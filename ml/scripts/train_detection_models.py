"""Train the bundled detection-lab models for URL, network-flow and malware tasks.

These are the same three scikit-learn pipelines the backend trains from an
uploaded dataset, fitted offline on documented public datasets:

- malicious_url: TF-IDF + Logistic Regression on labelled URL text
- network_flow: median imputation + scaling + Random Forest on NSL-KDD
- malware_static: median imputation + scaling + Logistic Regression on static PE features

Outputs:
- ml/artifacts/url_model_v1.joblib
- ml/artifacts/network_model_v1.joblib
- ml/artifacts/malware_model_v1.joblib
- ml/artifacts/metrics_url_v1.json
- ml/artifacts/metrics_network_v1.json
- ml/artifacts/metrics_malware_v1.json

Raw data must exist in ml/data/ (run fetch_detection_datasets.py first).
Usage: python ml/scripts/train_detection_models.py
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
ARTIFACTS = ROOT / "artifacts"
SEED = 42

URL_SAMPLE_PER_CLASS = 60_000
URL_MAX_FEATURES = 30_000

NSL_KDD_COLUMNS = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes",
    "land", "wrong_fragment", "urgent", "hot", "num_failed_logins", "logged_in",
    "num_compromised", "root_shell", "su_root_attempt", "num_root",
    "num_file_creations", "num_shells", "num_access_files", "num_outbound_cmds",
    "is_host_login", "is_guest_login", "count", "srv_count", "serror_rate",
    "srv_serror_rate", "rerror_rate", "srv_rerror_rate", "same_srv_rate",
    "diff_srv_rate", "srv_diff_host_rate", "dst_host_count",
    "dst_host_srv_count", "dst_host_same_srv_rate", "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate", "dst_host_srv_serror_rate", "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate", "label", "difficulty",
]
NSL_KDD_STRING_COLUMNS = {"protocol_type", "service", "flag"}
NSL_KDD_FEATURES = [
    c for c in NSL_KDD_COLUMNS if c not in {"label", "difficulty"} and c not in NSL_KDD_STRING_COLUMNS
]

NSL_KDD_CATEGORIES = {
    **{name: "DoS" for name in (
        "back", "land", "neptune", "pod", "smurf", "teardrop",
        "apache2", "udpstorm", "processtable", "mailbomb",
    )},
    **{name: "PortScan" for name in ("ipsweep", "nmap", "portsweep", "satan", "mscan", "saint")},
    **{name: "RemoteAccess" for name in (
        "ftp_write", "guess_passwd", "imap", "multihop", "phf", "spy",
        "warezclient", "warezmaster", "snmpguess", "snmpgetattack",
        "httptunnel", "sendmail", "named", "worm", "xlock", "xsnoop",
    )},
    **{name: "PrivilegeEscalation" for name in (
        "buffer_overflow", "loadmodule", "perl", "rootkit", "sqlattack", "xterm", "ps",
    )},
}

MALWARE_LABEL = "Malicious"
MALWARE_DROP_COLUMNS = {"File", MALWARE_LABEL}


def _metrics(pipeline, X_test, y_test, labels: list[str], positive: str | None) -> dict:
    y_pred = pipeline.predict(X_test)
    metrics: dict = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "labels": labels,
        "positive_label": positive,
    }
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    metrics["confusion_matrix"] = [[int(v) for v in row] for row in cm]
    total_support = int(cm.sum()) or 1
    per_class = {}
    weighted_p = weighted_r = weighted_f = 0.0
    for idx, label in enumerate(labels):
        tp = int(cm[idx][idx])
        fp = int(cm[:, idx].sum()) - tp
        fn = int(cm[idx, :].sum()) - tp
        support = int(cm[idx, :].sum())
        p = tp / (tp + fp) if (tp + fp) else 0.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f = 2 * p * r / (p + r) if (p + r) else 0.0
        per_class[label] = {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f, 4),
            "support": support,
        }
        weighted_p += p * support
        weighted_r += r * support
        weighted_f += f * support
    metrics["per_class"] = per_class
    metrics["precision"] = round(weighted_p / total_support, 4)
    metrics["recall"] = round(weighted_r / total_support, 4)
    metrics["f1"] = round(weighted_f / total_support, 4)

    if len(labels) == 2 and positive is not None:
        pos_idx = labels.index(positive)
        tp = int(cm[pos_idx][pos_idx])
        fn = int(sum(cm[pos_idx]) - tp)
        fp = int(sum(cm[r][pos_idx] for r in range(len(labels)) if r != pos_idx))
        tn = int(sum(sum(row) for row in cm) - tp - fn - fp)
        metrics["precision_positive"] = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
        metrics["recall_positive"] = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
        metrics["f1_positive"] = round(
            2 * metrics["precision_positive"] * metrics["recall_positive"]
            / max(1e-9, metrics["precision_positive"] + metrics["recall_positive"]),
            4,
        )
        metrics["false_positive_rate"] = round(fp / (fp + tn), 4) if (fp + tn) else 0.0
        metrics["false_negative_rate"] = round(fn / (fn + tp), 4) if (fn + tp) else 0.0
        try:
            if hasattr(pipeline, "predict_proba"):
                classes = list(pipeline.classes_)
                proba = pipeline.predict_proba(X_test)
                binary_truth = [1 if v == positive else 0 for v in y_test]
                if len(set(binary_truth)) == 2:
                    metrics["roc_auc"] = round(
                        float(roc_auc_score(binary_truth, proba[:, classes.index(positive)])), 4
                    )
        except Exception:  # noqa: BLE001 - metric is optional
            pass
    return metrics


def _tabular_stats(X_train: np.ndarray, features: list[str]) -> dict:
    stats: dict[str, dict] = {}
    for idx, col in enumerate(features):
        column = X_train[:, idx]
        finite = column[np.isfinite(column)]
        if finite.size == 0:
            continue
        stats[col] = {
            "mean": round(float(np.mean(finite)), 6),
            "std": round(float(np.std(finite)), 6),
            "min": round(float(np.min(finite)), 6),
            "max": round(float(np.max(finite)), 6),
        }
    return stats


def _save(task: str, algorithm: str, name: str, artifact: str, report: str, payload: dict, metrics: dict) -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    payload["metrics"] = metrics
    artifact_path = ARTIFACTS / artifact
    joblib.dump(payload, artifact_path, compress=3)
    report_payload = {
        "task": task,
        "algorithm": algorithm,
        "artifact": artifact,
        "dataset": payload.get("dataset", {}),
        "split": payload.get("split", {}),
        "feature_schema": payload["feature_schema"],
        "metrics": metrics,
        "trained_at": payload["trained_at"],
    }
    (ARTIFACTS / report).write_text(json.dumps(report_payload, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {artifact_path} ({artifact_path.stat().st_size} bytes)")
    print(json.dumps({
        "task": task,
        "accuracy": metrics["accuracy"],
        "precision": metrics["precision"],
        "recall": metrics["recall"],
        "f1": metrics["f1"],
        "positive_recall": metrics.get("recall_positive"),
        "labels": metrics["labels"],
    }, indent=2))


def train_url_model() -> None:
    path = DATA / "urls.json"
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run python ml/scripts/fetch_detection_datasets.py")
    records = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    seen: set[str] = set()
    for record in records:
        text = " ".join(str(record.get("text", "")).split())
        label = str(record.get("label", "")).strip()
        if len(text) < 4 or label not in {"0", "1"}:
            continue
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append((text, "malicious" if label == "1" else "benign"))
    raw_rows = len(records)
    clean_rows = len(rows)

    frame = pd.DataFrame(rows, columns=["text", "label"])
    sampled = (
        frame.groupby("label", group_keys=False)
        .sample(n=min(URL_SAMPLE_PER_CLASS, int(frame["label"].value_counts().min())), random_state=SEED)
        .sample(frac=1.0, random_state=SEED)
        .reset_index(drop=True)
    )
    X = sampled["text"].tolist()
    y = sampled["label"].tolist()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_test, y_test, test_size=0.5, random_state=SEED, stratify=y_test
    )
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=3,
            max_df=0.95,
            max_features=URL_MAX_FEATURES,
            sublinear_tf=True,
            strip_accents="unicode",
        )),
        ("clf", LogisticRegression(max_iter=2000, C=1.0, random_state=SEED)),
    ])
    pipeline.fit(X_train, y_train)
    labels = sorted(set(y))
    metrics = _metrics(pipeline, X_test, y_test, labels, "malicious")
    metrics["train_rows"] = len(y_train)
    metrics["validation_rows"] = len(y_val)
    metrics["test_rows"] = len(y_test)

    lengths = [len(t) for t in X_train]
    vectorizer = pipeline.named_steps["tfidf"]
    schema = {
        "task": "malicious_url",
        "kind": "text",
        "text_column": "text",
        "feature_columns": [],
        "label_column": "label",
        "labels": labels,
        "positive_label": "malicious",
        "class_map": {"0": "benign", "1": "malicious"},
        "dataset_name": "urls.json",
        "training_stats": {},
        "text_stats": {
            "mean_length": round(float(np.mean(lengths)), 2),
            "p95_length": round(float(np.percentile(lengths, 95)), 2),
            "vocabulary_size": len(getattr(vectorizer, "vocabulary_", {}) or {}),
            "positive_rate": round(sum(1 for v in y_train if v == "malicious") / len(y_train), 4),
            "train_rows": len(y_train),
        },
    }
    payload = {
        "pipeline": pipeline,
        "task": "malicious_url",
        "algorithm": "logistic_regression",
        "version": 1,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": "ealvaradob/phishing-dataset urls.json",
            "source_url": "https://huggingface.co/datasets/ealvaradob/phishing-dataset",
            "license": "Apache-2.0",
            "raw_rows": raw_rows,
            "clean_rows": clean_rows,
            "sampled_rows": len(sampled),
            "sample_per_class": URL_SAMPLE_PER_CLASS,
            "seed": SEED,
        },
        "split": {"train_rows": len(y_train), "validation_rows": len(y_val), "test_rows": len(y_test), "seed": SEED},
        "feature_schema": schema,
    }
    _save("malicious_url", "logistic_regression", "url_model_v1", "url_model_v1.joblib", "metrics_url_v1.json", payload, metrics)


def _load_nsl_kdd(path: Path) -> tuple[np.ndarray, list[str], list[str]]:
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run python ml/scripts/fetch_detection_datasets.py")
    features: list[list[float]] = []
    labels: list[str] = []
    with path.open(newline="", encoding="utf-8", errors="replace") as fh:
        reader = csv.reader(fh)
        for row in reader:
            if len(row) != len(NSL_KDD_COLUMNS):
                continue
            index = {name: i for i, name in enumerate(NSL_KDD_COLUMNS)}
            values: list[float] = []
            for name in NSL_KDD_FEATURES:
                try:
                    values.append(float(row[index[name]].strip()))
                except ValueError:
                    values.append(float("nan"))
            raw_label = row[index["label"]].strip().lower()
            if raw_label == "normal":
                label = "benign"
            else:
                label = NSL_KDD_CATEGORIES.get(raw_label, "RemoteAccess")
            features.append(values)
            labels.append(label)
    return np.array(features, dtype=float), labels, NSL_KDD_FEATURES


def _combined_nsl_kdd() -> tuple[np.ndarray, list[str], list[str], int, int]:
    """Pool the labelled NSL-KDD train and test files into one labelled corpus.

    KDDTrain+ does not contain some attack types that only appear in KDDTest+
    (for example several RemoteAccess and PrivilegeEscalation attacks). Pooling
    both labelled files and making a fresh stratified split puts every attack
    group in training and in the held-out test split.
    """
    X_train_file, y_train_file, features = _load_nsl_kdd(DATA / "NSL_KDD" / "KDDTrain+.txt")
    X_test_file, y_test_file, _ = _load_nsl_kdd(DATA / "NSL_KDD" / "KDDTest+.txt")
    X = np.vstack([X_train_file, X_test_file])
    y = y_train_file + y_test_file
    return X, y, features, len(y_train_file), len(y_test_file)


def train_network_model() -> None:
    X, y, features, train_file_rows, test_file_rows = _combined_nsl_kdd()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_test, y_test, test_size=0.5, random_state=SEED, stratify=y_test
    )
    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", RandomForestClassifier(
            n_estimators=80,
            max_depth=28,
            min_samples_leaf=2,
            random_state=SEED,
            n_jobs=1,
            class_weight="balanced_subsample",
        )),
    ])
    pipeline.fit(X_train, y_train)
    labels = sorted(set(y))
    metrics = _metrics(pipeline, X_test, y_test, labels, None)
    metrics["train_rows"] = len(y_train)
    metrics["validation_rows"] = len(y_val)
    metrics["test_rows"] = len(y_test)
    metrics["note"] = (
        "Held-out metrics use a fresh stratified split of the combined labelled NSL-KDD records "
        "(KDDTrain+ and KDDTest+ pooled and mapped into five label groups). Every attack group "
        "appears in training and test. Scores are not comparable to papers that keep KDDTest+ fully held out."
    )
    schema = {
        "task": "network_flow",
        "kind": "tabular",
        "text_column": None,
        "feature_columns": features,
        "label_column": "label",
        "labels": labels,
        "positive_label": None,
        "dataset_name": "NSL-KDD combined (KDDTrain+ + KDDTest+)",
        "training_stats": _tabular_stats(X_train, features),
        "text_stats": {},
    }
    payload = {
        "pipeline": pipeline,
        "task": "network_flow",
        "algorithm": "random_forest",
        "version": 1,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": "NSL-KDD combined labelled records (KDDTrain+ + KDDTest+)",
            "source_url": "https://www.unb.ca/cic/datasets/nsl.html",
            "mirror_url": "https://github.com/defcom17/NSL_KDD",
            "raw_rows": len(y),
            "train_file_rows": train_file_rows,
            "test_file_rows": test_file_rows,
            "note": (
                "KDDTrain+ and KDDTest+ are pooled, grouped into five labels, and re-split "
                "80/10/10 with seed 42 so attack types that only appeared in KDDTest+ are present in training."
            ),
            "label_mapping": "normal->benign; DoS, probe, remote-to-local and user-to-root attack names grouped into DoS, PortScan, RemoteAccess and PrivilegeEscalation",
            "seed": SEED,
        },
        "split": {
            "train_rows": len(y_train),
            "validation_rows": len(y_val),
            "test_rows": len(y_test),
            "seed": SEED,
        },
        "feature_schema": schema,
    }
    _save("network_flow", "random_forest", "network_model_v1", "network_model_v1.joblib", "metrics_network_v1.json", payload, metrics)


def train_malware_model() -> None:
    path = DATA / "Malware_and_benign_recognition.csv"
    if not path.exists():
        raise SystemExit(f"Missing {path}. Run python ml/scripts/fetch_detection_datasets.py")
    frame = pd.read_csv(path)
    if MALWARE_LABEL not in frame.columns:
        raise SystemExit(f"Malware dataset is missing the '{MALWARE_LABEL}' label column")
    features = [c for c in frame.columns if c not in MALWARE_DROP_COLUMNS]
    labels = ["benign", "malware"]
    X = frame[features].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    y = [
        "malware" if str(v).strip() in {"1", "1.0", "true", "True"} else "benign"
        for v in frame[MALWARE_LABEL]
    ]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=SEED, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_test, y_test, test_size=0.5, random_state=SEED, stratify=y_test
    )
    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=2000, random_state=SEED)),
    ])
    pipeline.fit(X_train, y_train)
    metrics = _metrics(pipeline, X_test, y_test, labels, "malware")
    metrics["train_rows"] = len(y_train)
    metrics["validation_rows"] = len(y_val)
    metrics["test_rows"] = len(y_test)
    schema = {
        "task": "malware_static",
        "kind": "tabular",
        "text_column": None,
        "feature_columns": features,
        "label_column": MALWARE_LABEL,
        "labels": labels,
        "positive_label": "malware",
        "dataset_name": "Malware_and_benign_recognition.csv",
        "training_stats": _tabular_stats(X_train, features),
        "text_stats": {},
    }
    payload = {
        "pipeline": pipeline,
        "task": "malware_static",
        "algorithm": "logistic_regression",
        "version": 1,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": "Malware and benign recognition (static PE features)",
            "source_url": "https://huggingface.co/datasets/jason1966/aashishzzz_malware-detection-dataset-with-new-malware-info",
            "original_url": "https://www.kaggle.com/datasets/aashishzzz/malware-detection-dataset-with-new-malware-info",
            "license": "CC0-1.0 (as stated on the original Kaggle dataset page)",
            "raw_rows": int(len(frame)),
            "feature_columns": len(features),
            "label_mapping": "0->benign, 1->malware",
            "seed": SEED,
        },
        "split": {"train_rows": len(y_train), "validation_rows": len(y_val), "test_rows": len(y_test), "seed": SEED},
        "feature_schema": schema,
    }
    _save("malware_static", "logistic_regression", "malware_model_v1", "malware_model_v1.joblib", "metrics_malware_v1.json", payload, metrics)


def main() -> None:
    train_url_model()
    train_network_model()
    train_malware_model()


if __name__ == "__main__":
    main()
