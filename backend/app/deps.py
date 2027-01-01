"""Authentication and role dependencies supporting JWT + legacy DB sessions."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import RevokedToken, Session as UserSession, User, utcnow
from app.security import decode_jwt, hash_token


def extract_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip() or None
    return request.cookies.get(settings.cookie_name)


def resolve_user(request: Request, db: Session) -> User | None:
    token = extract_token(request)
    if not token:
        return None

    # Prefer HS256 JWT verification when token has three dot-separated segments.
    if token.count(".") == 2:
        payload = decode_jwt(token)
        if payload is None:
            return None
        jti = str(payload["jti"])
        if db.query(RevokedToken.id).filter(RevokedToken.jti == jti).first() is not None:
            return None
        user = db.get(User, str(payload["sub"]))
        if user is None or not user.is_active:
            return None
        return user

    # Fallback: legacy opaque DB session token.
    row = db.query(UserSession).filter(UserSession.token_hash == hash_token(token)).first()
    if row is None or row.expires_at <= utcnow():
        return None
    user = db.get(User, row.user_id)
    if user is None or not user.is_active:
        return None
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    return resolve_user(request, db)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = resolve_user(request, db)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTH_REQUIRED", "message": "Sign in to continue."},
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Administrator access is required."},
        )
    return user
