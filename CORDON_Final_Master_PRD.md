# CORDON --- Final Master Product Requirements Document (PRD)

**Document type:** Product Requirements + Engineering Execution
Specification\
**Product:** CORDON\
**Purpose:** Upgrade the existing Cordon repository into an integrated
AI-powered cybersecurity intelligence, threat detection, and adaptive
training platform.\
**Implementation approach:** Extend the existing project; do not rebuild
it from scratch.

------------------------------------------------------------------------

## 1. Product vision

Transform Cordon into a comprehensive platform combining:

1.  Cybersecurity threat intelligence.
2.  Dataset management and ML model training.
3.  Multi-domain threat detection and analysis.
4.  Interactive cybersecurity simulations.
5.  Adaptive student learning and performance analytics.

The platform has two primary user roles:

-   **Admin / Security Analyst:** Manages datasets, models, threat
    intelligence, scenarios, users, and platform analytics.
-   **Student / Trainee:** Learns cybersecurity through simulations,
    threat analysis, practical exercises, assessments, and personalised
    learning recommendations.

This is an evolution of the existing Cordon application, not a new
project.

## 2. Non-negotiable repository-first instructions

Before changing code, thoroughly inspect the existing repository:

-   Read the README and project documentation.
-   Inspect the frontend, backend, database schema, migrations, APIs,
    authentication, ML code, tests, and deployment configuration.
-   Identify which features are complete, partial, broken, or missing.
-   Map each requirement in this PRD to the existing implementation.
-   Reuse working components, APIs, database structures, authentication,
    models, and UI.
-   Preserve all working functionality, including existing phishing
    detection, scenario-based training, deepfake investigation, admin
    management, and student functionality.
-   Do not create duplicate dashboards, authentication systems, tables,
    or services.
-   Do not replace the existing framework, hosting provider, or
    architecture without a demonstrated technical need.

Create a concise audit checklist and implementation plan, then continue
with implementation. Do not stop after planning.

## 3. Product architecture

Integrate the following systems through the existing backend, APIs, and
persistent database:

1.  Threat Intelligence Engine.
2.  Dataset Management and ML Training Pipeline.
3.  Multi-Domain Threat Detection Engine.
4.  Cybersecurity Simulation and Training Engine.
5.  Adaptive Student Learning and Analytics Engine.

Use modular, maintainable components. Keep existing conventions and
dependencies wherever practical.

------------------------------------------------------------------------

# 4. Admin / Security Analyst module

## 4.1 Admin dashboard

Upgrade the existing dashboard into a cybersecurity management centre.

Show actual, database-backed information:

-   Total registered students.
-   Active and inactive users.
-   Uploaded datasets and dataset status.
-   Trained models and active model versions.
-   Model training status and history.
-   Detection statistics by threat category and severity.
-   Student assessment performance.
-   Common student mistakes and weak learning domains.
-   Simulation completion rates.
-   Recent security and administrative activity.
-   Dataset and model health indicators.

Provide useful date, category, and status filters. Use interactive
charts where they add value. Never use hardcoded counts, fabricated
activity, or placeholder charts.

## 4.2 Dataset management

Build a complete dataset management workflow.

Admins must be able to:

-   Upload CSV and JSON datasets.
-   Preview dataset contents.
-   View file size, record count, columns, upload date, and processing
    status.
-   Validate schema and supported formats.
-   Detect missing values, duplicates, invalid values, and class
    imbalance.
-   Select datasets for supported ML tasks.
-   Archive or delete datasets subject to permissions and safe
    data-retention rules.
-   See which models and training runs used each dataset.

Support dataset-specific preprocessing adapters. Do not assume different
public datasets share identical column names or schemas.

Suggested public datasets:

  -----------------------------------------------------------------------
  Domain                              Candidate datasets
  ----------------------------------- -----------------------------------
  Network intrusion                   CIC-IDS2017, CSE-CIC-IDS2018,
                                      UNSW-NB15, NSL-KDD

  Malware classification              EMBER

  Phishing and malicious URLs         Suitable labelled phishing URL
                                      datasets

  Network anomaly detection           Suitable labelled network-flow
                                      datasets
  -----------------------------------------------------------------------

Do not automatically download huge datasets. Let administrators upload
them. Check dataset licences, document provenance, and avoid
redistributing restricted data. Provide clear supported-schema
documentation and sample templates where appropriate.

## 4.3 ML training and model management

Preserve and improve the existing phishing models. Expand the
infrastructure into task-specific training pipelines.

