"""Multilingual Audio Deepfake Awareness Lab API (educational synthetic voice media only)."""

from __future__ import annotations

import json
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deepfake_catalog import LANGUAGE_BY_CODE, get_supported_languages_from_db
from app.deps import get_current_user, get_optional_user
from app.models import DeepfakeAttempt, DeepfakeCase, User, utcnow
from app.schemas import (
    DeepfakeAttemptRequest,
    DeepfakeAttemptResult,
    DeepfakeCaseDetail,
    DeepfakeCaseSummary,
    DeepfakeLanguageItem,
    DeepfakeLanguageProgress,
    DeepfakeMediaAsset,
    DeepfakeOptionPublic,
    DeepfakeProgressResponse,
    DeepfakeReportItem,
    DeepfakeReportResponse,
)
from app.services import accuracy_pct, award_user_xp_and_streak, evaluate_achievements

router = APIRouter(prefix="/api/v1/deepfake", tags=["deepfake"])


def _xp_for_difficulty(difficulty: str) -> int:
    return {"beginner": 100, "intermediate": 150, "advanced": 200}.get(difficulty, 100)


def _safe_json(raw: str | None, fallback):
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return fallback


def _resolve_translation(row: DeepfakeCase, lang: str) -> tuple[str, dict]:
    translations = _safe_json(row.translations_json, {})
    avail = _safe_json(row.available_languages_json, ["en"])
    chosen = lang if (lang in translations and lang in avail) else ("en" if "en" in translations else next(iter(translations), "en"))
    if chosen in translations:
        return chosen, translations[chosen]
    # Fallback to flat columns for legacy rows
    return "en", {
        "title": row.title,
        "description": row.description,
        "scenario_brief": row.scenario_brief,
        "spoken_script": row.media_script,
        "prompt": row.prompt,
        "recommended_action": row.recommended_action,
        "indicators": _safe_json(row.indicators_json, []),
        "options": _safe_json(row.options_json, []),
    }


def _resolve_media(row: DeepfakeCase, lang: str) -> DeepfakeMediaAsset:
    manifest = _safe_json(row.media_manifest_json, {})
    entry = manifest.get(lang) or manifest.get("en") or {}
    return DeepfakeMediaAsset(
        media_url=entry.get("media_url") or entry.get("audio_url"),
        audio_url=entry.get("audio_url") or entry.get("media_url"),
        subtitle_url=entry.get("subtitle_url"),
        voice_id=entry.get("voice_id"),
        duration_seconds=float(entry.get("duration_seconds") or row.duration_seconds or 0.0),
    )


