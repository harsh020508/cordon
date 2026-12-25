# Reproduce the ML training run

Run these commands from the project root. You need Python 3.11 or newer with the packages in `ml/requirements.txt` installed. `backend/requirements.txt` installs the runtime dependencies.

## Download the dataset

```bash
python ml/scripts/fetch_dataset.py
```

On a first run, the script downloads `Phishing_Email.csv` to `ml/data/` and checks its SHA-256 digest against `18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97`. A digest mismatch stops the script. If the file already exists, the script prints its digest and warns if the digest differs.

Expect `Saved ml/data/Phishing_Email.csv (52034604 bytes)` on a first run.

## Train and evaluate

```bash
python ml/scripts/train.py
python ml/scripts/evaluate.py
```

`train.py` writes four files into `ml/artifacts/`: `phishing_model_v1.joblib`, `metrics_v1.json`, `metrics_v1.md`, and `confusion_matrix_v1.png`. It prints the baseline and model metrics as JSON.

`evaluate.py` reloads the saved Pipeline, rebuilds the same held-out split, and compares the metrics with `metrics_v1.json`. Expect `"matches_saved_report": true`. A `false` value means the artifact and the report no longer agree. Investigate before shipping the model.

## Expected numbers

Counts come from `ml/artifacts/metrics_v1.json`.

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

Dataset license and source are in [Dataset provenance](../ml/DATASET.md). The method and limits are in [Model notes](../ml/README.md).