Required capabilities:

-   Select an eligible dataset and task.
-   Validate dataset compatibility before training.
-   Preprocess data and handle missing values appropriately.
-   Split training, validation, and test data correctly.
-   Prevent data leakage.
-   Show training progress and status.
-   Save model artefacts and version metadata.
-   Record training parameters, dataset provenance, and timestamps.
-   Evaluate models and store evaluation results.
-   Compare model versions.
-   Activate or deactivate model versions.
-   Roll back to a previous stable version.
-   Keep a clear audit trail.

Use algorithms appropriate to each task, potentially including:

-   Logistic Regression.
-   Random Forest.
-   Decision Trees.
-   Gradient Boosting / XGBoost where justified.
-   Isolation Forest for suitable anomaly-detection tasks.
-   Other models only where justified by the data and evaluation.

Do not use one generic model for every cybersecurity category.

Display metrics appropriate to the task:

-   Accuracy.
-   Precision.
-   Recall.
-   F1-score.
-   Confusion matrix.
-   False-positive and false-negative rates.
-   ROC-AUC where appropriate.

Do not claim model improvement without measured evaluation results. Do
not automatically deploy an unverified model. Require administrator
approval before activating a newly trained production model.

## 4.4 Model monitoring

Display:

-   Active model and version.
-   Model task and supported input schema.
-   Training dataset and run.
-   Training and evaluation dates.
-   Evaluation metrics.
-   Previous-version comparisons.
-   Prediction and detection history where appropriate.
-   Data-quality or drift warnings where implemented.
-   Retraining recommendations.

Clearly distinguish implemented drift monitoring from planned or
unsupported monitoring.

## 4.5 Threat intelligence management

Create a central threat intelligence area that organises findings by:

-   Threat category and technique.
-   Severity and status.
-   Detection confidence.
-   Source or dataset provenance.
-   Detection date.
-   Supporting indicators and explanation.

Allow admins to inspect findings and mark false positives. Record
administrative changes in an audit log.

Use actual uploaded datasets, model outputs, rule-based findings, and
documented public information. Do not fabricate live threat feeds or
imply real-time intelligence without a real source integration.

------------------------------------------------------------------------

# 5. Multi-domain cybersecurity detection

Expand the existing phishing functionality into a set of clearly
separated analysis modules.

## 5.1 Phishing and social engineering

Preserve and improve existing functionality.

Support suitable analysis of:

-   Suspicious emails.
-   Malicious URLs.
-   SMS scams.
-   Social-engineering indicators.
-   Impersonation attempts.
-   Suspicious messages.

Show:

-   Classification or assessment.
-   Confidence score where produced by a calibrated model.
-   Risk level.
-   Suspicious indicators.
-   Explanation of the result.
-   Recommended defensive action.

Clearly label heuristic results, model predictions, and verified facts
separately. Do not present confidence as certainty.

## 5.2 Network intrusion analysis

Build a network-flow analysis module using supported public datasets.

Support detection or classification of relevant patterns such as:

-   Denial-of-Service and distributed denial-of-service patterns.
-   Port scanning.
-   Brute-force patterns.
-   Suspicious traffic.
-   Network anomalies.

Allow CSV upload for documented, supported network-flow schemas. Show
dataset validation, traffic summaries, detected patterns,
classifications, and risk assessments.

Do not claim live packet inspection or real-time network monitoring
unless actual capture and monitoring infrastructure has been built,
secured, and tested.

## 5.3 Malware analysis

Create a safe malware classification and analysis module.

Support, where the data and models allow:

-   Static feature-based analysis.
-   Dataset-based malware classification.
-   File metadata inspection.
-   Suspicious indicator identification.
-   Hash calculation and lookup against a configured source.
-   Malware family classification only when supported by the trained
    model.

Security requirements:

-   Never execute uploaded malware.
-   Never execute uploaded files on the host.
-   Validate file type and size.
-   Store samples securely and restrict access.
-   Isolate file processing.
-   Prefer static analysis and pre-extracted features.
-   Clearly distinguish suspicious heuristics from verified malware
    identification.
-   Avoid exposing uploaded samples publicly.

Use EMBER or another appropriate labelled dataset where compatible.

## 5.4 Web application security education and analysis

Create an educational module covering:

-   SQL injection.
-   Cross-site scripting (XSS).
-   Broken authentication.
-   Insecure access control.
-   Security misconfiguration.
-   Insecure file uploads.

