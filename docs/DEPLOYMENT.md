# Deploy Cordon

Cordon runs as three services in production.

| Service | Platform | Live URL |
| --- | --- | --- |
| Frontend | Vercel | `https://frontend-lucky21.vercel.app` |
| Backend | Render | `https://cordon-7fdg.onrender.com` |
| Database | Supabase | Managed PostgreSQL (`cordon`, eu-central-1) |

Supabase provides PostgreSQL only. Cordon stores Argon2id password hashes and revocable HS256 JWTs in its own tables. It does not use Supabase Auth. A push to `main` triggers redeploys on Vercel and Render.

## Backend (Render)

`render.yaml` defines the `cordon-api` web service on the free plan with no persistent disk. The build command installs `backend/requirements.txt`, runs `python -m alembic upgrade head` (migrations `0001_initial` through `0006_advanced_learning`), then runs `python -m app.seed`. The seed command adds 42 scenarios, 12 learning resources, 10 achievements, 10 multilingual audio deepfake cases, 7 domain assessments (35 questions), 4 bundled datasets, and 4 bundled detection model versions on a fresh database. It skips rows that already exist.

Set these environment variables on `cordon-api`. Render dashboard values override `render.yaml`.

| Variable | Value | Notes |
| --- | --- | --- |
| `DATABASE_URL` | Supabase PostgreSQL URI | From Supabase Settings -> Database. Do not commit it. |
| `FRONTEND_ORIGINS` | `https://frontend-lucky21.vercel.app,https://frontend-sable-xi-73.vercel.app` | Comma-separated, no spaces. |
| `COOKIE_SECURE` | `true` | Required over HTTPS. |
| `ENVIRONMENT` | `production` | Generic 500 responses; hides `dev_reset_token`. |
| `JWT_SECRET` | Strong random secret | Generated in `render.yaml`. Keep it stable across deploys. |
| `SEED_ADMIN_EMAIL` | `admin@cordon.example` | Rotate after first deploy. |
| `SEED_ADMIN_PASSWORD` | Strong password | Rotate after first deploy. |
| `MODEL_ARTIFACT` | `../ml/artifacts/phishing_model_v1.joblib` | Logistic Regression analyser. |
| `RF_MODEL_ARTIFACT` | `../ml/artifacts/phishing_rf_v2.joblib` | Random Forest analyser. |
| `METRICS_REPORT` | `../ml/artifacts/metrics_v2.json` | Held-out analyser metrics. |
| `URL_MODEL_ARTIFACT` | `../ml/artifacts/url_model_v1.joblib` | Bundled URL detection model. |
| `NETWORK_MODEL_ARTIFACT` | `../ml/artifacts/network_model_v1.joblib` | Bundled network-flow model. |
| `MALWARE_MODEL_ARTIFACT` | `../ml/artifacts/malware_model_v1.joblib` | Bundled malware model. |
| `BUNDLED_DATASETS_DIR` | `../ml/bundled_datasets` | Compressed datasets used for in-app retraining. |
| `DATASET_STORAGE_DIR` | `/var/data/datasets` | Ephemeral on the free plan. |
| `MODEL_VERSIONS_DIR` | `/var/data/models` | Ephemeral on the free plan. |
| `RATE_LIMIT_AUTH` | `60/minute` | Register, login, password reset. |
| `RATE_LIMIT_ANALYSIS` | `120/minute` | `/api/v1/analysis`. |
| `RATE_LIMIT_DETECTION` | `60/minute` | `/api/v1/detect/*`. |
| `MAX_BODY_BYTES` | `1048576` | 1 MB request cap. |
| `SESSION_HOURS` | `24` | JWT lifetime. |
| `RESET_TOKEN_MINUTES` | `30` | Password reset token lifetime. |

`backend/requirements.txt` pins `scikit-learn==1.9.0` to match committed `.joblib` artifacts.

## Frontend (Vercel)

`vercel.json` and `frontend/vercel.json` proxy `/api/*` to `https://cordon-7fdg.onrender.com/api/*`, serve deepfake media under `/media/deepfake/*` with cache headers (`text/vtt; charset=utf-8` for subtitles), and rewrite SPA routes to `/index.html`.

Set `VITE_API_BASE_URL` to `https://cordon-7fdg.onrender.com/api/v1` in Vercel project settings.

## Verify the live deployment

1. Check `https://cordon-7fdg.onrender.com/api/v1/health`. Expect `{"status": "ok", "model_loaded": true, "rf_model_loaded": true}`. A cold Render instance can take about 22 seconds.
2. Check `https://cordon-7fdg.onrender.com/api/v1/analysis/models`. Confirm both `logistic_regression` and `random_forest` metrics return.
3. Check CORS preflight:

```bash
curl -i -X OPTIONS "https://cordon-7fdg.onrender.com/api/v1/auth/login" \
  -H "Origin: https://frontend-lucky21.vercel.app" \
  -H "Access-Control-Request-Method: POST"
```

4. Open `https://frontend-lucky21.vercel.app/deepfake`. Confirm only English, Hindi, and Marathi appear and audio/subtitles play.
5. Register, complete a scenario, and confirm XP/streak/level persist on `/dashboard` and `/leaderboard`.
6. Confirm session cookies carry `HttpOnly`, `Secure`, and `SameSite=Lax`.
7. After API changes, run `python -m app.export_openapi` from `backend/` and commit the regenerated `docs/openapi.json`.

## Free-tier limits

- Render free web services sleep after inactivity. The first request can take about 22 seconds.
- Render free services use an ephemeral filesystem. Uploaded datasets, trained model versions, and the in-process training queue do not survive restart or redeploy. Supabase PostgreSQL data persists.
- Supabase free projects pause after 7 days of inactivity.
