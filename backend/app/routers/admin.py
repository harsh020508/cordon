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
    Assessment,
    AssessmentAttempt,
    Dataset,
    DeepfakeAttempt,
    MLModelVersion,
    ModelTrainingRun,
    Scenario,
    ScenarioAttempt,
    ScenarioIndicator,
    ScenarioOption,
    ThreatDetection,
    User,
)
from app.schemas import (
    AdminAnalysisStats,
    AdminAnalytics,
    AdminAssessmentDomainStat,
    AdminMistakeRow,
    AdminOverview,
    AdminScenarioList,
    AdminScenarioStat,
    AdminUserList,
    AdminUserRow,
    AdminUserUpdateRequest,
    AuditLogList,
    AuditLogRow,
    ScenarioAdmin,
    ScenarioCreate,
    ScenarioUpdate,
    WeakDomainItem,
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


DETECTION_CATEGORY_MAP = {
    "network_security": "network_intrusion",
    "malware_awareness": "malware",
}


def _domain_weak(items: list[AssessmentAttempt], db: Session) -> tuple[list[dict], list[WeakDomainItem]]:
    grouped: dict[str, list[AssessmentAttempt]] = {}
    for a in items:
        assessment = db.get(Assessment, a.assessment_id)
        if assessment is not None:
            grouped.setdefault(assessment.domain, []).append(a)
    stats = [
        AdminAssessmentDomainStat(
            domain=domain,
            attempts=len(rows),
            average_score=round(sum(r.score for r in rows) / len(rows), 1),
            best_score=max(r.score for r in rows),
        )
        for domain, rows in sorted(grouped.items())
    ]
    weak = sorted(stats, key=lambda s: (s.average_score or 0.0, -s.attempts))[:3]
    weak_items = [
        WeakDomainItem(domain=s.domain, average_score=s.average_score or 0.0, attempts=s.attempts)
        for s in weak
        if (s.average_score or 0.0) < 65
    ]
    return [s.model_dump() for s in stats], weak_items


@router.get("/overview", response_model=AdminOverview)
def overview(
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    start, end = _parse_date(date_from), _parse_date(date_to, end=True)
    users = db.query(User).all()
    scenarios = db.query(Scenario).all()
    attempt_query = db.query(ScenarioAttempt)
    if category:
        attempt_query = attempt_query.join(Scenario, Scenario.id == ScenarioAttempt.scenario_id).filter(Scenario.category == category)
    if start:
        attempt_query = attempt_query.filter(ScenarioAttempt.completed_at >= start)
    if end:
        attempt_query = attempt_query.filter(ScenarioAttempt.completed_at <= end)
    attempts = attempt_query.all()
    correct = sum(1 for a in attempts if a.is_correct)
    analyses = db.query(AnalysisHistory).all()
    avg_risk = round(sum(a.risk_score or 0 for a in analyses) / len(analyses), 1) if analyses else None
    deepfake_total = db.query(func.count(DeepfakeAttempt.id)).scalar() or 0
    datasets = db.query(Dataset).all()
    runs = db.query(ModelTrainingRun).all()
    versions = db.query(MLModelVersion).all()
    detection_query = db.query(ThreatDetection)
    if category:
        detection_query = detection_query.filter(
            ThreatDetection.category == DETECTION_CATEGORY_MAP.get(category, category)
        )
    if start:
        detection_query = detection_query.filter(ThreatDetection.created_at >= start)
    if end:
        detection_query = detection_query.filter(ThreatDetection.created_at <= end)
    detections = detection_query.all()
    assessment_query = db.query(AssessmentAttempt)
    if start:
        assessment_query = assessment_query.filter(AssessmentAttempt.completed_at >= start)
    if end:
        assessment_query = assessment_query.filter(AssessmentAttempt.completed_at <= end)
    assessment_attempts = assessment_query.all()
    _assessment_by_domain, weak_domain_items = _domain_weak(assessment_attempts, db)
    learners = [u for u in users if u.role == "learner"]
    published = [s for s in scenarios if s.status == "published"]
    active_learners = {a.user_id for a in attempts} | {a.user_id for a in assessment_attempts}
    completion_rate = (
        round(len(active_learners) / len(learners) * 100, 1) if learners else None
    )
    audit_rows = (
        db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(6).all()
    )
    actor_ids = {r.actor_id for r in audit_rows if r.actor_id}
    actor_names = (
        {u.id: u.full_name for u in db.query(User).filter(User.id.in_(actor_ids)).all()}
        if actor_ids else {}
    )
    recent_activity = []
    for r in audit_rows:
        try:
            detail = json.loads(r.detail or "{}")
        except (TypeError, json.JSONDecodeError):
            detail = {}
        recent_activity.append({
            "id": r.id,
            "actor_name": actor_names.get(r.actor_id or ""),
            "action": r.action,
            "target_type": r.target_type,
            "target_id": r.target_id,
            "detail": detail,
            "created_at": r.created_at.isoformat(),
        })

    return AdminOverview(
        user_count=len(users),
        learner_count=len(learners),
        admin_count=sum(1 for u in users if u.role == "admin"),
        inactive_users=sum(1 for u in users if not u.is_active),
        active_users=sum(1 for u in users if u.is_active),
        scenario_count=len(scenarios),
        published_count=len(published),
        draft_count=sum(1 for s in scenarios if s.status == "draft"),
        total_attempts=len(attempts),
        overall_accuracy=round(correct / len(attempts) * 100, 1) if attempts else None,
        analyses_saved=len(analyses),
        deepfake_attempts=int(deepfake_total),
        avg_risk_score=avg_risk,
        datasets_count=len(datasets),
        validated_datasets=sum(1 for d in datasets if d.status == "validated"),
        model_versions_count=len(versions),
        active_models=sum(1 for v in versions if v.is_active),
        training_runs_count=len(runs),
        failed_training_runs=sum(1 for r in runs if r.status == "failed"),
        detection_count=len(detections),
        detections_by_category=dict(Counter(d.category for d in detections)),
        detections_by_severity=dict(Counter(d.severity for d in detections)),
        assessments_count=db.query(func.count(Assessment.id)).scalar() or 0,
        assessment_attempts=len(assessment_attempts),
        avg_assessment_score=(
            round(sum(a.score for a in assessment_attempts) / len(assessment_attempts), 1)
            if assessment_attempts else None
        ),
        simulation_completion_rate=completion_rate,
        active_model_rows=[
            {
                "id": v.id,
                "name": v.name,
                "task": v.task,
                "algorithm": v.algorithm,
                "version": v.version,
                "activated_at": v.activated_at.isoformat() if v.activated_at else None,
            }
            for v in versions if v.is_active
        ],
        weak_domains=weak_domain_items,
        recent_activity=recent_activity,
    )


@router.get("/audit-logs", response_model=AuditLogList)
def audit_logs(
    action: str | None = Query(default=None),
    target_type: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = db.query(AdminAuditLog)
    if action:
        query = query.filter(AdminAuditLog.action == action)
    if target_type:
        query = query.filter(AdminAuditLog.target_type == target_type)
    start, end = _parse_date(date_from), _parse_date(date_to, end=True)
    if start:
        query = query.filter(AdminAuditLog.created_at >= start)
    if end:
        query = query.filter(AdminAuditLog.created_at <= end)
    total = query.count()
    rows = (
        query.order_by(AdminAuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    actor_ids = {r.actor_id for r in rows if r.actor_id}
    names = {
        u.id: u.full_name
        for u in db.query(User).filter(User.id.in_(actor_ids)).all()
    } if actor_ids else {}
    items = []
    for r in rows:
        try:
            detail = json.loads(r.detail or "{}")
        except (TypeError, json.JSONDecodeError):
            detail = {}
        items.append(AuditLogRow(
            id=r.id,
            actor_id=r.actor_id,
            actor_name=names.get(r.actor_id or ""),
            action=r.action,
            target_type=r.target_type,
            target_id=r.target_id,
            detail=detail,
            created_at=r.created_at,
        ).model_dump())
    return {"items": items, "total": total, "page": page, "page_size": page_size}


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

    aq = db.query(AssessmentAttempt).join(Assessment, Assessment.id == AssessmentAttempt.assessment_id)
    if start:
        aq = aq.filter(AssessmentAttempt.completed_at >= start)
    if end:
        aq = aq.filter(AssessmentAttempt.completed_at <= end)
    if category:
        mapped_domain = "phishing_social" if category == "phishing" else category
        aq = aq.filter(Assessment.domain == mapped_domain)
    assessment_by_domain, weak_domains = _domain_weak(aq.all(), db)

    return AdminAnalytics(
        by_scenario=stats,
        by_category=category_breakdown(attempts),
        daily=daily_progress(attempts),
        common_mistakes=mistakes[:6],
        analysis_stats=analysis_stats,
        assessment_by_domain=assessment_by_domain,
        weak_domains=weak_domains,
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
