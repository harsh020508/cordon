"""Scenario catalogue, detail and server-side scoring with XP, streaks and badges."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user, get_optional_user
from app.models import Scenario, ScenarioAttempt, User, utcnow
from app.schemas import AttemptResult, AttemptSubmission, ScenarioList, ScenarioPublic
from app.services import (
    attempt_result,
    award_user_xp_and_streak,
    evaluate_achievements,
    public_from_scenario,
    summary_from_scenario,
    user_attempt_map,
    xp_for_difficulty,
)

router = APIRouter(prefix="/api/v1", tags=["scenarios"])


@router.get("/scenarios", response_model=ScenarioList)
def list_scenarios(
    category: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(Scenario).filter(Scenario.status == "published")
    if category:
        # Accept friendly alias "qr_code" for "suspicious_link".
        mapped_cat = "suspicious_link" if category == "qr_code" else category
        query = query.filter(Scenario.category == mapped_cat)
    if difficulty:
        mapped_diff = {"easy": "beginner", "medium": "intermediate", "hard": "advanced"}.get(difficulty, difficulty)
        query = query.filter(Scenario.difficulty == mapped_diff)
    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.filter(or_(Scenario.title.ilike(term), Scenario.description.ilike(term)))
    total = query.count()
    difficulty_rank = case({"beginner": 0, "intermediate": 1, "advanced": 2}, value=Scenario.difficulty)
    rows = query.order_by(difficulty_rank, Scenario.title).offset((page - 1) * page_size).limit(page_size).all()
    attempts = user_attempt_map(db, user.id) if user else {}
    return {
        "items": [summary_from_scenario(s, attempts.get(s.id)) for s in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/scenarios/{scenario_id}", response_model=ScenarioPublic)
def get_scenario(
    scenario_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    scenario = (
        db.query(Scenario)
        .options(selectinload(Scenario.options))
        .filter(Scenario.id == scenario_id, Scenario.status == "published")
        .first()
    )
    if scenario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SCENARIO_NOT_FOUND", "message": "Scenario not found."},
        )
    attempts = user_attempt_map(db, user.id) if user else {}
    return public_from_scenario(scenario, attempts.get(scenario.id))


@router.post("/scenarios/{scenario_id}/attempts", response_model=AttemptResult)
def submit_attempt(
    scenario_id: str,
    payload: AttemptSubmission,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scenario = (
        db.query(Scenario)
        .options(selectinload(Scenario.options), selectinload(Scenario.indicators))
        .filter(Scenario.id == scenario_id, Scenario.status == "published")
        .first()
    )
    if scenario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "SCENARIO_NOT_FOUND", "message": "Scenario not found."},
        )
    option = next((o for o in scenario.options if o.id == payload.option_id), None)
    if option is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_OPTION", "message": "Choose one of the listed options."},
        )

    existing = (
        db.query(ScenarioAttempt)
        .options(
            selectinload(ScenarioAttempt.scenario).selectinload(Scenario.options),
            selectinload(ScenarioAttempt.scenario).selectinload(Scenario.indicators),
            selectinload(ScenarioAttempt.selected_option),
        )
        .filter(ScenarioAttempt.user_id == user.id, ScenarioAttempt.scenario_id == scenario.id)
        .first()
    )
    if existing is not None:
        return attempt_result(existing, duplicate=True, user=user)

    xp_earned = xp_for_difficulty(scenario.difficulty) if option.is_correct else 0
    attempt = ScenarioAttempt(
        user_id=user.id,
        scenario_id=scenario.id,
        selected_option_id=option.id,
        is_correct=option.is_correct,
        score=100 if option.is_correct else 0,
        xp_earned=xp_earned,
        duration_seconds=payload.duration_seconds,
        started_at=utcnow(),
        completed_at=utcnow(),
    )
    attempt.scenario = scenario
    attempt.selected_option = option
    db.add(attempt)
    newly_unlocked = []
    try:
        award_user_xp_and_streak(user, xp_earned)
        db.flush()
        newly_unlocked = evaluate_achievements(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(ScenarioAttempt)
            .options(
                selectinload(ScenarioAttempt.scenario).selectinload(Scenario.options),
                selectinload(ScenarioAttempt.scenario).selectinload(Scenario.indicators),
                selectinload(ScenarioAttempt.selected_option),
            )
            .filter(ScenarioAttempt.user_id == user.id, ScenarioAttempt.scenario_id == scenario.id)
            .first()
        )
        if existing is None:
            raise
        return attempt_result(existing, duplicate=True, user=user)
    db.refresh(attempt)
    db.refresh(user)
    return attempt_result(attempt, duplicate=False, user=user, newly_unlocked=newly_unlocked)
