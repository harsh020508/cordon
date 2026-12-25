"""Train and evaluate Cordon's TF-IDF + Logistic Regression phishing classifier.

Usage: python ml/scripts/train.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline

from dataset import ARTIFACTS, CLASS_NAMES, SEED, TEST_SIZE, load_clean_dataset, stratified_split

MODEL_VERSION = "phishing_model_v1.joblib"


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    report = classification_report(
        y_true, y_pred, target_names=["legitimate", "phishing"], output_dict=True, zero_division=0
    )
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_phishing": round(float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "recall_phishing": round(float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "f1_phishing": round(float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "confusion_matrix": cm.tolist(),
        "confusion_matrix_labels": ["legitimate", "phishing"],
        "per_class": {
            name: {
                "precision": round(float(report[name]["precision"]), 4),
                "recall": round(float(report[name]["recall"]), 4),
                "f1": round(float(report[name]["f1-score"]), 4),
                "support": int(report[name]["support"]),
            }
            for name in ["legitimate", "phishing"]
        },
    }


def plot_confusion_matrix(cm: list[list[int]], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(5.2, 4.2), dpi=150)
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1], ["legitimate", "phishing"])
    ax.set_yticks([0, 1], ["legitimate", "phishing"])
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")
    ax.set_title("Cordon v1 confusion matrix (held-out test set)")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i][j]), ha="center", va="center",
                    color="white" if cm[i][j] > cm[0][0] * 0.5 and i == 0 and j == 0 else "#0f172a",
                    fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    df, dataset_report = load_clean_dataset()
    train, test = stratified_split(df)
    y_train, y_test = train["label"].to_numpy(), test["label"].to_numpy()

    # Baseline fitted on training data only.
    baseline = DummyClassifier(strategy="most_frequent", random_state=SEED)
    baseline.fit(np.zeros(len(y_train)), y_train)
    baseline_metrics = compute_metrics(y_test, baseline.predict(np.zeros(len(y_test))))

    # TF-IDF is fitted inside the pipeline on training text only.
    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_df=0.95,
            max_features=50_000,
            sublinear_tf=True,
            strip_accents="unicode",
        )),
        ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=SEED)),
    ])
    model.fit(train["text"], y_train)
    y_pred = model.predict(test["text"])
    metrics = compute_metrics(y_test, y_pred)

    payload = {
        "pipeline": model,
        "version": "v1",
        "model_type": "TfidfVectorizer + LogisticRegression",
        "seed": SEED,
        "test_size": TEST_SIZE,
        "classes": {0: "legitimate", 1: "phishing"},
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": dataset_report,
        "test_metrics": metrics,
        "baseline_metrics": baseline_metrics,
    }
    artifact_path = ARTIFACTS / MODEL_VERSION
    joblib.dump(payload, artifact_path, compress=3)

    results = {
        "dataset": dataset_report,
        "split": {"train_rows": int(len(train)), "test_rows": int(len(test)), "seed": SEED},
        "baseline_majority_class": baseline_metrics,
        "logistic_regression": metrics,
        "artifact": artifact_path.name,
        "trained_at": payload["trained_at"],
    }
    (ARTIFACTS / "metrics_v1.json").write_text(json.dumps(results, indent=2) + "\n")
    plot_confusion_matrix(metrics["confusion_matrix"], ARTIFACTS / "confusion_matrix_v1.png")

    lines = [
        "# Cordon ML evaluation report (v1)",
        "",
        f"Generated: {payload['trained_at']}",
        "",
        "## Dataset",
        "",
        f"- Source file: `{dataset_report['source_file']}`, sha256 `{dataset_report['sha256']}`",
        f"- Raw rows: {dataset_report['raw_rows']}, missing text: {dataset_report['missing_text']}, "
        f"duplicates removed: {dataset_report['duplicates_removed']}",
        f"- Clean rows: {dataset_report['clean_rows']}",
        f"- Class distribution: {dataset_report['class_distribution']}",
        "",
        "## Method",
        "",
        f"The split is stratified {int((1-TEST_SIZE)*100)}/{int(TEST_SIZE*100)} train/test with seed {SEED}. "
        "Exact and whitespace/case-normalized duplicates were removed before the split. "
        "TfidfVectorizer (1-2 grams, min_df=2, max_features=50000, sublinear_tf) sits inside a scikit-learn Pipeline "
        "with LogisticRegression (C=1.0, max_iter=1000) and sees training text only.",
        "",
        "## Held-out test results",
        "",
        "| Model | Accuracy | Precision (phishing) | Recall (phishing) | F1 (phishing) |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| Majority-class baseline | {baseline_metrics['accuracy']:.4f} | "
        f"{baseline_metrics['precision_phishing']:.4f} | {baseline_metrics['recall_phishing']:.4f} | "
        f"{baseline_metrics['f1_phishing']:.4f} |",
        f"| TF-IDF + Logistic Regression | {metrics['accuracy']:.4f} | "
        f"{metrics['precision_phishing']:.4f} | {metrics['recall_phishing']:.4f} | "
        f"{metrics['f1_phishing']:.4f} |",
        "",
        "### Per-class support",
        "",
        "| Class | Precision | Recall | F1 | Support |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, m in metrics["per_class"].items():
        lines.append(f"| {name} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | {m['support']} |")
    cm = metrics["confusion_matrix"]
    lines += [
        "",
        "### Confusion matrix (rows are true labels, columns are predicted labels)",
        "",
        "| | legitimate | phishing |",
        "| --- | ---: | ---: |",
        f"| legitimate | {cm[0][0]} | {cm[0][1]} |",
        f"| phishing | {cm[1][0]} | {cm[1][1]} |",
        "",
        "`confusion_matrix_v1.png` shows the same matrix.",
        "",
        "## Reading these numbers",
        "",
        "Recall on the phishing class is the share of phishing messages the model catches. "
        "A false negative labels phishing as legitimate, and that is the costly error in training. "
        "A false positive flags legitimate mail as phishing and trains unnecessary suspicion. "
        "Accuracy alone hides both on an imbalanced dataset, so the majority-class baseline sits beside the model.",
        "",
        "The output score is uncalibrated. The app shows it as an uncalibrated model score, "
        "not as a probability. Deterministic heuristic indicators appear separately. "
        "This is a binary classifier trained on historical email text. It has no validated third class, "
        "no URL inspection, and no knowledge of the sender's real identity.",
    ]
    (ARTIFACTS / "metrics_v1.md").write_text("\n".join(lines) + "\n")

    print(f"Saved {artifact_path}")
    print(json.dumps({"baseline": baseline_metrics, "model": metrics}, indent=2))


if __name__ == "__main__":
    main()