Use intentionally vulnerable local training examples and safe
demonstrations. Explain how each issue works, how to recognise it, its
potential impact, and how to prevent it.

Do not scan or attack external websites or systems. Do not provide an
interface that targets systems without explicit authorisation.

## 5.5 IoT security awareness

Create an IoT security module covering:

-   Weak authentication and default credentials.
-   Insecure communication.
-   Exposed services.
-   Firmware security risks.
-   Device misconfiguration.

Use educational datasets and simulated environments. Provide defensive
explanations and recommendations. Do not claim to inspect real devices
unless a secure, authorised integration exists.

------------------------------------------------------------------------

# 6. Interactive cybersecurity training engine

Expand the existing scenario-based training system into a multi-domain
learning environment.

Training domains:

1.  Phishing and Social Engineering.
2.  Network Security.
3.  Malware and Ransomware Awareness.
4.  Web Application Security.
5.  IoT Security.
6.  Identity and Access Management.
7.  Deepfake and Digital Identity Fraud.
8.  Password and Authentication Security.

Preserve existing scenarios, including the documented 30 scenarios, and
extend them rather than replacing them.

## 6.1 Scenario experience

Create realistic, safe, decision-based exercises. Examples:

-   Investigating a suspicious email.
-   Identifying a fraudulent login page.
-   Analysing a suspicious SMS.
-   Interpreting a simulated network intrusion alert.
-   Reviewing static indicators from a suspicious file.
-   Identifying a vulnerability in a deliberately vulnerable training
    application.
-   Investigating a suspicious voice call.
-   Recognising an IoT device security weakness.

Each scenario should support:

-   Introduction and learning objective.
-   Realistic context.
-   Interactive choices and decision points.
-   Correct and incorrect feedback.
-   Explanation of the correct response.
-   Risk and impact explanation.
-   Scoring rules.
-   Final result and learning feedback.

Keep scenarios educational and defensive. Do not turn them into
instructions for attacking real systems.

## 6.2 Difficulty adaptation

Support Beginner, Intermediate, and Advanced difficulty.

Adapt recommendations and subsequent scenario difficulty using actual
student performance. Students who struggle should receive suitable
foundational practice; students who perform well should receive more
challenging exercises.

Do not make difficulty changes arbitrary or hide the reason for
recommendations.

## 6.3 Admin scenario management

Admins should be able to:

-   Create and edit scenarios.
-   Categorise scenarios by domain.
-   Set difficulty and learning objectives.
-   Configure questions, choices, feedback, and scoring.
-   Publish, unpublish, and archive scenarios.
-   Review aggregate student performance.

Validate scenario content and ensure changes appear correctly in the
student interface.

------------------------------------------------------------------------

# 7. Adaptive student learning

## 7.1 Student dashboard

Display real, student-specific data:

-   Overall learning progress.
-   Completed simulations.
-   Average assessment score.
-   Category-wise performance.
-   Current learning level.
-   Weak cybersecurity domains.
-   Recommended activities.
-   Recent activity.
-   Achievement milestones.

## 7.2 Personalised recommendations

Start with a transparent, explainable rule-based recommendation engine.
Use:

-   Assessment scores.
-   Previous mistakes.
-   Category-wise performance.
-   Difficulty level.
-   Completed learning activities.

Example: repeated mistakes in phishing exercises should trigger
additional phishing practice and relevant learning content. Strong
performance in network security may trigger advanced network exercises.

Do not introduce an unnecessary LLM dependency. Explain why an activity
is recommended.

## 7.3 Progress tracking

Persist:

-   Completed scenarios.
-   Assessment attempts and scores.
-   Time spent where measured reliably.
-   Correct and incorrect answers.
-   Category-wise performance.
-   Learning history.

Students must only be able to access their own private performance data.
Admin access must follow role permissions.

## 7.4 Assessments and quizzes

Support:

-   Multiple-choice questions.
-   Scenario-based questions.
-   Domain-specific assessments.
-   Difficulty-aware question selection where supported.
-   Instant or post-submission feedback.
-   Final scores and answer explanations.
-   Persistent assessment history.

Prevent accidental duplicate submissions and handle retries
consistently.

------------------------------------------------------------------------

# 8. Deepfake investigation lab

Preserve the existing deepfake investigation lab and improve it with:

-   English, Hindi, and Marathi scenarios.
-   Synthetic voice-call investigation exercises.
-   Identity verification exercises.
-   Evidence-based decisions.
-   Explanations of deepfake warning signs.
-   Final investigation reports.
-   Student performance tracking.

