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
    "network_security",
    "malware_awareness",
    "web_security",
    "iot_security",
    "identity_access",
    "password_security",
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
    duration_seconds: int | None = Field(default=None, ge=0, le=7200)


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


class WeakDomainItem(BaseModel):
    domain: str
    average_score: float
    attempts: int


class RecommendedAssessment(BaseModel):
    id: str
    slug: str
    title: str
    domain: str
    difficulty: str
    reason: str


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
    assessment_average_score: float | None = None
    assessment_attempts: int = 0
    weak_domains: list[WeakDomainItem] = []
    adaptive_difficulty: str = "beginner"
    adaptive_reason: str = "Complete a few scenarios to unlock performance-based difficulty adaptation."
    total_time_spent_seconds: int = 0
    recommended_assessment: RecommendedAssessment | None = None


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


class DeepfakeReportItem(BaseModel):
    case_id: str
    slug: str
    title: str
    difficulty: str
    language_code: str
    completed_at: datetime
    score: int
    outcome: Literal["strong", "partial", "needs_review"]
    selected_key: str
    is_correct: bool
    verdict: str | None = None
    verdict_correct: bool | None = None
    trust_decision: str | None = None
    trust_correct: bool | None = None
    signs_matched: int = 0
    signs_total: int = 0
    xp_earned: int = 0
    recommended_action: str = ""


class DeepfakeReportResponse(BaseModel):
    total_cases: int
    completed: int
    average_score: float | None
    strong_count: int
    partial_count: int
    needs_review_count: int
    items: list[DeepfakeReportItem]


class ResourcePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    slug: str
    category: str
    body: str
    published_at: datetime
    updated_at: datetime


class ModelMonitoringResponse(BaseModel):
    model_id: str
    name: str
    task: str
    algorithm: str
    version: int
    is_active: bool
    approved: bool
    artifact_exists: bool
    artifact_size_bytes: int | None = None
    training_date: datetime
    training_age_days: int
    dataset_name: str | None = None
    predictions_total: int = 0
    predictions_last_7_days: int = 0
    last_prediction_at: datetime | None = None
    detections_by_severity: dict[str, int] = {}
    detections_by_status: dict[str, int] = {}
    false_positive_rate: float | None = None
    recent_detections: list[dict] = []
    previous_version: dict | None = None
    drift_monitoring: str = ""
    retraining_note: str = ""
    retrain_recommended: bool = False
    drift_events_total: int = 0
    recent_drift_warnings: list[str] = []
    metrics: dict = {}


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
    inactive_users: int = 0
    active_users: int = 0
    datasets_count: int = 0
    validated_datasets: int = 0
    model_versions_count: int = 0
    active_models: int = 0
    training_runs_count: int = 0
    failed_training_runs: int = 0
    detection_count: int = 0
    detections_by_category: dict[str, int] = {}
    detections_by_severity: dict[str, int] = {}
    assessments_count: int = 0
    assessment_attempts: int = 0
    avg_assessment_score: float | None = None
    simulation_completion_rate: float | None = None
    active_model_rows: list[dict] = []
    weak_domains: list[WeakDomainItem] = []
    recent_activity: list[dict] = []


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


class AdminAssessmentDomainStat(BaseModel):
    domain: str
    attempts: int
    average_score: float | None
    best_score: int | None


class AdminAnalytics(BaseModel):
    by_scenario: list[AdminScenarioStat]
    by_category: list[CategoryStat]
    daily: list[ProgressPoint]
    common_mistakes: list[AdminMistakeRow] = []
    analysis_stats: AdminAnalysisStats = AdminAnalysisStats(
        total_saved=0, by_classification={}, by_risk_level={}, by_model={}
    )
    assessment_by_domain: list[AdminAssessmentDomainStat] = []
    weak_domains: list[WeakDomainItem] = []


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


# ---------------------------------------------------------------------------
# Dataset management, ML model registry, detection, threats and assessments
# ---------------------------------------------------------------------------

DatasetTask = Literal["phishing_text", "malicious_url", "network_flow", "malware_static"]
Algorithm = Literal["logistic_regression", "random_forest", "decision_tree", "gradient_boosting"]


class DatasetValidation(BaseModel):
    valid: bool = False
    errors: list[str] = []
    warnings: list[str] = []
    label_column: str | None = None
    text_column: str | None = None
    feature_columns: list[str] = []
    classes: dict[str, int] = {}
    missing_values: dict[str, int] = {}
    duplicate_rows: int = 0
    class_imbalance_ratio: float | None = None
    numeric_feature_count: int = 0


