export type Role = 'learner' | 'admin'
export type Category =
  | 'phishing'
  | 'smishing'
  | 'vishing'
  | 'impersonation'
  | 'suspicious_link'
  | 'social_media'
  | 'network_security'
  | 'malware_awareness'
  | 'web_security'
  | 'iot_security'
  | 'identity_access'
  | 'password_security'
export type Difficulty = 'beginner' | 'intermediate' | 'advanced'
export type ScenarioStatus = 'draft' | 'published' | 'archived'
export type ModelChoice = 'logistic_regression' | 'random_forest' | 'ensemble'

export interface User {
  id: string
  full_name: string
  email: string
  role: Role
  is_active: boolean
  avatar_key?: string
  xp?: number
  level?: number
  streak_days?: number
  best_streak?: number
  created_at: string
}

export interface Paginated<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface ScenarioSummary {
  id: string
  title: string
  slug: string
  description: string
  category: string
  difficulty: string
  status: string
  xp_reward?: number
  completed: boolean
  last_is_correct: boolean | null
  updated_at: string
}

export interface OptionPublic {
  id: string
  option_key: string
  option_text: string
}

export interface OptionAdmin extends OptionPublic {
  is_correct: boolean
  feedback: string
  position: number
}

export interface Indicator {
  id: string
  indicator_text: string
  explanation: string
}

export interface ScenarioPublic {
  id: string
  title: string
  slug: string
  description: string
  category: string
  difficulty: string
  fictional_context: string
  message_content: string
  decision_prompt: string
  status: string
  xp_reward?: number
  options: OptionPublic[]
  completed: boolean
}

export interface ScenarioAdmin extends Omit<ScenarioPublic, 'options'> {
  recommended_action: string
  options: OptionAdmin[]
  indicators: Indicator[]
  created_at: string
  updated_at: string
}

export interface UnlockedBadge {
  code: string
  title: string
  description: string
  icon_key: string
  xp_bonus: number
}

export interface AttemptSubmission {
  option_id: string
}

export interface AttemptResult {
  id: string
  scenario_id: string
  scenario_title: string
  is_correct: boolean
  score: number
  xp_earned?: number
  total_xp?: number
  level?: number
  streak_days?: number
  newly_unlocked?: UnlockedBadge[]
  selected_option_id: string
  selected_option_text: string
  selected_feedback: string
  correct_option_id: string
  correct_option_text: string
  explanation: string
  warning_signs: Indicator[]
  recommended_action: string
  completed_at: string
  duplicate: boolean
}

export interface AttemptHistoryItem {
  id: string
  scenario_id: string
  scenario_title: string
  category: string
  difficulty: string
  is_correct: boolean
  score: number
  xp_earned?: number
  completed_at: string
}

export interface CategoryStat {
  category: string
  completed: number
  correct: number
  accuracy: number | null
}

export interface ProgressPoint {
  date: string
  completed: number
  correct: number
}

export interface RecommendationItem {
  scenario_id: string
  title: string
  category: string
  difficulty: string
  reason: string
}

export interface AchievementItem {
  code: string
  title: string
  description: string
  category: string
  icon_key: string
  xp_bonus: number
  unlocked: boolean
  unlocked_at: string | null
}

export interface ChallengeItem {
  id: string
  period: 'daily' | 'weekly'
  title: string
  description: string
  progress: number
  target: number
  xp_reward: number
  completed: boolean
}

export interface PersonalisedInsight {
  strongest_category: string | null
  weakest_category: string | null
  suggestions: string[]
  training_path: RecommendationItem[]
}

export interface DashboardResponse {
  completed: number
  correct: number
  incorrect?: number
  total_points: number
  xp?: number
  level?: number
  level_title?: string
  xp_to_next_level?: number
  level_progress_pct?: number
  streak_days?: number
  best_streak?: number
  accuracy: number | null
  by_category: CategoryStat[]
  recent_attempts: AttemptHistoryItem[]
  recommended_next: RecommendationItem | null
  progress_over_time: ProgressPoint[]
  weekly_progress?: ProgressPoint[]
  achievements?: AchievementItem[]
  challenges?: ChallengeItem[]
  insights?: PersonalisedInsight
  assessment_average_score?: number | null
  assessment_attempts?: number
  weak_domains?: WeakDomainItem[]
  adaptive_difficulty?: string
  adaptive_reason?: string
  total_time_spent_seconds?: number
  recommended_assessment?: {
    id: string
    slug: string
    title: string
    domain: string
    difficulty: string
    reason: string
  } | null
}

