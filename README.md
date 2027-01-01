# Cordon

Cordon is a training platform for social-engineering awareness. It includes a scenario simulator, a two-model message analyser, a detection lab for network flows, URLs, text, malware features, and file hashes, and a multilingual audio deepfake lab. Group G12 built it for the AI/ML and Cybersecurity internship project, A.Y. 2026-27.

Learners work with fictional emails, SMS messages, phone scripts, QR-code exhibits, impersonation chats, social-media DMs, synthetic voice calls, network flows, malware feature sets, and file hashes. Cordon does not send live messages, host credential forms, fetch pasted URLs, or run uploaded files.

![Cordon landing page](docs/screenshots/01-landing-dark.png)

## Architecture at a glance

```mermaid
flowchart LR
  User["Browser (React + Vite)"] -->|HTTPS| Vercel["Vercel (frontend + 7.90 MB audio/VTT)"]
  Vercel -->|"/api/v1 proxy"| Render["Render (FastAPI + ML models)"]
  Render -->|SQLAlchemy| Supabase["Supabase PostgreSQL"]
```

Live endpoints:

- Frontend: `https://frontend-lucky21.vercel.app`
- Backend health: `https://cordon-7fdg.onrender.com/api/v1/health`

See [Architecture](docs/ARCHITECTURE.md), [Database ERD](docs/ERD.md), [Deployment](docs/DEPLOYMENT.md), and [Demo walkthrough](docs/DEMO.md).

## What Cordon includes

### Core platform

- **Interface.** Obsidian and acid-lime UI with `Inter` and `IBM Plex Mono`, sharp corners, and a light mode. The main colors are `#090909`, `#171717`, `#C6FF00`, `#FFB547`, `#B8B8B8`, and `#F2F2EE`.
- **Simulations.** 42 scenarios across 12 categories: phishing, smishing, vishing, impersonation, QR-code scams (`suspicious_link`), social media, network security, malware awareness, web application security, IoT security, identity and access, and password security. Difficulty values are `beginner`, `intermediate`, and `advanced` (shown as Easy, Medium, Hard). Vishing uses scripted call transcripts with optional browser text-to-speech. QR exhibits are inert SVG matrices.
- **Audio deepfake lab.** 10 synthetic voice calls and memos (44.1 kHz, 96 kbps) with synced WebVTT subtitles, waveform, playback speed control, and a 4-step investigation (verdict, suspicious signs, trust decision, recommended action). Each case has English, Hindi, and Marathi media (30 MP3 files and 30 subtitle files under `frontend/public/media/deepfake/`). The UI shows only languages with verified media. Every clip is labelled as synthetic training media. Cordon does not detect real deepfakes.
- **Message analyser.** Two models trained on 17,500 cleaned emails from `ml/data/Phishing_Email.csv` (stratified 80/20 split, seed 42):
  - TF-IDF + Logistic Regression: accuracy `98.60%`, phishing precision `98.83%`, recall `97.39%`, F1 `98.11%`.
  - TF-IDF + Random Forest: accuracy `96.57%`, phishing precision `96.84%`, recall `93.87%`, F1 `95.33%`.
  Deterministic checks for urgency, impersonation, suspicious URLs, and sensitive-information requests run separately from model scores. The UI shows a 0-100 risk score, a Low/Medium/High tier, highlighted phrases, and held-out metrics. Cordon does not save message bodies by default.
- **Progression.** Difficulty-weighted XP (100/150/200), 8 levels, daily streaks, 10 achievement badges, daily and weekly challenges, a privacy-safe leaderboard, and rule-based recommendations.
- **Security.** Argon2id password hashing, HS256 JWT authentication with `jti` revocation on logout, token-based password reset, password strength feedback, six profile glyphs, rate limiting, CORS, body-size limits, and security response headers.
- **Admin console.** Scenario search, filters, pagination, create/edit/delete, user role and status controls, category analytics, common mistakes, and metadata-only analyser statistics.

### Platform upgrade (v3)

