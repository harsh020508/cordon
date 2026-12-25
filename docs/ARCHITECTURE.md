# Cordon architecture

Cordon separates three responsibilities: rendering interactive simulations in the browser, enforcing security and scoring rules in the FastAPI backend, and persisting learner outcomes in a relational database. The browser never receives an answer key before submission.

## High-level system architecture

```mermaid
flowchart TD
  Browser["Browser (React 18, TypeScript, Tailwind, Vite)"] -->|"HTTPS / JSON REST + HttpOnly JWT"| Proxy["Vercel edge rewrite (/api/*)"]
  Proxy --> API["FastAPI backend (Render)"]
  API --> Auth["HS256 JWT + Argon2id + revocation table"]
  API --> Scenarios["Scenario engine (30 cases, 6 vectors)"]
  API --> Progress["Dashboard, XP, streaks, badges, rules"]
  API --> Analyser["Threat Analyser (ML + rules)"]
  API --> Deepfake["Audio Deepfake Lab (en, hi, mr)"]
  API --> Admin["Admin console + audit logs"]
  Analyser --> LR["TF-IDF + Logistic Regression (98.60%)"]
  Analyser --> RF["TF-IDF + Random Forest (96.57%)"]
  Analyser --> Rules["9 deterministic heuristic checks"]
  API --> DB[("SQLite (local) / Supabase PostgreSQL (prod)")]
  Browser -->|"Static cached media (.mp3, .vtt)"| Media["Vercel static assets (/media/deepfake/)"]
```

## Production deployment topology

```mermaid
flowchart LR
  Learner["Learner / Admin browser"] -->|HTTPS| Vercel["Vercel (frontend-lucky21.vercel.app)"]
  Vercel -->|"Static bundle + 60 audio/VTT files"| Learner
  Vercel -->|"Same-origin /api/v1 proxy"| Render["Render (cordon-7fdg.onrender.com)"]
  Learner -.->|"Direct CORS (matching FRONTEND_ORIGINS)"| Render
  Render -->|"SQLAlchemy + psycopg"| Supabase["Supabase PostgreSQL (eu-central-1)"]
  Render --> Artifacts["Committed LR + RF .joblib artifacts"]
```

Vercel serves the Vite production build and pre-generated Audio Deepfake Lab media (`30` MP3 tracks + `30` WebVTT subtitle files = `7.90 MB`). The `/api/*` rewrite keeps session cookies same-origin in browsers. Render also permits direct cross-origin requests from both live Vercel domains via `FRONTEND_ORIGINS`. On startup, Render runs `alembic upgrade head`, idempotently runs `python -m app.seed`, and loads both fitted ML pipelines into memory. Supabase provides managed PostgreSQL only; Cordon does not use Supabase Auth.

## Authentication and request lifecycle

```mermaid
sequenceDiagram
  actor User as Learner or Admin
  participant UI as React Frontend
  participant API as FastAPI API
  participant DB as PostgreSQL / SQLite

  User->>UI: Submit email + password
  UI->>API: POST /api/v1/auth/login
  API->>DB: Load User by normalized email
  API->>API: Verify Argon2id password hash
  API->>UI: Set HttpOnly, SameSite=Lax JWT cookie (jti)
  User->>UI: Open protected route / submit action
  UI->>API: Request with cordon_session cookie
  API->>DB: Verify jti not in revoked_tokens
  API-->>UI: Authorized JSON response
  User->>UI: Sign out
  UI->>API: POST /api/v1/auth/logout
  API->>DB: Insert jti into revoked_tokens
```

## Why scoring and answer keys stay on the backend

`GET /api/v1/scenarios/{id}` strips `is_correct`, `feedback`, `indicators`, and `recommended_action`. Only after `POST /api/v1/scenarios/{id}/attempts` does the backend record the attempt and return the explanation. A unique constraint on `(user_id, scenario_id)` in `scenario_attempts` guarantees idempotency: retries return the saved attempt with `duplicate: true` and award zero duplicate XP.

Audio deepfake investigations follow the same invariant with `deepfake_attempts` unique on `(user_id, case_id)`, computing a 0–100 composite score across authenticity verdict, spotted warning signs, trust decision, and recommended action.

## Why ML predictions and heuristic rules stay separate

```mermaid
flowchart LR
  Input["Pasted message text (never logged)"] --> LR["TF-IDF + Logistic Regression"]
  Input --> RF["TF-IDF + Random Forest"]
  Input --> Heur["Deterministic rules (9 checks)"]
  LR --> Compare["Model score comparison (0-100 risk score)"]
  RF --> Compare
  Heur --> Spans["Non-overlapping highlight spans (XSS-safe)"]
  Compare --> Response["AnalysisResponse (distinct ML vs. rule blocks)"]
  Spans --> Response
```

Both models output uncalibrated phishing scores from `predict_proba` with binary `phishing`/`legitimate` labels. Users can choose `logistic_regression`, `random_forest`, or `ensemble` (average of both). Deterministic checks (`heuristics.collect_indicators`) detect urgency, credential requests, payment pressure, link wording, authority claims, secrecy, generic greetings, threats, and sender mismatch independently. Text is never fetched for URLs, never logged, and never stored in `analysis_history` unless the user enables both opt-in consent toggles.

![Model comparison across held-out evaluation metrics](../ml/artifacts/model_comparison_v2.png)

## Audio Deepfake Lab media pipeline

```mermaid
flowchart LR
  Catalog["deepfake_audios.py (10 cases x en, hi, mr)"] --> TTS["Edge Neural TTS (native voices, 0Hz shift)"]
  TTS --> Mix["FFmpeg call acoustics + -44 dB room floor"]
  Mix --> Norm["loudnorm (-16 LUFS, -1.5 dBTP) -> 96k MP3"]
  TTS --> VTT["Shift WebVTT cue timings by lead-in offset"]
  Norm --> Static["frontend/public/media/deepfake/ (7.90 MB)"]
  VTT --> Static
  Static --> Manifest["manifest.json -> DB seed"]
```

No audio is synthesized at request time. Native voices eliminate robotic pitch distortion: 10 distinct English neural voices, `hi-IN-MadhurNeural`/`hi-IN-SwaraNeural`, and `mr-IN-ManoharNeural`/`mr-IN-AarohiNeural`. Only languages with verified generated audio (`en`, `hi`, `mr`) are displayed in the learner UI selector.

## Recommendation engine and SQLite-to-PostgreSQL parity

- **Transparent rules:** `services.recommendations_for` guides learners from introductory drills to untouched categories, revisits categories below 60% accuracy, and advances learners above 80% accuracy. `personalised_insights` exposes strongest/weakest categories with plain reasons.
- **Database parity:** SQLite (`backend/cordon.db`) powers zero-setup local development. Production switches cleanly to Supabase PostgreSQL via `DATABASE_URL` using the same SQLAlchemy models and Alembic migrations (`0001_initial` through `0004_audio_only_deepfake`).

## Visual overview

| Landing (Dark) | Operations Dashboard | Audio Deepfake Lab |
| --- | --- | --- |
| ![Landing dark](screenshots/01-landing-dark.png) | ![Dashboard](screenshots/04-dashboard.png) | ![Audio Deepfake Lab](screenshots/12-deepfake-audio-lab.png) |

## Where to look next

- [API reference](API.md) and [OpenAPI schema](openapi.json)
- [Database ERD](ERD.md)
- [Security and privacy](SECURITY.md)
- [Deployment guide](DEPLOYMENT.md)
- [Test report](TEST_REPORT.md)
- [ML model notes](../ml/README.md)