export interface WeakDomainItem {
  domain: string
  average_score: number
  attempts: number
}

export interface LeaderboardEntry {
  rank: number
  user_id: string
  display_name: string
  avatar_key: string
  level: number
  xp: number
  completed: number
  accuracy: number | null
  streak_days: number
  is_current_user: boolean
}

export interface LeaderboardResponse {
  entries: LeaderboardEntry[]
  current_user_rank: number | null
}

export interface HighlightSpan {
  start: number
  end: number
  text: string
  group: string
  code: string
}

export interface IndicatorHit {
  code: string
  label: string
  detail: string
  group?: string
  matches?: string[]
}

export interface ModelComparisonItem {
  model_name: string
  label: string
  phishing_score: number
  model_label: 'phishing' | 'legitimate'
}

export interface ModelMetricsSummary {
  model_name: string
  display_name: string
  accuracy: number
  precision_phishing: number
  recall_phishing: number
  f1_phishing: number
  confusion_matrix: number[][]
}

export interface ModelCatalogResponse {
  dataset_name: string
  clean_rows: number
  train_rows: number
  test_rows: number
  models: ModelMetricsSummary[]
}

export interface AnalysisResponse {
  classification: 'likely_phishing' | 'suspicious' | 'likely_legitimate'
  risk_level?: 'low' | 'medium' | 'high'
  risk_score?: number
  model_name?: string
  model_label: 'phishing' | 'legitimate'
  model_score: number | null
  model_comparison?: ModelComparisonItem[]
  score_note: string
  indicators: IndicatorHit[]
  indicator_groups?: Record<string, number>
  highlights?: HighlightSpan[]
  explanation: string
  recommended_actions: string[]
  disclaimer: string
  saved_history_id: string | null
}

export interface AnalysisHistoryItem {
  id: string
  classification: string
  model_name?: string
  model_score: number | null
  risk_score?: number
  risk_level?: string
  indicators: IndicatorHit[]
  created_at: string
  expires_at: string
}

export interface DeepfakeLanguageItem {
  code: string
  name: string
  native_name: string
  group: 'indian' | 'international'
  direction: 'ltr' | 'rtl'
  voice_support: boolean
  available: boolean
  voice_count: number
  total_count: number
  status: 'available' | 'planned' | 'pending_tts'
  note?: string | null
}

export interface DeepfakeMediaAsset {
  media_url: string | null
  audio_url: string | null
  subtitle_url: string | null
  voice_id: string | null
  duration_seconds: number
}

export interface DeepfakeCaseSummary {
  id: string
  slug: string
  title: string
  media_type: 'voice' | string
  difficulty: string
  description: string
  language?: string
  available_languages?: string[]
  speaker_name?: string
  speaker_role?: string
  organization?: string
  theme_color?: string
  is_synthetic?: boolean
  duration_seconds?: number
  poster_url?: string | null
  completed: boolean
  last_is_correct: boolean | null
  last_language?: string | null
}

export interface DeepfakeCaseDetail extends DeepfakeCaseSummary {
  scenario_brief: string
  media_script: string
  prompt: string
  options: Array<{ key: string; text: string }>
  sign_choices?: string[]
  media?: DeepfakeMediaAsset
}

export interface DeepfakeAttemptPayload {
  selected_key: string
  language_code: string
  verdict: 'genuine' | 'ai_generated' | ''
  selected_signs: string[]
  trust_decision: 'yes' | 'no' | ''
}

export interface DeepfakeAttemptResult {
  case_id: string
  title: string
  language_code?: string
  selected_key: string
  correct_key: string
  is_correct: boolean
  verdict_correct?: boolean | null
  trust_correct?: boolean | null
  signs_matched?: number
  signs_total?: number
  score?: number
  xp_earned: number
  total_xp?: number
  level?: number
  streak_days?: number
  newly_unlocked?: UnlockedBadge[]
  duplicate: boolean
  selected_feedback: string
  explanation: string
  recommended_action: string
  indicators: Array<{ indicator_text: string; explanation: string }>
}

