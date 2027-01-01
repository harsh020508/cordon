# PRD implementation checklist

Source: `CORDON_Final_Master_PRD.md`. This file maps each PRD area to the
implementation in the repository and states the remaining gaps honestly.

## Audit of the starting point

Already complete before this upgrade: FastAPI backend with SQLite/PostgreSQL
support, Alembic migrations `0001`-`0004`, Argon2id + HS256 JWT with revocation,
learner scenarios (30), gamification, multilingual audio deepfake lab, two-model
phishing analyser (`phishing_model_v1`, `phishing_rf_v2`), admin scenario/user
management, audit log table, React/Vite frontend, tests (`backend/tests`,
`frontend/src/test`).

Missing before this upgrade: dataset management, task-specific training and model
registry, network and malware detection, threat intelligence workspace, new
training domains, assessments, web/IoT education modules, and extended admin
observability.

## What was implemented

| PRD area | Status | Where |
| --- | --- | --- |
| Admin dashboard with real database counts, filters and health indicators | Implemented | `GET /api/v1/admin/overview` with `date_from`, `date_to`, `category` filters, datasets, models, detections, assessments, simulation reach, `weak_domains` and `recent_activity`; `AdminOverviewPage` shows filters, weak domains and recent audit activity; `/admin/analytics` adds assessment-by-domain performance and weak domains, and the UI shows both |
| Dataset upload, preview, validation, metadata, archive/delete, retention | Implemented | `backend/app/dataset_service.py`, `backend/app/routers/datasets.py`, `/admin/datasets` pages. Supports CSV/JSON; 4 task schemas; missing values, duplicates, label cardinality and class imbalance checks; invalid dataset cannot train; deletion blocked while referenced |
| Task-specific preprocessing adapters | Implemented | Task profiles in `dataset_service.py`; text tasks use TF-IDF, tabular tasks use median imputation + scaling |
| ML training: validation, leakage-safe split, metrics, artifacts, versioning | Implemented | `backend/app/ml_training.py`, `backend/app/routers/models.py`. Stratified train/validation/test split, pipeline saved per version, metrics stored, runs persisted |
| Background training queue, progress and retraining | Implemented (single process) | `backend/app/training_queue.py`; `POST /admin/models/train` with `queue: true` returns a queued run; `GET /admin/models/runs/{run_id}` reports status; `POST /admin/models/{id}/retrain` queues a new run from the version's dataset and algorithm. One worker thread runs jobs sequentially. Queued jobs resume on startup; a run interrupted by a restart is marked failed. `AUTO_RETRAIN_ON_DRIFT=true` queues a retraining run on a drift warning if no run for that task is queued or running and no newer non-archived version exists. Queue checks and training runs are serialised inside one process to keep version numbers unique. No version is approved or activated automatically |
| Metrics: accuracy, precision, recall, F1, confusion matrix, FPR/FNR, ROC-AUC | Implemented | `ModelMetricsDetail`; weighted and positive-class metrics, per-class table, ROC-AUC for binary tasks |
| Model approval, activation, deactivation, rollback, comparison, audit | Implemented | `/admin/models/{id}/approve`, `activate`, `deactivate`, `rollback`, `archive`; every action, plus queueing and retraining, writes `admin_audit_logs`; versions page compares metrics side by side |
| Model monitoring and drift warnings | Implemented (basic signals) | `GET /admin/models/{id}/monitoring` shows artifact health, training age, prediction counts, 7-day count, detections by severity/status, false-positive rate from reviewed findings, recent detections, previous-version accuracy/F1 deltas, drift events, recent drift warnings, `retrain_recommended` and a rule-based `retraining_note`. Tabular models store training-split feature stats and compare network batch means/ranges or malware single values; text models store training length, vocabulary size and positive-rate stats and compare batches at `/detect/text` for length shift, unseen-token rate and predicted positive-rate shift. These are basic signals, not statistical drift tests |
| Threat intelligence management | Implemented | `threat_detections` table, `backend/app/routers/threats.py`, `/admin/threats`. Findings come from real analyses, hash lookups and detections only; false-positive/confirmed review is audit-logged; raw message and text content is never stored |
| Phishing and social-engineering analysis | Preserved and extended | Existing `/api/v1/analysis` unchanged; now also records metadata-only findings. `POST /api/v1/detect/text` adds registry-model batch text classification with drift warnings. A bundled `malicious_url` model (`url_model_v1.joblib`) is active on startup so URL text detection works without an upload |
| Network intrusion analysis | Implemented (uploaded flows only) | `POST /api/v1/detect/network` with active `network_flow` model; flow summaries, patterns, risk, per-row predictions, rate limiting via `RATE_LIMIT_DETECTION`, and data-drift warnings in `validation_warnings` and the UI. A bundled `network_flow` model (`network_model_v1.joblib`, NSL-KDD) is active on startup. No live packet capture or blocking |
| Malware analysis | Implemented (static features and hash lookup) | `POST /api/v1/detect/malware` with active `malware_static` model; never executes files; rate limited; out-of-distribution caveats when features are extreme. A bundled `malware_static` model (`malware_model_v1.joblib`, static PE features) is active on startup. Supplying `sha256` performs a configured-source lookup. `POST /api/v1/detect/hash` hashes uploaded bytes in memory and looks up the SHA-256; `POST /api/v1/detect/hash/lookup` looks up a submitted hash. Sources: local blocklist file (`MALWARE_HASH_BLOCKLIST`) and/or JSON endpoint (`HASH_LOOKUP_URL`, optional Bearer token). With no source configured, or a missing local blocklist file, the result is `matched: null` and clearly reported as unknown; a matched hash changes the malware advice to quarantine |
| Web application security education | Implemented | `/api/v1/modules/web_security` with 6 defensive lessons; no scanning or attacking tools |
| IoT security education | Implemented | `/api/v1/modules/iot_security` with 5 defensive lessons; simulated content only |
| Multi-domain training engine | Implemented | 12 new scenarios (2 each for network, malware, web, IoT, IAM, password) seeded via `seed_platform.py`; original 30 scenarios preserved |
| Existing scenario admin lifecycle | Preserved | Existing create/edit/publish/unpublish/archive/delete unchanged |
| Difficulty adaptation | Implemented (rule-based) | `adaptive_level` returns `beginner`, `intermediate`, `advanced` and a plain-language reason from scenario accuracy (and assessment average when no scenario attempts exist). Dashboard shows the level, reason, total measured learning time (from optional `duration_seconds` submitted with attempts, clamped to 2 hours) and a `recommended_assessment` that matches the level and prioritises weak, unattempted domains. Recommendations rank weak assessment domains, missed scenarios, strong categories and the adaptive level. There is no ML difficulty model |
| Assessments: MCQ, server grading, feedback, history, duplicate handling | Implemented | `assessments`, `assessment_questions`, `assessment_attempts`; 7 seeded assessments (35 questions); submission keys prevent duplicate XP; history, per-domain progress, weak-domain detection (average below 65%) feeding dashboard and recommendations; optional `difficulty` filter on the list endpoint (aliases `easy`/`medium`/`hard`); optional `duration_seconds` stored per attempt; single-level per assessment |
| Student dashboard and recommendations | Preserved and extended | Dashboard adds assessment average/attempts, weak domains, adaptive difficulty and reason, measured learning time, recommended assessment and links to assessments and detection lab; recommendations cite weak assessment domains, missed scenarios and strong categories |
| Deepfake lab | Preserved and extended | Original audio lab and routes unchanged (`0004`); added `GET /deepfake/report/me` final report with per-case outcomes, verdict/trust/sign accuracy and recommended actions; UI shows it in a collapsible report panel |
| Authentication, roles, rate limiting, security headers | Preserved | No auth rewrite. New admin routes use `require_admin`; dataset upload has size/type limits; detection uploads have size and row limits |
| Database and migrations | Implemented | `0005_platform_upgrade` creates 7 new tables via `create_all`; `0006_advanced_learning` adds nullable `duration_seconds` to `scenario_attempts` and `assessment_attempts`. No existing table or row is dropped; downgrades drop only the new objects |
| Frontend integration | Implemented | `frontend/src/pages/Platform.tsx`: assessments, detection lab (network, text, static malware and hash lookup tabs with drift warnings), education modules, admin datasets (`used_by_runs`), models (queued training, polling runs, retrain button, monitoring panel with drift events and comparison table), threats (date filters and category chart), audit logs (date filters and new actions). `Admin.tsx` overview/analytics filters and platform metrics; `Dashboard.tsx` adaptive/assessment panel with recommended assessment and measured time; `Deepfake.tsx` report panel. All pages call real APIs and show loading/error/empty states |
| Documentation | Implemented | README, `docs/API.md`, `.env.example`, this checklist; OpenAPI export refreshed |
| Tests | Implemented | `backend/tests/test_advanced.py` (5 tests: hash lookup, text drift, queue/retrain/auto-trigger, concurrent queued and synchronous training, time spent/recommended assessment/difficulty filter), `test_platform.py` (8 tests, including bundled model and dataset registration, detection for all four tasks and in-app retraining of a bundled model) and `test_completion.py` (4 tests). Existing tests retained |

