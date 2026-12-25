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

`RATE_LIMIT_AUTH` (default `60/minute`) applies to `/auth/register`, `/auth/login`, and `/auth/password-reset/*`. `RATE_LIMIT_ANALYSIS` (default `120/minute`) applies to `POST /analysis`. Bodies over `MAX_BODY_BYTES` (default `1048576`) return 413 `PAYLOAD_TOO_LARGE`.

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
| `POST /scenarios/{scenario_id}/attempts` | Session | `{"option_id": "<uuid>"}` | `AttemptResult` |
| `GET /attempts/me` | Session | `page`, `page_size` | `AttemptList` |
| `GET /progress/me` | Session | None | `ProgressResponse` |
| `GET /recommendations/me` | Session | None | `RecommendationList` |
| `GET /gamification/me` | Session | None | `GamificationResponse` |
| `GET /leaderboard` | Session | `limit` (5 to 100, default 25) | `LeaderboardResponse` |

`GET /scenarios` accepts `qr_code` as an alias for `suspicious_link`, and `easy`, `medium`, `hard` as aliases for `beginner`, `intermediate`, `advanced`. Only `published` scenarios appear. `ScenarioPublic` excludes `is_correct`, `feedback`, `indicators`, and `recommended_action`.

`AttemptResult` contains `is_correct`, `score` (100 or 0), `xp_earned`, `total_xp`, `level`, `streak_days`, `selected_option_text`, `selected_feedback`, `correct_option_text`, `explanation`, `warning_signs`, `recommended_action`, `newly_unlocked`, and `duplicate`. Correct answers earn 100, 150, or 200 XP by difficulty. The unique constraint on `(user_id, scenario_id)` makes a repeated submission return the stored result with `duplicate: true` and no extra XP.

`DashboardResponse` contains `completed`, `correct`, `incorrect`, `accuracy`, `total_points`, `xp`, `level`, `level_title`, `xp_to_next_level`, `level_progress_pct`, `streak_days`, `best_streak`, `by_category`, `recent_attempts`, `progress_over_time`, `weekly_progress`, `recommended_next`, `achievements`, `challenges`, and `insights`. `RecommendationList` adds `insights` with `strongest_category`, `weakest_category`, `suggestions`, and `training_path`.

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

## Administration

All paths below require `role == "admin"`. Status changes, scenario deletes, and user updates write an `admin_audit_logs` row.

| Method and path | Parameters or body | Response |
| --- | --- | --- |
| `GET /admin/overview` | None | `AdminOverview` |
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

`AdminOverview` includes user counts by role, scenario counts by status, total attempts, `overall_accuracy`, `analyses_saved`, `deepfake_attempts`, and `avg_risk_score`. `AdminAnalytics` includes `by_scenario`, `by_category`, `daily`, `common_mistakes` (top 6 by miss rate), and `analysis_stats` (counts of saved analyses by `classification`, `risk_level`, and `model_name`). `AdminUserRow` adds aggregate `attempts` and `correct` counts plus XP, level, and avatar key. Admins cannot demote or deactivate their own account; that returns 400 `SELF_MODIFICATION_BLOCKED`.

`ScenarioCreate` requires 2 to 4 options with unique keys and exactly one `is_correct: true`, plus 2 to 8 indicators. Publishing checks required text fields, the answer key, and at least 2 indicators.

## Health

`GET /health` returns `{"status": "ok", "model_loaded": true, "rf_model_loaded": true}` when both fitted pipelines are loaded. A missing Logistic Regression artifact returns `false` for `model_loaded` and makes `POST /analysis` return 503 `MODEL_UNAVAILABLE`.