class DatasetSummary(BaseModel):
    id: str
    name: str
    filename: str
    format: str
    task: str
    size_bytes: int
    row_count: int
    column_count: int
    columns: list[str] = []
    status: str
    validation: DatasetValidation = DatasetValidation()
    created_at: datetime
    uploaded_by: str | None = None
    uploaded_by_name: str | None = None
    archived_at: datetime | None = None
    used_by_models: int = 0


class DatasetDetail(DatasetSummary):
    preview: list[dict] = []
    used_by_model_names: list[str] = []
    used_by_runs: list[dict] = []


class DatasetProfileItem(BaseModel):
    task: str
    description: str
    supported_formats: list[str]
    required: str
    text_columns: list[str] = []
    label_hints: list[str] = []
    minimum_rows: int
    sample_csv: str


class DatasetProfileList(BaseModel):
    items: list[DatasetProfileItem]


class ModelMetricsDetail(BaseModel):
    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1: float | None = None
    precision_positive: float | None = None
    recall_positive: float | None = None
    f1_positive: float | None = None
    false_positive_rate: float | None = None
    false_negative_rate: float | None = None
    roc_auc: float | None = None
    confusion_matrix: list[list[int]] = []
    labels: list[str] = []
    train_rows: int = 0
    validation_rows: int = 0
    test_rows: int = 0
    positive_label: str | None = None
    per_class: dict[str, dict[str, float]] = {}
    note: str | None = None


class TrainingRunRow(BaseModel):
    id: str
    task: str
    dataset_id: str | None = None
    dataset_name: str | None = None
    algorithm: str
    status: str
    error: str | None = None
    params: dict = {}
    metrics: dict = {}
    model_version_id: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class ModelVersionRow(BaseModel):
    id: str
    name: str
    task: str
    algorithm: str
    version: int
    dataset_id: str | None = None
    dataset_name: str | None = None
    training_run_id: str | None = None
    metrics: ModelMetricsDetail = ModelMetricsDetail()
    params: dict = {}
    feature_schema: dict = {}
    status: str
    is_active: bool
    approved: bool = False
    approved_at: datetime | None = None
    approved_by_name: str | None = None
    created_at: datetime
    activated_at: datetime | None = None
    artifact_exists: bool = True


class ModelVersionList(Paginated):
    items: list[ModelVersionRow]


class TrainingRunList(Paginated):
    items: list[TrainingRunRow]


class ModelTrainRequest(BaseModel):
    dataset_id: str = Field(min_length=36, max_length=36)
    task: DatasetTask
    algorithm: Algorithm
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    queue: bool = False


class ModelTrainResponse(BaseModel):
    run: TrainingRunRow
    model_version: ModelVersionRow | None = None


class DetectionFinding(BaseModel):
    id: str
    category: str
    severity: str
    label: str
    confidence: float | None = None
    source: str
    model_version_id: str | None = None
    indicators: list[dict] = []
    explanation: str = ""
    details: dict = {}
    status: str
    created_at: datetime
    reviewed_at: datetime | None = None


class DetectionFindingList(Paginated):
    items: list[DetectionFinding]


class ThreatSummary(BaseModel):
    total: int
    open: int
    confirmed: int
    false_positive: int
    by_category: dict[str, int] = {}
    by_severity: dict[str, int] = {}
    by_status: dict[str, int] = {}
    daily: list[ProgressPoint] = []


class ThreatStatusUpdate(BaseModel):
    status: Literal["open", "confirmed", "false_positive"]


class FlowPredictionRow(BaseModel):
    row: int
    label: str
    confidence: float | None = None
    suggested_pattern: str
    risk: Literal["low", "medium", "high"]


class NetworkAnalysisResponse(BaseModel):
    engine: str
    model_name: str
    model_version_id: str | None = None
    model_confidence_note: str
    rows_analysed: int
    flagged_count: int
    benign_count: int
    flagged_ratio: float
    label_counts: dict[str, int] = {}
    detected_patterns: list[str] = []
    severity: Literal["low", "medium", "high"]
    summary: str
    rows: list[FlowPredictionRow] = []
    rows_truncated: bool = False
    validation_warnings: list[str] = []
    detection_id: str | None = None
    recommended_actions: list[str] = []
    disclaimer: str


class MalwareFeatureRequest(BaseModel):
    filename: str = Field(default="sample", max_length=255)
    file_size_bytes: int | None = Field(default=None, ge=0)
    sha256: str | None = Field(default=None, max_length=64)
    features: dict[str, float | int | str] = Field(min_length=1)


class HashLookupRequest(BaseModel):
    sha256: str = Field(min_length=1, max_length=80)


