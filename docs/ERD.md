# Database schema

`backend/app/models.py` defines 17 tables. Every primary key is a UUID string stored as `String(36)`, and every timestamp is UTC without timezone.

```mermaid
erDiagram
  users ||--o{ sessions : "has"
  users ||--o{ revoked_tokens : "revokes"
  users ||--o{ password_reset_tokens : "resets"
  users ||--o{ scenario_attempts : "makes"
  users ||--o{ user_achievements : "unlocks"
  users ||--o{ deepfake_attempts : "makes"
  users ||--o{ recommendations : "receives"
  users ||--o{ analysis_history : "opts into"
  users ||--o{ admin_audit_logs : "acts in"
  users ||--o{ scenarios : "creates"
  scenarios ||--|{ scenario_options : "has"
  scenarios ||--|{ scenario_indicators : "has"
  scenarios ||--o{ scenario_attempts : "receives"
  scenarios ||--o{ recommendations : "suggests"
  scenario_options ||--o{ scenario_attempts : "selected in"
  achievements ||--o{ user_achievements : "grants"
  deepfake_cases ||--o{ deepfake_attempts : "receives"

  users {
    string id PK
    string full_name
    string email UK "lowercase"
    string password_hash "Argon2id"
    string role "learner or admin"
    boolean is_active
    string avatar_key "grid, crosshair, shield, signal, node, hex"
    integer xp
    integer level
    integer streak_days
    integer best_streak
    string last_active_date "nullable ISO date"
    datetime created_at
    datetime updated_at
  }

  sessions {
    string id PK
    string user_id FK
    string token_hash UK "SHA-256 of legacy opaque token"
    datetime expires_at
    datetime created_at
  }

  revoked_tokens {
    string id PK
    string jti UK "JWT ID"
    string user_id FK "nullable"
    datetime expires_at
    datetime revoked_at
  }

  password_reset_tokens {
    string id PK
    string user_id FK
    string token_hash UK "SHA-256 of raw reset token"
    datetime expires_at
    datetime used_at "nullable"
    datetime created_at
  }

  scenarios {
    string id PK
    string title
    string slug UK
    string description
    string category
    string difficulty
    string fictional_context
    string message_content
    string decision_prompt
    string recommended_action
    string status "draft, published, or archived"
    string created_by FK "nullable"
    datetime created_at
    datetime updated_at
  }

  scenario_options {
    string id PK
    string scenario_id FK
    string option_text
    string option_key "A to D, unique per scenario"
    boolean is_correct "server only"
    string feedback
    integer position
  }

  scenario_indicators {
    string id PK
    string scenario_id FK
    string indicator_text
    string explanation
    integer position
  }

  scenario_attempts {
    string id PK
    string user_id FK
    string scenario_id FK
    string selected_option_id FK
    boolean is_correct
    integer score "100 or 0"
    integer xp_earned
    datetime started_at
    datetime completed_at
  }

  achievements {
    string id PK
    string code UK
    string title
    string description
    string category
    string icon_key
    integer xp_bonus
    datetime created_at
  }

  user_achievements {
    string id PK
    string user_id FK
    string achievement_id FK
    datetime unlocked_at
  }

  deepfake_cases {
    string id PK
    string slug UK
    string title
    string media_type "voice (audio-only)"
    string difficulty
    string description
    string scenario_brief
    string media_script
    string prompt
    string recommended_action
    string indicators_json "JSON"
    string options_json "JSON"
    string speaker_name
    string speaker_role
    string organization
    string theme_color
    boolean is_synthetic
    string correct_trust "yes or no"
    integer duration_seconds
    string available_languages_json "JSON list"
    string translations_json "JSON by language"
    string media_manifest_json "JSON by language"
    datetime created_at
  }

  deepfake_attempts {
    string id PK
    string user_id FK
    string case_id FK
    string selected_key
    boolean is_correct
    integer xp_earned
    string language_code
    integer score "0 to 100"
    string answers_json "JSON"
    datetime completed_at
  }

  recommendations {
    string id PK
    string user_id FK
    string scenario_id FK
    string reason
    integer priority
    datetime created_at
  }

  learning_resources {
    string id PK
    string title
    string slug UK
    string category
    string body
    datetime published_at
    datetime updated_at
  }

  analysis_history {
    string id PK
    string user_id FK
    string classification
    string model_name
    float model_score
    integer risk_score
    string risk_level
    string indicators "JSON list"
    string consented_message "nullable, explicit opt-in only"
    datetime created_at
    datetime expires_at "30 days"
  }

  admin_audit_logs {
    string id PK
    string actor_id FK "nullable"
    string action
    string target_type
    string target_id "nullable"
    string detail "JSON"
    datetime created_at
  }
```

## Constraints

- `users.email` is unique after trimming and lowercasing.
- `sessions.token_hash`, `revoked_tokens.jti`, and `password_reset_tokens.token_hash` are unique. Raw tokens are never stored.
- `scenario_options` has a unique constraint on `(scenario_id, option_key)`.
- `scenario_attempts` has a unique constraint on `(user_id, scenario_id)`. That constraint makes retries idempotent.
- `user_achievements` has a unique constraint on `(user_id, achievement_id)`.
- `deepfake_attempts` has a unique constraint on `(user_id, case_id)`.
- `recommendations` has a unique constraint on `(user_id, scenario_id)`.
- `scenarios.slug`, `deepfake_cases.slug`, `achievements.code`, and `learning_resources.slug` are unique.
- `analysis_history` has no required message body column. `consented_message` is populated only when the learner opts in to both `save_to_history` and `consent_save_message`.

## Indexes

Single-column indexes cover `users.email`, `sessions.token_hash`, `sessions.user_id`, `revoked_tokens.jti`, `revoked_tokens.user_id`, `password_reset_tokens.token_hash`, `password_reset_tokens.user_id`, `scenarios.slug`, `scenarios.category`, `scenarios.difficulty`, `scenarios.status`, `scenario_options.scenario_id`, `scenario_indicators.scenario_id`, `scenario_attempts.user_id`, `scenario_attempts.completed_at`, `achievements.code`, `user_achievements.user_id`, `user_achievements.achievement_id`, `deepfake_cases.slug`, `deepfake_cases.media_type`, `deepfake_attempts.user_id`, `deepfake_attempts.case_id`, `recommendations.user_id`, `recommendations.scenario_id`, `analysis_history.user_id`, `analysis_history.created_at`, and `admin_audit_logs.created_at`.

Composite indexes cover `(scenario_attempts.user_id, completed_at)` for dashboard queries and `(analysis_history.risk_level, created_at)` for analyser statistics.

## Migrations

Run `python -m alembic upgrade head` from `backend/`. The chain applies three revisions:

1. `0001_initial` creates the base schema.
2. `0002_upgrade_schema` adds gamification, JWT revocation, password reset, achievements, deepfake, recommendation, and analyser metadata tables. It uses SQLAlchemy inspection so it works on both SQLite and PostgreSQL.
3. `0003_multilingual_deepfake` adds multilingual media and 4-step investigation columns to `deepfake_cases` and `deepfake_attempts`.

`docker-compose.yml` provisions PostgreSQL for local development with the same `DATABASE_URL` switch.
