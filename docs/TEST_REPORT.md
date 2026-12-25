# Test report

Commands ran from `backend/`, `frontend/`, and the project root with Python 3.13 and Node 24.17.0.

## Automated results

| Command | Expected | Observed |
| --- | --- | --- |
| `python -m pytest -q` (in `backend/`) | All tests pass | 26 passed |
| `npm test` (in `frontend/`) | All tests pass | 11 passed |
| `npm run typecheck` (in `frontend/`) | Zero TypeScript errors | passed |
| `npm run build` (in `frontend/`) | TypeScript and Vite build pass | built in 12.32 s |
| `python ml/scripts/evaluate.py` | Saved metrics reproduce | `matches_saved_report: true` |
| `python -m alembic upgrade head` | Schema migrations apply | `0001_initial`, `0002_upgrade_schema`, `0003_multilingual_deepfake`, `0004_audio_only_deepfake` applied |
| `python -m app.seed` | Content loads idempotently | 30 scenarios, 8 resources, 10 achievements, 10 multilingual audio deepfake cases |
| `python scripts/generate_deepfake_media.py --langs en,hi,mr --force` | Pre-generated audio media built | 30 neural MP3 audio tracks (44.1 kHz, 96 kbps, `-16 LUFS`), 30 WebVTT subtitles (7.90 MB) |

## Backend coverage

`backend/tests/conftest.py` resets an isolated SQLite database for each test and loads the seeded content.

- `test_auth.py`: registration, duplicate normalized email, validation, generic login failure, session invalidation on logout, profile update, learner denied admin routes, admin allowed admin routes.
- `test_scenarios.py`: seeded counts and difficulty split, answer key absent before submission, catalogue filters and search, unpublished hidden, correct and incorrect scoring, idempotent retry, dashboard accuracy, progress points, recommendations, invalid option, and unauthenticated attempt.
- `test_admin.py`: draft create, publish, unpublish, archive, answer key validation, direct publish rejection, analytics filters, and user aggregate counts.
- `test_analysis.py`: model classification and separate indicators, uncalibrated score note, opt-in history and deletion, input validation, missing artifact 503, and standalone service load.

## Frontend coverage

`frontend/src/test/App.test.tsx` mocks `fetch` and renders the full app with Vitest and Testing Library.

- Landing headline and CTA.
- Registration validation before any POST to `/auth/register`.
- Login redirect and protected route behavior.
- Dashboard empty state and populated values.
- Scenario selection, submission payload, result feedback, and warning signs.
- Analyser input validation and separated model and heuristic output.
- Admin route denial for learners and admin form validation.
- Mobile menu toggle with `aria-expanded`.

Vitest prints two React Router v7 future-flag warnings and one Recharts zero-dimension warning under jsdom. Neither affects the test outcome.

## ML metrics

The test split has 3500 rows: 2195 legitimate and 1305 phishing. Seed 42, 80/20 stratified split, deduplication before fitting.

| Model | Accuracy | Precision (phishing) | Recall (phishing) | F1 (phishing) |
| --- | ---: | ---: | ---: | ---: |
| Majority-class baseline | 0.6271 | 0.0000 | 0.0000 | 0.0000 |
| TF-IDF + Logistic Regression | 0.9860 | 0.9883 | 0.9739 | 0.9811 |

Per-class detail for the fitted model:

| Class | Precision | Recall | F1 | Support |
| --- | ---: | ---: | ---: | ---: |
| legitimate | 0.9846 | 0.9932 | 0.9889 | 2195 |
| phishing | 0.9883 | 0.9739 | 0.9811 | 1305 |

![Confusion matrix for the held-out test set](../ml/artifacts/confusion_matrix_v1.png)

Confusion matrix as a table, rows true and columns predicted:

| | legitimate | phishing |
| --- | ---: | ---: |
| legitimate | 2180 | 15 |
| phishing | 34 | 1271 |

The method and limits are in [Model notes](../ml/README.md). Dataset counts and license are in [Dataset provenance](../ml/DATASET.md).

## Smoke test

The API smoke test ran against the live production deployment.

1. `GET https://cordon-7fdg.onrender.com/api/v1/health` returned `{"status": "ok", "model_loaded": true}`.
2. A fresh learner registered and signed in through the Vercel frontend.
3. Two scenario submissions returned scores and warning signs.
4. After logout and login, both attempts persisted and the dashboard reported `completed: 2`.
5. Analysis of an urgent credential message returned `likely_phishing` with score `0.6775` and four indicators.
6. `GET https://cordon-7fdg.onrender.com/api/v1/admin/overview` returned 403 for the learner.
7. The admin created a draft, confirmed 404 for learners, published it, confirmed it appeared in the catalogue, then archived it and confirmed 404 again.

The browser walkthrough in [Demo script](DEMO.md) ran against the current dark and light design. Layout checks at 1280 and 390 showed no horizontal overflow. All ten screenshots in `docs/screenshots/` reflect the current frontend and seeded database, without the temporary smoke-test scenario.

## Deployment verification

Cordon is deployed to Vercel for the frontend, Render for the backend, and Supabase for the database. Check the production setup with these steps.

1. `GET https://cordon-7fdg.onrender.com/api/v1/health` returns `{"status": "ok", "model_loaded": true}`.
2. The Vercel frontend loads and the browser console shows no CORS errors.
3. A fresh learner can register and sign in through the Vercel frontend.
4. Session cookies carry the `Secure` and `SameSite=Lax` attributes.
5. A scenario submission succeeds and the dashboard reflects the completed attempt.
6. `SEED_ADMIN_PASSWORD` was rotated after the first deploy.
7. `DATABASE_URL` points to Supabase, not a local SQLite file.
8. The ML model artifact loads on backend startup. Render logs show no `MODEL_UNAVAILABLE` errors.
