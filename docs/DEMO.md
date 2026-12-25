# Walk through Cordon

This walkthrough tours every major workflow in Cordon: landing page, authentication, dashboard & gamification, 30 simulations across 6 categories, dual-model Threat Analyser, multilingual Audio Deepfake Lab, and admin console.

Live production URLs:
- Frontend: `https://frontend-lucky21.vercel.app`
- Backend API: `https://cordon-7fdg.onrender.com/api/v1/health`

## 1. Landing page & theme toggle

Open the app to see **"Human is the new attack surface."**, the interactive tactical radar monitor (labelled `Demonstration data`), live 3-case exhibit, 6 attack vectors, and held-out LR vs. RF metrics.

![Landing page in dark theme](screenshots/01-landing-dark.png)

![Landing page in light theme](screenshots/02-landing-light.png)

Use the theme toggle to switch between obsidian dark and high-contrast light modes, and resize to check responsive layout:

![Landing page on mobile](screenshots/03-landing-mobile.png)

## 2. Operations dashboard & gamification

Sign in (or register a new account with the live password strength meter and geometric profile glyph). Your dashboard tracks awareness accuracy, total XP, level progress, completed/correct/incorrect decisions, daily streak, strongest/weakest categories, daily & weekly challenges, and achievement badges.

![Learner dashboard](screenshots/04-dashboard.png)

## 3. Simulation centre (30 scenarios across 6 vectors)

Open **Simulations** to filter across **Phishing**, **Smishing**, **Vishing** (with optional browser text-to-speech), **Impersonation**, **QR-code scams** (inert non-scannable SVG matrices), and **Social media scams**.

![Scenario catalogue](screenshots/05-catalogue.png)

Open a scenario, inspect the fictional exhibit, choose an option, and submit:

![Scenario runner](screenshots/06-scenario-runner.png)

After submission, Cordon reveals the verdict, feedback, warning signs, safe action, XP awarded, and any newly unlocked achievement badges. Re-submitting returns the saved result with `duplicate: true` and no extra XP.

![Scenario result](screenshots/07-scenario-result.png)

## 4. AI-powered Threat Analyser

Open **Analyser**, choose **Logistic Regression**, **Random Forest**, or **Combined avg**, and paste a fictional suspicious message. The response cleanly separates:
- **ML model score (0–100)** with side-by-side LR vs. RF comparison and held-out dataset metrics
- **Deterministic heuristic checks** grouped by urgency, impersonation, suspicious URLs, and sensitive info requests, with XSS-safe inline phrase highlighting

Submitted text is never stored unless you enable both opt-in consent toggles.

![Threat analyser result](screenshots/08-analyser-result.png)

## 5. Multilingual Audio Deepfake Lab

Open **Deepfake lab**. Only languages with verified playable audio appear (**English**, **Hindi**, **Marathi** — no unavailable "soon" placeholders).

![Audio Deepfake Lab language selector](screenshots/11-deepfake-languages.png)

Enter the lab to browse all 10 fictional audio calls and memos (with playback speed `0.75×/1×/1.25×`, live Web Audio waveform, synchronized WebVTT captions, and the 4-step interactive investigation).

![Audio Deepfake Lab player and investigation](screenshots/12-deepfake-audio-lab.png)

## 6. Administration console

Sign in as an administrator to manage all 30 scenarios (search, category/difficulty/status filters, pagination, create, edit, publish, archive, delete), inspect user roles/statuses, review common mistakes, and view metadata-only analyser usage statistics.

![Admin scenario list](screenshots/09-admin-scenarios.png)

![Admin scenario form](screenshots/10-admin-form.png)