class HashLookupResponse(BaseModel):
    sha256: str
    matched: bool | None = None
    source: str | None = None
    family: str | None = None
    sources_configured: list[str] = []
    checked_sources: list[str] = []
    note: str = ""


class HashAnalysisResponse(BaseModel):
    sha256: str
    size_bytes: int | None = None
    lookup: HashLookupResponse
    detection_id: str | None = None
    recommended_actions: list[str] = []
    disclaimer: str


class TextDetectionRequest(BaseModel):
    task: Literal["phishing_text", "malicious_url"] = "phishing_text"
    texts: list[str] = Field(min_length=1, max_length=50)


class TextPredictionRow(BaseModel):
    index: int
    label: str
    confidence: float | None = None
    risk: Literal["low", "medium", "high"]


class TextAnalysisResponse(BaseModel):
    engine: str
    model_name: str
    model_version_id: str | None = None
    model_confidence_note: str
    texts_analysed: int
    flagged_count: int
    benign_count: int
    label_counts: dict[str, int] = {}
    severity: Literal["low", "medium", "high"]
    summary: str
    predictions: list[TextPredictionRow] = []
    drift_warnings: list[str] = []
    input_stats: dict = {}
    detection_id: str | None = None
    recommended_actions: list[str] = []
    disclaimer: str


class MalwareAnalysisResponse(BaseModel):
    engine: str
    model_name: str
    model_version_id: str | None = None
    filename: str
    sha256: str | None = None
    label: str
    confidence: float | None = None
    risk_level: Literal["low", "medium", "high"]
    indicators: list[dict] = []
    explanation: str
    caveats: list[str] = []
    detection_id: str | None = None
    hash_lookup: HashLookupResponse | None = None
    recommended_actions: list[str] = []
    disclaimer: str


class DetectionSchemaList(BaseModel):
    items: list[DatasetProfileItem]


class AssessmentSummary(BaseModel):
    id: str
    slug: str
    title: str
    domain: str
    difficulty: str
    description: str
    question_count: int
    best_score: int | None = None
    attempts: int = 0


class AssessmentQuestionPublic(BaseModel):
    id: str
    position: int
    prompt: str
    options: list[dict]
    points: int


class AssessmentDetail(AssessmentSummary):
    questions: list[AssessmentQuestionPublic]


class AssessmentAttemptRequest(BaseModel):
    answers: dict[str, str] = {}
    submission_key: str | None = Field(default=None, max_length=80)
    duration_seconds: int | None = Field(default=None, ge=0, le=7200)


class AssessmentAnswerResult(BaseModel):
    question_id: str
    prompt: str
    selected_key: str | None = None
    correct_key: str
    is_correct: bool
    explanation: str
    points: int


class AssessmentAttemptResult(BaseModel):
    id: str
    assessment_id: str
    assessment_title: str
    domain: str
    score: int
    correct_count: int
    total_questions: int
    xp_earned: int
    total_xp: int = 0
    level: int = 1
    streak_days: int = 0
    newly_unlocked: list[UnlockedBadge] = []
    duplicate: bool = False
    results: list[AssessmentAnswerResult] = []
    duration_seconds: int | None = None
    completed_at: datetime


class AssessmentAttemptHistoryItem(BaseModel):
    id: str
    assessment_id: str
    assessment_title: str
    domain: str
    score: int
    correct_count: int
    total_questions: int
    xp_earned: int
    duration_seconds: int | None = None
    completed_at: datetime


class AssessmentAttemptHistoryList(Paginated):
    items: list[AssessmentAttemptHistoryItem]


class DomainPerformance(BaseModel):
    domain: str
    attempts: int
    average_score: float | None
    best_score: int | None
    last_attempt_at: datetime | None = None


class AssessmentProgressResponse(BaseModel):
    total_attempts: int
    average_score: float | None
    by_domain: list[DomainPerformance] = []


class AuditLogRow(BaseModel):
    id: str
    actor_id: str | None = None
    actor_name: str | None = None
    action: str
    target_type: str
    target_id: str | None = None
    detail: dict = {}
    created_at: datetime


class AuditLogList(Paginated):
    items: list[AuditLogRow]


class EducationLesson(BaseModel):
    slug: str
    title: str
    summary: str
    how_it_works: list[str]
    how_to_recognise: list[str]
    impact: list[str]
    prevention: list[str]
    example: str
    practice_scenario_ids: list[str] = []


class EducationModule(BaseModel):
    domain: str
    title: str
    description: str
    safety_scope: str
    lessons: list[EducationLesson]


class EducationModuleList(BaseModel):
    items: list[dict]