## Completion update after the first final report

- Retrained `ml/artifacts/phishing_rf_v2.joblib` with the installed
  scikit-learn 1.9.0 from the documented `ml/data/Phishing_Email.csv` source
  (`fetch_dataset.py` checksum verified). Metrics are unchanged, and the
  previously failing legacy test now passes. `phishing_model_v1.joblib` was not
  retrained and still loads with a version warning on 1.9.0.
- Added background training queue, manual and opt-in automatic retraining, text
  detection with text drift checks, hash calculation and configured-source hash
  lookup, attempt time measurement, recommended assessment by level, and
  assessment difficulty filtering.
- New frontend tabs and admin controls were added; typecheck, component tests and
  production build pass. A local browser spot-check against a fresh seeded SQLite
  database loaded `/detection` (network, text and hash tabs), `/admin/models` and
  `/dashboard` (recommended assessment shown), and a hash lookup from the UI
  returned the "Not configured" state when no source was set. This was a spot-check,
  not an exhaustive click-through of every screen.
- Review-pass browser check against a fresh seeded SQLite database loaded `/detection` (network, text, static malware and hash lookup tabs; active network model form) and `/admin/models` (empty states, queued training run, active version, metrics and monitoring panel) with no frontend console errors. The production build also passed.
- Added a concurrency test for queued and synchronous training. It checks that each path is rejected with `TRAINING_IN_PROGRESS` while the other is running, that training never overlaps, and that model version numbers stay unique.
- Full backend suite: 43 passed. Fresh SQLite migration reaches
  `0006_advanced_learning`. `render.yaml` parses as valid YAML and declares the
  disk and storage environment variables.