Clearly label simulated or generated media. Do not claim actual deepfake
detection unless a real detection model has been integrated and
evaluated.

------------------------------------------------------------------------

# 9. Authentication, security, and permissions

Preserve the current authentication implementation and extend it safely.

## Admin permissions

-   Manage users.
-   Manage datasets.
-   Train and manage models.
-   Manage scenarios.
-   View platform analytics.
-   Review threats.
-   Access administrative audit logs.

## Student permissions

-   Access the learning dashboard.
-   Complete simulations.
-   Attempt assessments.
-   View personal progress.
-   Receive recommendations.

Security requirements:

-   Enforce authorisation on the backend for every protected endpoint.
-   Validate all user input.
-   Secure file uploads and storage.
-   Use secure password handling.
-   Secure sessions or tokens.
-   Apply rate limiting to sensitive endpoints.
-   Maintain audit logs for sensitive administrative operations.
-   Keep secrets in environment variables or the existing
    secret-management system.
-   Protect against common web vulnerabilities.
-   Never rely solely on frontend role checks.

------------------------------------------------------------------------

# 10. Database and persistence

Inspect the existing database before making changes. Extend existing
entities wherever practical.

Potential conceptual entities include:

-   datasets
-   dataset metadata and validation results
-   ml_models
-   model_versions
-   model_training_runs
-   model_evaluations
-   threat_detections
-   threat_indicators
-   scenarios
-   scenario_questions
-   scenario_attempts
-   student_progress
-   student_recommendations
-   admin_audit_logs

These are conceptual requirements, not instructions to create duplicate
tables. Adapt names and relationships to the existing schema.

Requirements:

-   Correct foreign keys and relationships.
-   Appropriate indexes.
-   Safe, reversible migrations where possible.
-   Persistent storage.
-   Input and data validation.
-   No unnecessary duplication.
-   No destructive migrations or deletion of existing user data.
-   Clear handling of uploaded-file metadata and storage locations.

------------------------------------------------------------------------

# 11. UI/UX requirements

Preserve Cordon's existing visual identity and improve consistency
rather than redesigning everything without reason.

The product should feel like a polished cybersecurity application.

Requirements:

-   Professional typography and spacing.
-   Clear information hierarchy.
-   Consistent navigation.
-   Responsive desktop, tablet, and mobile layouts.
-   Accessible forms and controls.
-   Useful loading, empty, error, and success states.
-   Interactive charts only when they communicate real data.
-   Clear risk and severity indicators.
-   Functional navigation between modules.

Avoid generic dashboard clutter, excessive gradients, unnecessary
animations, decorative cards, meaningless charts, and nonfunctional
buttons.

Every new interface must connect to a real feature. No dead buttons,
fake charts, placeholder pages, or UI-only implementations.

------------------------------------------------------------------------

# 12. API and end-to-end integration

Every feature must work end-to-end:

1.  Implement the frontend.
2.  Implement or extend the backend endpoint.
3.  Validate inputs and permissions.
4.  Integrate persistent storage.
5.  Connect the appropriate ML or rule-based analysis.
6.  Implement error handling.
7.  Add loading and success states.
8.  Test the full workflow.

Do not return hardcoded API responses. Do not silently substitute fake
predictions when a model is unavailable. Show a clear unavailable or
error state.

Document new and changed API endpoints.

------------------------------------------------------------------------

# 13. Deployment and infrastructure

Preserve the existing deployment architecture and production URLs.

Inspect current hosting, database, storage, build, and environment
configuration before changing anything.

Verify:

-   Frontend and backend integration.
-   API base URLs and rewrites.
-   Database migrations.
-   Persistent file storage.
-   Backend startup and health endpoints.
-   Environment variable documentation.
-   No committed secrets.
-   Production build.
-   Existing deployment compatibility.

Do not replace hosting providers without a genuine technical reason. Do
not claim deployment success unless it has actually been verified.

------------------------------------------------------------------------

# 14. Testing and quality assurance

Add or update tests for critical functionality.

## Authentication

-   Admin login.
-   Student login.
-   Role restrictions.
-   Unauthorised access.

## Dataset management

-   Valid uploads.
-   Invalid uploads.
-   Duplicate records.
-   Missing values.
-   File-size limits.
-   Dataset archival and deletion permissions.

## ML pipeline

-   Dataset compatibility checks.
-   Training.
-   Evaluation.
-   Model versioning.
-   Model activation and rollback.
-   Prediction.
-   Failure handling.

