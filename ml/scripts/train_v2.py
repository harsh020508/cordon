"""Train and compare TF-IDF + Logistic Regression and TF-IDF + Random Forest (v2).

Keeps v1 artifacts intact and writes:
- ml/artifacts/phishing_rf_v2.joblib
- ml/artifacts/metrics_v2.json
- ml/artifacts/model_comparison_v2.png

Usage: python ml/scripts/train_v2.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

from dataset import ARTIFACTS, SEED, TEST_SIZE, load_clean_dataset, stratified_split
from train import MODEL_VERSION, compute_metrics

RF_MODEL_VERSION = "phishing_rf_v2.joblib"


def plot_comparison(lr: dict, rf: dict, path) -> None:
    labels = ["Accuracy", "Precision", "Recall", "F1"]
    lr_vals = [lr["accuracy"], lr["precision_phishing"], lr["recall_phishing"], lr["f1_phishing"]]
    rf_vals = [rf["accuracy"], rf["precision_phishing"], rf["recall_phishing"], rf["f1_phishing"]]

    x = np.arange(len(labels))
    width = 0.34
    fig, ax = plt.subplots(figsize=(7, 4), dpi=150, facecolor="#090909")
    ax.set_facecolor("#121212")
    ax.bar(x - width / 2, lr_vals, width, label="Logistic Regression", color="#C6FF00")
    ax.bar(x + width / 2, rf_vals, width, label="Random Forest", color="#FFB547")
    ax.set_ylim(0.85, 1.01)
    ax.set_xticks(x, labels, color="#F2F2EE")
    ax.tick_params(axis="y", colors="#B8B8B8")
    for spine in ax.spines.values():
        spine.set_color("#2e2e2c")
    ax.grid(axis="y", color="#262624", linestyle="--", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_title("Held-out phishing class comparison (v2)", color="#F2F2EE", fontsize=12)
    ax.legend(facecolor="#171717", edgecolor="#2e2e2c", labelcolor="#F2F2EE")
    fig.tight_layout()
    fig.savefig(path, facecolor="#090909")
    plt.close(fig)


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    df, dataset_report = load_clean_dataset()
    train, test = stratified_split(df)
    y_train, y_test = train["label"].to_numpy(), test["label"].to_numpy()

    baseline = DummyClassifier(strategy="most_frequent", random_state=SEED)
    baseline.fit(np.zeros(len(y_train)), y_train)
    baseline_metrics = compute_metrics(y_test, baseline.predict(np.zeros(len(y_test))))

    # Evaluate existing v1 Logistic Regression on the identical split.
    lr_path = ARTIFACTS / MODEL_VERSION
    if not lr_path.exists():
        raise SystemExit(f"Run python ml/scripts/train.py first to build {MODEL_VERSION}")
    lr_payload = joblib.load(lr_path)
    lr_metrics = compute_metrics(y_test, lr_payload["pipeline"].predict(test["text"]))

    rf_model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=3,
            max_df=0.95,
            max_features=20_000,
            sublinear_tf=True,
            strip_accents="unicode",
        )),
        ("clf", RandomForestClassifier(
            n_estimators=180,
            max_depth=45,
            min_samples_leaf=2,
            random_state=SEED,
            n_jobs=-1,
        )),
    ])
    rf_model.fit(train["text"], y_train)
    rf_metrics = compute_metrics(y_test, rf_model.predict(test["text"]))

    trained_at = datetime.now(timezone.utc).isoformat()
    rf_payload = {
        "pipeline": rf_model,
        "version": "v2",
        "model_type": "TfidfVectorizer + RandomForestClassifier",
        "seed": SEED,
        "test_size": TEST_SIZE,
        "classes": {0: "legitimate", 1: "phishing"},
        "trained_at": trained_at,
        "dataset": dataset_report,
        "test_metrics": rf_metrics,
    }
    joblib.dump(rf_payload, ARTIFACTS / RF_MODEL_VERSION, compress=3)

    report = {
        "dataset": dataset_report,
        "split": {"train_rows": int(len(train)), "test_rows": int(len(test)), "seed": SEED},
        "baseline_majority_class": baseline_metrics,
        "logistic_regression": lr_metrics,
        "random_forest": rf_metrics,
        "artifacts": {"logistic_regression": MODEL_VERSION, "random_forest": RF_MODEL_VERSION},
        "trained_at": trained_at,
    }
    (ARTIFACTS / "metrics_v2.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    plot_comparison(lr_metrics, rf_metrics, ARTIFACTS / "model_comparison_v2.png")
    print(f"Saved {ARTIFACTS / RF_MODEL_VERSION}")
    print(json.dumps({"logistic_regression": lr_metrics, "random_forest": rf_metrics}, indent=2))


if __name__ == "__main__":
    main()