export interface DeepfakeLanguageProgress {
  code: string
  name: string
  native_name: string
  completed: number
  correct: number
  total_cases: number
  accuracy: number | null
}

export interface DeepfakeProgressResponse {
  total_completed: number
  total_correct: number
  total_cases: number
  voice_completed: number
  languages_practised: string[]
  by_language: DeepfakeLanguageProgress[]
}

export interface LearningResource {
  id: string
  title: string
  slug: string
  category: string
  body: string
  published_at: string
  updated_at: string
}

export interface AdminOverview {
  user_count: number
  learner_count: number
  admin_count: number
  scenario_count: number
  published_count: number
  draft_count: number
  total_attempts: number
  overall_accuracy: number | null
  analyses_saved: number
  deepfake_attempts?: number
  avg_risk_score?: number | null
  inactive_users?: number
  active_users?: number
  datasets_count?: number
  validated_datasets?: number
  model_versions_count?: number
  active_models?: number
  training_runs_count?: number
  failed_training_runs?: number
  detection_count?: number
  detections_by_category?: Record<string, number>
  detections_by_severity?: Record<string, number>
  assessments_count?: number
  assessment_attempts?: number
  avg_assessment_score?: number | null
  simulation_completion_rate?: number | null
  active_model_rows?: Array<{
    id: string
    name: string
    task: string
    algorithm: string
    version: number
    activated_at: string | null
  }>
  weak_domains?: WeakDomainItem[]
  recent_activity?: Array<{
    id: string
    actor_name: string
    action: string
    target_type: string
    target_id: string | null
    detail: Record<string, unknown>
    created_at: string
  }>
}

export interface DatasetValidation {
  valid: boolean
  errors: string[]
  warnings: string[]
  label_column: string | null
  text_column: string | null
  feature_columns: string[]
  classes: Record<string, number>
  missing_values: Record<string, number>
  duplicate_rows: number
  class_imbalance_ratio: number | null
  numeric_feature_count: number
}

export interface DatasetSummary {
  id: string
  name: string
  filename: string
  format: string
  task: string
  size_bytes: number
  row_count: number
  column_count: number
  columns: string[]
  status: string
  validation: DatasetValidation
  created_at: string
  uploaded_by: string | null
  uploaded_by_name: string | null
  archived_at: string | null
  used_by_models: number
}

export interface DatasetDetail extends DatasetSummary {
  preview: Array<Record<string, unknown>>
  used_by_model_names: string[]
  used_by_runs: Array<{ id: string; task: string; algorithm: string; status: string; created_at: string }>
}

export interface DatasetProfile {
  task: string
  description: string
  supported_formats: string[]
  required: string
  text_columns: string[]
  label_hints: string[]
  minimum_rows: number
  sample_csv: string
}

export interface ModelMetricsDetail {
  accuracy: number | null
  precision: number | null
  recall: number | null
  f1: number | null
  precision_positive: number | null
  recall_positive: number | null
  f1_positive: number | null
  false_positive_rate: number | null
  false_negative_rate: number | null
  roc_auc: number | null
  confusion_matrix: number[][]
  labels: string[]
  train_rows: number
  validation_rows: number
  test_rows: number
  positive_label: string | null
  per_class: Record<string, { precision: number; recall: number; f1: number; support: number }>
  note?: string | null
}

export interface TrainingRunRow {
  id: string
  task: string
  dataset_id: string | null
  dataset_name: string | null
  algorithm: string
  status: string
  error: string | null
  params: Record<string, unknown>
  metrics: Record<string, unknown>
  model_version_id: string | null
  created_at: string
  completed_at: string | null
}

export interface ModelVersionRow {
  id: string
  name: string
  task: string
  algorithm: string
  version: number
  dataset_id: string | null
  dataset_name: string | null
  training_run_id: string | null
  metrics: ModelMetricsDetail
  params: Record<string, unknown>
  feature_schema: {
    task?: string
    kind?: string
    text_column?: string | null
    feature_columns?: string[]
    label_column?: string | null
    labels?: string[]
    positive_label?: string | null
    dataset_name?: string
  }
  status: string
  is_active: boolean
  approved: boolean
  approved_at: string | null
  approved_by_name: string | null
  created_at: string
  activated_at: string | null
  artifact_exists: boolean
}

