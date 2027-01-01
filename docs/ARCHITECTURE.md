# Cordon architecture

Cordon separates three responsibilities: the browser renders simulations, the FastAPI backend enforces security and scoring rules, and the database stores learner outcomes. The browser never receives an answer key before submission.

## High-level system architecture

```mermaid
flowchart TD
  Browser["Browser (React 18, TypeScript, Tailwind, Vite)"] -->|"HTTPS / JSON REST + HttpOnly JWT"| Proxy["Vercel edge rewrite (/api/*)"]
  Proxy --> API["FastAPI backend (Render)"]
  API --> Auth["HS256 JWT + Argon2id + revocation table"]
  API --> Scenarios["Scenario engine (42 cases, 12 categories)"]
  API --> Progress["Dashboard, XP, streaks, badges, rules"]
  API --> Assessments["Assessments (7 domains, 35 questions)"]
  API --> Analyser["Threat Analyser (ML + rules)"]
  API --> Detection["Detection lab (network, text, malware, hash)"]
  API --> Registry["Dataset validation, training queue, model registry"]
  API --> Deepfake["Audio Deepfake Lab (en, hi, mr)"]
  API --> Admin["Admin console + threat findings + audit logs"]
  Analyser --> LR["TF-IDF + Logistic Regression (98.60%)"]
  Analyser --> RF["TF-IDF + Random Forest (96.57%)"]
  Analyser --> Rules["Deterministic heuristic checks"]
  API --> DB[("SQLite (local) / Supabase PostgreSQL (prod)")]
  Browser -->|"Static cached media (.mp3, .vtt)"| Media["Vercel static assets (/media/deepfake/)"]
```

## Production deployment topology

```mermaid
flowchart LR
  Learner["Learner / Admin browser"] -->|HTTPS| Vercel["Vercel (frontend-lucky21.vercel.app)"]
  Vercel -->|"Static bundle + 60 audio/VTT files"| Learner
  Vercel -->|"Same-origin /api/v1 proxy"| Render["Render (cordon-7fdg.onrender.com)"]
  Render -->|"SQLAlchemy + psycopg"| Supabase["Supabase PostgreSQL (eu-central-1)"]
  Render --> Artifacts["Committed LR + RF .joblib artifacts"]
```

Vercel serves the Vite production build and pre-generated Audio Deepfake Lab media, 30 MP3 tracks and 30 WebVTT subtitle files (7.90 MB). The `/api/*` rewrite keeps session cookies same-origin in browsers. Render also permits direct cross-origin requests from the live Vercel domains listed in `FRONTEND_ORIGINS`. On startup, Render runs `alembic upgrade head`, runs `python -m app.seed` idempotently, and loads both fitted ML pipelines into memory. Supabase provides managed PostgreSQL only; Cordon does not use Supabase Auth.

`render.yaml` uses the free Render plan with no persistent disk. Datasets uploaded through `/api/v1/admin/datasets` and pipelines trained through `/api/v1/admin/models/train` live under `/var/data` on the service filesystem. They disappear on restart or redeploy. The committed LR and RF artefacts under `ml/artifacts/` survive because they are in the repository.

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

`GET /api/v1/scenarios/{id}` strips `is_correct`, `feedback`, `indicators`, and `recommended_action`. Only after `POST /api/v1/scenarios/{id}/attempts` does the backend record the attempt and return the explanation. A unique constraint on `(user_id, scenario_id)` in `scenario_attempts` makes retries idempotent: they return the saved attempt with `duplicate: true` and award zero extra XP.

Audio deepfake investigations use the same rule with `deepfake_attempts` unique on `(user_id, case_id)`, computing a 0 to 100 composite score across authenticity verdict, spotted warning signs, trust decision, and recommended action. Assessment submissions use a `submission_key` to prevent double XP on retries.

## Why ML predictions and heuristic rules stay separate

```mermaid
flowchart LR
  Input["Pasted message text (never logged)"] --> LR["TF-IDF + Logistic Regression"]
  Input --> RF["TF-IDF + Random Forest"]
  Input --> Heur["Deterministic rules"]
  LR --> Compare["Model score comparison (0-100 risk score)"]
  RF --> Compare
  Heur --> Spans["Non-overlapping highlight spans (XSS-safe)"]
  Compare --> Response["AnalysisResponse (distinct ML vs. rule blocks)"]
  Spans --> Response
```

Both models output uncalibrated phishing scores from `predict_proba` with binary `phishing` and `legitimate` labels. Users can choose `logistic_regression`, `random_forest`, or `ensemble`, which averages both scores. Deterministic checks in `heuristics.collect_indicators` detect urgency, credential requests, payment pressure, link wording, authority claims, secrecy, generic greetings, threats, and sender mismatch independently. Text is never fetched for URLs, never logged, and never stored in `analysis_history` unless the learner enables both opt-in consent flags.

![Model comparison across held-out evaluation metrics](../ml/artifacts/model_comparison_v2.png)

## Why the v3 model registry gates activation

The platform upgrade adds four task-specific scikit-learn pipelines, a dataset service, and a single-process training queue. `dataset_service.py` validates uploaded CSV or JSON files against a task profile before a run can start. `ml_training.py` splits rows into train, validation, and test sets, computes held-out metrics, and writes a versioned pipeline to `MODEL_VERSIONS_DIR`.

Training never changes production detection on its own. An admin approves a version, then activates it. Activation deactivates the other active version of the same task, and `rollback` reactivates an older approved version. Every action writes an `admin_audit_logs` row. `GET /api/v1/models/catalog` lists active versions, and detection endpoints return `503 MODEL_UNAVAILABLE` when no active version exists for the task.

`training_queue.py` runs one worker thread inside the API process. Queued runs resume on startup and interrupted running runs are marked failed. That is enough for the 5 MB dataset limit on one instance. Horizontal scaling needs a shared worker queue.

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

No audio is synthesized at request time. Native voices avoid robotic pitch distortion: 10 distinct English neural voices, `hi-IN-MadhurNeural` and `hi-IN-SwaraNeural`, and `mr-IN-ManoharNeural` and `mr-IN-AarohiNeural`. Only languages with verified generated audio (`en`, `hi`, `mr`) appear in the learner UI selector.

## Recommendation engine and SQLite-to-PostgreSQL parity

- `services.recommendations_for` guides learners from introductory drills to untouched categories, revisits categories below 60% accuracy, and advances learners above 80% accuracy. `personalised_insights` exposes strongest and weakest categories with plain reasons.
- `services.adaptive_difficulty` picks `beginner`, `intermediate`, or `advanced` from scenario accuracy, or from assessment average when the learner has no scenario attempts. The dashboard uses that label to pick a recommended assessment and to order suggestions. Weak assessment domains are those with an average below 65%.
- SQLite (`backend/cordon.db`) powers zero-setup local development. Production switches to Supabase PostgreSQL through `DATABASE_URL` using the same SQLAlchemy models and Alembic migrations, `0001_initial` through `0006_advanced_learning`.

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
