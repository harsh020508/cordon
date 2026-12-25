# Cordon

Cordon is a social-engineering awareness simulator, a two-model ML message analyser, and a multilingual audio deepfake lab. Group G12 built it for the AI/ML and Cybersecurity internship project, A.Y. 2026–27.

Learners inspect fictional emails, SMS messages, scripted phone calls, QR-code exhibits, impersonation chats, social-media DMs, and synthetic voice calls. Cordon never sends live messages, never hosts credential forms, and never links to real phishing pages.

![Cordon landing page](docs/screenshots/01-landing-dark.png)

## Architecture at a glance

```mermaid
flowchart LR
  User["Browser (React + Vite)"] -->|HTTPS| Vercel["Vercel (frontend + 7.90 MB audio/VTT)"]
  Vercel -->|"/api/v1 proxy"| Render["Render (FastAPI + LR/RF models)"]
  Render -->|SQLAlchemy| Supabase["Supabase PostgreSQL"]
```

Live production endpoints:
- Frontend: `https://frontend-lucky21.vercel.app`
- Backend health: `https://cordon-7fdg.onrender.com/api/v1/health`

See [Architecture](docs/ARCHITECTURE.md), [Database ERD](docs/ERD.md), and [Demo walkthrough](docs/DEMO.md) for full diagrams and screenshots.

## What Cordon includes

- An obsidian and acid-lime interface with sharp corners, hairline borders, corner reticles, `Inter` plus `IBM Plex Mono`, and a high-contrast light mode. The palette uses `#090909`, `#171717`, `#C6FF00`, `#FFB547`, `#B8B8B8`, and `#F2F2EE`; acid lime marks the primary action and active signal.
- 30 original scenarios across 6 categories (5 per category): phishing, smishing, vishing, impersonation, QR-code scams (`suspicious_link`), and social-media scams. Easy, Medium, and Hard map to `beginner`, `intermediate`, and `advanced` in the database. Vishing includes scripted call transcripts with optional browser text-to-speech; QR exhibits are inert SVG matrices.
- A multilingual audio deepfake investigation lab with 10 synthetic voice calls and memos, 44.1 kHz / 96 kbps neural speech with context-accurate call acoustics (no pitch shifting), synced WebVTT subtitles, a live audio waveform, playback speed control, and a 4-step investigation (authenticity verdict, suspicious signs, trust decision, recommended action). All 10 audio cases are playable in English, Hindi, and Marathi (30 MP3 tracks and 30 subtitle files under `frontend/public/media/deepfake/`). Unavailable languages are hidden from the learner UI selector until verified media exists. Every clip carries a synthetic training disclosure. Cordon does not claim to detect real deepfakes.
- A two-model threat analyser trained on 17,500 cleaned emails from `ml/data/Phishing_Email.csv` (stratified 80/20 split, seed 42):
  - TF-IDF + Logistic Regression: accuracy `98.60%`, phishing precision `98.83%`, recall `97.39%`, F1 `98.11%`
  - TF-IDF + Random Forest: accuracy `96.57%`, phishing precision `96.84%`, recall `93.87%`, F1 `95.33%`
  - Deterministic rule checks for urgency, impersonation, suspicious URLs, and requests for sensitive information stay separate from the model scores. The UI shows a 0 to 100 risk score, Low/Medium/High tier, highlighted suspicious phrases, and the held-out metrics. Message bodies are never saved by default.
- Progression with difficulty-weighted XP (100/150/200), 8 levels, daily streaks, 10 achievement badges, daily and weekly challenges, a privacy-safe leaderboard, and rule-based category recommendations.
- Argon2id password hashing, HS256 JWT authentication with `jti` revocation on logout, a token-based password reset flow, password strength feedback, six geometric profile glyphs, rate limiting, CORS, body-size limits, and security response headers.
- An admin console with scenario search, filters, pagination, create/edit/delete, user role and status controls, category analytics, common mistakes, and metadata-only analyser statistics.

## Run locally

You need Python 3.11 or newer (verified on 3.13) and Node 24.

1. Start the backend:

```bash
cd backend
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/api/v1/health`. Expect `{"status": "ok", "model_loaded": true, "rf_model_loaded": true}`.

2. Start the frontend in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to `http://127.0.0.1:8000`.

3. Optionally retrain the models:

```bash
cd ml
python scripts/train.py     # Logistic Regression v1
python scripts/train_v2.py  # Random Forest v2 and metrics_v2.json
python scripts/evaluate.py  # Verify the saved v1 evaluation
```

## Environment variables

| Variable | Description | Default |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL URI (`postgresql+psycopg://...`) or SQLite file | `sqlite:///backend/cordon.db` |
| `JWT_SECRET` | HS256 signing secret; set a strong value in production | ephemeral dev secret |
| `FRONTEND_ORIGINS` | Comma-separated CORS origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `COOKIE_SECURE` | Set `true` behind HTTPS | `false` |
| `SESSION_HOURS` | JWT lifetime in hours | `24` |
| `RESET_TOKEN_MINUTES` | Password reset token lifetime | `30` |
| `SEED_ADMIN_EMAIL` / `SEED_ADMIN_PASSWORD` | Initial admin account for `app.seed` | `admin@cordon.example` / generated |
| `MODEL_ARTIFACT` / `RF_MODEL_ARTIFACT` | Paths to the two `.joblib` pipelines | `ml/artifacts/*.joblib` |
| `METRICS_REPORT` | Held-out metrics JSON | `ml/artifacts/metrics_v2.json` |
| `ENVIRONMENT` | `development`, `test`, or `production` | `development` |

See [.env.example](.env.example) for the full list, including rate limits and body-size limit.

## Verify the build

```bash
cd backend && python -m pytest -q
cd ../frontend && npm run typecheck && npm test && npm run build
cd ../ml && python scripts/evaluate.py
```

## Team structure (Group G12)

- Member 1, frontend and UX: `frontend/src/` (React, TypeScript, Tailwind, Recharts, Framer Motion)
- Member 2, backend and database: `backend/app/`, `backend/migrations/` (FastAPI, SQLAlchemy, Alembic, PostgreSQL)
- Member 3, AI/ML and cybersecurity: `ml/scripts/`, `backend/app/ml_service.py`, `backend/app/heuristics.py`, `backend/app/security.py`

## Live deployment

| Service | Platform | URL |
| --- | --- | --- |
| Frontend | Vercel | `https://frontend-lucky21.vercel.app` |
| Backend | Render | `https://cordon-7fdg.onrender.com` |
| Database | Supabase | Managed PostgreSQL |

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for setup and CORS details, [API.md](docs/API.md) for endpoints, [ARCHITECTURE.md](docs/ARCHITECTURE.md) for design decisions, and [TEST_REPORT.md](docs/TEST_REPORT.md) for verification results.

## License

MIT. See [LICENSE](LICENSE).
