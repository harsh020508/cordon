# Test report

Commands ran from `backend/`, `frontend/`, and the project root with Python 3.11 and Node 24.17.0.

## Automated results

| Command | Expected | Observed |
| --- | --- | --- |
| `python -m pytest -q` (in `backend/`) | All tests pass | 43 passed, 178 warnings |
| `npm run typecheck` (in `frontend/`) | Zero TypeScript errors | passed |
| `npm test -- --run` (in `frontend/`) | All tests pass | 11 passed |
| `npm run build` (in `frontend/`) | TypeScript and Vite build pass | built in 19.05 s |
| `python ml/scripts/evaluate.py` | Saved metrics reproduce | `matches_saved_report: true` |
| `python -m alembic upgrade head` | Migrations apply | `0001_initial` through `0006_advanced_learning` applied |
| `python -m app.seed` | Content loads idempotently | 42 scenarios, 12 resources, 10 achievements, 10 deepfake cases, 7 assessments, 4 bundled datasets, 4 bundled detection model versions on a fresh database |
| `python ml/scripts/train_detection_models.py` | Bundled detection artifacts train | URL accuracy 0.9187, network accuracy 0.9941, malware accuracy 0.9713 |
| `python ml/scripts/build_bundled_datasets.py` | Bundled datasets build | 4 files, manifest written, 6000 / 120000 / 148517 / 1156 rows |
| `python -m app.export_openapi` | Schema matches app routes | `docs/openapi.json` unchanged |

Warnings come from scikit-learn unpickling of `phishing_model_v1.joblib` and Starlette 422 deprecation notices. No test fails.

## Backend coverage

- `test_auth.py`: registration, duplicate email, validation, login failure, logout invalidation, profile update, role access.
- `test_scenarios.py`: seeded counts, answer key hidden before submission, filters/search, unpublished hidden, scoring, idempotent retry, dashboard/progress/recommendations.
- `test_admin.py`: scenario lifecycle, validation, analytics filters, user aggregate counts.
- `test_analysis.py`: classification, separate indicators, score note, opt-in history/deletion, validation, missing artifact 503.
- `test_v2_features.py`: deepfake scoring, multilingual cases, dashboard progress.
- `test_platform.py`: dataset validation/preview, model lifecycle, approval/activation gates, network detection, assessment grading/duplicate handling, bundled model+dataset registration, all four detectors, in-app retraining of a bundled model.
- `test_advanced.py`: hash lookup/file hashing, text detection/drift warnings, queue/retrain/auto-trigger, concurrent/sync training guard, time measurement, assessment recommendations.
- `test_completion.py`: platform completeness across v3 API and migrations.

## Frontend coverage

`frontend/src/test/App.test.tsx` (Vitest + Testing Library, 11 tests): landing, registration validation, login redirect/protected route, dashboard states, scenario submit/result, analyser validation/output, admin route denial/form validation, mobile menu toggle, deepfake language selector.

## Analyser metrics

Test split: 3,500 rows (2,195 legitimate, 1,305 phishing), seed 42, 80/20 stratified.

| Model | Accuracy | Precision (phishing) | Recall (phishing) | F1 (phishing) |
| --- | ---: | ---: | ---: | ---: |
| Majority-class baseline | 0.6271 | 0.0000 | 0.0000 | 0.0000 |
| TF-IDF + Logistic Regression | 0.9860 | 0.9883 | 0.9739 | 0.9811 |
| TF-IDF + Random Forest | 0.9657 | 0.9684 | 0.9387 | 0.9533 |

Confusion matrix (LR, rows true, columns predicted): `[[2180, 15], [34, 1271]]`.

![Confusion matrix for the held-out test set](../ml/artifacts/confusion_matrix_v1.png)

## Bundled detection models

| Task | Artifact | Model | Accuracy | Positive recall |
| --- | --- | --- | ---: | ---: |
| `malicious_url` | `url_model_v1.joblib` | TF-IDF + Logistic Regression | 0.9187 | 0.9458 (malicious) |
| `network_flow` | `network_model_v1.joblib` | Imputer + scaler + Random Forest | 0.9941 | n/a (multiclass) |
| `malware_static` | `malware_model_v1.joblib` | Imputer + scaler + Logistic Regression | 0.9713 | 0.9884 (malware) |

Network split: 118,813 train / 14,852 validation / 14,852 test from pooled labelled NSL-KDD records (seed 42). Per-class recall: DoS 0.9981, PortScan 0.9922, benign 0.9940, RemoteAccess 0.9536, PrivilegeEscalation 0.75 (12 held-out rows). Pooled-split scores are not comparable to papers that keep KDDTest+ fully held out.

## Bundled datasets and in-app retraining

| Task | File | Rows | Gzip bytes |
| --- | --- | ---: | ---: |
| `phishing_text` | `phishing_text.csv.gz` | 6,000 | 1,977,373 |
| `malicious_url` | `malicious_url.csv.gz` | 120,000 | 2,986,234 |
| `network_flow` | `network_flow.csv.gz` | 148,517 | 1,977,716 |
| `malware_static` | `malware_static.csv.gz` | 1,156 | 52,651 |

A fresh dev-database probe registered 4 datasets and 4 active bundled models. It returned 200 from `/analysis`, both `/detect/text` tasks, `/detect/network`, `/detect/malware`, `/detect/hash/lookup`, and monitoring for every bundled model. It retrained every bundled model through `POST /admin/models/{id}/retrain` with no upload:

| Task | Result | Time | New version accuracy | New version active |
| --- | --- | ---: | ---: | --- |
| `malware_static` | completed | 0.6 s | 0.9741 | no |
| `phishing_text` | completed | 4.8 s | 0.9683 | no |
| `malicious_url` | completed | 8.4 s | 0.9171 | no |
| `network_flow` | completed | 60.9 s | 0.9952 | no |

The probe also classified a real `snmpgetattack` row as `RemoteAccess` and a real `ps` row as `PrivilegeEscalation`.

## Live deployment verification

Verified against `https://frontend-lucky21.vercel.app` and `https://cordon-7fdg.onrender.com/api/v1`.

| Check | Result | Detail |
| --- | --- | --- |
| `app_load` | PASS | 200 |
| `health_models` | PASS | `{"status":"ok","model_loaded":true,"rf_model_loaded":true}` |
| `unauth_blocked` | PASS | `GET /auth/me` returned 401 |
| `auth_register_login` | PASS | Throwaway learner registered and signed in |
| `protected_route_auth` | PASS | `GET /auth/me` returned 200 |
| `cookie_flags` | PASS | `HttpOnly; Secure; SameSite=Lax` |
| `db_persistence` | PASS | Attempt 200 and dashboard `completed: 1` read back |
| `core_analysis` | PASS | `likely_phishing`, risk score 82 |
| `deepfake_report` | PASS | `GET /deepfake/report/me` returned 200 |
| `admin_rbac` | PASS | Learner `GET /admin/overview` returned 403 |
| `cleanup_token` | PASS | Logout 204 and replayed token 401 |
| `cleanup_user_row` | FAIL | Supabase `service_role` has no DELETE grant on `public.users`; row remains but token is revoked |

Static media and CORS passed (MP3 200, VTT 200, OPTIONS preflight 200 with matching origin).
