"""Administrator-only scenario management, user controls and aggregate analytics."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import require_admin
from app.models import (
    AdminAuditLog,
    AnalysisHistory,
    DeepfakeAttempt,
    Scenario,
    ScenarioAttempt,
    ScenarioIndicator,
    ScenarioOption,
    User,
)
from app.schemas import (
    AdminAnalysisStats,
    AdminAnalytics,
    AdminMistakeRow,
    AdminOverview,
    AdminScenarioList,
    AdminScenarioStat,
    AdminUserList,
    AdminUserRow,
    AdminUserUpdateRequest,
    ScenarioAdmin,
    ScenarioCreate,
    ScenarioUpdate,
)
from app.services import admin_from_scenario, category_breakdown, daily_progress

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _slugify(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:160]
    return base or "scenario"


def _unique_slug(db: Session, title: str, exclude_id: str | None = None) -> str:
    base = _slugify(title)
    candidate = base
    n = 2
    while True:
        q = db.query(Scenario.id).filter(Scenario.slug == candidate)
        if exclude_id:
            q = q.filter(Scenario.id != exclude_id)
        if q.first() is None:
            return candidate
        candidate = f"{base}-{n}"
        n += 1


def _audit(db: Session, actor: User, action: str, target_type: str, target_id: str | None, detail: dict) -> None:
    db.add(AdminAuditLog(
        actor_id=actor.id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=json.dumps(detail),
    ))


def _get_scenario(db: Session, scenario_id: str) -> Scenario:
    scenario = (
        db.query(Scenario)
        .options(selectinload(Scenario.options), selectinload(Scenario.indicators))
        .filter(Scenario.id == scenario_id)
        .first()
    )
    if scenario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SCENARIO_NOT_FOUND", "message": "Scenario not found."},
        )
    return scenario


def _apply_fields(db: Session, scenario: Scenario, payload: ScenarioCreate | ScenarioUpdate) -> None:
    for field in (
        "title", "description", "category", "difficulty", "fictional_context",
        "message_content", "decision_prompt", "recommended_action",
    ):
        setattr(scenario, field, getattr(payload, field).strip())
    scenario.slug = _unique_slug(db, scenario.title, exclude_id=scenario.id)
    scenario.options.clear()
    scenario.indicators.clear()
    db.flush()
    for idx, opt in enumerate(payload.options):
        scenario.options.append(ScenarioOption(
            option_text=opt.option_text.strip(),
            option_key=opt.option_key.strip().upper(),
            is_correct=opt.is_correct,
            feedback=opt.feedback.strip(),
            position=idx,
        ))
    for idx, ind in enumerate(payload.indicators):
        scenario.indicators.append(ScenarioIndicator(
            indicator_text=ind.indicator_text.strip(),
            explanation=ind.explanation.strip(),
            position=idx,
        ))


@router.get("/overview", response_model=AdminOverview)
def overview(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    users = db.query(User).all()
    scenarios = db.query(Scenario).all()
    attempts = db.query(ScenarioAttempt).all()
    correct = sum(1 for a in attempts if a.is_correct)
    analyses = db.query(AnalysisHistory).all()
    avg_risk = round(sum(a.risk_score or 0 for a in analyses) / len(analyses), 1) if analyses else None
    deepfake_total = db.query(func.count(DeepfakeAttempt.id)).scalar() or 0

    return AdminOverview(
        user_count=len(users),
        learner_count=sum(1 for u in users if u.role == "learner"),
        admin_count=sum(1 for u in users if u.role == "admin"),
        scenario_count=len(scenarios),
        published_count=sum(1 for s in scenarios if s.status == "published"),
        draft_count=sum(1 for s in scenarios if s.status == "draft"),
        total_attempts=len(attempts),
        overall_accuracy=round(correct / len(attempts) * 100, 1) if attempts else None,
        analyses_saved=len(analyses),
        deepfake_attempts=int(deepfake_total),
        avg_risk_score=avg_risk,
    )


@router.get("/scenarios", response_model=AdminScenarioList)
def list_admin_scenarios(
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = db.query(Scenario)
    if status_filter:
        query = query.filter(Scenario.status == status_filter)
    if category:
        query = query.filter(Scenario.category == category)
    if difficulty:
        query = query.filter(Scenario.difficulty == difficulty)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(or_(Scenario.title.ilike(term), Scenario.description.ilike(term)))
    total = query.count()
    rows = (
        query.options(selectinload(Scenario.options), selectinload(Scenario.indicators))
        .order_by(Scenario.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"items": [admin_from_scenario(s) for s in rows], "total": total, "page": page, "page_size": page_size}


@router.get("/scenarios/{scenario_id}", response_model=ScenarioAdmin)
def get_admin_scenario(
    scenario_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return admin_from_scenario(_get_scenario(db, scenario_id))


@router.post("/scenarios", response_model=ScenarioAdmin, status_code=status.HTTP_201_CREATED)
def create_scenario(
    payload: ScenarioCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if payload.status == "published":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "PUBLISH_REQUIRED", "message": "Create a draft, then use Publish after review."},
        )
    scenario = Scenario(status="draft", created_by=admin.id)
    db.add(scenario)
    _apply_fields(db, scenario, payload)
    _audit(db, admin, "create_scenario", "scenario", scenario.id, {"title": scenario.title})
    db.commit()
    db.refresh(scenario)
    return admin_from_scenario(_get_scenario(db, scenario.id))


@router.put("/scenarios/{scenario_id}", response_model=ScenarioAdmin)
def update_scenario(
    scenario_id: str,
    payload: ScenarioUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    scenario = _get_scenario(db, scenario_id)
    if scenario.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ARCHIVED", "message": "Archived scenarios cannot be edited. Restore by publishing first."},
        )
    previous_status = scenario.status
    scenario.status = "draft" if payload.status == "draft" else scenario.status
    _apply_fields(db, scenario, payload)
    _audit(db, admin, "update_scenario", "scenario", scenario.id, {"previous_status": previous_status})
    db.commit()
    return admin_from_scenario(_get_scenario(db, scenario_id))


@router.delete("/scenarios/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scenario(
    scenario_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    scenario = _get_scenario(db, scenario_id)
    _audit(db, admin, "delete_scenario", "scenario", scenario.id, {"title": scenario.title})
    db.delete(scenario)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _transition(db: Session, admin: User, scenario_id: str, new_status: str) -> ScenarioAdmin:
    scenario = _get_scenario(db, scenario_id)
    if new_status == "published":
        if not scenario.title.strip() or not scenario.description.strip() or not scenario.fictional_context.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "INCOMPLETE_SCENARIO", "message": "Fill in all scenario fields before publishing."},
            )
        if len(scenario.options) < 2 or sum(1 for o in scenario.options if o.is_correct) != 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "INVALID_ANSWER_KEY", "message": "A published scenario needs 2 to 4 options and exactly one correct answer."},
            )
        if len(scenario.indicators) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "MISSING_INDICATORS", "message": "Add at least two warning signs before publishing."},
            )
    previous_status = scenario.status
    scenario.status = new_status
    _audit(db, admin, f"set_status_{new_status}", "scenario", scenario.id, {"previous_status": previous_status})
    db.commit()
    return admin_from_scenario(_get_scenario(db, scenario_id))


@router.post("/scenarios/{scenario_id}/publish", response_model=ScenarioAdmin)
def publish_scenario(scenario_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return _transition(db, admin, scenario_id, "published")


@router.post("/scenarios/{scenario_id}/unpublish", response_model=ScenarioAdmin)
def unpublish_scenario(scenario_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return _transition(db, admin, scenario_id, "draft")


@router.post("/scenarios/{scenario_id}/archive", response_model=ScenarioAdmin)
def archive_scenario(scenario_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return _transition(db, admin, scenario_id, "archived")


def _parse_date(value: str | None, end: bool = False) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_DATE", "message": "Use an ISO date such as 2026-12-24."},
        )
    return dt.replace(hour=23, minute=59, second=59) if end and len(value) == 10 else dt


@router.get("/analytics", response_model=AdminAnalytics)
def analytics(
    category: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    start, end = _parse_date(date_from), _parse_date(date_to, end=True)
    query = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .join(Scenario, Scenario.id == ScenarioAttempt.scenario_id)
    )
    if category:
        query = query.filter(Scenario.category == category)
    if start:
        query = query.filter(ScenarioAttempt.completed_at >= start)
    if end:
        query = query.filter(ScenarioAttempt.completed_at <= end)
    attempts = query.all()

    grouped: dict[str, list[ScenarioAttempt]] = {}
    for a in attempts:
        grouped.setdefault(a.scenario_id, []).append(a)
    stats = [
        AdminScenarioStat(
            scenario_id=s_id,
            title=rows[0].scenario.title,
            category=rows[0].scenario.category,
            difficulty=rows[0].scenario.difficulty,
            status=rows[0].scenario.status,
            attempts=len(rows),
            correct=sum(1 for a in rows if a.is_correct),
            accuracy=round(sum(1 for a in rows if a.is_correct) / len(rows) * 100, 1),
        )
        for s_id, rows in grouped.items()
    ]
    stats.sort(key=lambda x: -x.attempts)

    mistakes = [
        AdminMistakeRow(
            scenario_id=s.scenario_id,
            title=s.title,
            category=s.category,
            incorrect_count=s.attempts - s.correct,
            total_attempts=s.attempts,
            miss_rate=round((s.attempts - s.correct) / s.attempts * 100, 1),
        )
        for s in stats
        if (s.attempts - s.correct) > 0
    ]
    mistakes.sort(key=lambda m: (-m.miss_rate, -m.incorrect_count))

    analyses = db.query(AnalysisHistory).all()
    analysis_stats = AdminAnalysisStats(
        total_saved=len(analyses),
        by_classification=dict(Counter(a.classification for a in analyses)),
        by_risk_level=dict(Counter((a.risk_level or "low") for a in analyses)),
        by_model=dict(Counter((a.model_name or "logistic_regression") for a in analyses)),
    )

    return AdminAnalytics(
        by_scenario=stats,
        by_category=category_breakdown(attempts),
        daily=daily_progress(attempts),
        common_mistakes=mistakes[:6],
        analysis_stats=analysis_stats,
    )


@router.get("/users", response_model=AdminUserList)
def list_users(
    q: str | None = Query(default=None, max_length=120),
    role: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(or_(User.full_name.ilike(term), User.email.ilike(term)))
    total = query.count()
    rows = query.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    counts = {
        user_id: (int(total_c or 0), int(correct_c or 0))
        for user_id, total_c, correct_c in db.query(
            ScenarioAttempt.user_id,
            func.count(ScenarioAttempt.id),
            func.sum(case((ScenarioAttempt.is_correct.is_(True), 1), else_=0)),
        ).group_by(ScenarioAttempt.user_id).all()
    }
    items = [
        AdminUserRow(
            id=u.id,
            full_name=u.full_name,
            email=u.email,
            role=u.role,
            is_active=u.is_active,
            avatar_key=u.avatar_key or "grid",
            xp=u.xp or 0,
            level=u.level or 1,
            created_at=u.created_at,
            attempts=counts.get(u.id, (0, 0))[0],
            correct=counts.get(u.id, (0, 0))[1],
        )
        for u in rows
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.patch("/users/{user_id}", response_model=AdminUserRow)
def update_user(
    user_id: str,
    payload: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "User not found."},
        )
    if target.id == admin.id and (payload.role == "learner" or payload.is_active is False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "SELF_MODIFICATION_BLOCKED", "message": "You cannot demote or deactivate your own admin account."},
        )
    changes: dict = {}
    if payload.role is not None and payload.role != target.role:
        changes["role"] = [target.role, payload.role]
        target.role = payload.role
    if payload.is_active is not None and payload.is_active != target.is_active:
        changes["is_active"] = [target.is_active, payload.is_active]
        target.is_active = payload.is_active
    if changes:
        _audit(db, admin, "update_user", "user", target.id, changes)
        db.commit()
        db.refresh(target)

    total_c, correct_c = db.query(
        func.count(ScenarioAttempt.id),
        func.sum(case((ScenarioAttempt.is_correct.is_(True), 1), else_=0)),
    ).filter(ScenarioAttempt.user_id == target.id).first() or (0, 0)

    return AdminUserRow(
        id=target.id,
        full_name=target.full_name,
        email=target.email,
        role=target.role,
        is_active=target.is_active,
        avatar_key=target.avatar_key or "grid",
        xp=target.xp or 0,
        level=target.level or 1,
        created_at=target.created_at,
        attempts=int(total_c or 0),
        correct=int(correct_c or 0),
    )
