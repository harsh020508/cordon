"""Request and response schemas shared by the API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Category = Literal[
    "phishing",
    "smishing",
    "vishing",
    "impersonation",
    "suspicious_link",
    "social_media",
]
Difficulty = Literal["beginner", "intermediate", "advanced"]
ScenarioStatus = Literal["draft", "published", "archived"]
ModelChoice = Literal["logistic_regression", "random_forest", "ensemble"]


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: EmailStr
    role: Literal["learner", "admin"]
    is_active: bool
    avatar_key: str = "grid"
    xp: int = 0
    level: int = 1
    streak_days: int = 0
    best_streak: int = 0
    created_at: datetime


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    avatar_key: str = "grid"

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Name must contain at least two characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    avatar_key: str | None = None

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Name must contain at least two characters")
        return v


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetRequestResponse(BaseModel):
    message: str
    expires_in_minutes: int
    dev_reset_token: str | None = None


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=16, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)


class OptionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    option_key: str
    option_text: str


class OptionInput(BaseModel):
    option_key: str = Field(min_length=1, max_length=2)
    option_text: str = Field(min_length=3)
    is_correct: bool
    feedback: str = Field(min_length=5)
    position: int = 0

    @field_validator("option_key")
    @classmethod
    def upper_key(cls, v: str) -> str:
        return v.strip().upper()


class OptionAdmin(OptionInput):
    id: str


class IndicatorPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    indicator_text: str
    explanation: str


class IndicatorInput(BaseModel):
    indicator_text: str = Field(min_length=5, max_length=300)
    explanation: str = Field(min_length=5, max_length=1000)
    position: int = 0


class ScenarioBase(BaseModel):
    title: str = Field(min_length=5, max_length=180)
    description: str = Field(min_length=10, max_length=400)
    category: Category
    difficulty: Difficulty
    fictional_context: str = Field(min_length=20)
    message_content: str = Field(min_length=20)
    decision_prompt: str = Field(min_length=10, max_length=400)
    recommended_action: str = Field(min_length=10)


class ScenarioCreate(ScenarioBase):
    status: ScenarioStatus = "draft"
    options: list[OptionInput] = Field(min_length=2, max_length=4)
    indicators: list[IndicatorInput] = Field(min_length=2, max_length=8)

    @field_validator("options")
    @classmethod
    def validate_options(cls, options: list[OptionInput]) -> list[OptionInput]:
        keys = [o.option_key for o in options]
        if len(set(keys)) != len(keys):
            raise ValueError("Option keys must be unique")
        if sum(1 for o in options if o.is_correct) != 1:
            raise ValueError("Exactly one option must be marked correct")
        return options


class ScenarioUpdate(ScenarioCreate):
    pass


class ScenarioSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    slug: str
    description: str
    category: str
    difficulty: str
    status: str
    xp_reward: int = 100
    completed: bool = False
    last_is_correct: bool | None = None
    updated_at: datetime


class ScenarioPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    slug: str
    description: str
    category: str
    difficulty: str
    fictional_context: str
    message_content: str
    decision_prompt: str
    status: str
    xp_reward: int = 100
    options: list[OptionPublic]
    completed: bool = False


class ScenarioAdmin(ScenarioPublic):
    recommended_action: str
    options: list[OptionAdmin]
    indicators: list[IndicatorPublic]
    created_at: datetime
    updated_at: datetime


class AttemptSubmission(BaseModel):
    option_id: str = Field(min_length=36, max_length=36)


class UnlockedBadge(BaseModel):
    code: str
    title: str
    description: str
    icon_key: str
    xp_bonus: int


class AttemptResult(BaseModel):
    id: str
    scenario_id: str
    scenario_title: str
    is_correct: bool
    score: int
    xp_earned: int = 0
    total_xp: int = 0
    level: int = 1
    streak_days: int = 0
    newly_unlocked: list[UnlockedBadge] = []
    selected_option_id: str
    selected_option_text: str
    selected_feedback: str
    correct_option_id: str
    correct_option_text: str
    explanation: str
    warning_signs: list[IndicatorPublic]
    recommended_action: str
    completed_at: datetime
    duplicate: bool = False


class AttemptHistoryItem(BaseModel):
    id: str
    scenario_id: str
    scenario_title: str
    category: str
    difficulty: str
    is_correct: bool
    score: int
    xp_earned: int = 0
    completed_at: datetime


class CategoryStat(BaseModel):
    category: str
    completed: int
    correct: int
    accuracy: float | None


class ProgressPoint(BaseModel):
    date: str
    completed: int
    correct: int


class RecommendationItem(BaseModel):
    scenario_id: str
    title: str
    category: str
    difficulty: str
    reason: str


class AchievementItem(BaseModel):
    code: str
    title: str
    description: str
    category: str
    icon_key: str
    xp_bonus: int
    unlocked: bool
    unlocked_at: datetime | None = None


class ChallengeItem(BaseModel):
    id: str
    period: Literal["daily", "weekly"]
    title: str
    description: str
    progress: int
    target: int
    xp_reward: int
    completed: bool


class PersonalisedInsight(BaseModel):
    strongest_category: str | None = None
    weakest_category: str | None = None
    suggestions: list[str] = []
    training_path: list[RecommendationItem] = []


class DashboardResponse(BaseModel):
    completed: int
    correct: int
    incorrect: int = 0
    total_points: int
    xp: int = 0
    level: int = 1
    level_title: str = "Observer"
    xp_to_next_level: int = 300
    level_progress_pct: float = 0.0
    streak_days: int = 0
    best_streak: int = 0
    accuracy: float | None
    by_category: list[CategoryStat]
    recent_attempts: list[AttemptHistoryItem]
    recommended_next: RecommendationItem | None = None
    progress_over_time: list[ProgressPoint]
    weekly_progress: list[ProgressPoint] = []
    achievements: list[AchievementItem] = []
    challenges: list[ChallengeItem] = []
    insights: PersonalisedInsight = PersonalisedInsight()


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: str
    display_name: str
    avatar_key: str
    level: int
    xp: int
    completed: int
    accuracy: float | None
    streak_days: int
    is_current_user: bool = False


class LeaderboardResponse(BaseModel):
    entries: list[LeaderboardEntry]
    current_user_rank: int | None = None


class GamificationResponse(BaseModel):
    xp: int
    level: int
    level_title: str
    xp_to_next_level: int
    level_progress_pct: float
    streak_days: int
    best_streak: int
    achievements: list[AchievementItem]
    challenges: list[ChallengeItem]


class AnalysisRequest(BaseModel):
    message_body: str = Field(min_length=10, max_length=10000)
    sender_display: str | None = Field(default=None, max_length=200)
    subject: str | None = Field(default=None, max_length=300)
    model_choice: ModelChoice = "logistic_regression"
    save_to_history: bool = False
    consent_save_message: bool = False

    @field_validator("message_body")
    @classmethod
    def non_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Message body cannot be blank")
        return v.strip()


class HighlightSpan(BaseModel):
    start: int
    end: int
    text: str
    group: str
    code: str


class IndicatorHit(BaseModel):
    code: str
    label: str
    detail: str
    group: str = "general"
    matches: list[str] = []


class ModelComparisonItem(BaseModel):
    model_name: str
    label: str
    phishing_score: float
    model_label: Literal["phishing", "legitimate"]


class ModelMetricsSummary(BaseModel):
    model_name: str
    display_name: str
    accuracy: float
    precision_phishing: float
    recall_phishing: float
    f1_phishing: float
    confusion_matrix: list[list[int]]


class ModelCatalogResponse(BaseModel):
    dataset_name: str
    clean_rows: int
    train_rows: int
    test_rows: int
    models: list[ModelMetricsSummary]


class AnalysisResponse(BaseModel):
    classification: Literal["likely_phishing", "suspicious", "likely_legitimate"]
    risk_level: Literal["low", "medium", "high"]
    risk_score: int
    model_name: str
    model_label: Literal["phishing", "legitimate"]
    model_score: float | None
    model_comparison: list[ModelComparisonItem] = []
    score_note: str
    indicators: list[IndicatorHit]
    indicator_groups: dict[str, int] = {}
    highlights: list[HighlightSpan] = []
    explanation: str
    recommended_actions: list[str]
    disclaimer: str
    saved_history_id: str | None = None


class AnalysisHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    classification: str
    model_name: str = "logistic_regression"
    model_score: float | None
    risk_score: int = 0
    risk_level: str = "low"
    indicators: list[IndicatorHit]
    created_at: datetime
    expires_at: datetime


class DeepfakeLanguageItem(BaseModel):
    code: str
    name: str
    native_name: str
    group: Literal["indian", "international"]
    direction: Literal["ltr", "rtl"] = "ltr"
    voice_support: bool = False
    available: bool = False
    voice_count: int = 0
    total_count: int = 0
    status: Literal["available", "planned", "pending_tts"] = "planned"
    note: str | None = None


class DeepfakeMediaAsset(BaseModel):
    media_url: str | None = None
    audio_url: str | None = None
    subtitle_url: str | None = None
    voice_id: str | None = None
    duration_seconds: float = 0.0


class DeepfakeOptionPublic(BaseModel):
    key: str
    text: str


class DeepfakeCaseSummary(BaseModel):
    id: str
    slug: str
    title: str
    media_type: str
    difficulty: str
    description: str
    language: str = "en"
    available_languages: list[str] = ["en"]
    speaker_name: str = ""
    speaker_role: str = ""
    organization: str = ""
    theme_color: str = "#c6ff00"
    is_synthetic: bool = True
    duration_seconds: float = 0.0
    poster_url: str | None = None
    completed: bool = False
    last_is_correct: bool | None = None
    last_language: str | None = None


class DeepfakeCaseDetail(DeepfakeCaseSummary):
    scenario_brief: str
    media_script: str
    prompt: str
    options: list[DeepfakeOptionPublic]
    sign_choices: list[str] = []
    media: DeepfakeMediaAsset = DeepfakeMediaAsset()


class DeepfakeAttemptRequest(BaseModel):
    selected_key: str = Field(min_length=1, max_length=2)
    language_code: str = Field(default="en", min_length=2, max_length=10)
    verdict: Literal["genuine", "ai_generated", ""] = ""
    selected_signs: list[str] = []
    trust_decision: Literal["yes", "no", ""] = ""


class DeepfakeAttemptResult(BaseModel):
    case_id: str
    title: str
    language_code: str = "en"
    selected_key: str
    correct_key: str
    is_correct: bool
    verdict_correct: bool | None = None
    trust_correct: bool | None = None
    signs_matched: int = 0
    signs_total: int = 0
    score: int = 0
    xp_earned: int
    total_xp: int = 0
    level: int = 1
    streak_days: int = 0
    newly_unlocked: list[UnlockedBadge] = []
    duplicate: bool
    selected_feedback: str
    explanation: str
    recommended_action: str
    indicators: list[dict]


class DeepfakeLanguageProgress(BaseModel):
    code: str
    name: str
    native_name: str
    completed: int
    correct: int
    total_cases: int
    accuracy: float | None


class DeepfakeProgressResponse(BaseModel):
    total_completed: int
    total_correct: int
    total_cases: int
    voice_completed: int
    languages_practised: list[str]
    by_language: list[DeepfakeLanguageProgress]


class ResourcePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    slug: str
    category: str
    body: str
    published_at: datetime
    updated_at: datetime


class AdminOverview(BaseModel):
    user_count: int
    learner_count: int
    admin_count: int
    scenario_count: int
    published_count: int
    draft_count: int
    total_attempts: int
    overall_accuracy: float | None
    analyses_saved: int
    deepfake_attempts: int = 0
    avg_risk_score: float | None = None


class AdminScenarioStat(BaseModel):
    scenario_id: str
    title: str
    category: str
    difficulty: str
    status: str
    attempts: int
    correct: int
    accuracy: float | None


class AdminMistakeRow(BaseModel):
    scenario_id: str
    title: str
    category: str
    incorrect_count: int
    total_attempts: int
    miss_rate: float


class AdminAnalysisStats(BaseModel):
    total_saved: int
    by_classification: dict[str, int]
    by_risk_level: dict[str, int]
    by_model: dict[str, int]


class AdminAnalytics(BaseModel):
    by_scenario: list[AdminScenarioStat]
    by_category: list[CategoryStat]
    daily: list[ProgressPoint]
    common_mistakes: list[AdminMistakeRow] = []
    analysis_stats: AdminAnalysisStats = AdminAnalysisStats(
        total_saved=0, by_classification={}, by_risk_level={}, by_model={}
    )


class AdminUserRow(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    avatar_key: str = "grid"
    xp: int = 0
    level: int = 1
    created_at: datetime
    attempts: int = 0
    correct: int = 0


class AdminUserUpdateRequest(BaseModel):
    role: Literal["learner", "admin"] | None = None
    is_active: bool | None = None


class Paginated(BaseModel):
    total: int
    page: int
    page_size: int


class ScenarioList(Paginated):
    items: list[ScenarioSummary]


class AttemptList(Paginated):
    items: list[AttemptHistoryItem]


class AnalysisList(Paginated):
    items: list[AnalysisHistoryItem]


class ProgressResponse(BaseModel):
    completed: int
    correct: int
    accuracy: float | None
    by_category: list[CategoryStat]
    progress_over_time: list[ProgressPoint]


class RecommendationList(BaseModel):
    items: list[RecommendationItem]
    insights: PersonalisedInsight = PersonalisedInsight()


class ResourceList(BaseModel):
    items: list[ResourcePublic]


class AdminScenarioList(Paginated):
    items: list[ScenarioAdmin]


class AdminUserList(Paginated):
    items: list[AdminUserRow]