export interface ActiveModelCatalog {
  items: Array<{
    id: string
    name: string
    task: string
    algorithm: string
    version: number
    metrics: ModelMetricsDetail
    feature_schema: ModelVersionRow['feature_schema']
    activated_at: string | null
  }>
  count: number
}

export interface DetectionFinding {
  id: string
  category: string
  severity: string
  label: string
  confidence: number | null
  source: string
  model_version_id: string | null
  indicators: Array<{ code?: string; label?: string; detail?: string; count?: number }>
  explanation: string
  details: Record<string, unknown>
  status: string
  created_at: string
  reviewed_at: string | null
}

export interface ThreatSummary {
  total: number
  open: number
  confirmed: number
  false_positive: number
  by_category: Record<string, number>
  by_severity: Record<string, number>
  by_status: Record<string, number>
  daily: ProgressPoint[]
}

export interface NetworkAnalysisResponse {
  engine: string
  model_name: string
  model_version_id: string | null
  model_confidence_note: string
  rows_analysed: number
  flagged_count: number
  benign_count: number
  flagged_ratio: number
  label_counts: Record<string, number>
  detected_patterns: string[]
  severity: 'low' | 'medium' | 'high'
  summary: string
  rows: Array<{ row: number; label: string; confidence: number | null; suggested_pattern: string; risk: 'low' | 'medium' | 'high' }>
  rows_truncated: boolean
  validation_warnings: string[]
  detection_id: string | null
  recommended_actions: string[]
  disclaimer: string
}

export interface HashLookupResponse {
  sha256: string
  matched: boolean | null
  source: string | null
  family: string | null
  sources_configured: string[]
  checked_sources: string[]
  note: string
}

export interface HashAnalysisResponse {
  sha256: string
  size_bytes: number | null
  lookup: HashLookupResponse
  detection_id: string | null
  recommended_actions: string[]
  disclaimer: string
}

export interface TextPredictionRow {
  index: number
  label: string
  confidence: number | null
  risk: 'low' | 'medium' | 'high'
}

export interface TextAnalysisResponse {
  engine: string
  model_name: string
  model_version_id: string | null
  model_confidence_note: string
  texts_analysed: number
  flagged_count: number
  benign_count: number
  label_counts: Record<string, number>
  severity: 'low' | 'medium' | 'high'
  summary: string
  predictions: TextPredictionRow[]
  drift_warnings: string[]
  input_stats: Record<string, unknown>
  detection_id: string | null
  recommended_actions: string[]
  disclaimer: string
}

export interface MalwareAnalysisResponse {
  engine: string
  model_name: string
  model_version_id: string | null
  filename: string
  sha256: string | null
  label: string
  confidence: number | null
  risk_level: 'low' | 'medium' | 'high'
  indicators: Array<{ code?: string; label?: string; detail?: string }>
  explanation: string
  caveats: string[]
  detection_id: string | null
  hash_lookup?: HashLookupResponse | null
  recommended_actions: string[]
  disclaimer: string
}

export interface AssessmentSummary {
  id: string
  slug: string
  title: string
  domain: string
  difficulty: string
  description: string
  question_count: number
  best_score: number | null
  attempts: number
}

export interface AssessmentQuestionPublic {
  id: string
  position: number
  prompt: string
  options: Array<{ key: string; text: string }>
  points: number
}

export interface AssessmentDetail extends AssessmentSummary {
  questions: AssessmentQuestionPublic[]
}

export interface AssessmentAttemptResult {
  id: string
  assessment_id: string
  assessment_title: string
  domain: string
  score: number
  correct_count: number
  total_questions: number
  xp_earned: number
  total_xp: number
  level: number
  streak_days: number
  duplicate: boolean
  results: Array<{
    question_id: string
    prompt: string
    selected_key: string | null
    correct_key: string
    is_correct: boolean
    explanation: string
    points: number
  }>
  duration_seconds?: number | null
  completed_at: string
}