- **Dataset management.** Admins upload labelled CSV or JSON datasets (max 5 MB) for `phishing_text`, `malicious_url`, `network_flow`, and `malware_static`. Cordon validates schema, labels, missing values, duplicates, and class imbalance, stores an 8-row preview, and never downloads public datasets automatically.
- **Training and model registry.** Task-specific scikit-learn pipelines (Logistic Regression, Random Forest, Decision Tree, Gradient Boosting) train with stratified train/validation/test splits. Metrics include accuracy, precision, recall, F1, confusion matrix, FPR/FNR, ROC-AUC where valid, and per-class metrics. Training runs one job at a time (`queued`, `running`, `completed`, `failed`). Admins can retrain from an existing version. An admin must approve and activate a version before detection uses it. Lifecycle actions write `admin_audit_logs`. `GET /api/v1/models/catalog` lists active versions.
- **Detection lab.** `POST /api/v1/detect/network` classifies uploaded network-flow CSV rows with the active `network_flow` model. `POST /api/v1/detect/text` classifies up to 50 lines with the active `phishing_text` or `malicious_url` model and stores metadata only. `POST /api/v1/detect/malware` classifies caller-supplied static features with the active `malware_static` model; it never uploads, opens, or runs a file. With no active model, the API returns `503 MODEL_UNAVAILABLE`.
  Startup and `python -m app.seed` register one real committed model per task when that task has no registry version: `phishing_text-logistic_regression-v1`, `malicious_url-logistic_regression-v1`, `network_flow-random_forest-v1` (38 numeric NSL-KDD flow features, trained on a fresh stratified split of pooled labelled KDDTrain+ and KDDTest+ rows), and `malware_static-logistic_regression-v1` (25 numeric static PE features). All four detectors work without an upload.
  The same startup step registers one real bundled dataset per task from compressed files in `ml/bundled_datasets/`, so an admin can retrain any bundled model from the console without uploading data. A retrained version stays inactive until an admin approves and activates it. Registration skips tasks that already have a registry version, so restart does not overwrite a deactivated or replaced model.
- **Hash tools.** `POST /api/v1/detect/hash` computes a SHA-256 for an uploaded file in memory. `POST /api/v1/detect/hash/lookup` checks a hash against a local blocklist (`MALWARE_HASH_BLOCKLIST`) or an optional JSON endpoint (`HASH_LOOKUP_URL`, `HASH_LOOKUP_TOKEN`). With no source configured, the result is unknown, not safe.
- **Threat workspace.** Message analyses, network runs, text runs, malware runs, and hash lookups create metadata-only `threat_detections` findings. Admins can filter findings and mark them `confirmed` or `false_positive`. Cordon does not claim a live threat feed.
- **Assessments.** 7 domain assessments (5 multiple-choice questions each) are graded on the server with explanations, XP, retry handling through `submission_key`, attempt history, an optional difficulty filter, and per-domain performance. Scenario and assessment attempts accept `duration_seconds` (0 to 7200) for measured learning time.
- **Education modules.** `GET /api/v1/modules` serves Web Application Security (6 lessons) and IoT Security (5 lessons). The content is defensive and does not scan external sites or real devices.
- **Monitoring.** `GET /api/v1/admin/models/{id}/monitoring` reports artifact health, prediction counts, detection mix, false-positive rate, previous-version metric deltas, drift events, recent drift warnings, a retraining recommendation, and rule-based notes. Network detection compares batch feature means and ranges with training statistics. Text detection compares input length, unseen-token rate, and predicted positive rate with the training baseline. Malware detection flags extreme feature values. These are basic signals, not statistical drift tests. `AUTO_RETRAIN_ON_DRIFT=true` queues an inactive retraining run (default `false`).
- **Dashboard and recommendations.** The learner dashboard shows assessment average and attempts, weak assessment domains, measured learning time, a recommended assessment for the current level, and a rule-based adaptive difficulty label with a reason. Recommendations cite weak assessment domains, missed scenarios, and strong categories.
- **Deepfake report.** `GET /api/v1/deepfake/report/me` summarises completed audio cases with verdict, trust, sign accuracy, score, outcome, and recommended action.
- **Admin telemetry.** Overview and analytics accept date ranges and categories, show weak assessment domains and recent audit activity, and support date-filtered threat and audit-log lists. The threats page includes a findings-by-category chart.

See [docs/PRD_IMPLEMENTATION.md](docs/PRD_IMPLEMENTATION.md) for the requirement mapping and remaining gaps.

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

3. Retrain models (optional):