## Training engine

-   Scenario creation and editing.
-   Scenario completion.
-   Scoring.
-   Difficulty adaptation.
-   Progress persistence.

## Student system

-   Recommendations.
-   Assessment history.
-   Progress analytics.
-   Student data privacy.

## Security and integration

-   Unauthorised API requests.
-   Invalid inputs.
-   File-upload restrictions.
-   Sensitive data exposure.
-   Database connectivity.
-   Frontend/backend integration.
-   Production build.
-   Mobile responsiveness.
-   Regression tests for existing functionality.

Fix critical errors discovered during testing. Report tests that could
not be run and explain why.

------------------------------------------------------------------------

# 15. Acceptance criteria

The project is complete only when:

1.  Existing functionality continues to work.
2.  Admin and student roles work correctly.
3.  Dataset upload and management work end-to-end.
4.  Dataset preprocessing and validation work.
5.  Admins can train, evaluate, version, and manage supported ML models.
6.  Existing phishing detection remains functional.
7.  Network, malware, web security, and IoT modules are implemented to
    their documented scope.
8.  Threat results use actual model outputs or clearly labelled
    rule-based analysis.
9.  All training domains are accessible.
10. Scenarios are interactive and results persist.
11. Recommendations use actual student performance.
12. Student analytics work correctly.
13. Deepfake investigation functionality is preserved.
14. Backend role permissions are enforced.
15. Database migrations are safe and documented.
16. Important APIs are integrated and documented.
17. Critical workflows pass tests.
18. Existing deployment configuration remains functional.
19. Documentation and README are updated.
20. No fake functionality, placeholder implementations, or misleading
    detection claims remain.

------------------------------------------------------------------------

# 16. Coding-agent execution instructions

Act as the lead software architect, full-stack engineer, ML engineer,
cybersecurity engineer, QA engineer, and DevOps engineer responsible for
completing Cordon.

Work directly in the existing repository.

Follow this order:

### Phase 1 --- Audit

Inspect the complete project, architecture, existing features,
dependencies, database, tests, and deployment setup. Map every PRD
requirement to existing code and identify gaps.

### Phase 2 --- Architecture

Choose the safest implementation strategy. Plan migrations, APIs,
integrations, and module boundaries. Preserve existing conventions.

### Phase 3 --- Core backend

Implement dataset management, training infrastructure, threat
intelligence, and missing backend services.

### Phase 4 --- ML systems

Implement task-specific pipelines, evaluation, model versioning, and
safe model activation.

### Phase 5 --- Frontend

Build and connect the admin and student interfaces to real backend
services.

### Phase 6 --- Training engine

Complete multi-domain simulations, adaptive difficulty, assessments,
progress tracking, and recommendations.

### Phase 7 --- Security and QA

Test critical workflows, permissions, file handling, integration, and
regressions. Fix discovered issues.

### Phase 8 --- Finalisation

Update documentation, README, migrations, environment configuration, and
deployment instructions.

## Mandatory engineering rules

-   Do not stop after creating a plan. Continue with implementation.
-   Do not ask for approval after every phase; make sensible engineering
    decisions.
-   Do not rebuild working features.
-   Do not create duplicate functionality.
-   Do not remove existing user data.
-   Do not introduce unnecessary frameworks or paid services.
-   Prefer open-source tools and locally trainable models.
-   Do not use fake datasets, hardcoded analytics, fabricated model
    results, or placeholder APIs.
-   If credentials or external services are required, implement the
    integration safely and document the configuration needed.
-   Keep the application usable throughout implementation.
-   Maintain clean, modular, maintainable code.
-   Update documentation as features are implemented.
-   Do not mark unfinished features as complete.
-   If context or execution limits are reached, persist progress in a
    clear implementation checklist and report exactly what remains
    rather than claiming completion.

## Final deliverables

At completion, provide:

1.  Updated repository implementation.
2.  Existing features retained.
3.  New features implemented.
4.  New and modified files.
5.  Database migrations and schema changes.
6.  Supported datasets and ML models.
7.  API endpoints added or changed.
8.  Tests executed and their actual results.
9.  Build and deployment verification.
10. Environment variables and setup instructions.
11. Remaining limitations and exact steps to resolve them.

## Final objective

Deliver CORDON as one integrated, functional, secure, maintainable, and
production-quality AI-powered cybersecurity intelligence and adaptive
training platform --- not a collection of disconnected modules or a
visually complete but technically unfinished prototype.
