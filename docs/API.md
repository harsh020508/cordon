# API reference

All endpoints use the `/api/v1` prefix and exchange JSON. Interactive docs are at `/docs`. The generated OpenAPI schema is in [openapi.json](openapi.json), written by `python -m app.export_openapi` from `backend/`.

## Conventions

Authentication uses the `cordon_session` HttpOnly cookie or the same token in an `Authorization: Bearer <token>` header. Login issues an HS256 JWT carrying `sub`, `role`, `jti`, `iat`, and `exp`. `deps.resolve_user` verifies the signature and `exp`, then checks `revoked_tokens.jti`. Opaque database session tokens from earlier versions remain supported as a fallback. Admin routes require `User.role == "admin"`.

Paginated list responses use `{"items": [...], "total": n, "page": p, "page_size": s}`. `page` starts at 1. `page_size` is at most 50. Defaults are 12 for `/scenarios`, 10 for `/attempts/me` and `/analysis/me`, and 20 for admin lists.

Application errors use this shape:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Check the highlighted fields and try again.",
    "fields": { "password": "String should have at least 8 characters" }
  }
}
```

`fields` appears only on 422 validation errors. Error codes include `AUTH_REQUIRED`, `FORBIDDEN`, `INVALID_CREDENTIALS`, `EMAIL_EXISTS`, `INVALID_RESET_TOKEN`, `INVALID_AVATAR`, `SCENARIO_NOT_FOUND`, `INVALID_OPTION`, `ANALYSIS_NOT_FOUND`, `SELF_MODIFICATION_BLOCKED`, `PAYLOAD_TOO_LARGE`, `MODEL_UNAVAILABLE`, and `VALIDATION_ERROR`. Status codes are 400, 401, 403, 404, 409, 413, 422, 429, and 503. SlowAPI returns 429 as `{"error": "Rate limit exceeded: ..."}`.

`RATE_LIMIT_AUTH` (default `60/minute`) applies to `/auth/register`, `/auth/login`, and `/auth/password-reset/*`. `RATE_LIMIT_ANALYSIS` (default `120/minute`) applies to `POST /analysis`. `RATE_LIMIT_DETECTION` (default `60/minute`) applies to `POST /detect/*`. Bodies over `MAX_BODY_BYTES` (default `1048576`) return 413 `PAYLOAD_TOO_LARGE`.

Every response carries `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and `Content-Security-Policy`.

## Authentication

| Method and path | Auth | Body | Response |
| --- | --- | --- | --- |
| `POST /auth/register` | Public | `full_name`, `email`, `password`, optional `avatar_key` | 201 `UserPublic` |
| `POST /auth/login` | Public | `email`, `password` | 200 `UserPublic`, sets `cordon_session` |
| `POST /auth/logout` | Session | None | 204, revokes `jti` and deletes cookie |
| `POST /auth/password-reset/request` | Public | `email` | `PasswordResetRequestResponse` |
| `POST /auth/password-reset/confirm` | Public | `token`, `new_password` | 200 status message |
| `GET /auth/me` | Session | None | 200 `UserPublic` |
| `PATCH /auth/me` | Session | `full_name`, optional `avatar_key` | 200 `UserPublic` |

`UserPublic` contains `id`, `full_name`, `email`, `role`, `is_active`, `avatar_key`, `xp`, `level`, `streak_days`, `best_streak`, and `created_at`. Password hashes and tokens never appear in responses. Registration trims and lowercases `email`, accepts passwords of 8 to 128 characters, and returns 409 `EMAIL_EXISTS` for duplicates. Allowed avatar keys are `grid`, `crosshair`, `shield`, `signal`, `node`, and `hex`. Login returns 401 `INVALID_CREDENTIALS` for unknown emails and wrong passwords after comparable Argon2id work.

Password reset tokens are SHA-256 hashed in `password_reset_tokens`, expire after `RESET_TOKEN_MINUTES` (default 30), and are marked `used_at` on confirm. `dev_reset_token` in the response is populated only when `ENVIRONMENT` is `development` or `test`. Production deployment requires an SMTP or delivery integration to send the token.

## Learner

| Method and path | Auth | Parameters or body | Response |
| --- | --- | --- | --- |
| `GET /dashboard` | Session | None | `DashboardResponse` |
| `GET /scenarios` | Optional session | `category`, `difficulty`, `q`, `page`, `page_size` | `ScenarioList` |
| `GET /scenarios/{scenario_id}` | Optional session | Path ID | `ScenarioPublic` |
| `POST /scenarios/{scenario_id}/attempts` | Session | `{"option_id": "<uuid>", "duration_seconds"?: 0..7200}` | `AttemptResult` |
| `GET /attempts/me` | Session | `page`, `page_size` | `AttemptList` |
| `GET /progress/me` | Session | None | `ProgressResponse` |
| `GET /recommendations/me` | Session | None | `RecommendationList` |
| `GET /gamification/me` | Session | None | `GamificationResponse` |
| `GET /leaderboard` | Session | `limit` (5 to 100, default 25) | `LeaderboardResponse` |

`GET /scenarios` accepts `qr_code` as an alias for `suspicious_link`, and `easy`, `medium`, `hard` as aliases for `beginner`, `intermediate`, `advanced`. Only `published` scenarios appear. `ScenarioPublic` excludes `is_correct`, `feedback`, `indicators`, and `recommended_action`.

`AttemptResult` contains `is_correct`, `score` (100 or 0), `xp_earned`, `total_xp`, `level`, `streak_days`, `selected_option_text`, `selected_feedback`, `correct_option_text`, `explanation`, `warning_signs`, `recommended_action`, `newly_unlocked`, and `duplicate`. Correct answers earn 100, 150, or 200 XP by difficulty. The unique constraint on `(user_id, scenario_id)` makes a repeated submission return the stored result with `duplicate: true` and no extra XP.

`DashboardResponse` contains `completed`, `correct`, `incorrect`, `accuracy`, `total_points`, `xp`, `level`, `level_title`, `xp_to_next_level`, `level_progress_pct`, `streak_days`, `best_streak`, `by_category`, `recent_attempts`, `progress_over_time`, `weekly_progress`, `recommended_next`, `achievements`, `challenges`, and `insights`, plus `assessment_average_score`, `assessment_attempts`, `weak_domains`, `adaptive_difficulty`, `adaptive_reason`, `total_time_spent_seconds` (sum of submitted `duration_seconds`) and `recommended_assessment` (an assessment matching the current level, preferring weak and unattempted domains, with a plain reason). `RecommendationList` adds `insights` with `strongest_category`, `weakest_category`, `suggestions`, and `training_path`.

`GamificationResponse` contains level progress, streak fields, 10 `AchievementItem` rows with `unlocked` and `unlocked_at`, and 5 daily and weekly `ChallengeItem` rows. `LeaderboardResponse` ranks active learners by `xp`, then `streak_days`, then `created_at`, and returns `entries` with `display_name`, `avatar_key`, `level`, `xp`, `completed`, `accuracy`, `streak_days`, `is_current_user`, plus `current_user_rank`. Email addresses never appear in leaderboard entries.

## Message analysis

| Method and path | Auth | Parameters or body | Response |
| --- | --- | --- | --- |
| `GET /analysis/models` | Public | None | `ModelCatalogResponse` |
| `POST /analysis` | Session | `AnalysisRequest` | `AnalysisResponse` |
| `GET /analysis/me` | Session | `page`, `page_size` | `AnalysisList` |
| `DELETE /analysis/me/{analysis_id}` | Session | Path ID owned by the caller | 204 |

`AnalysisRequest` contains `message_body` (10 to 10000 non-blank characters), optional `sender_display` and `subject`, `model_choice` (`logistic_regression`, `random_forest`, or `ensemble`, default `logistic_regression`), `save_to_history` (default `false`), and `consent_save_message` (default `false`).

`ModelCatalogResponse` reports `dataset_name`, `clean_rows`, `train_rows`, `test_rows`, and held-out accuracy, phishing precision, recall, F1, and confusion matrix for both `logistic_regression` and `random_forest`. Values come from `METRICS_REPORT` (`ml/artifacts/metrics_v2.json`).

`AnalysisResponse` contains `classification` (`likely_phishing`, `suspicious`, or `likely_legitimate`), `risk_level` (`low`, `medium`, or `high`), `risk_score` (0 to 100), `model_name`, `model_label` (`phishing` or `legitimate`), `model_score`, `model_comparison` (both classifiers' uncalibrated phishing scores), `score_note`, `indicators`, `indicator_groups` (`urgency`, `impersonation`, `suspicious_url`, `sensitive_info`), `highlights` (non-overlapping character spans for safe inline rendering), `explanation`, `recommended_actions`, `disclaimer`, and `saved_history_id`.

The two classifiers produce only `phishing` and `legitimate` labels. The `suspicious` classification comes from the separate rule-based indicator count and is labelled as such in the explanation. `risk_score` derives from the selected model's phishing score. `GET /analysis/me` returns metadata rows with a 30-day `expires_at`. `analysis_history` stores `classification`, `model_name`, `model_score`, `risk_score`, `risk_level`, and indicator JSON, plus `consented_message` only when the learner opts in to both consent flags. Message text is never logged.

## Multilingual Audio Deepfake Awareness Lab

All media assets are fictional, pre-generated synthetic voice exhibits served statically under `/media/deepfake/`. Cordon does not claim to detect real deepfakes.

| Method and path | Auth | Parameters or body | Response |
| --- | --- | --- | --- |
| `GET /deepfake/languages` | Public | Optional `available_only` (`bool`) | `list[DeepfakeLanguageItem]` (17 registered languages with honest `available`, `status`, `voice_count`, `total_count`; learner UI displays only available languages) |
| `GET /deepfake` | Optional session | `lang` (`en`, `hi`, `mr`), optional `difficulty` | `list[DeepfakeCaseSummary]` (audio-only `media_type == "voice"`) |
| `GET /deepfake/progress` | Session | None | `DeepfakeProgressResponse` |
| `GET /deepfake/report/me` | Session | None | `DeepfakeReportResponse`: completed count, average score, strong/partial/needs-review counts and per-case items (verdict and trust correctness, signs matched out of total, score, outcome, recommended action) |
| `GET /deepfake/{case_id}` | Optional session | Path ID or slug, `lang` | `DeepfakeCaseDetail` |
| `POST /deepfake/{case_id}/attempt` | Session | `DeepfakeAttemptRequest` | `DeepfakeAttemptResult` |

`DeepfakeLanguageItem` marks `en`, `hi`, and `mr` as available with 10 audio cases each. The remaining 14 languages stay `available: false` (`planned` or `pending_tts`) in the API and are hidden from the learner UI selector until generated audio exists.

`DeepfakeCaseDetail` includes localized title, description, brief, script, prompt, options without `is_correct`, `sign_choices`, and `media` URLs (`media_url`, `audio_url`, `subtitle_url`, `voice_id`, `duration_seconds`).

`DeepfakeAttemptRequest` contains `selected_key`, `language_code`, `verdict` (`genuine`, `ai_generated`, or empty), `selected_signs` (list of sign keys), and `trust_decision` (`yes`, `no`, or empty). `DeepfakeAttemptResult` returns a 0 to 100 composite score across the 4 investigation steps, XP, level, streak, `newly_unlocked` badges, `duplicate`, localized feedback, indicators, and `recommended_action`. The unique constraint on `(user_id, case_id)` prevents duplicate XP.

## Learning resources

| Method and path | Auth | Parameters | Response |
| --- | --- | --- | --- |
| `GET /resources` | Public | Optional `category` | `ResourceList` |
| `GET /resources/{resource_id}` | Public | UUID or slug | `ResourcePublic` |

Seed creates 12 learning resources, including network security, malware/ransomware handling, identity and access, and password reset safety.

## Administration

All paths below require `role == "admin"`. Status changes, scenario deletes, and user updates write an `admin_audit_logs` row.

| Method and path | Parameters or body | Response |
| --- | --- | --- |
| `GET /admin/overview` | `date_from`, `date_to`, `category` (attempts, detections and assessment attempts are filtered) | `AdminOverview` |
| `GET /admin/scenarios` | `status`, `category`, `difficulty`, `q`, `page`, `page_size` | `AdminScenarioList` |
| `GET /admin/scenarios/{scenario_id}` | Path ID | `ScenarioAdmin` |
| `POST /admin/scenarios` | `ScenarioCreate`, `status` must be `draft` | 201 `ScenarioAdmin` |
| `PUT /admin/scenarios/{scenario_id}` | `ScenarioUpdate` | `ScenarioAdmin` |
| `DELETE /admin/scenarios/{scenario_id}` | Path ID | 204 |
| `POST /admin/scenarios/{scenario_id}/publish` | Path ID | `ScenarioAdmin` |
| `POST /admin/scenarios/{scenario_id}/unpublish` | Path ID | `ScenarioAdmin` |
| `POST /admin/scenarios/{scenario_id}/archive` | Path ID | `ScenarioAdmin` |
| `GET /admin/analytics` | `category`, `date_from`, `date_to` | `AdminAnalytics` |
| `GET /admin/users` | `q`, `role`, `page`, `page_size` | `AdminUserList` |
| `PATCH /admin/users/{user_id}` | `role`, `is_active` | `AdminUserRow` |

`AdminOverview` includes user counts by role, scenario counts by status, total attempts, `overall_accuracy`, `analyses_saved`, `deepfake_attempts`, `avg_risk_score`, `weak_domains` (domains below 65% average) and `recent_activity` (latest audit-log entries). `AdminAnalytics` includes `by_scenario`, `by_category`, `daily`, `common_mistakes` (top 6 by miss rate), `analysis_stats` (counts of saved analyses by `classification`, `risk_level`, and `model_name`), `assessment_by_domain` and `weak_domains`. `AdminUserRow` adds aggregate `attempts` and `correct` counts plus XP, level, and avatar key. Admins cannot demote or deactivate their own account; that returns 400 `SELF_MODIFICATION_BLOCKED`.

`ScenarioCreate` requires 2 to 4 options with unique keys and exactly one `is_correct: true`, plus 2 to 8 indicators. Publishing checks required text fields, the answer key, and at least 2 indicators.

## Platform upgrade endpoints (v3)

All `/admin/datasets*`, `/admin/models*`, `/admin/threats*` and `/admin/audit-logs` paths require `role == "admin"`. Dataset and model lifecycle changes write `admin_audit_logs` rows.

### Datasets (admin)

| Method and path | Parameters or body | Response |
| --- | --- | --- |
| `GET /admin/datasets/schemas` | None | `DatasetProfileList` (four supported tasks with schema rules and CSV templates) |
| `GET /admin/datasets` | `task`, `status`, `q`, `page`, `page_size` | paginated `DatasetSummary` |
| `POST /admin/datasets` | multipart `file` (.csv/.json, max `MAX_DATASET_BYTES`), `task`, optional `name` | 201 `DatasetDetail` with validation and 8-row preview |
| `GET /admin/datasets/{id}` | Path ID | `DatasetDetail` including `used_by_runs` (training runs that used the dataset) |
| `GET /admin/datasets/{id}/preview` | `limit` (1 to 50) | columns and preview rows |
| `POST /admin/datasets/{id}/validate` | Path ID | `DatasetSummary` re-parsed from stored file |
| `POST /admin/datasets/{id}/archive` | Path ID | `DatasetSummary` (status `archived`) |
| `DELETE /admin/datasets/{id}` | Path ID | 204, or 409 `DATASET_IN_USE` when training runs or models reference it |

Supported tasks: `phishing_text` (text + label), `malicious_url` (url + label), `network_flow` (numeric features + label), `malware_static` (numeric features + label). Validation reports label/text/feature columns, class counts, missing values, duplicate rows, class-imbalance ratio, blocking errors and warnings. Invalid uploads are stored with `status: "invalid"` and cannot train until fixed or re-uploaded. Error codes include `UNSUPPORTED_FORMAT`, `DATASET_TOO_LARGE` (413), `EMPTY_FILE`, `DATASET_PARSE_ERROR`, `DATASET_NOT_FOUND`, `DATASET_IN_USE`, and `INVALID_TASK`.

### ML training and model management (admin)

| Method and path | Parameters or body | Response |
| --- | --- | --- |
| `GET /admin/models/algorithms` | None | supported algorithms, task profiles, approval policy note |
| `GET /admin/models/versions` | `task`, `status`, `active`, `page`, `page_size` | paginated `ModelVersionRow` |
| `GET /admin/models/runs` | `task`, `status`, `page`, `page_size` | paginated `TrainingRunRow` |
| `GET /admin/models/runs/{run_id}` | Path ID | `TrainingRunRow` status for polling |
| `POST /admin/models/train` | `{dataset_id, task, algorithm, test_size?, queue?}` | `{run, model_version}`; `queue: true` creates a `queued` background run and returns `model_version: null`; 409 `TRAINING_IN_PROGRESS`; 422 `TASK_MISMATCH`, `DATASET_INVALID`, `DATASET_ARCHIVED`, `TRAINING_FAILED` |
| `POST /admin/models/{id}/retrain` | Path ID | 202 `TrainingRunRow` queued from the version's dataset and algorithm; 409 `TRAINING_IN_PROGRESS`, `MODEL_ARCHIVED`, `DATASET_MISSING`, `DATASET_ARCHIVED`; 422 `DATASET_INVALID` |
| `POST /admin/models/{id}/approve` | Path ID | marks version approved |
| `POST /admin/models/{id}/activate` | Path ID | 409 `APPROVAL_REQUIRED` until approved; deactivates the other active version of the task |
| `POST /admin/models/{id}/deactivate` | Path ID | marks inactive |
| `POST /admin/models/{id}/rollback` | Path ID | reactivates an older approved version; 409 `ROLLBACK_REQUIRES_OLDER` / `ALREADY_ACTIVE` |
| `POST /admin/models/{id}/archive` | Path ID | archives an inactive version |
| `GET /admin/models/{id}/monitoring` | Path ID | `ModelMonitoringResponse`: artifact presence/size, training age, prediction counts, 7-day count, last prediction, detections by severity/status, false-positive rate, recent detections, previous-version accuracy/F1 deltas, `drift_monitoring` note, `drift_events_total`, `recent_drift_warnings`, `retrain_recommended` and `retraining_note` |
| `GET /models/catalog` | Public | active versions per task with metrics and input schema |

`ModelMetricsDetail` contains `accuracy`, weighted `precision`/`recall`/`f1`, `precision_positive`/`recall_positive`/`f1_positive`, `false_positive_rate`, `false_negative_rate`, `roc_auc` (binary tasks), `confusion_matrix`, `labels`, `per_class`, split row counts and `positive_label`. Pipeline artifacts are stored under `MODEL_VERSIONS_DIR`; training never activates a version automatically.

Monitoring is computed from stored records, not a live metrics server. `retraining_note` is a rule-based suggestion (drift events, false-positive rate, or older training date). Drift checks are basic signals: `/detect/network` compares batch feature means and ranges against stored training statistics and returns `validation_warnings`; `/detect/text` compares input length, unseen-token rate and predicted positive rate against the stored text baseline; `/detect/malware` adds an out-of-distribution caveat when a feature is more than 3 training standard deviations from its training mean. Warnings are stored on the detection, including malware out-of-distribution caveats, and counted as `drift_events_total`. With `AUTO_RETRAIN_ON_DRIFT=true`, a drift warning queues one retraining run for that task if no run is already queued or running and no newer non-archived version exists for the task. The new version remains unapproved and inactive. Training jobs run one at a time in a single in-process worker; queued jobs resume on startup and interrupted running jobs are marked failed.

### Detection (learner session)

| Method and path | Parameters or body | Response |
| --- | --- | --- |
| `GET /detect/schemas` | None | documented `network_flow` and `malware_static` schemas |
| `POST /detect/network` | multipart CSV (max 2 MB, at most `MAX_DETECTION_ROWS` rows matching the active model feature schema) | `NetworkAnalysisResponse`; 503 `MODEL_UNAVAILABLE` when no active model |
| `POST /detect/text` | `{task: "phishing_text" | "malicious_url", texts: [1..50 strings, max 10000 chars each]}` | `TextAnalysisResponse`; 503 `MODEL_UNAVAILABLE` when no active model |
| `POST /detect/malware` | `{filename?, file_size_bytes?, sha256?, features: {feature: number}}` | `MalwareAnalysisResponse` (includes `hash_lookup` when `sha256` is supplied); 503 `MODEL_UNAVAILABLE` when no active model |
| `POST /detect/hash` | multipart `file` (max `min(MAX_HASH_FILE_BYTES, MAX_BODY_BYTES)`) | `HashAnalysisResponse`; hashes bytes in memory, never stores or executes the file |
| `POST /detect/hash/lookup` | `{sha256}` (64 hex characters) | `HashAnalysisResponse`; 422 `INVALID_HASH` |
| `GET /detect/history/me` | `page`, `page_size` | own detection findings |

`NetworkAnalysisResponse` reports flagged/benign counts, label counts, suggested patterns (DDoS, DoS, port scanning, brute force, botnet, web attack, infiltration, remote-to-local access, privilege escalation, suspicious traffic), severity, first 100 per-row predictions, `validation_warnings` (possible data drift), recommended actions and an explicit non-live-capture disclaimer. `TextAnalysisResponse` reports label counts, severity, predictions, `drift_warnings`, aggregate `input_stats` and an explicit metadata-only disclaimer; raw text is not stored. Each analysis stores a `threat_detections` finding. Malware analysis is static-feature only: Cordon never executes, opens or uploads the sample, and labels results as model estimates; `caveats` include out-of-distribution warnings for extreme feature values. If a supplied `sha256` matches a configured source, the response includes `hash_lookup` and the risk level is raised; absence of a match does not prove safety. Hash lookups use `MALWARE_HASH_BLOCKLIST` (local text file, one SHA-256 per line, optional `,family`) and/or `HASH_LOOKUP_URL` (JSON; optional Bearer token via `HASH_LOOKUP_TOKEN`). With no source configured, or when the configured local file is missing, the lookup returns `matched: null` with a clear note. An explicit remote miss stays a miss even when the response includes extra metadata. A matched hash also changes the malware advice to quarantine the file. The seed command and app startup register one committed real model for each task when that task has no registry version: `phishing_text-logistic_regression-v1`, `malicious_url-logistic_regression-v1`, `network_flow-random_forest-v1` and `malware_static-logistic_regression-v1`. All four detectors therefore work without an upload. The same step registers four bundled real datasets (`bundled-dataset-phishing-text`, `bundled-dataset-malicious-url`, `bundled-dataset-network-flow`, `bundled-dataset-malware-static`) from `ml/bundled_datasets/*.csv.gz`, extracts them to `DATASET_STORAGE_DIR`, validates them and links each bundled version to its dataset. `POST /admin/models/{id}/retrain` therefore works on a bundled version without an upload (202, queued run; the new version stays inactive until approved and activated). Registration skips any task that already has a registry version, so a deactivated or replaced model is not overwritten on restart; old bundled rows without a dataset link receive the bundled dataset once. Bundled datasets appear in `GET /admin/datasets` and cannot be deleted while a model version or training run references them. All four bundled schemas include baseline statistics (training-split feature stats for tabular tasks, and text stats from `phishing_text_stats.json` for the phishing-text model), so model monitoring can run basic drift checks on every bundled model. All detection endpoints use `RATE_LIMIT_DETECTION` per signed-in user.

### Threat intelligence (admin)

| Method and path | Parameters or body | Response |
| --- | --- | --- |
| `GET /admin/threats` | `category`, `severity`, `status`, `date_from`, `date_to`, `page`, `page_size` | paginated `DetectionFinding` |
| `GET /admin/threats/summary` | `date_from`, `date_to` | `ThreatSummary` counts and 14-day series |
| `PATCH /admin/threats/{id}` | `{"status": "open" | "confirmed" | "false_positive"}` | updated finding; writes `review_detection` audit log |

Findings are created from message analyses (`phishing`), network-flow runs (`network_intrusion`), text-model runs (`phishing` or `malicious_url`), static malware runs and hash lookups (`malware`). Message bodies and raw text are never stored in findings.

### Assessments (public list, learner attempts)

| Method and path | Auth | Parameters or body | Response |
| --- | --- | --- | --- |
| `GET /assessments` | Optional session | `domain`, `difficulty` (aliases `easy`, `medium`, `hard`) | `{items: list[AssessmentSummary]}` with own best score and attempt count |
| `GET /assessments/{id or slug}` | Optional session | Path | `AssessmentDetail` (questions and options, no answer key or explanations) |
| `POST /assessments/{id or slug}/attempts` | Session | `{answers: {question_id: option_key}, submission_key?, duration_seconds? (0..7200)}` | `AssessmentAttemptResult` (includes `duration_seconds`) |
| `GET /assessments/me/history` | Session | `page`, `page_size` | own attempt history |
| `GET /assessments/me/progress` | Session | None | totals and per-domain average/best |

Grading uses the server-side answer key. Score is the percentage of correct answers; XP is 40 (at least 80%), 25 (at least 60%) or 10. Reusing a `submission_key` returns the stored attempt with `duplicate: true` and no extra XP. Unknown question IDs return 422 `INVALID_QUESTION`.

### Education modules (public)

| Method and path | Parameters | Response |
| --- | --- | --- |
| `GET /modules` | None | module summaries (`web_security`, `iot_security`) |
| `GET /modules/{domain}` | Path | `EducationModule` with defensive lessons |

### Admin observability additions

- `GET /admin/overview` accepts `date_from`, `date_to` and `category` filters and also returns `inactive_users`, `active_users`, `datasets_count`, `validated_datasets`, `model_versions_count`, `active_models`, `training_runs_count`, `failed_training_runs`, `detection_count`, `detections_by_category`, `detections_by_severity`, `assessments_count`, `assessment_attempts`, `avg_assessment_score`, `simulation_completion_rate`, `active_model_rows`, `weak_domains` and `recent_activity`.
- `GET /admin/analytics` returns `assessment_by_domain` and `weak_domains` in addition to existing fields.
- `GET /admin/audit-logs` supports `action`, `target_type`, `date_from`, `date_to`, `page`, `page_size` and returns actor names and parsed detail JSON.
- Learner `GET /dashboard` adds `assessment_average_score`, `assessment_attempts`, `weak_domains`, `adaptive_difficulty`, `adaptive_reason`, `total_time_spent_seconds` and `recommended_assessment`. Adaptive difficulty is a rule-based label (`beginner`, `intermediate`, `advanced`) from scenario accuracy and, when there are no scenario attempts yet, assessment average; it changes recommendation ordering and the recommended assessment difficulty. `duration_seconds` is client-reported and clamped to 2 hours per attempt. `GET /recommendations/me` cites weak assessment domains, missed scenarios and strong categories with plain reasons.
- Scenario categories now also accept `network_security`, `malware_awareness`, `web_security`, `iot_security`, `identity_access`, and `password_security`.

## Health

`GET /health` returns `{"status": "ok", "model_loaded": true, "rf_model_loaded": true}` when both fitted pipelines are loaded. A missing Logistic Regression artifact returns `false` for `model_loaded` and makes `POST /analysis` return 503 `MODEL_UNAVAILABLE`. A missing or incompatible Random Forest artifact returns `false` for `rf_model_loaded`; `model_choice: "random_forest"` then returns 503 `MODEL_UNAVAILABLE`. The backend pins `scikit-learn==1.9.0` to match the committed `.joblib` artifacts.