```bash
cd ml
python scripts/train.py     # Logistic Regression v1
python scripts/train_v2.py  # Random Forest v2 and metrics_v2.json
python scripts/evaluate.py  # Verify the saved v1 evaluation
python scripts/fetch_detection_datasets.py  # URL, NSL-KDD, and static malware datasets
python scripts/train_detection_models.py    # Bundled URL, network-flow, and malware models
python scripts/build_bundled_datasets.py    # Compressed datasets for in-app retraining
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
| `MODEL_ARTIFACT` / `RF_MODEL_ARTIFACT` | Paths to the analyser `.joblib` pipelines | `ml/artifacts/*.joblib` |
| `METRICS_REPORT` | Held-out analyser metrics JSON | `ml/artifacts/metrics_v2.json` |
| `URL_MODEL_ARTIFACT` / `NETWORK_MODEL_ARTIFACT` / `MALWARE_MODEL_ARTIFACT` | Paths to bundled detection `.joblib` pipelines | `ml/artifacts/url_model_v1.joblib`, `network_model_v1.joblib`, `malware_model_v1.joblib` |
| `DATASET_STORAGE_DIR` | Directory for uploaded datasets | `backend/storage/datasets` |
| `MODEL_VERSIONS_DIR` | Directory for trained model artifacts | `ml/artifacts/versions` |
| `BUNDLED_DATASETS_DIR` | Directory for compressed bundled datasets | `ml/bundled_datasets` |
| `RATE_LIMIT_DETECTION` | Rate limit for `/detect/*` | `60/minute` |
| `AUTO_RETRAIN_ON_DRIFT` | Queue a retraining run when detection records drift warnings (new versions stay inactive) | `false` |
| `MALWARE_HASH_BLOCKLIST` | Local hash blocklist file (one SHA-256 per line, optional `,family`) | empty |
| `HASH_LOOKUP_URL` | Optional JSON hash lookup endpoint; `{sha256}` placeholder or hash appended | empty |
| `HASH_LOOKUP_TOKEN` | Optional Bearer token for `HASH_LOOKUP_URL` | empty |
| `HASH_LOOKUP_TIMEOUT` | Timeout in seconds for remote hash lookup | `5` |
| `MAX_HASH_FILE_BYTES` | Maximum upload size for hash calculation | `5242880` |
| `ENVIRONMENT` | `development`, `test`, or `production` | `development` |

See [.env.example](.env.example) for the full list.

## Verify the build

```bash
cd backend && python -m pytest -q
cd ../frontend && npm run typecheck && npm test -- --run && npm run build
cd ../ml && python scripts/evaluate.py
```

At this commit, the backend suite has 43 passed tests, the frontend suite has 11 passed tests, and `typecheck` reports no errors.

Backend dependencies pin `scikit-learn==1.9.0` to match committed `.joblib` artifacts. `phishing_model_v1.joblib` was saved with 1.10.0 and loads with an `InconsistentVersionWarning` on 1.9.0. `url_model_v1.joblib`, `network_model_v1.joblib`, and `malware_model_v1.joblib` were saved with 1.9.0. If you change the scikit-learn version, retrain with `ml/scripts/train.py`, `ml/scripts/train_v2.py`, and `ml/scripts/train_detection_models.py`.

## Team structure (Group G12)

- Member 1, frontend and UX: `frontend/src/`
- Member 2, backend and database: `backend/app/`, `backend/migrations/`
- Member 3, AI/ML and cybersecurity: `ml/scripts/`, `backend/app/ml_service.py`, `backend/app/heuristics.py`, `backend/app/security.py`

## Live deployment

| Service | Platform | URL |
| --- | --- | --- |
| Frontend | Vercel | `https://frontend-lucky21.vercel.app` |
| Backend | Render | `https://cordon-7fdg.onrender.com` |
| Database | Supabase | Managed PostgreSQL (`cordon`, eu-central-1) |

`render.yaml` uses the free Render plan with no paid disk. Uploaded datasets and trained model artifacts live in `/var/data` on the service filesystem and do not survive a Render restart or redeploy. See [Deployment](docs/DEPLOYMENT.md), [API](docs/API.md), [Architecture](docs/ARCHITECTURE.md), and [Test report](docs/TEST_REPORT.md).

## License

MIT. See [LICENSE](LICENSE).
