# Reproduce the ML training run

Run these commands from the project root. You need Python 3.11 or newer and the packages in `ml/requirements.txt`.

## Analyser models

### 1. Download the dataset

```bash
python ml/scripts/fetch_dataset.py
```

The script downloads `ml/data/Phishing_Email.csv` and verifies its SHA-256 against `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97`.

### 2. Train and evaluate

```bash
python ml/scripts/train.py
python ml/scripts/train_v2.py
python ml/scripts/evaluate.py
```

`train.py` writes `ml/artifacts/phishing_model_v1.joblib`, `metrics_v1.json`, `metrics_v1.md`, and `confusion_matrix_v1.png`.
`train_v2.py` writes `phishing_rf_v2.joblib`, `metrics_v2.json`, and `model_comparison_v2.png`.
`evaluate.py` rebuilds the same held-out split and compares metrics with `metrics_v1.json`. Expect `"matches_saved_report": true`.

Use scikit-learn 1.9.0 to match committed artifacts.

### Expected numbers

| Field | Value |
| --- | --- |
| Raw rows | 18650 |
| Missing text dropped | 16 |
| Short rows dropped | 549 |
| Normalized duplicates dropped | 585 |
| Clean rows | 17500 |
| Legitimate rows | 10973 |
| Phishing rows | 6527 |
| Train rows | 14000 |
| Test rows | 3500 |
| Seed | 42 |
| Baseline accuracy | 0.6271 |
| Model accuracy | 0.9860 |
| Model phishing recall | 0.9739 |
| Model phishing precision | 0.9883 |
| Confusion matrix | `[[2180, 15], [34, 1271]]` |

Random Forest: accuracy `0.9657`, phishing precision `0.9684`, recall `0.9387`, F1 `0.9533`, confusion matrix `[[2155, 40], [80, 1225]]`.

## Detection-lab models

### 1. Download datasets

```bash
python ml/scripts/fetch_detection_datasets.py
```

This downloads and verifies the URL, NSL-KDD, and static malware datasets.

### 2. Train models and build bundled datasets

```bash
python ml/scripts/train_detection_models.py
python ml/scripts/build_bundled_datasets.py
```

The training script writes `url_model_v1.joblib`, `network_model_v1.joblib`, `malware_model_v1.joblib`, and `metrics_*_v1.json` to `ml/artifacts/`.
The build script writes four gzip CSV files and `manifest.json` to `ml/bundled_datasets/`. Startup and seed register these datasets so admins can retrain bundled models from the console without uploading data.

### Expected numbers

| Task | Accuracy | Precision (weighted) | Recall (weighted) | F1 (weighted) | Positive recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| `malicious_url` (TF-IDF + Logistic Regression) | 0.9187 | 0.9200 | 0.9187 | 0.9187 | 0.9458 (malicious) |
| `network_flow` (Random Forest, pooled NSL-KDD 80/10/10 split) | 0.9941 | 0.9941 | 0.9941 | 0.9941 | n/a (multiclass) |
| `malware_static` (Logistic Regression) | 0.9713 | 0.9718 | 0.9713 | 0.9713 | 0.9884 (malware) |

Network split: 118,813 train / 14,852 validation / 14,852 test from pooled labelled KDDTrain+ and KDDTest+ records. Per-class recall: DoS 0.9981, PortScan 0.9922, benign 0.9940, RemoteAccess 0.9536, PrivilegeEscalation 0.75 (12 held-out rows). These scores are not comparable to papers that keep KDDTest+ fully held out.

Bundled datasets:

| Task | File | Rows |
| --- | --- | ---: |
| `phishing_text` | `phishing_text.csv.gz` | 6,000 |
| `malicious_url` | `malicious_url.csv.gz` | 120,000 |
| `network_flow` | `network_flow.csv.gz` | 148,517 |
| `malware_static` | `malware_static.csv.gz` | 1,156 |
