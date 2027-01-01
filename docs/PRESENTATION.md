# Presentation and viva notes

Use these notes with the live demo in [DEMO.md](DEMO.md).

## Slide outline

1. **Problem.** Social engineering targets people through urgency, fear, authority, and fake voices.
2. **Product.** Cordon includes 42 simulations across 12 categories, a two-model message analyser, a multilingual audio deepfake lab (`en`, `hi`, `mr`), 7 domain assessments, a detection lab, gamification, and a protected admin console.
3. **UI.** Obsidian/acid-lime design with `Inter` and `IBM Plex Mono`.
4. **Dashboard.** Accuracy, XP, 8 levels, streaks, 10 badges, challenges, insights, measured learning time, adaptive difficulty, and a privacy-safe leaderboard.
5. **Deepfake lab.** 10 pre-generated fictional voice cases in English, Hindi, and Marathi (30 MP3 files, synced WebVTT). Unavailable languages stay hidden.
6. **Architecture.** React/Vite on Vercel, FastAPI and ML artifacts on Render, Supabase PostgreSQL.
7. **ML evidence.** Trained on 17,500 cleaned emails (stratified 80/20 split, seed 42):
   - TF-IDF + Logistic Regression: 98.60% accuracy, 98.83% precision, 97.39% recall, 98.11% F1.
   - TF-IDF + Random Forest: 96.57% accuracy, 96.84% precision, 93.87% recall, 95.33% F1.
8. **Platform upgrade (v3).** Dataset validation, four task-specific pipelines, a single-process training queue, approval-gated model registry, network/text/malware/hash detection, drift warnings, metadata-only threat findings, 7 graded assessments, and defensive web/IoT modules. Startup registers four real bundled models and four bundled datasets, so every detector works out of the box and admins can retrain from the console without uploading data. New versions stay inactive until approved.
9. **Security.** Argon2id, HS256 JWT with `jti` revocation, token-based password reset, server-side RBAC, XSS-safe highlights, rate limiting, strict CSP headers, opt-in-only analyser storage, and fictional media only.

## Viva answers

- **Safe?** Fictional orgs/domains/media only. No live messages, no URL fetching, no file execution, no credential collection, no real-deepfake claims.
- **Why server-side scoring?** Answer keys are removed before submission; unique constraints and submission keys prevent duplicate XP.
- **Logout?** JWT `jti` is stored in `revoked_tokens`; replayed tokens return 401.
- **Why two models + rules?** Visible model comparison; deterministic checks stay separate from ML predictions.
- **Leakage prevention?** Deduplicate before split, vectorizer inside pipeline on training rows only, stratified train/validation/test for v3.
- **Deepfake cost?** Offline generation; static MP3/VTT served from Vercel.
- **Limits?** Historical email corpus, process-local rate limits/queue, ephemeral free Render storage, uploaded-flow network detection only, configured-source hash lookup only.