## Detection-lab models for all four tasks

- Added `ml/scripts/fetch_detection_datasets.py` and `ml/scripts/train_detection_models.py`. The fetch script downloads three documented public datasets with SHA-256 verification: labelled URL text (835,697 rows, `ealvaradob/phishing-dataset`, Apache-2.0), NSL-KDD network flows (125,973 train and 22,544 test rows, original UNB dataset via a public mirror) and static PE malware features (1,156 rows, CC0 Kaggle dataset via a public mirror). Raw data stays in the gitignored `ml/data/` folder.
- Trained three real pipelines with scikit-learn 1.9.0 and committed them under `ml/artifacts/`: `url_model_v1.joblib` (94.58% malicious recall, 0.9187 accuracy), `network_model_v1.joblib` (Random Forest, 0.9941 accuracy) and `malware_model_v1.joblib` (98.84% malware recall, 0.9713 accuracy). Metrics JSON files and input statistics are committed with them.
- Network model retrained on pooled labelled NSL-KDD records. KDDTrain+ and KDDTest+ are combined (`ml/scripts/train_detection_models.py`), grouped into the same five classes and split 80/10/10 with seed 42, so the attack types that only appeared in KDDTest+ are now in training. Random Forest uses `class_weight=balanced_subsample`. All attack groups appear in train and test: RemoteAccess recall rose from 0.0378 to 0.9536, PrivilegeEscalation recall from 0.0149 to 0.75 (12 held-out rows), overall accuracy is 0.9941 on 14,852 held-out rows. Scores are not comparable to papers that keep KDDTest+ fully held out; this is stated in the docs and metrics note.
- Added `ml/scripts/build_bundled_datasets.py`. It writes four compressed real datasets to `ml/bundled_datasets/` (about 7 MB total): 6,000 cleaned phishing emails (3,000 per class, text cut to 1,200 characters), 120,000 labelled URLs (60,000 per class), 148,517 pooled NSL-KDD flow rows and 1,156 static PE rows. A `manifest.json` records rows, sizes and SHA-256 hashes.
- `ensure_bundled_datasets` extracts each file to `DATASET_STORAGE_DIR`, validates it and stores a normal `Dataset` row (`bundled-dataset-*`). Bundled versions link to these datasets, and existing bundled version rows with no dataset link are backfilled once. `POST /admin/models/{id}/retrain` now accepts bundled versions (202) and creates a new inactive version. Bundled datasets appear in the admin dataset list; deleting them is blocked while referenced.
- `ensure_bundled_models` now registers all four bundled artifacts (`phishing_text`, `malicious_url`, `network_flow`, `malware_static`) as approved and active version 1 rows when a task has no registry version. Startup and `python -m app.seed` call it. Existing versions are never overwritten. All four schemas carry baseline statistics for drift checks: `evaluate.py` now writes `ml/artifacts/phishing_text_stats.json` (training-split mean length 3092.11, p95 6319.9, positive rate 0.373, vocabulary size 50000, train rows 14000) and the backend attaches it to the bundled phishing-text schema; the other three artifacts carry their training-split feature or text statistics.
- Network pattern mapping now labels remote-to-local and privilege-escalation classes from NSL-KDD.
- Tests: `test_platform.py` bundled test now checks registration of all four models and datasets, the catalog, `/detect/text` for both text tasks, `/detect/network`, `/detect/malware`, and an in-app retrain of the bundled malware model that completes as an inactive v2. A fresh development database probe retrained all four bundled models through the API: malware 0.6 s, accuracy 0.9741; phishing 4.8 s, accuracy 0.9683; URL 8.4 s, accuracy 0.9171; network 60.9 s, accuracy 0.9952. The probe also classified a real `snmpgetattack` test row as RemoteAccess and a real `ps` test row as PrivilegeEscalation.
- Limit: the pooled NSL-KDD split means the network scores are not benchmark-comparable to the official KDDTest+ holdout. PrivilegeEscalation has only 119 labelled rows in the whole corpus, so its held-out support is 12 rows; recall 0.75 on that small sample has wide uncertainty. Raw public datasets stay out of git; the compressed bundled subsets are committed for in-app retraining.