export interface AssessmentAttemptHistoryItem {
  id: string
  assessment_id: string
  assessment_title: string
  domain: string
  score: number
  correct_count: number
  total_questions: number
  xp_earned: number
  duration_seconds?: number | null
  completed_at: string
}

export interface AssessmentProgress {
  total_attempts: number
  average_score: number | null
  by_domain: Array<{ domain: string; attempts: number; average_score: number | null; best_score: number | null; last_attempt_at: string | null }>
}

export interface EducationLesson {
  slug: string
  title: string
  summary: string
  how_it_works: string[]
  how_to_recognise: string[]
  impact: string[]
  prevention: string[]
  example: string
  practice_scenario_ids: string[]
}

export interface EducationModule {
  domain: string
  title: string
  description: string
  safety_scope: string
  lessons: EducationLesson[]
}

export interface EducationModuleSummary {
  domain: string
  title: string
  description: string
  safety_scope: string
  lesson_count: number
}

export interface AuditLogRow {
  id: string
  actor_id: string | null
  actor_name: string | null
  action: string
  target_type: string
  target_id: string | null
  detail: Record<string, unknown>
  created_at: string
}

export interface AdminScenarioStat {
  scenario_id: string
  title: string
  category: string
  difficulty: string
  status: string
  attempts: number
  correct: number
  accuracy: number | null
}

export interface AdminMistakeRow {
  scenario_id: string
  title: string
  category: string
  incorrect_count: number
  total_attempts: number
  miss_rate: number
}

export interface AdminAnalysisStats {
  total_saved: number
  by_classification: Record<string, number>
  by_risk_level: Record<string, number>
  by_model: Record<string, number>
}

export interface AdminAnalytics {
  by_scenario: AdminScenarioStat[]
  by_category: CategoryStat[]
  daily: ProgressPoint[]
  common_mistakes?: AdminMistakeRow[]
  analysis_stats?: AdminAnalysisStats
  assessment_by_domain?: Array<{ domain: string; attempts: number; average_score: number | null; best_score: number | null }>
  weak_domains?: WeakDomainItem[]
}

export interface ModelMonitoringResponse {
  model_id: string
  name: string
  task: string
  algorithm: string
  version: number
  is_active: boolean
  approved: boolean
  artifact_exists: boolean
  artifact_size_bytes: number | null
  training_date: string
  training_age_days: number
  dataset_name: string | null
  predictions_total: number
  predictions_last_7_days: number
  last_prediction_at: string | null
  detections_by_severity: Record<string, number>
  detections_by_status: Record<string, number>
  false_positive_rate: number | null
  recent_detections: Array<{ id: string; category: string; severity: string; label: string; confidence: number | null; status: string; created_at: string }>
  previous_version: { id: string; name: string; version: number; accuracy: number | null; f1: number | null; accuracy_delta: number | null; f1_delta: number | null } | null
  drift_monitoring: string
  retraining_note: string
  retrain_recommended: boolean
  drift_events_total: number
  recent_drift_warnings: string[]
  metrics: Record<string, unknown>
}

export interface DeepfakeReportResponse {
  total_cases: number
  completed: number
  average_score: number | null
  strong_count: number
  partial_count: number
  needs_review_count: number
  items: Array<{
    case_id: string
    slug: string
    title: string
    difficulty: string
    language_code: string
    completed_at: string
    score: number
    outcome: 'strong' | 'partial' | 'needs_review'
    selected_key: string
    is_correct: boolean
    verdict: string | null
    verdict_correct: boolean | null
    trust_decision: string | null
    trust_correct: boolean | null
    signs_matched: number
    signs_total: number
    xp_earned: number
    recommended_action: string
  }>
}

export interface AdminUserRow extends User {
  attempts: number
  correct: number
}

export interface ScenarioFormInput {
  title: string
  description: string
  category: Category
  difficulty: Difficulty
  fictional_context: string
  message_content: string
  decision_prompt: string
  recommended_action: string
  status: 'draft'
  options: Array<{
    option_key: string
    option_text: string
    is_correct: boolean
    feedback: string
    position: number
  }>
  indicators: Array<{
    indicator_text: string
    explanation: string
    position: number
  }>
}
