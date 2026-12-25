"""Gamification, achievements, challenges and privacy-safe leaderboard endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user
from app.models import DeepfakeAttempt, ScenarioAttempt, User
from app.schemas import GamificationResponse, LeaderboardEntry, LeaderboardResponse
from app.services import (
    accuracy_pct,
    achievements_for,
    challenges_for,
    level_info,
)

router = APIRouter(prefix="/api/v1", tags=["gamification"])


@router.get("/gamification/me", response_model=GamificationResponse)
def my_gamification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempts = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .filter(ScenarioAttempt.user_id == user.id)
        .all()
    )
    deepfake_rows = db.query(DeepfakeAttempt).filter(DeepfakeAttempt.user_id == user.id).all()
    deepfake_count = len(deepfake_rows)
    deepfake_langs_count = len({getattr(r, "language_code", "en") or "en" for r in deepfake_rows})
    lvl, title, to_next, pct = level_info(user.xp or 0)
    return GamificationResponse(
        xp=user.xp or 0,
        level=lvl,
        level_title=title,
        xp_to_next_level=to_next,
        level_progress_pct=pct,
        streak_days=user.streak_days or 0,
        best_streak=user.best_streak or 0,
        achievements=achievements_for(db, user),
        challenges=challenges_for(
            attempts,
            deepfake_count=int(deepfake_count),
            deepfake_langs_count=int(deepfake_langs_count),
        ),
    )


@router.get("/leaderboard", response_model=LeaderboardResponse)
def leaderboard(
    limit: int = Query(default=25, ge=5, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Real DB leaderboard rankings. Emails are never returned."""
    users = (
        db.query(User)
        .filter(User.is_active.is_(True), User.role == "learner")
        .order_by(User.xp.desc(), User.streak_days.desc(), User.created_at.asc())
        .all()
    )
    counts = {
        uid: (int(total or 0), int(correct or 0))
        for uid, total, correct in db.query(
            ScenarioAttempt.user_id,
            func.count(ScenarioAttempt.id),
            func.sum(case((ScenarioAttempt.is_correct.is_(True), 1), else_=0)),
        ).group_by(ScenarioAttempt.user_id).all()
    }

    entries: list[LeaderboardEntry] = []
    current_rank: int | None = None
    for idx, u in enumerate(users, start=1):
        completed, correct = counts.get(u.id, (0, 0))
        if u.id == user.id:
            current_rank = idx
        if idx <= limit:
            entries.append(
                LeaderboardEntry(
                    rank=idx,
                    user_id=u.id,
                    display_name=u.full_name,
                    avatar_key=u.avatar_key or "grid",
                    level=u.level or 1,
                    xp=u.xp or 0,
                    completed=completed,
                    accuracy=accuracy_pct(correct, completed),
                    streak_days=u.streak_days or 0,
                    is_current_user=u.id == user.id,
                )
            )

    return LeaderboardResponse(entries=entries, current_user_rank=current_rank)