## Remaining limitations and exact next steps

1. **Ephemeral storage on the free Render plan.**
   `render.yaml` uses `plan: free` with no paid disk and sets
   `DATASET_STORAGE_DIR=/var/data/datasets` and `MODEL_VERSIONS_DIR=/var/data/models`.
   Uploaded datasets and trained pipeline versions live on the service filesystem
   and disappear on restart or redeploy. PostgreSQL data in the Supabase `cordon`
   project persists. A persistent Render disk requires a paid plan.
   Production verification left one throwaway verification user row in
   `public.users`: the Supabase `service_role` key has no DELETE grant on that
   table, so cleanup could revoke the JWT but not remove the row.
2. **No live packet capture, live monitoring, automatic blocking, or bundled
   threat feed.** Network analysis works on uploaded CSV flows only. Hash lookup
   checks only the configured local blocklist file and/or configured JSON
   endpoint; no commercial reputation service or sample download is included. A
   match raises risk, but no match does not prove safety. A live sensor or feed
   integration is a separate, larger deployment.
3. **Drift checks are basic signals and training runs use one in-process
   worker.** Monitoring is computed from stored records when requested; there is
   no metrics daemon or scheduled drift test. Text and tabular drift checks use
   simple statistics (length, unseen-token rate, predicted positive rate; batch
   means/ranges/standard deviations), not statistical drift tests. The training
   queue handles the 5 MB dataset limit, but it is not durable across multiple
   worker processes; queued runs resume on startup and interrupted running runs
   are marked failed. For horizontal scaling, move `training_queue.py` to a
   shared worker queue. Automatic retraining is opt-in
   (`AUTO_RETRAIN_ON_DRIFT=false` by default) and only queues an inactive,
   unapproved version.
4. **Adaptive difficulty is a rule and time spent is client-reported.**
   Difficulty uses scenario accuracy and assessment averages; time spent uses
   the optional `duration_seconds` field from the client (0 to 7200 seconds per
   attempt), not server-side active-time tracking. There is no ML difficulty
   estimator. Assessments each have one difficulty level; matching uses the
   `recommended_assessment` rule and the `difficulty` list filter.
5. **No LLM or generative AI is used.** All explanations, feedback and
   recommendations are templates filled from stored data and model metrics.
6. **Legacy Logistic Regression artifact version warning.** The committed
   `phishing_model_v1.joblib` was saved with scikit-learn 1.10.0 and loads with
   `InconsistentVersionWarning` on the pinned 1.9.0. If you change the
   scikit-learn version, retrain with `ml/scripts/train.py` and
   `ml/scripts/train_v2.py`.
7. **Network scores use a pooled NSL-KDD split.** The bundled network model is
   trained and tested on a fresh stratified split of pooled labelled KDDTrain+
   and KDDTest+ records, because KDDTrain+ alone misses several attack types.
   Every attack group is now present in training and test, and RemoteAccess and
   PrivilegeEscalation detection works. The scores are not comparable to papers
   that keep KDDTest+ fully held out. PrivilegeEscalation has only 119 labelled
   rows in total, so its held-out support is 12 rows and recall 0.75 has wide
   uncertainty.
8. **Bundled datasets are compact real subsets.** Raw public datasets stay out
   of git. The committed compressed files under `ml/bundled_datasets/` are real
   rows sized for retraining: 6,000 phishing emails (text cut to 1,200
   characters), 120,000 URLs, 148,517 NSL-KDD flows and 1,156 static PE rows.
   Retraining a bundled model works without an upload, but its metrics can
   differ slightly from the bundled artifact metrics because the dataset sizes
   differ from the full raw sources. Rebuild the raw-data artifacts with the
   documented fetch and training scripts.
