# Demo walkthrough

This walkthrough covers the main Cordon flows.

Live URLs:
- Frontend: `https://frontend-lucky21.vercel.app`
- Backend health: `https://cordon-7fdg.onrender.com/api/v1/health`

## 1. Landing page
Open the app. The landing page shows the main headline, a tactical radar panel labelled `Demonstration data`, a 3-case exhibit, six attack vectors, and held-out LR versus RF metrics.

![Landing page in dark theme](screenshots/01-landing-dark.png)
![Landing page in light theme](screenshots/02-landing-light.png)
![Landing page on mobile](screenshots/03-landing-mobile.png)

## 2. Dashboard and gamification
Register an account, then sign in. The dashboard shows accuracy, XP, level progress, completed/correct decisions, streak, strongest/weakest categories, challenges, and badges. The v3 panel shows assessment average and attempts, weak assessment domains, measured learning time, adaptive difficulty with a reason, and a recommended assessment.

![Learner dashboard](screenshots/04-dashboard.png)

## 3. Scenarios
Open **Simulations**. Filter by the original six categories or the six newer categories (network security, malware awareness, web application security, IoT security, identity and access, password security).

![Scenario catalogue](screenshots/05-catalogue.png)

Open a scenario, choose an option, and submit.

![Scenario runner](screenshots/06-scenario-runner.png)

Cordon shows the verdict, feedback, warning signs, safe action, XP, and unlocked badges. A repeat submission returns the saved result with `duplicate: true` and no extra XP.

![Scenario result](screenshots/07-scenario-result.png)

## 4. Threat analyser
Open **Analyser**. Choose **Logistic Regression**, **Random Forest**, or **Combined avg**, then paste a fictional suspicious message. The response shows a 0-100 model risk score with LR/RF comparison and deterministic checks (urgency, impersonation, suspicious URLs, sensitive-information requests) with safe inline highlights. Text is stored only when both consent toggles are enabled.

![Threat analyser result](screenshots/08-analyser-result.png)

## 5. Audio deepfake lab
Open **Deepfake lab**. The language selector shows only English, Hindi, and Marathi (verified audio).

![Audio deepfake lab language selector](screenshots/11-deepfake-languages.png)

Play any of the 10 fictional audio cases. Use playback speed, waveform, and synced WebVTT captions. Complete the 4-step investigation. The final report panel summarises verdict, trust, and sign accuracy.

![Audio deepfake lab player and investigation](screenshots/12-deepfake-audio-lab.png)

## 6. Assessments and detection lab
Open **Assessments**. Each of the 7 domain assessments has 5 multiple-choice questions, server-side grading, explanations, and XP for a score of at least 60%.

Open **Detection**:
- **Network:** upload a CSV with the 38 numeric flow features the active `network_flow` model expects. The bundled model is active after startup.
- **Text:** classify up to 50 lines with the active `phishing_text` or `malicious_url` model. Metadata only is stored.
- **Malware:** submit the 25 static numeric features the active `malware_static` model expects. Cordon does not upload or run a file.
- **Hash:** hash an uploaded file in memory and check its SHA-256 against the configured blocklist or lookup endpoint. With no source configured, the result is unknown, not safe.

Each run creates a metadata-only finding in the admin threat workspace.

## 7. Admin console
Sign in as an admin to manage scenarios, users, common mistakes, and analyser statistics.

![Admin scenario list](screenshots/09-admin-scenarios.png)
![Admin scenario form](screenshots/10-admin-form.png)

Admin platform pages cover dataset upload/validation, queued training and version comparison, model monitoring and drift warnings, threat review, audit logs, and filtered overview/analytics. Startup registers four bundled real datasets, so an admin can retrain any bundled model without uploading data. A retrained version stays inactive until approved and activated.
