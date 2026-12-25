# Security and privacy controls

This page records the controls implemented in `backend/app` and `frontend/src`. Configuration keys live in [.env.example](../.env.example).

## Authentication and access

- `security.hash_password` hashes passwords with Argon2id through `argon2-cffi` (`time_cost=2`, `memory_cost=65536`, `parallelism=2`). Plaintext passwords are neither stored nor logged.
- `POST /api/v1/auth/login` returns `401 INVALID_CREDENTIALS` with the same message for unknown emails and wrong passwords. Both cases run comparable Argon2id verification.
- `security.create_jwt` signs an HS256 JWT with `sub`, `role`, `jti`, `iat`, and `exp`. `JWT_SECRET` signs the token; `JWT_SECRET` has an ephemeral fallback in development only.
- `POST /api/v1/auth/logout` stores the `jti` in `revoked_tokens`. `deps.resolve_user` rejects revoked `jti` values on every authenticated request. Legacy opaque DB session tokens in `sessions` remain supported and are deleted on logout.
- `config.settings.cookie_name` is `cordon_session`. The cookie is HttpOnly and SameSite=Lax. `COOKIE_SECURE=true` sets the Secure flag.
- `POST /api/v1/auth/password-reset/request` issues a single-use SHA-256 hashed token in `password_reset_tokens` with `RESET_TOKEN_MINUTES` expiry. `dev_reset_token` appears in the response only when `ENVIRONMENT` is `development` or `test`.
- `deps.require_admin` checks `User.role` on every `/admin` route. Frontend guards in `Layout.tsx` only control navigation. Admins cannot demote or deactivate their own account.
- `admin._audit` writes an `admin_audit_logs` row for scenario create, update, status change, and delete, and for user role or active-state changes.
- `UserPublic` omits `password_hash`. Tokens never appear in responses, and `leaderboard` never returns email addresses.

## Input handling

- Pydantic validates all request bodies and query parameters.
- SQLAlchemy uses parameterized queries throughout. Admin aggregates use `case` expressions instead of `sum(boolean)` for PostgreSQL compatibility.
- `main.security_and_size_middleware` rejects bodies over `MAX_BODY_BYTES` (default 1048576) with 413 `PAYLOAD_TOO_LARGE`, and sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and `Content-Security-Policy` on every response.
- `AnalysisRequest.message_body` accepts 10 to 10000 characters and rejects whitespace-only text. `heuristics.collect_highlights` returns character offsets, so the frontend renders highlights as React text nodes without `dangerouslySetInnerHTML`. QR-code exhibits are inert SVG matrices.
- `limiter` applies SlowAPI limits to `/auth/register`, `/auth/login`, and `/auth/password-reset/*` (default `60/minute`), and to `/analysis` (default `120/minute`). Counters live in process memory.
- `CORSMiddleware` allows only origins in `FRONTEND_ORIGINS`, with credentials enabled for those origins.
- `main.unhandled_exception_handler` returns a generic 500 message outside development.

## Data collected

| Data | Stored in | Retention |
| --- | --- | --- |
| Full name, normalized email, Argon2id hash, avatar key | `users` | Until account deletion |
| Revoked JWT IDs and expiry | `revoked_tokens` | Until JWT `exp` |
| Hashed legacy session tokens and expiry | `sessions` | `SESSION_HOURS` (default 24), removed on logout |
| Hashed password reset tokens and expiry | `password_reset_tokens` | `RESET_TOKEN_MINUTES` (default 30), marked `used_at` on confirm |
| Scenario and deepfake choices, scores, XP, timestamps | `scenario_attempts`, `deepfake_attempts` | Kept for learner progress |
| Achievements, challenges progress, recommendations | `user_achievements`, `recommendations`, `users` | Kept for learner progress |
| Analysis classification, model name, score, risk tier, indicator names | `analysis_history` | 30 days, optional opt-in, deletable by the learner |
| Submitted message text | `analysis_history.consented_message` | Only when the learner opts in to both `save_to_history` and `consent_save_message`; 30 days, deletable |
| Admin audit records | `admin_audit_logs` | Kept for audit |

## Safe simulation rules

- All 30 scenarios and 10 audio deepfake cases use fictional organizations and reserved `example.com`, `example.net`, or `example.org` addresses. See [Scenario catalogue](SCENARIOS.md).
- No scenario or deepfake case asks for real passwords, one-time codes, payment details, or bank credentials.
- `MLService` and `heuristics.collect_indicators` treat pasted links as inert text. No code fetches, resolves, or visits a submitted URL.
- Cordon sends no emails, SMS messages, or calls and hosts no credential collection form or tracking pixel.
- Deepfake audio clips are pre-generated synthetic training exhibits clearly labelled as fictional AI voice training media in the player. Cordon does not claim to detect real deepfakes.
- The analyser warns learners not to paste real passwords, one-time codes, or private messages.

## Secrets

- `.gitignore` excludes `.env`, `*.db`, `*.log`, `node_modules`, and `frontend/dist`.
- `.env.example` contains no secrets.
- `seed_admin` prints a generated admin password once when `SEED_ADMIN_PASSWORD` is unset.

## Production deployment security

- Set `JWT_SECRET` to a strong persistent value on Render. Rotating it invalidates all active JWTs.
- Set `COOKIE_SECURE=true` behind HTTPS on Vercel and Render.
- Set `ENVIRONMENT=production` so unhandled exceptions return a generic 500 message and `dev_reset_token` stays hidden. Connect an email delivery service before exposing password reset in production.
- Set `FRONTEND_ORIGINS` to the live Vercel origins only. The current production value is `https://frontend-lucky21.vercel.app,https://frontend-sable-xi-73.vercel.app`. Render dashboard values override `render.yaml`; verify with a CORS preflight request as shown in [DEPLOYMENT.md](DEPLOYMENT.md).
- Set `DATABASE_URL` to the Supabase PostgreSQL connection string as a Render environment variable. It contains a password, so never commit it.
- Rotate `SEED_ADMIN_PASSWORD` after the first production deploy.
- Rate limit counters live in process memory. One Render web service instance works with those counters. Multiple instances need a shared store such as Redis for the limits to apply across instances.