@router.get("/languages", response_model=list[DeepfakeLanguageItem])
def list_deepfake_languages(
    available_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    rows = db.query(DeepfakeCase).filter(DeepfakeCase.media_type == "voice").all()
    items = get_supported_languages_from_db(rows)
    if available_only:
        return [item for item in items if item["available"]]
    return items


@router.get("/progress", response_model=DeepfakeProgressResponse)
def deepfake_progress(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(DeepfakeCase).filter(DeepfakeCase.media_type == "voice").all()
    case_ids = {r.id for r in rows}
    attempts = [
        a for a in db.query(DeepfakeAttempt).filter(DeepfakeAttempt.user_id == user.id).all()
        if a.case_id in case_ids
    ]

    voice_completed = len(attempts)

    by_lang: dict[str, list[DeepfakeAttempt]] = defaultdict(list)
    for a in attempts:
        by_lang[a.language_code or "en"].append(a)

    lang_counts: dict[str, int] = defaultdict(int)
    for r in rows:
        for code in _safe_json(r.available_languages_json, ["en"]):
            lang_counts[code] += 1

    lang_progress: list[DeepfakeLanguageProgress] = []
    for code, total_cases in sorted(lang_counts.items()):
        meta = LANGUAGE_BY_CODE.get(code, {"name": code.upper(), "native_name": code.upper()})
        bucket = by_lang.get(code, [])
        done = len(bucket)
        corr = sum(1 for a in bucket if a.is_correct)
        lang_progress.append(
            DeepfakeLanguageProgress(
                code=code,
                name=meta["name"],
                native_name=meta["native_name"],
                completed=done,
                correct=corr,
                total_cases=total_cases,
                accuracy=accuracy_pct(corr, done),
            )
        )

    return DeepfakeProgressResponse(
        total_completed=len(attempts),
        total_correct=sum(1 for a in attempts if a.is_correct),
        total_cases=len(rows),
        voice_completed=voice_completed,
        languages_practised=sorted(by_lang.keys()),
        by_language=lang_progress,
    )


@router.get("", response_model=list[DeepfakeCaseSummary])
def list_deepfake_cases(
    lang: str = Query(default="en", min_length=2, max_length=10),
    difficulty: str | None = Query(default=None),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    query = db.query(DeepfakeCase).filter(DeepfakeCase.media_type == "voice")
    if difficulty in {"beginner", "intermediate", "advanced"}:
        query = query.filter(DeepfakeCase.difficulty == difficulty)
    rows = query.order_by(DeepfakeCase.difficulty, DeepfakeCase.slug).all()

    attempts = {}
    if user:
        attempts = {
            a.case_id: a
            for a in db.query(DeepfakeAttempt).filter(DeepfakeAttempt.user_id == user.id).all()
        }

    items: list[DeepfakeCaseSummary] = []
    for r in rows:
        avail = _safe_json(r.available_languages_json, ["en"])
        chosen_lang, trans = _resolve_translation(r, lang.strip().lower())
        media = _resolve_media(r, chosen_lang)
        att = attempts.get(r.id)
        items.append(
            DeepfakeCaseSummary(
                id=r.id,
                slug=r.slug,
                title=trans["title"],
                media_type=r.media_type,
                difficulty=r.difficulty,
                description=trans["description"],
                language=chosen_lang,
                available_languages=avail,
                speaker_name=r.speaker_name or "",
                speaker_role=r.speaker_role or "",
                organization=r.organization or "",
                theme_color=r.theme_color or "#c6ff00",
                is_synthetic=bool(r.is_synthetic),
                duration_seconds=media.duration_seconds,
                poster_url=None,
                completed=att is not None,
                last_is_correct=att.is_correct if att else None,
                last_language=att.language_code if att else None,
            )
        )
    return items


@router.get("/report/me", response_model=DeepfakeReportResponse)
def my_deepfake_report(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Final investigation report for the signed-in learner across all audio cases."""
    cases = db.query(DeepfakeCase).filter(DeepfakeCase.media_type == "voice").all()
    case_map = {c.id: c for c in cases}
    attempts = (
        db.query(DeepfakeAttempt)
        .filter(DeepfakeAttempt.user_id == user.id)
        .order_by(DeepfakeAttempt.completed_at.desc())
        .all()
    )
    items: list[DeepfakeReportItem] = []
    for a in attempts:
        case = case_map.get(a.case_id)
        if case is None:
            continue
        lang, trans = _resolve_translation(case, a.language_code or "en")
        answers = _safe_json(a.answers_json, {})
        verdict = answers.get("verdict") or None
        trust = answers.get("trust_decision") or None
        expected_verdict = "ai_generated" if case.is_synthetic else "genuine"
        indicators = trans.get("indicators", [])
        valid_signs = {ind["indicator_text"] for ind in indicators if isinstance(ind, dict) and ind.get("indicator_text")}
        selected_signs = answers.get("selected_signs", []) or []
        score = a.score or 0
        outcome = "strong" if score >= 80 else ("partial" if score >= 50 else "needs_review")
        items.append(DeepfakeReportItem(
            case_id=case.id,
            slug=case.slug,
            title=trans["title"],
            difficulty=case.difficulty,
            language_code=lang,
            completed_at=a.completed_at,
            score=score,
            outcome=outcome,
            selected_key=a.selected_key,
            is_correct=bool(a.is_correct),
            verdict=verdict,
            verdict_correct=(verdict == expected_verdict) if verdict else None,
            trust_decision=trust,
            trust_correct=(trust == case.correct_trust) if trust else None,
            signs_matched=len({s for s in selected_signs if s in valid_signs}),
            signs_total=len(valid_signs),
            xp_earned=a.xp_earned or 0,
            recommended_action=trans["recommended_action"],
        ))
    return DeepfakeReportResponse(
        total_cases=len(cases),
        completed=len(items),
        average_score=round(sum(i.score for i in items) / len(items), 1) if items else None,
        strong_count=sum(1 for i in items if i.outcome == "strong"),
        partial_count=sum(1 for i in items if i.outcome == "partial"),
        needs_review_count=sum(1 for i in items if i.outcome == "needs_review"),
        items=items,
    )


@router.get("/{case_id}", response_model=DeepfakeCaseDetail)
def get_deepfake_case(
    case_id: str,
    lang: str = Query(default="en", min_length=2, max_length=10),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    row = db.query(DeepfakeCase).filter(
        DeepfakeCase.media_type == "voice",
        (DeepfakeCase.id == case_id) | (DeepfakeCase.slug == case_id),
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CASE_NOT_FOUND", "message": "Deepfake awareness case not found."},
        )
    attempt = None
    if user:
        attempt = db.query(DeepfakeAttempt).filter(
            DeepfakeAttempt.user_id == user.id,
            DeepfakeAttempt.case_id == row.id,
        ).first()

    avail = _safe_json(row.available_languages_json, ["en"])
    chosen_lang, trans = _resolve_translation(row, lang.strip().lower())
    media = _resolve_media(row, chosen_lang)
    options = trans.get("options", [])
    indicators = trans.get("indicators", [])
    # Provide localized suspicious-sign choices WITHOUT explanations before submission
    sign_choices = [ind["indicator_text"] for ind in indicators if isinstance(ind, dict) and ind.get("indicator_text")]

    return DeepfakeCaseDetail(
        id=row.id,
        slug=row.slug,
        title=trans["title"],
        media_type=row.media_type,
        difficulty=row.difficulty,
        description=trans["description"],
        language=chosen_lang,
        available_languages=avail,
        speaker_name=row.speaker_name or "",
        speaker_role=row.speaker_role or "",
        organization=row.organization or "",
        theme_color=row.theme_color or "#c6ff00",
        is_synthetic=bool(row.is_synthetic),
        duration_seconds=media.duration_seconds,
        poster_url=None,
        scenario_brief=trans["scenario_brief"],
        media_script=trans.get("spoken_script", row.media_script),
        prompt=trans["prompt"],
        options=[DeepfakeOptionPublic(key=o["key"], text=o["text"]) for o in options],
        sign_choices=sign_choices,
        media=media,
        completed=attempt is not None,
        last_is_correct=attempt.is_correct if attempt else None,
        last_language=attempt.language_code if attempt else None,
    )


@router.post("/{case_id}/attempt", response_model=DeepfakeAttemptResult)
def submit_deepfake_attempt(
    case_id: str,
    payload: DeepfakeAttemptRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.query(DeepfakeCase).filter(
        DeepfakeCase.media_type == "voice",
        (DeepfakeCase.id == case_id) | (DeepfakeCase.slug == case_id),
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CASE_NOT_FOUND", "message": "Deepfake awareness case not found."},
        )

    chosen_lang, trans = _resolve_translation(row, (payload.language_code or "en").strip().lower())
    options = trans.get("options", [])
    indicators = trans.get("indicators", [])
    key = payload.selected_key.strip().upper()
    selected = next((o for o in options if o["key"].upper() == key), None)
    correct = next(o for o in options if o["is_correct"])
    if selected is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_OPTION", "message": "Select one of the listed responses."},
        )

    expected_verdict = "ai_generated" if row.is_synthetic else "genuine"
    verdict_correct = (payload.verdict == expected_verdict) if payload.verdict else None
    trust_correct = (payload.trust_decision == row.correct_trust) if payload.trust_decision else None
    valid_signs = {ind["indicator_text"] for ind in indicators if isinstance(ind, dict) and ind.get("indicator_text")}
    matched_signs = len({s for s in payload.selected_signs if s in valid_signs})
    signs_total = len(valid_signs)

    # Composite investigation score (0-100)
    action_pts = 50 if selected["is_correct"] else 0
    verdict_pts = 20 if verdict_correct is True else (20 if verdict_correct is None and selected["is_correct"] else 0)
    trust_pts = 15 if trust_correct is True else (15 if trust_correct is None and selected["is_correct"] else 0)
    sign_pts = round(15 * (matched_signs / signs_total)) if signs_total and payload.selected_signs else (15 if selected["is_correct"] else 0)
    total_score = min(100, action_pts + verdict_pts + trust_pts + sign_pts)

    existing = db.query(DeepfakeAttempt).filter(
        DeepfakeAttempt.user_id == user.id,
        DeepfakeAttempt.case_id == row.id,
    ).first()
    if existing is not None:
        prev = next((o for o in options if o["key"].upper() == existing.selected_key.upper()), selected)
        saved_ans = _safe_json(existing.answers_json, {})
        prev_verdict = saved_ans.get("verdict")
        prev_trust = saved_ans.get("trust_decision")
        prev_signs = saved_ans.get("selected_signs", [])
        return DeepfakeAttemptResult(
            case_id=row.id,
            title=trans["title"],
            language_code=existing.language_code or chosen_lang,
            selected_key=existing.selected_key,
            correct_key=correct["key"],
            is_correct=existing.is_correct,
            verdict_correct=(prev_verdict == expected_verdict) if prev_verdict else None,
            trust_correct=(prev_trust == row.correct_trust) if prev_trust else None,
            signs_matched=len({s for s in prev_signs if s in valid_signs}),
            signs_total=signs_total,
            score=existing.score or (100 if existing.is_correct else 20),
            xp_earned=existing.xp_earned,
            total_xp=user.xp or 0,
            level=user.level or 1,
            streak_days=user.streak_days or 0,
            newly_unlocked=[],
            duplicate=True,
            selected_feedback=prev["feedback"],
            explanation=correct["feedback"],
            recommended_action=trans["recommended_action"],
            indicators=indicators,
        )

    base_xp = _xp_for_difficulty(row.difficulty) if selected["is_correct"] else 25
    bonus_xp = 25 if (verdict_correct is True and trust_correct is True) else 0
    xp_earned = base_xp + bonus_xp

    attempt = DeepfakeAttempt(
        user_id=user.id,
        case_id=row.id,
        selected_key=selected["key"],
        is_correct=bool(selected["is_correct"]),
        xp_earned=xp_earned,
        language_code=chosen_lang,
        score=total_score,
        answers_json=json.dumps(
            {
                "verdict": payload.verdict,
                "trust_decision": payload.trust_decision,
                "selected_signs": payload.selected_signs,
            },
            ensure_ascii=False,
        ),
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
        existing = db.query(DeepfakeAttempt).filter(
            DeepfakeAttempt.user_id == user.id,
            DeepfakeAttempt.case_id == row.id,
        ).first()
        if existing is None:
            raise
        prev = next((o for o in options if o["key"].upper() == existing.selected_key.upper()), selected)
        return DeepfakeAttemptResult(
            case_id=row.id,
            title=trans["title"],
            language_code=existing.language_code or chosen_lang,
            selected_key=existing.selected_key,
            correct_key=correct["key"],
            is_correct=existing.is_correct,
            signs_total=signs_total,
            score=existing.score or 0,
            xp_earned=existing.xp_earned,
            total_xp=user.xp or 0,
            level=user.level or 1,
            streak_days=user.streak_days or 0,
            newly_unlocked=[],
            duplicate=True,
            selected_feedback=prev["feedback"],
            explanation=correct["feedback"],
            recommended_action=trans["recommended_action"],
            indicators=indicators,
        )

    return DeepfakeAttemptResult(
        case_id=row.id,
        title=trans["title"],
        language_code=chosen_lang,
        selected_key=selected["key"],
        correct_key=correct["key"],
        is_correct=bool(selected["is_correct"]),
        verdict_correct=verdict_correct,
        trust_correct=trust_correct,
        signs_matched=matched_signs,
        signs_total=signs_total,
        score=total_score,
        xp_earned=xp_earned,
        total_xp=user.xp or 0,
        level=user.level or 1,
        streak_days=user.streak_days or 0,
        newly_unlocked=newly_unlocked,
        duplicate=False,
        selected_feedback=selected["feedback"],
        explanation=correct["feedback"],
        recommended_action=trans["recommended_action"],
        indicators=indicators,
    )
