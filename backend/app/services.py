"""Shared scoring, gamification, streak, achievement and recommendation logic."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Achievement,
    AnalysisHistory,
    Assessment,
    AssessmentAttempt,
    DeepfakeAttempt,
    Recommendation,
    Scenario,
    ScenarioAttempt,
    ScenarioOption,
    User,
    UserAchievement,
    utcnow,
)
from app.schemas import (
    AchievementItem,
    AttemptHistoryItem,
    AttemptResult,
    CategoryStat,
    ChallengeItem,
    DashboardResponse,
    PersonalisedInsight,
    ProgressPoint,
    RecommendationItem,
    RecommendedAssessment,
    ScenarioAdmin,
    ScenarioPublic,
    ScenarioSummary,
    UnlockedBadge,
    WeakDomainItem,
)

ASSESSMENT_DOMAIN_TO_CATEGORY = {
    "phishing_social": "phishing",
    "network_security": "network_security",
    "malware_awareness": "malware_awareness",
    "web_security": "web_security",
    "iot_security": "iot_security",
    "identity_access": "identity_access",
    "password_security": "password_security",
}

CATEGORIES = [
    "phishing",
    "smishing",
    "vishing",
    "impersonation",
    "suspicious_link",
    "social_media",
    "network_security",
    "malware_awareness",
    "web_security",
    "iot_security",
    "identity_access",
    "password_security",
]
DIFFICULTY_ORDER = {"beginner": 0, "intermediate": 1, "advanced": 2}
XP_BY_DIFFICULTY = {"beginner": 100, "intermediate": 150, "advanced": 200}

# Cumulative XP thresholds for levels 1..8
LEVEL_THRESHOLDS: list[tuple[int, int, str]] = [
    (1, 0, "Observer"),
    (2, 250, "Analyst"),
    (3, 600, "Sentinel"),
    (4, 1050, "Defender"),
    (5, 1600, "Tactician"),
    (6, 2300, "Guardian"),
    (7, 3200, "Specialist"),
    (8, 4300, "Security Master"),
]


def xp_for_difficulty(difficulty: str) -> int:
    return XP_BY_DIFFICULTY.get(difficulty, 100)


def level_info(xp: int) -> tuple[int, str, int, float]:
    """Return (level, title, xp_to_next_level, progress_pct)."""
    current = LEVEL_THRESHOLDS[0]
    next_threshold: int | None = None
    for idx, entry in enumerate(LEVEL_THRESHOLDS):
        if xp >= entry[1]:
            current = entry
            next_threshold = LEVEL_THRESHOLDS[idx + 1][1] if idx + 1 < len(LEVEL_THRESHOLDS) else None
    level, base_xp, title = current
    if next_threshold is None:
        return level, title, 0, 100.0
    span = max(1, next_threshold - base_xp)
    pct = round(max(0.0, min(100.0, (xp - base_xp) / span * 100.0)), 1)
    return level, title, max(0, next_threshold - xp), pct


def award_user_xp_and_streak(user: User, xp_delta: int) -> None:
    """Update user XP, level and consecutive daily training streak."""
    today = utcnow().date()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    if user.last_active_date == today_str:
        pass
    elif user.last_active_date == yesterday_str:
        user.streak_days = (user.streak_days or 0) + 1
    else:
        user.streak_days = 1

    user.last_active_date = today_str
    user.best_streak = max(user.best_streak or 0, user.streak_days)
    user.xp = (user.xp or 0) + max(0, xp_delta)
    new_level, _title, _to_next, _pct = level_info(user.xp)
    user.level = new_level


def evaluate_achievements(db: Session, user: User) -> list[UnlockedBadge]:
    """Unlock any newly earned achievements once and grant their XP bonus."""
    achievements = db.query(Achievement).all()
    if not achievements:
        return []
    existing_ids = {
        ua.achievement_id
        for ua in db.query(UserAchievement.achievement_id).filter(UserAchievement.user_id == user.id).all()
    }
    attempts = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .filter(ScenarioAttempt.user_id == user.id)
        .all()
    )
    deepfake_rows = db.query(DeepfakeAttempt).filter(DeepfakeAttempt.user_id == user.id).all()
    deepfake_count = len(deepfake_rows)
    deepfake_langs = {getattr(r, "language_code", "en") or "en" for r in deepfake_rows}

    completed = len(attempts)
    correct = sum(1 for a in attempts if a.is_correct)
    accuracy = (correct / completed * 100.0) if completed else 0.0
    categories_tried = {a.scenario.category for a in attempts if a.scenario}
    phishing_correct = sum(1 for a in attempts if a.is_correct and a.scenario and a.scenario.category == "phishing")
    vishing_correct = sum(1 for a in attempts if a.is_correct and a.scenario and a.scenario.category == "vishing")

    checks = {
        "first_defender": completed >= 1,
        "phishing_hunter": phishing_correct >= 3,
        "scam_detective": len(categories_tried) >= 4,
        "voice_skeptic": vishing_correct >= 2,
        "digital_guardian": completed >= 10 and accuracy >= 70.0,
        "streak_keeper": (user.streak_days or 0) >= 3 or (user.best_streak or 0) >= 3,
        "deepfake_watcher": deepfake_count >= 2,
        "multilingual_analyst": len(deepfake_langs) >= 2,
        "deepfake_investigator": deepfake_count >= 10,
        "security_master": completed >= 20 and accuracy >= 80.0,
    }

    unlocked: list[UnlockedBadge] = []
    for ach in achievements:
        if ach.id in existing_ids:
            continue
        if checks.get(ach.code, False):
            db.add(UserAchievement(user_id=user.id, achievement_id=ach.id, unlocked_at=utcnow()))
            user.xp = (user.xp or 0) + (ach.xp_bonus or 0)
            new_level, _t, _n, _p = level_info(user.xp)
            user.level = new_level
            unlocked.append(
                UnlockedBadge(
                    code=ach.code,
                    title=ach.title,
                    description=ach.description,
                    icon_key=ach.icon_key,
                    xp_bonus=ach.xp_bonus,
                )
            )
    return unlocked


def achievements_for(db: Session, user: User) -> list[AchievementItem]:
    all_rows = db.query(Achievement).order_by(Achievement.xp_bonus, Achievement.title).all()
    earned = {
        ua.achievement_id: ua.unlocked_at
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == user.id).all()
    }
    return [
        AchievementItem(
            code=a.code,
            title=a.title,
            description=a.description,
            category=a.category,
            icon_key=a.icon_key,
            xp_bonus=a.xp_bonus,
            unlocked=a.id in earned,
            unlocked_at=earned.get(a.id),
        )
        for a in all_rows
    ]


def challenges_for(
    attempts: list[ScenarioAttempt],
    deepfake_count: int = 0,
    deepfake_langs_count: int = 0,
) -> list[ChallengeItem]:
    today = utcnow().date()
    week_start = today - timedelta(days=6)
    today_attempts = [a for a in attempts if a.completed_at.date() == today]
    week_attempts = [a for a in attempts if a.completed_at.date() >= week_start]
    week_categories = {a.scenario.category for a in week_attempts if a.scenario}
    week_correct = sum(1 for a in week_attempts if a.is_correct)

    return [
        ChallengeItem(
            id="daily-drill",
            period="daily",
            title="Daily Triage",
            description="Complete 1 simulation scenario today.",
            progress=min(1, len(today_attempts)),
            target=1,
            xp_reward=50,
            completed=len(today_attempts) >= 1,
        ),
        ChallengeItem(
            id="weekly-breadth",
            period="weekly",
            title="Multi-Vector Sweep",
            description="Complete scenarios across 3 different categories this week.",
            progress=min(3, len(week_categories)),
            target=3,
            xp_reward=150,
            completed=len(week_categories) >= 3,
        ),
        ChallengeItem(
            id="weekly-accuracy",
            period="weekly",
            title="Clean Decisions",
            description="Make 4 correct decisions over the last 7 days.",
            progress=min(4, week_correct),
            target=4,
            xp_reward=120,
            completed=week_correct >= 4,
        ),
        ChallengeItem(
            id="weekly-deepfake",
            period="weekly",
            title="Synthetic Media Check",
            description="Review at least 1 case in the Deepfake Awareness Lab.",
            progress=min(1, deepfake_count),
            target=1,
            xp_reward=75,
            completed=deepfake_count >= 1,
        ),
        ChallengeItem(
            id="multilingual-drill",
            period="weekly",
            title="Multilingual Investigator",
            description="Complete Deepfake Lab investigations in 2 different languages.",
            progress=min(2, deepfake_langs_count),
            target=2,
            xp_reward=125,
            completed=deepfake_langs_count >= 2,
        ),
    ]


def published_scenario(db: Session, scenario_id: str) -> Scenario | None:
    return (
        db.query(Scenario)
        .options(selectinload(Scenario.options), selectinload(Scenario.indicators))
        .filter(Scenario.id == scenario_id, Scenario.status == "published")
        .first()
    )


def user_attempt_map(db: Session, user_id: str) -> dict[str, ScenarioAttempt]:
    rows = db.query(ScenarioAttempt).filter(ScenarioAttempt.user_id == user_id).all()
    return {r.scenario_id: r for r in rows}


def summary_from_scenario(scenario: Scenario, attempt: ScenarioAttempt | None = None) -> ScenarioSummary:
    return ScenarioSummary(
        id=scenario.id,
        title=scenario.title,
        slug=scenario.slug,
        description=scenario.description,
        category=scenario.category,
        difficulty=scenario.difficulty,
        status=scenario.status,
        xp_reward=xp_for_difficulty(scenario.difficulty),
        completed=attempt is not None,
        last_is_correct=attempt.is_correct if attempt else None,
        updated_at=scenario.updated_at,
    )


def public_from_scenario(scenario: Scenario, attempt: ScenarioAttempt | None = None) -> ScenarioPublic:
    return ScenarioPublic(
        id=scenario.id,
        title=scenario.title,
        slug=scenario.slug,
        description=scenario.description,
        category=scenario.category,
        difficulty=scenario.difficulty,
        fictional_context=scenario.fictional_context,
        message_content=scenario.message_content,
        decision_prompt=scenario.decision_prompt,
        status=scenario.status,
        xp_reward=xp_for_difficulty(scenario.difficulty),
        options=[{"id": o.id, "option_key": o.option_key, "option_text": o.option_text} for o in scenario.options],
        completed=attempt is not None,
    )


def admin_from_scenario(scenario: Scenario) -> ScenarioAdmin:
    return ScenarioAdmin(
        id=scenario.id,
        title=scenario.title,
        slug=scenario.slug,
        description=scenario.description,
        category=scenario.category,
        difficulty=scenario.difficulty,
        fictional_context=scenario.fictional_context,
        message_content=scenario.message_content,
        decision_prompt=scenario.decision_prompt,
        recommended_action=scenario.recommended_action,
        status=scenario.status,
        xp_reward=xp_for_difficulty(scenario.difficulty),
        options=[
            {
                "id": o.id,
                "option_key": o.option_key,
                "option_text": o.option_text,
                "is_correct": o.is_correct,
                "feedback": o.feedback,
                "position": o.position,
            }
            for o in scenario.options
        ],
        indicators=[
            {"id": i.id, "indicator_text": i.indicator_text, "explanation": i.explanation}
            for i in scenario.indicators
        ],
        created_at=scenario.created_at,
        updated_at=scenario.updated_at,
    )


def attempt_result(
    attempt: ScenarioAttempt,
    duplicate: bool = False,
    user: User | None = None,
    newly_unlocked: list[UnlockedBadge] | None = None,
) -> AttemptResult:
    scenario = attempt.scenario
    selected = db_option_by_id(scenario, attempt.selected_option_id)
    correct = next(o for o in scenario.options if o.is_correct)
    return AttemptResult(
        id=attempt.id,
        scenario_id=scenario.id,
        scenario_title=scenario.title,
        is_correct=attempt.is_correct,
        score=attempt.score,
        xp_earned=attempt.xp_earned or 0,
        total_xp=user.xp if user else 0,
        level=user.level if user else 1,
        streak_days=user.streak_days if user else 0,
        newly_unlocked=newly_unlocked or [],
        selected_option_id=selected.id,
        selected_option_text=selected.option_text,
        selected_feedback=selected.feedback,
        correct_option_id=correct.id,
        correct_option_text=correct.option_text,
        explanation=correct.feedback,
        warning_signs=[
            {"id": i.id, "indicator_text": i.indicator_text, "explanation": i.explanation}
            for i in scenario.indicators
        ],
        recommended_action=scenario.recommended_action,
        completed_at=attempt.completed_at,
        duplicate=duplicate,
    )


def db_option_by_id(scenario: Scenario, option_id: str) -> ScenarioOption:
    return next(o for o in scenario.options if o.id == option_id)


def history_items(attempts: list[ScenarioAttempt]) -> list[AttemptHistoryItem]:
    return [
        AttemptHistoryItem(
            id=a.id,
            scenario_id=a.scenario.id,
            scenario_title=a.scenario.title,
            category=a.scenario.category,
            difficulty=a.scenario.difficulty,
            is_correct=a.is_correct,
            score=a.score,
            xp_earned=a.xp_earned or 0,
            completed_at=a.completed_at,
        )
        for a in attempts
    ]


def accuracy_pct(correct: int, total: int) -> float | None:
    if total == 0:
        return None
    return round(correct / total * 100, 1)


def category_breakdown(attempts: list[ScenarioAttempt]) -> list[CategoryStat]:
    grouped: dict[str, list[ScenarioAttempt]] = defaultdict(list)
    for a in attempts:
        grouped[a.scenario.category].append(a)
    return [
        CategoryStat(
            category=cat,
            completed=len(grouped[cat]),
            correct=sum(1 for a in grouped[cat] if a.is_correct),
            accuracy=accuracy_pct(sum(1 for a in grouped[cat] if a.is_correct), len(grouped[cat])),
        )
        for cat in CATEGORIES
        if grouped[cat]
    ]


def daily_progress(attempts: list[ScenarioAttempt], days: int = 14) -> list[ProgressPoint]:
    today = utcnow().date()
    start = today - timedelta(days=days - 1)
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for a in attempts:
        day = a.completed_at.date().isoformat()
        if day >= start.isoformat():
            counts[day][0] += 1
            counts[day][1] += int(a.is_correct)
    return [
        ProgressPoint(
            date=(start + timedelta(days=i)).isoformat(),
            completed=counts[(start + timedelta(days=i)).isoformat()][0],
            correct=counts[(start + timedelta(days=i)).isoformat()][1],
        )
        for i in range(days)
    ]


def assessment_domain_stats(db: Session, user_id: str) -> list[dict]:
    rows = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user_id).all()
    grouped: dict[str, list[AssessmentAttempt]] = defaultdict(list)
    for row in rows:
        assessment = db.get(Assessment, row.assessment_id)
        if assessment is not None:
            grouped[assessment.domain].append(row)
    return [
        {
            "domain": domain,
            "attempts": len(items),
            "average_score": round(sum(a.score for a in items) / len(items), 1),
            "best_score": max(a.score for a in items),
        }
        for domain, items in sorted(grouped.items())
    ]


def weak_domains_from_assessments(domain_stats: list[dict]) -> list[WeakDomainItem]:
    weak = [
        WeakDomainItem(domain=s["domain"], average_score=s["average_score"], attempts=s["attempts"])
        for s in domain_stats
        if s["average_score"] is not None and s["average_score"] < 65
    ]
    weak.sort(key=lambda w: (w.average_score, -w.attempts))
    return weak[:4]


def adaptive_level(
    attempts: list[ScenarioAttempt],
    assessment_count: int = 0,
    assessment_average: float | None = None,
) -> tuple[str, str]:
    if not attempts:
        if assessment_count and assessment_average is not None:
            if assessment_average < 60.0:
                return (
                    "beginner",
                    f"Your assessment average is {assessment_average:.0f}% with no scenario attempts yet. "
                    "Recommendations now favour foundational scenarios.",
                )
            return (
                "intermediate",
                f"Your assessment average is {assessment_average:.0f}% but you have no scenario attempts yet. "
                "Start with introductory scenarios to confirm that performance.",
            )
        return (
            "beginner",
            "Complete a few scenarios to unlock performance-based difficulty adaptation.",
        )
    ordered = sorted(attempts, key=lambda a: a.completed_at)
    correct = sum(1 for a in ordered if a.is_correct)
    overall = correct / len(ordered) * 100.0
    recent = ordered[-3:]
    recent_acc = sum(1 for a in recent if a.is_correct) / len(recent) * 100.0
    if overall >= 80.0 and recent_acc >= 75.0:
        return (
            "advanced",
            f"Your overall accuracy is {overall:.0f}% and your last {len(recent)} decision(s) are "
            f"{recent_acc:.0f}% correct. Recommendations now favour Advanced scenarios.",
        )
    if overall < 60.0:
        return (
            "beginner",
            f"Your overall accuracy is {overall:.0f}%. Recommendations now favour foundational "
            "scenarios to rebuild confidence.",
        )
    return (
        "intermediate",
        f"Your overall accuracy is {overall:.0f}% with {recent_acc:.0f}% on your last {len(recent)} "
        "decision(s). Recommendations target Intermediate practice.",
    )


def recommendations_for(db: Session, user: User) -> list[RecommendationItem]:
    attempts = (
        db.query(ScenarioAttempt)
        .options(selectinload(ScenarioAttempt.scenario))
        .filter(ScenarioAttempt.user_id == user.id)
        .all()
    )
    domain_stats = assessment_domain_stats(db, user.id)
    _assess_count = sum(s["attempts"] for s in domain_stats)
    _assess_avg = (
        sum(s["average_score"] * s["attempts"] for s in domain_stats) / _assess_count
        if _assess_count else None
    )
    adaptive, _adaptive_reason = adaptive_level(attempts, _assess_count, _assess_avg)
    published = (
        db.query(Scenario)
        .filter(Scenario.status == "published")
        .order_by(Scenario.category, Scenario.difficulty, Scenario.title)
        .all()
    )
    uncompleted = [s for s in published if all(a.scenario_id != s.id for a in attempts)]
    if not uncompleted:
        return []

    picks: list[RecommendationItem] = []
    used: set[str] = set()

    def add(scenario: Scenario, reason: str) -> None:
        if scenario.id not in used:
            picks.append(
                RecommendationItem(
                    scenario_id=scenario.id,
                    title=scenario.title,
                    category=scenario.category,
                    difficulty=scenario.difficulty,
                    reason=reason,
                )
            )
            used.add(scenario.id)

    if not attempts:
        beginner = next((s for s in uncompleted if s.difficulty == "beginner"), uncompleted[0])
        add(beginner, "Start here to see how a scenario works before trying harder ones.")

    # Weak assessment domains drive targeted scenario practice with a plain reason.
    for stat in sorted(domain_stats, key=lambda s: s["average_score"] or 0.0):
        if (stat["average_score"] or 0.0) >= 65:
            continue
        cat = ASSESSMENT_DOMAIN_TO_CATEGORY.get(stat["domain"], stat["domain"])
        target = next(
            (s for s in uncompleted if s.category == cat and s.difficulty in ("beginner", "intermediate")),
            None,
        ) or next((s for s in uncompleted if s.category == cat), None)
        if target:
            add(
                target,
                f"Your {stat['domain'].replace('_', ' ')} assessment average is {stat['average_score']:.0f}%. "
                "Practise scenarios in this domain.",
            )

    by_cat: dict[str, list[ScenarioAttempt]] = defaultdict(list)
    for a in attempts:
        by_cat[a.scenario.category].append(a)
    for cat in CATEGORIES:
        if not by_cat[cat]:
            intro = next((s for s in uncompleted if s.category == cat and s.difficulty == "beginner"), None)
            if intro:
                add(intro, f"You have not tried {cat.replace('_', ' ')} yet. Start with its introductory scenario.")

    for cat, rows in by_cat.items():
        if rows:
            score = accuracy_pct(sum(1 for a in rows if a.is_correct), len(rows)) or 0.0
            if score < 60:
                target = next(
                    (s for s in uncompleted if s.category == cat and s.difficulty in ("beginner", "intermediate")),
                    None,
                )
                if target:
                    add(target, f"Your {cat.replace('_', ' ')} accuracy is {score:.0f}%. Practise this category again.")
            elif score < 75 and any(not a.is_correct for a in rows):
                target = next(
                    (s for s in uncompleted if s.category == cat and s.difficulty in ("beginner", "intermediate")),
                    None,
                )
                if target:
                    add(target, f"You missed a {cat.replace('_', ' ')} scenario (accuracy {score:.0f}%). Revisit the reasoning before moving on.")
        if len(rows) >= 2:
            score = accuracy_pct(sum(1 for a in rows if a.is_correct), len(rows)) or 0.0
            if score >= 80:
                harder = next(
                    (s for s in uncompleted if s.category == cat and s.difficulty == "advanced"),
                    None,
                )
                if harder:
                    add(harder, f"Your {cat.replace('_', ' ')} accuracy is {score:.0f}%. You are ready for a harder scenario in this category.")

    overall = accuracy_pct(sum(1 for a in attempts if a.is_correct), len(attempts)) or 0.0
    if len(attempts) >= 2 and adaptive == "advanced":
        advanced = next((s for s in uncompleted if s.difficulty == "advanced"), None)
        if advanced:
            add(advanced, f"Your overall accuracy is {overall:.0f}%. Try a harder scenario.")

    if len(picks) < 4:
        def rank(scenario: Scenario) -> tuple:
            target_rank = DIFFICULTY_ORDER.get(adaptive, 0)
            own_rank = DIFFICULTY_ORDER.get(scenario.difficulty, 0)
            return (0 if own_rank == target_rank else 1, abs(own_rank - target_rank), scenario.title)

        for s in sorted(uncompleted, key=rank):
            add(s, f"Next uncompleted scenario in your training path ({adaptive} focus).")
            if len(picks) >= 4:
                break

    # Persist lightweight rule-based recommendation snapshot.
    try:
        db.query(Recommendation).filter(Recommendation.user_id == user.id).delete(synchronize_session=False)
        for idx, rec in enumerate(picks[:4]):
            db.add(Recommendation(
                user_id=user.id,
                scenario_id=rec.scenario_id,
                reason=rec.reason,
                priority=idx,
                created_at=utcnow(),
            ))
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()

    return picks[:4]


def personalised_insights(
    attempts: list[ScenarioAttempt],
    recs: list[RecommendationItem],
) -> PersonalisedInsight:
    stats = category_breakdown(attempts)
    strongest = None
    weakest = None
    suggestions: list[str] = []

    if stats:
        ranked = sorted(stats, key=lambda s: (s.accuracy or 0.0, s.completed), reverse=True)
        strongest = ranked[0].category
        if len(ranked) >= 2:
            weakest = ranked[-1].category
        elif (ranked[0].accuracy or 0.0) < 70:
            weakest = ranked[0].category

    untried = [c for c in CATEGORIES if all(s.category != c for s in stats)]
    if weakest:
        suggestions.append(
            f"Prioritise {weakest.replace('_', ' ')} scenarios next — it currently carries your lowest accuracy."
        )
    if untried:
        names = ", ".join(c.replace("_", " ") for c in untried[:2])
        suggestions.append(f"Expand coverage into untested attack vectors: {names}.")
    if not suggestions:
        suggestions.append("You have broad coverage across all attack vectors. Move into Hard scenarios to stress-test judgement.")

    return PersonalisedInsight(
        strongest_category=strongest,
        weakest_category=weakest,
        suggestions=suggestions,
        training_path=recs[:3],
    )


def recommended_assessment(
    db: Session,
    user: User,
    adaptive: str,
    weak_domains: list[WeakDomainItem],
) -> RecommendedAssessment | None:
    rows = db.query(Assessment).order_by(Assessment.title).all()
    if not rows:
        return None
    attempts = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).all()
    attempt_counts: dict[str, int] = defaultdict(int)
    for row in attempts:
        attempt_counts[row.assessment_id] += 1
    weak = {w.domain: w for w in weak_domains}
    target_rank = DIFFICULTY_ORDER.get(adaptive, 0)

    def rank(a: Assessment) -> tuple:
        own_rank = DIFFICULTY_ORDER.get(a.difficulty, 0)
        return (
            0 if a.domain in weak else 1,
            0 if attempt_counts.get(a.id, 0) == 0 else 1,
            abs(own_rank - target_rank),
            own_rank,
            a.title,
        )

    pick = sorted(rows, key=rank)[0]
    parts = [f"Your current level is {adaptive}. This {pick.difficulty} assessment matches that level."]
    if pick.domain in weak:
        w = weak[pick.domain]
        parts.append(
            f"Your {w.domain.replace('_', ' ')} assessment average is {w.average_score:.0f}%, so this domain is prioritised."
        )
    done = attempt_counts.get(pick.id, 0)
    if done == 0:
        parts.append("You have not attempted it yet.")
    else:
        parts.append(f"You have attempted it {done} time(s); retake it to measure progress.")
    return RecommendedAssessment(
        id=pick.id,
        slug=pick.slug,
        title=pick.title,
        domain=pick.domain,
        difficulty=pick.difficulty,
        reason=" ".join(parts),
    )


def dashboard_data(db: Session, user: User) -> DashboardResponse:
    attempts = (
        db.query(ScenarioAttempt)
        .options(
            selectinload(ScenarioAttempt.scenario),
            selectinload(ScenarioAttempt.scenario).selectinload(Scenario.indicators),
        )
        .filter(ScenarioAttempt.user_id == user.id)
        .order_by(ScenarioAttempt.completed_at.desc())
        .all()
    )
    deepfake_rows = db.query(DeepfakeAttempt).filter(DeepfakeAttempt.user_id == user.id).all()
    deepfake_count = len(deepfake_rows)
    deepfake_langs_count = len({getattr(r, "language_code", "en") or "en" for r in deepfake_rows})
    recs = recommendations_for(db, user)
    correct = sum(1 for a in attempts if a.is_correct)
    incorrect = len(attempts) - correct
    lvl, lvl_title, xp_to_next, lvl_pct = level_info(user.xp or 0)
    assessment_rows = db.query(AssessmentAttempt).filter(AssessmentAttempt.user_id == user.id).all()
    domain_stats = assessment_domain_stats(db, user.id)
    weak_domains = weak_domains_from_assessments(domain_stats)
    _assess_avg = (
        round(sum(a.score for a in assessment_rows) / len(assessment_rows), 1)
        if assessment_rows else None
    )
    adaptive, adaptive_reason = adaptive_level(attempts, len(assessment_rows), _assess_avg)
    total_time_spent = sum((a.duration_seconds or 0) for a in attempts) + sum(
        (r.duration_seconds or 0) for r in assessment_rows
    )
    insights = personalised_insights(attempts, recs)
    for weak in weak_domains[:2]:
        insights.suggestions.append(
            f"Your {weak.domain.replace('_', ' ')} assessment average is {weak.average_score:.0f}%. "
            "Review that assessment and its linked practice scenarios."
        )

    return DashboardResponse(
        completed=len(attempts),
        correct=correct,
        incorrect=incorrect,
        total_points=sum(a.score for a in attempts),
        xp=user.xp or 0,
        level=lvl,
        level_title=lvl_title,
        xp_to_next_level=xp_to_next,
        level_progress_pct=lvl_pct,
        streak_days=user.streak_days or 0,
        best_streak=user.best_streak or 0,
        accuracy=accuracy_pct(correct, len(attempts)),
        by_category=category_breakdown(attempts),
        recent_attempts=history_items(attempts[:8]),
        recommended_next=recs[0] if recs else None,
        progress_over_time=daily_progress(attempts, days=14),
        weekly_progress=daily_progress(attempts, days=7),
        achievements=achievements_for(db, user),
        challenges=challenges_for(
            attempts,
            deepfake_count=int(deepfake_count),
            deepfake_langs_count=int(deepfake_langs_count),
        ),
        insights=insights,
        assessment_average_score=(
            round(sum(a.score for a in assessment_rows) / len(assessment_rows), 1)
            if assessment_rows else None
        ),
        assessment_attempts=len(assessment_rows),
        weak_domains=weak_domains,
        adaptive_difficulty=adaptive,
        adaptive_reason=adaptive_reason,
        total_time_spent_seconds=int(total_time_spent),
        recommended_assessment=recommended_assessment(db, user, adaptive, weak_domains),
    )


def saved_analysis_count(db: Session, user_id: str) -> int:
    return db.query(func.count(AnalysisHistory.id)).filter(
        AnalysisHistory.user_id == user_id,
        AnalysisHistory.expires_at > utcnow(),
    ).scalar() or 0
