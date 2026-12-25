# Presentation and viva notes

These notes support a live demo of Cordon (Group G12 · A.Y. 2026–27) alongside the walkthrough in [Demo script](DEMO.md).

## Slide outline

1. **The problem — Human is the new attack surface.** Technical filters miss social manipulation built on urgency, fear, authority, and cloned voices.
2. **Cordon overview.** 30 interactive simulations across 6 attack vectors, a dual-model ML Threat Analyser, a multilingual Audio Deepfake Lab (`en`, `hi`, `mr`), gamification, and a protected admin console.
3. **Visual identity & UX.** Obsidian `#090909`, charcoal `#171717`, off-white `#F2F2EE`, amber `#FFB547`, and restrained acid lime `#C6FF00`, paired with corner reticles, `Inter` + `IBM Plex Mono`, and a high-contrast light companion theme.
   - Show [01-landing-dark.png](screenshots/01-landing-dark.png), [02-landing-light.png](screenshots/02-landing-light.png), [05-catalogue.png](screenshots/05-catalogue.png), and [07-scenario-result.png](screenshots/07-scenario-result.png).
4. **Operations dashboard & gamification.** Awareness accuracy, XP, 8 levels, daily streaks, 10 badges, daily/weekly challenges, strongest/weakest insights, and privacy-safe leaderboard.
   - Show [04-dashboard.png](screenshots/04-dashboard.png).
5. **Multilingual Audio Deepfake Lab.** 10 pre-generated fictional voice scenarios in English, Hindi, and Marathi (`30` MP3 tracks at 44.1 kHz / 96 kbps, `-16 LUFS`, zero pitch shifting, call-accurate acoustics + voicemail beep, synced WebVTT captions) with a 4-step investigation. Unavailable languages are hidden until media exists.
   - Show [11-deepfake-languages.png](screenshots/11-deepfake-languages.png) and [12-deepfake-audio-lab.png](screenshots/12-deepfake-audio-lab.png).
6. **System architecture & deployment.** React/Vite on Vercel (same-origin `/api/*` proxy + static audio), FastAPI + ML artifacts on Render, managed PostgreSQL on Supabase.
   - Show the diagrams in [Architecture](ARCHITECTURE.md) and [Database ERD](ERD.md).
7. **Dual-model ML evidence.** Trained on 17,500 cleaned emails (`ml/data/Phishing_Email.csv`, stratified 80/20 split, seed 42, deduplicated before splitting):
   - TF-IDF + Logistic Regression: **98.60%** accuracy, **98.83%** precision, **97.39%** recall, **98.11%** F1
   - TF-IDF + Random Forest: **96.57%** accuracy, **96.84%** precision, **93.87%** recall, **95.33%** F1
   - Show [08-analyser-result.png](screenshots/08-analyser-result.png), [model_comparison_v2.png](../ml/artifacts/model_comparison_v2.png), and [confusion_matrix_v1.png](../ml/artifacts/confusion_matrix_v1.png).
8. **Security & ethical boundaries.** Argon2id hashing, HS256 JWT with DB `jti` revocation, token-based password reset, server-side RBAC, XSS-safe highlights, rate limiting, strict CSP headers, opt-in-only analyser storage, and fictional media only.

![ML model comparison](../ml/artifacts/model_comparison_v2.png)

![Confusion matrix for Logistic Regression](../ml/artifacts/confusion_matrix_v1.png)

## Key viva answers

### What makes Cordon safe and educational?
Every organization, domain (`example.com`/`.net`/`.org`), QR matrix, phone transcript, and audio clip is fictional. Cordon never sends emails/SMS, never fetches pasted URLs, never collects real credentials, and never claims to detect real live deepfakes.

### Why are answer keys, scoring, and XP strictly server-side?
`GET /api/v1/scenarios/{id}` and `GET /api/v1/deepfake/{id}` strip `is_correct` and explanations before submission. Both `scenario_attempts` and `deepfake_attempts` enforce unique constraints on `(user_id, item_id)` to prevent duplicate XP rewards on retries or double-clicks.

### How does authentication and logout revocation work?
Passwords are hashed with Argon2id. Login issues an HS256 JWT (`sub`, `role`, `jti`, `iat`, `exp`) inside an `HttpOnly`, `SameSite=Lax` cookie (`Secure` in production). Logout writes the `jti` into `revoked_tokens`, so even replayed bearer tokens return `401`. Admin routes enforce `deps.require_admin` on the backend.

### Why show both Logistic Regression and Random Forest alongside heuristic rules?
Comparing a linear baseline (`98.60%`) against a tree ensemble (`96.57%`) shows how different model families score the same message without hiding uncertainty. Keeping deterministic rule checks separate ensures heuristic caution (`suspicious` tier) is never disguised as an ML prediction.

### How was data leakage prevented?
`ml/scripts/dataset.py` deduplicates exact and normalized message bodies before the stratified 80/20 split (seed 42). `TfidfVectorizer` fits inside each scikit-learn `Pipeline` on training rows only.

### How are the Audio Deepfake Lab tracks made realistic without runtime cost?
`scripts/generate_deepfake_media.py` runs offline using native Edge Neural TTS voices with zero pitch shifting (`+0Hz`), single-pass prosody, subtle context-specific call EQ (call center, mobile urgent, clean office, voicemail with 1000 Hz beep), a whisper-quiet ambient room floor, and `-16 LUFS` normalization. Static MP3 + shifted WebVTT files load directly from Vercel CDN (`7.90 MB` total).

### What are the current limitations and next steps?
- The ML training corpus contains historical emails; SMS, chat, and modern brand impersonation are out-of-distribution.
- Password reset uses `dev_reset_token` in development/test and needs an SMTP provider in production.
- Rate limits live in process memory (single instance); multi-worker scaling needs Redis.
- Additional regional/international audio languages can be added once native verified audio packs are generated.
