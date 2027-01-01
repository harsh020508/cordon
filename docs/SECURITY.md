# Security and privacy controls

This page describes controls implemented in `backend/app` and `frontend/src`. Configuration keys are in [.env.example](../.env.example).

## Authentication and access

- `security.hash_password` hashes passwords with Argon2id (`time_cost=2`, `memory_cost=65536`, `parallelism=2`). Cordon does not store or log plaintext passwords.
- `POST /api/v1/auth/login` returns `401 INVALID_CREDENTIALS` for unknown emails and wrong passwords. Both cases run comparable Argon2id verification.
- `security.create_jwt` signs an HS256 JWT with `sub`, `role`, `jti`, `iat`, and `exp`. Set `JWT_SECRET` in production.
- `POST /api/v1/auth/logout` stores the `jti` in `revoked_tokens`. `deps.resolve_user` rejects revoked `jti` values. Legacy opaque DB session tokens remain supported and are deleted on logout.
- The session cookie is `cordon_session` (HttpOnly, SameSite=Lax). `COOKIE_SECURE=true` sets Secure.
- Password reset tokens are SHA-256 hashed, single-use, and stored in `password_reset_tokens` with `RESET_TOKEN_MINUTES` expiry. `dev_reset_token` is returned only in `development` and `test`.
- `deps.require_admin` checks `User.role` on every `/admin` route. An admin cannot demote or deactivate their own account.
- `admin._audit` writes `admin_audit_logs` rows for scenario, user, dataset, model, and threat-review actions.
- `UserPublic` omits `password_hash`. Responses never include tokens, and the leaderboard never returns email addresses.

## Input handling

- Pydantic validates request bodies and query parameters.
- SQLAlchemy uses parameterized queries.
- `main.security_and_size_middleware` rejects bodies over `MAX_BODY_BYTES` (default 1,048,576) with 413 `PAYLOAD_TOO_LARGE`, and sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and `Content-Security-Policy`.
- `AnalysisRequest.message_body` accepts 10 to 10,000 non-whitespace characters. Highlights render as React text nodes (no `dangerouslySetInnerHTML`). QR exhibits are inert SVG matrices.
- SlowAPI limits: `/auth/*` (`RATE_LIMIT_AUTH`, default `60/minute`), `/analysis` (`RATE_LIMIT_ANALYSIS`, default `120/minute`), `/detect/*` (`RATE_LIMIT_DETECTION`, default `60/minute`). Counters live in process memory.
- Dataset uploads accept `.csv`/`.json` up to `MAX_DATASET_BYTES` (default 5 MB). Network-flow uploads accept at most 2 MB and `MAX_DETECTION_ROWS` (default 500). Hash uploads stay in memory and are capped by `MAX_HASH_FILE_BYTES` and `MAX_BODY_BYTES`. Cordon never runs uploaded bytes.
- `CORSMiddleware` allows only `FRONTEND_ORIGINS`.
- Outside development, unhandled exceptions return a generic 500 message.

## Data collected

| Data | Stored in | Retention |
| --- | --- | --- |
| Full name, normalized email, Argon2id hash, avatar key | `users` | Until account deletion |
| Revoked JWT IDs and expiry | `revoked_tokens` | Until JWT `exp` |
| Hashed legacy session tokens and expiry | `sessions` | `SESSION_HOURS` (default 24), removed on logout |
| Hashed password reset tokens and expiry | `password_reset_tokens` | `RESET_TOKEN_MINUTES` (default 30), marked `used_at` on confirm |
| Scenario and deepfake choices, scores, XP, timestamps | `scenario_attempts`, `deepfake_attempts` | Kept for learner progress |
| Achievements, recommendations, progress fields | `user_achievements`, `recommendations`, `users` | Kept for learner progress |
| Analysis classification, model name, score, risk tier, indicator names | `analysis_history` | 30 days, opt-in, deletable |
| Submitted message text | `analysis_history.consented_message` | Only with both consent flags; 30 days, deletable |
| Admin audit records | `admin_audit_logs` | Kept for audit |
| Uploaded datasets and trained model pipelines | `DATASET_STORAGE_DIR`, `MODEL_VERSIONS_DIR` | Kept while service filesystem persists; ephemeral on free Render |
| Threat findings (metadata/explanations only) | `threat_detections` | Kept for admin review; no message bodies, raw detection text, or file bytes |

## Safe simulation rules

- All 42 scenarios and 10 audio deepfake cases use fictional organizations and `example.com`, `example.net`, or `example.org` addresses.
- No scenario or deepfake case asks for real passwords, one-time codes, payment details, or bank credentials.
- Pasted links are treated as inert text. Cordon does not fetch or visit submitted URLs.
- Detection does not activate a new model without admin approval. The API returns `503 MODEL_UNAVAILABLE` when no model is active. An unconfigured hash lookup returns unknown, not safe.
- Cordon does not send emails, SMS messages, or calls, and does not host credential collection forms.
- Deepfake audio is pre-generated synthetic training media. Cordon does not claim to detect real deepfakes.

## Production checklist

- Set a strong persistent `JWT_SECRET`.
- Set `COOKIE_SECURE=true` and `ENVIRONMENT=production`.
- Set `FRONTEND_ORIGINS` to live Vercel origins only.
- Pin `scikit-learn==1.9.0` to match committed `.joblib` artifacts.
- Keep `DATABASE_URL` in environment variables only.
- Rotate `SEED_ADMIN_PASSWORD` after first deploy.
- Remember: rate limits and the training queue are process-local; free Render storage is ephemeral.
