"""Re-evaluate the saved v1 artifact on the held-out test split.

Usage: python ml/scripts/evaluate.py
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
from sklearn.metrics import classification_report, confusion_matrix

from dataset import ARTIFACTS, load_clean_dataset, stratified_split
from train import MODEL_VERSION, compute_metrics


def main() -> None:
    artifact_path = ARTIFACTS / MODEL_VERSION
    if not artifact_path.exists():
        raise SystemExit(f"Model artifact missing: {artifact_path}. Run python ml/scripts/train.py")

    payload = joblib.load(artifact_path)
    df, dataset_report = load_clean_dataset()
    _, test = stratified_split(df)
    y_true = test["label"].to_numpy()
    y_pred = payload["pipeline"].predict(test["text"])
    metrics = compute_metrics(y_true, y_pred)

    saved = json.loads((ARTIFACTS / "metrics_v1.json").read_text())
    matches = metrics == saved["logistic_regression"]
    print(json.dumps({"metrics": metrics, "matches_saved_report": matches}, indent=2))
    if not matches:
        raise SystemExit("Evaluation differs from metrics_v1.json; investigate before publishing")
    print(classification_report(y_true, y_pred, target_names=["legitimate", "phishing"], zero_division=0))
    print("Confusion matrix:", confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist())


if __name__ == "__main__":
    main()
