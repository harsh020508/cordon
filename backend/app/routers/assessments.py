"""Domain assessments: questions, server-side grading, history and progress."""

from __future__ import annotations

import json
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_optional_user
from app.models import Assessment, AssessmentAttempt, AssessmentQuestion, User, utcnow
from app.schemas import (
    AssessmentAnswerResult,
    AssessmentAttemptHistoryItem,
    AssessmentAttemptRequest,
    AssessmentAttemptResult,
    AssessmentDetail,
    AssessmentQuestionPublic,
    AssessmentSummary,
    DomainPerformance,
)
from app.services import accuracy_pct, award_user_xp_and_streak, evaluate_achievements

router = APIRouter(prefix="/api/v1/assessments", tags=["assessments"])


def _options(question: AssessmentQuestion) -> list[dict]:
    try:
        raw = json.loads(question.options_json or "[]")
    except json.JSONDecodeError:
        raw = []
    return [o for o in raw if isinstance(o, dict) and "key" in o and "text" in o]


def _summary(db: Session, assessment: Assessment, user: User | None) -> AssessmentSummary:
    attempts = []
    if user is not None:
        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.user_id == user.id,
            AssessmentAttempt.assessment_id == assessment.id,
        ).all()
    return AssessmentSummary(
        id=assessment.id,
        slug=assessment.slug,
        title=assessment.title,
        domain=assessment.domain,
        difficulty=assessment.difficulty,
        description=assessment.description,
        question_count=len(assessment.questions),
        best_score=max((a.score for a in attempts), default=None),
        attempts=len(attempts),
    )


def _grade(assessment: Assessment, answers: dict[str, str]) -> tuple[list[AssessmentAnswerResult], int, int]:
    results: list[AssessmentAnswerResult] = []
    correct = 0
    for q in assessment.questions:
        selected = answers.get(q.id)
        selected_key = str(selected).strip().upper() if selected is not None else None
        valid_keys = {str(o["key"]).upper() for o in _options(q)}
        if selected_key not in valid_keys:
            selected_key = None
        is_correct = selected_key == q.correct_key.upper()
        if is_correct:
            correct += 1
        results.append(AssessmentAnswerResult(
            question_id=q.id,
            prompt=q.prompt,
            selected_key=selected_key,
            correct_key=q.correct_key,
            is_correct=is_correct,
            explanation=q.explanation,
            points=q.points if is_correct else 0,
        ))
    return results, correct, len(assessment.questions)


def _attempt_response(
    attempt: AssessmentAttempt,
    assessment: Assessment,
    results: list[AssessmentAnswerResult],
    user: User,
    duplicate: bool = False,
    newly_unlocked: list | None = None,
) -> AssessmentAttemptResult:
    return AssessmentAttemptResult(
        id=attempt.id,
        assessment_id=assessment.id,
        assessment_title=assessment.title,
        domain=assessment.domain,
        score=attempt.score,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        xp_earned=attempt.xp_earned,
        total_xp=user.xp or 0,
        level=user.level or 1,
        streak_days=user.streak_days or 0,
        newly_unlocked=newly_unlocked or [],
        duplicate=duplicate,
        results=results,
        duration_seconds=attempt.duration_seconds,
        completed_at=attempt.completed_at,
    )


