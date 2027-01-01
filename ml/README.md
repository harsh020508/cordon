# ML models

This directory holds training code and committed artifacts for Cordon's analyser and detection-lab models.

## Analyser model

`scripts/dataset.py` loads `Phishing_Email.csv`, drops missing/short rows, removes exact and normalized duplicates, and splits data 80/20 with `random_state=42` stratification. `scripts/train.py` fits a `TfidfVectorizer` (1-2 grams, `min_df=2`, `max_df=0.95`, `max_features=50000`, `sublinear_tf=True`) and `LogisticRegression` inside one scikit-learn `Pipeline`. The vectorizer sees training rows only.

The fitted pipeline is saved as `artifacts/phishing_model_v1.joblib`. `backend/app/ml_service.py` loads it once at startup. A missing artifact makes `POST /api/v1/analysis` return `503 MODEL_UNAVAILABLE`.

Held-out test set: 3,500 rows (2,195 legitimate, 1,305 phishing).

| Model | Accuracy | Precision (phishing) | Recall (phishing) | F1 (phishing) |
| --- | ---: | ---: | ---: | ---: |
| Majority-class baseline | 0.6271 | 0.0000 | 0.0000 | 0.0000 |
| TF-IDF + Logistic Regression | 0.9860 | 0.9883 | 0.9739 | 0.9811 |

Confusion matrix: 2,180 TN, 15 FP, 34 FN, 1,271 TP.

The API returns two separate blocks: an uncalibrated model score and deterministic heuristic checks. The score is not a calibrated probability and not a security verdict.

## Detection-lab models

`scripts/train_detection_models.py` trains the three detection-lab artifacts from datasets downloaded by `scripts/fetch_detection_datasets.py` (scikit-learn 1.9.0).

| Task | Artifact | Pipeline | Dataset | Accuracy | Positive recall |
| --- | --- | --- | --- | ---: | ---: |
| `malicious_url` | `url_model_v1.joblib` | TF-IDF (1-2 grams, 30,000 features) + Logistic Regression | 120,000 sampled labelled URLs | 0.9187 | 0.9458 (malicious) |
| `network_flow` | `network_model_v1.joblib` | Median imputer + StandardScaler + Random Forest | Pooled NSL-KDD KDDTrain+ and KDDTest+, 38 numeric features, 5 label groups, fresh 80/10/10 split | 0.9941 | n/a (multiclass) |
| `malware_static` | `malware_model_v1.joblib` | Median imputer + StandardScaler + Logistic Regression | 1,156 static PE feature rows, 25 features | 0.9713 | 0.9884 (malware) |

Network metrics come from a fresh stratified split of pooled labelled NSL-KDD records (118,813 train / 14,852 validation / 14,852 test). Per-class recall: DoS 0.9981, PortScan 0.9922, benign 0.9940, RemoteAccess 0.9536, PrivilegeEscalation 0.75 (12 held-out rows). These scores are not comparable to papers that keep KDDTest+ fully held out.

## Bundled datasets and startup registration

`scripts/build_bundled_datasets.py` builds four compressed real datasets in `ml/bundled_datasets/` with `manifest.json`:
- `phishing_text.csv.gz`: 6,000 cleaned phishing emails (3,000 per class)
- `malicious_url.csv.gz`: 120,000 labelled URLs (60,000 per class)
- `network_flow.csv.gz`: 148,517 pooled NSL-KDD rows
- `malware_static.csv.gz`: 1,156 static PE rows

At startup and during `python -m app.seed`, `ensure_bundled_models` registers one approved active version per task when that task has no registry version. `ensure_bundled_datasets` extracts, validates, and registers the bundled datasets as `bundled-dataset-*` rows and links bundled model versions to them. An admin can retrain any bundled model from the console without uploading data. New versions stay inactive until approved and activated. Existing registry versions are never overwritten.

`scripts/evaluate.py` writes `artifacts/phishing_text_stats.json` for bundled phishing-text drift checks.

## Files

- `DATASET.md`: dataset sources, licenses, and counts.
- `scripts/fetch_dataset.py`, `scripts/fetch_detection_datasets.py`: download and verify datasets.
- `scripts/train.py`, `scripts/train_v2.py`, `scripts/train_detection_models.py`: train models.
- `scripts/build_bundled_datasets.py`: build compressed bundled datasets.
- `scripts/evaluate.py`: verify saved analyser v1 metrics.
- `artifacts/`: committed model artifacts and metrics.

See [docs/REPRODUCE.md](../docs/REPRODUCE.md) and [docs/TEST_REPORT.md](../docs/TEST_REPORT.md).
