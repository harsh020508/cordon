"""Learner dashboard, attempt history, progress and personalised recommendations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user
from app.models import ScenarioAttempt, User
from app.schemas import (
    AttemptList,
    DashboardResponse,
    ProgressResponse,
    RecommendationList,
)
from app.services import (
    accuracy_pct,
    category_breakdown,
    dashboard_data,
    daily_progress,
    history_items,
    personalised_insights,
    recommendations_for,
)

router = APIRouter(prefix="/api/v1", tags=["learner"])


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return dashboard_data(db, user)


@router.get("/attempts/me", response_model=AttemptList)
def my_attempts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .filter(ScenarioAttempt.user_id == user.id)
    )
    total = query.count()
    rows = query.order_by(ScenarioAttempt.completed_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"items": history_items(rows), "total": total, "page": page, "page_size": page_size}


@router.get("/progress/me", response_model=ProgressResponse)
def my_progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .filter(ScenarioAttempt.user_id == user.id)
        .all()
    )
    correct = sum(1 for a in rows if a.is_correct)
    return ProgressResponse(
        completed=len(rows),
        correct=correct,
        accuracy=accuracy_pct(correct, len(rows)),
        by_category=category_breakdown(rows),
        progress_over_time=daily_progress(rows),
    )


@router.get("/recommendations/me", response_model=RecommendationList)
def my_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempts = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .filter(ScenarioAttempt.user_id == user.id)
        .all()
    )
    recs = recommendations_for(db, user)
    return RecommendationList(items=recs, insights=personalised_insights(attempts, recs))