@router.get("")
def list_assessments(
    domain: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(Assessment)
    if domain:
        query = query.filter(Assessment.domain == domain)
    if difficulty:
        mapped_diff = {"easy": "beginner", "medium": "intermediate", "hard": "advanced"}.get(
            difficulty, difficulty
        )
        query = query.filter(Assessment.difficulty == mapped_diff)
    rows = query.order_by(Assessment.domain, Assessment.title).all()
    return {"items": [_summary(db, a, user).model_dump() for a in rows]}


@router.get("/me/history")
def my_assessment_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id)
    total = query.count()
    rows = (
        query.order_by(AssessmentAttempt.completed_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = []
    for r in rows:
        assessment = db.get(Assessment, r.assessment_id)
        items.append(AssessmentAttemptHistoryItem(
            id=r.id,
            assessment_id=r.assessment_id,
            assessment_title=assessment.title if assessment else "Assessment",
            domain=assessment.domain if assessment else "",
            score=r.score,
            correct_count=r.correct_count,
            total_questions=r.total_questions,
            xp_earned=r.xp_earned,
            duration_seconds=r.duration_seconds,
            completed_at=r.completed_at,
        ).model_dump())
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/me/progress")
def my_assessment_progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).all()
    grouped: dict[str, list[AssessmentAttempt]] = {}
    for r in rows:
        assessment = db.get(Assessment, r.assessment_id)
        if assessment is None:
            continue
        grouped.setdefault(assessment.domain, []).append(r)
    by_domain = [
        DomainPerformance(
            domain=domain,
            attempts=len(attempts),
            average_score=round(sum(a.score for a in attempts) / len(attempts), 1),
            best_score=max(a.score for a in attempts),
            last_attempt_at=max(a.completed_at for a in attempts),
        )
        for domain, attempts in sorted(grouped.items())
    ]
    return {
        "total_attempts": len(rows),
        "average_score": round(sum(r.score for r in rows) / len(rows), 1) if rows else None,
        "by_domain": [d.model_dump() for d in by_domain],
    }


@router.get("/{assessment_id}", response_model=AssessmentDetail)
def get_assessment(
    assessment_id: str,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    assessment = db.query(Assessment).filter(
        (Assessment.id == assessment_id) | (Assessment.slug == assessment_id)
    ).first()
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSESSMENT_NOT_FOUND", "message": "Assessment not found."},
        )
    summary = _summary(db, assessment, user)
    questions = [
        AssessmentQuestionPublic(
            id=q.id,
            position=q.position,
            prompt=q.prompt,
            options=_options(q),
            points=q.points,
        )
        for q in assessment.questions
    ]
    return AssessmentDetail(**summary.model_dump(), questions=questions)


@router.post("/{assessment_id}/attempts", response_model=AssessmentAttemptResult)
def submit_assessment_attempt(
    assessment_id: str,
    payload: AssessmentAttemptRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assessment = db.query(Assessment).filter(
        (Assessment.id == assessment_id) | (Assessment.slug == assessment_id)
    ).first()
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ASSESSMENT_NOT_FOUND", "message": "Assessment not found."},
        )
    if not assessment.questions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ASSESSMENT_EMPTY", "message": "This assessment has no questions."},
        )

    if payload.submission_key:
        existing = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.submission_key == payload.submission_key,
            AssessmentAttempt.user_id == user.id,
        ).first()
        if existing is not None:
            if existing.assessment_id != assessment.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={"code": "SUBMISSION_KEY_REUSED", "message": "Submission key belongs to another assessment."},
                )
            saved_answers = json.loads(existing.answers_json or "{}")
            results, _, _ = _grade(assessment, saved_answers)
            return _attempt_response(existing, assessment, results, user, duplicate=True)

    question_ids = {q.id for q in assessment.questions}
    unknown = [qid for qid in payload.answers.keys() if qid not in question_ids]
    if unknown:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_QUESTION", "message": "Answers include a question that is not part of this assessment."},
        )

    results, correct, total = _grade(assessment, payload.answers)
    score = round(correct / total * 100) if total else 0
    xp_earned = 40 if score >= 80 else (25 if score >= 60 else 10)

    attempt = AssessmentAttempt(
        user_id=user.id,
        assessment_id=assessment.id,
        answers_json=json.dumps(payload.answers),
        score=score,
        correct_count=correct,
        total_questions=total,
        xp_earned=xp_earned,
        duration_seconds=payload.duration_seconds,
        submission_key=payload.submission_key,
        started_at=utcnow(),
        completed_at=utcnow(),
    )
    db.add(attempt)
    newly_unlocked = []
    try:
        award_user_xp_and_streak(user, xp_earned)
        db.flush()
        newly_unlocked = evaluate_achievements(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = None
        if payload.submission_key:
            existing = db.query(AssessmentAttempt).filter(
                AssessmentAttempt.submission_key == payload.submission_key,
                AssessmentAttempt.user_id == user.id,
            ).first()
        if existing is None:
            raise
        saved_answers = json.loads(existing.answers_json or "{}")
        results, _, _ = _grade(assessment, saved_answers)
        return _attempt_response(existing, assessment, results, user, duplicate=True)
    db.refresh(attempt)
    db.refresh(user)
    return _attempt_response(attempt, assessment, results, user, duplicate=False, newly_unlocked=newly_unlocked)
