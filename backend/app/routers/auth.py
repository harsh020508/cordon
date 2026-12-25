"""Registration, JWT login/logout, password reset and profile endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import extract_token, get_current_user
from app.limiter import limiter
from app.models import PasswordResetToken, RevokedToken, Session as UserSession, User, utcnow
from app.schemas import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetRequestResponse,
    ProfileUpdateRequest,
    RegisterRequest,
    UserPublic,
)
from app.security import (
    create_jwt,
    decode_jwt,
    generate_session_token,
    hash_password,
    hash_token,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

ALLOWED_AVATARS = {"grid", "crosshair", "shield", "signal", "node", "hex"}


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.session_hours * 3600,
        path="/",
    )


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_auth)
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_EXISTS", "message": "That email is already registered. Sign in instead."},
        )
    avatar = payload.avatar_key if payload.avatar_key in ALLOWED_AVATARS else "grid"
    user = User(
        full_name=payload.full_name,
        email=email,
        password_hash=hash_password(payload.password),
        role="learner",
        is_active=True,
        avatar_key=avatar,
        xp=0,
        level=1,
        streak_days=0,
        best_streak=0,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=UserPublic)
@limiter.limit(settings.rate_limit_auth)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    # Same response and comparable Argon2 work when email is missing or password is wrong.
    valid = verify_password(
        payload.password,
        user.password_hash if user else "$argon2id$v=19$m=65536,t=2,p=2$invalidthereisnosuchuser0000000000000000000000",
    )
    if user is None or not valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
        )
    token, _jti, _expires_at = create_jwt(user.id, user.role)
    _set_session_cookie(response, token)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = extract_token(request)
    if token:
        if token.count(".") == 2:
            payload = decode_jwt(token)
            if payload:
                jti = str(payload["jti"])
                if db.query(RevokedToken.id).filter(RevokedToken.jti == jti).first() is None:
                    exp_ts = payload.get("exp")
                    expires_at = (
                        datetime.fromtimestamp(exp_ts)
                        if isinstance(exp_ts, (int, float))
                        else utcnow() + timedelta(hours=settings.session_hours)
                    )
                    db.add(
                        RevokedToken(
                            jti=jti,
                            user_id=str(payload["sub"]),
                            expires_at=expires_at,
                            revoked_at=utcnow(),
                        )
                    )
                    db.commit()
        else:
            db.query(UserSession).filter(UserSession.token_hash == hash_token(token)).delete(synchronize_session=False)
            db.commit()
    response.delete_cookie(key=settings.cookie_name, path="/")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/password-reset/request", response_model=PasswordResetRequestResponse)
@limiter.limit(settings.rate_limit_auth)
def request_password_reset(
    request: Request,
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    dev_token: str | None = None
    if user is not None:
        raw_token = generate_session_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=utcnow() + timedelta(minutes=settings.reset_token_minutes),
                created_at=utcnow(),
            )
        )
        db.commit()
        if settings.expose_dev_reset_token:
            dev_token = raw_token

    return PasswordResetRequestResponse(
        message="If an active account matches that email, a password reset token has been issued.",
        expires_in_minutes=settings.reset_token_minutes,
        dev_reset_token=dev_token,
    )


@router.post("/password-reset/confirm", status_code=status.HTTP_200_OK)
@limiter.limit(settings.rate_limit_auth)
def confirm_password_reset(
    request: Request,
    payload: PasswordResetConfirm,
    db: Session = Depends(get_db),
):
    row = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == hash_token(payload.token.strip()),
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > utcnow(),
        )
        .first()
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_RESET_TOKEN", "message": "This reset token is invalid or has expired."},
        )
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_RESET_TOKEN", "message": "This reset token is invalid or has expired."},
        )
    user.password_hash = hash_password(payload.new_password)
    row.used_at = utcnow()
    # Invalidate legacy opaque sessions after password change.
    db.query(UserSession).filter(UserSession.user_id == user.id).delete(synchronize_session=False)
    db.commit()
    return {"status": "ok", "message": "Password updated. Sign in with your new password."}


@router.get("/me", response_model=UserPublic)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserPublic)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.full_name = payload.full_name
    if payload.avatar_key is not None:
        if payload.avatar_key not in ALLOWED_AVATARS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "INVALID_AVATAR", "message": "Choose one of the available profile glyphs."},
            )
        user.avatar_key = payload.avatar_key
    db.commit()
    db.refresh(user)
    return user
