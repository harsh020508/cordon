"""Task-specific ML training, evaluation, versioning and prediction.

Pipelines are trained locally from administrator-uploaded datasets. A newly
trained model version is never activated automatically: an administrator must
approve it first, and activation/rollback are recorded in the audit log.
"""

from __future__ import annotations

import gzip
import json
import threading
import uuid
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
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
from sklearn.tree import DecisionTreeClassifier
from sklearn.feature_extraction.text import TfidfVectorizer

from app.config import settings
from app.dataset_service import (
    BENIGN_HINTS,
    POSITIVE_HINTS,
    TASK_PROFILES,
    TEXT_TASKS,
    parse_rows,
    validate_dataset,
)
from app.models import Dataset, MLModelVersion, ModelTrainingRun, utcnow

ALGORITHMS = {
    "logistic_regression": "Logistic Regression",
    "random_forest": "Random Forest",
    "decision_tree": "Decision Tree",
    "gradient_boosting": "Gradient Boosting",
}


def _classifier(algorithm: str, seed: int = 42):
    if algorithm == "logistic_regression":
        return LogisticRegression(max_iter=2000, random_state=seed)
    if algorithm == "random_forest":
        return RandomForestClassifier(n_estimators=200, random_state=seed, n_jobs=1)
    if algorithm == "decision_tree":
        return DecisionTreeClassifier(max_depth=12, random_state=seed)
    if algorithm == "gradient_boosting":
        return GradientBoostingClassifier(random_state=seed)
    raise ValueError(f"Unsupported algorithm: {algorithm}")


def _load_rows(dataset: Dataset) -> tuple[list[dict], list[str]]:
    path = Path(dataset.storage_path)
    if not path.exists():
        raise ValueError("Dataset file is missing from storage.")
    return parse_rows(path.read_bytes(), dataset.format)


def _positive_label(task: str, classes: list[str]) -> str | None:
    if len(classes) != 2:
        return None
    hints = POSITIVE_HINTS.get(task, ("malicious", "phishing", "1", "attack"))
    lowered = {c.lower(): c for c in classes}
    for hint in hints:
        for low, original in lowered.items():
            if hint == low or hint in low:
                if low in BENIGN_HINTS and hint not in ("0", "1"):
                    continue
                return original
    for c in classes:
        if c.lower() not in BENIGN_HINTS:
            return c
    return classes[1]


def _build_xy(task: str, validation: dict, rows: list[dict]):
    label_col = validation["label_column"]
    y = [str(r.get(label_col, "")).strip() for r in rows]
    if task in TEXT_TASKS:
        text_col = validation["text_column"]
        X = [str(r.get(text_col, "")) for r in rows]
        return X, y
    features = validation["feature_columns"]
    matrix: list[list[float]] = []
    for r in rows:
        row_vals: list[float] = []
        for col in features:
            raw = r.get(col)
            try:
                row_vals.append(float(str(raw).strip()))
            except (TypeError, ValueError):
                row_vals.append(np.nan)
        matrix.append(row_vals)
    return np.array(matrix, dtype=float), y


def _evaluate(pipeline, X_test, y_test, labels: list[str], positive: str | None) -> dict:
    y_pred = pipeline.predict(X_test)
    metrics: dict = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "labels": labels,
        "positive_label": positive,
    }
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    metrics["confusion_matrix"] = [[int(v) for v in row] for row in cm]
    metrics["precision"] = 0.0
    metrics["recall"] = 0.0
    metrics["f1"] = 0.0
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
            / max(1e-9, metrics["precision_positive"] + metrics["recall_positive"]), 4
        )
        metrics["false_positive_rate"] = round(fp / (fp + tn), 4) if (fp + tn) else 0.0
        metrics["false_negative_rate"] = round(fn / (fn + tp), 4) if (fn + tp) else 0.0
        try:
            if hasattr(pipeline, "predict_proba"):
                classes = list(pipeline.classes_)
                proba = pipeline.predict_proba(X_test)
                class_idx = classes.index(positive)
                binary_truth = [1 if v == positive else 0 for v in y_test]
                if len(set(binary_truth)) == 2:
                    metrics["roc_auc"] = round(float(roc_auc_score(binary_truth, proba[:, class_idx])), 4)
        except Exception:  # noqa: BLE001 - metric is optional
            pass
    return metrics


_TRAIN_LOCK = threading.Lock()


def execute_training(
    db,
    run: ModelTrainingRun,
    dataset: Dataset,
    task: str,
    algorithm: str,
    test_size: float,
    actor_id: str | None,
) -> MLModelVersion | None:
    # Serialise training inside this process so version numbers stay unique and
    # a synchronous request cannot run at the same time as the queue worker.
    with _TRAIN_LOCK:
        return _execute_training(db, run, dataset, task, algorithm, test_size, actor_id)


def _execute_training(
    db,
    run: ModelTrainingRun,
    dataset: Dataset,
    task: str,
    algorithm: str,
    test_size: float,
    actor_id: str | None,
) -> MLModelVersion | None:
    try:
        if task != dataset.task:
            raise ValueError(
                f"Dataset was uploaded for task '{dataset.task}' and cannot train task '{task}'."
            )
        if dataset.status == "archived":
            raise ValueError("Archived datasets cannot be used for training.")
        rows, columns = _load_rows(dataset)
        validation = validate_dataset(task, rows, columns)
        if not validation["valid"]:
            raise ValueError("Dataset validation failed: " + "; ".join(validation["errors"]))
        if not rows:
            raise ValueError("Dataset has no rows.")
        X, y = _build_xy(task, validation, rows)
        labels = sorted(set(y))
        if len(labels) < 2:
            raise ValueError("Dataset needs at least two classes.")
        min_count = min(y.count(label) for label in labels)
        stratify = y if min_count >= 2 else None
        if task in TEXT_TASKS:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42, stratify=stratify
            )
            X_val, X_test, y_val, y_test = train_test_split(
                X_test, y_test, test_size=0.5, random_state=42,
                stratify=y_test if (y_test.count(labels[0]) >= 2 and min(y_test.count(l) for l in set(y_test)) >= 2) else None,
            )
            pipeline = Pipeline([
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=20000, sublinear_tf=True)),
                ("clf", _classifier(algorithm)),
            ])
        else:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=42, stratify=stratify
            )
            X_val, X_test, y_val, y_test = train_test_split(
                X_test, y_test, test_size=0.5, random_state=42,
                stratify=y_test if (min(y_test.count(l) for l in set(y_test)) >= 2) else None,
            )
            pipeline = Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", _classifier(algorithm)),
            ])
        pipeline.fit(X_train, y_train)
        positive = _positive_label(task, labels)
        metrics = _evaluate(pipeline, X_test, y_test, labels, positive)
        metrics["train_rows"] = len(y_train)
        metrics["validation_rows"] = len(y_val)
        metrics["test_rows"] = len(y_test)

        version_number = (
            db.query(MLModelVersion).filter(MLModelVersion.task == task).count() + 1
        )
        version_id = str(uuid.uuid4())
        version_dir: Path = settings.model_versions_dir
        version_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = version_dir / f"{version_id}.joblib"
        feature_schema = {
            "task": task,
            "kind": "text" if task in TEXT_TASKS else "tabular",
            "text_column": validation.get("text_column"),
            "feature_columns": validation.get("feature_columns", []),
            "label_column": validation.get("label_column"),
            "labels": labels,
            "positive_label": positive,
            "dataset_name": dataset.name,
            "training_stats": {},
        }
        if task not in TEXT_TASKS:
            # Store baseline feature statistics from the training split so inference
            # can raise real mean-shift / out-of-range warnings (basic drift signal).
            train_matrix = np.asarray(X_train, dtype=float)
            stats: dict[str, dict] = {}
            for idx, col in enumerate(validation.get("feature_columns", [])):
                column = train_matrix[:, idx]
                finite = column[np.isfinite(column)]
                if finite.size == 0:
                    continue
                mean = float(np.mean(finite))
                std = float(np.std(finite))
                stats[col] = {
                    "mean": round(mean, 6),
                    "std": round(std, 6),
                    "min": round(float(np.min(finite)), 6),
                    "max": round(float(np.max(finite)), 6),
                }
            feature_schema["training_stats"] = stats
        else:
            train_texts = [str(t) for t in X_train]
            lengths = [len(t) for t in train_texts]
            vectorizer = pipeline.named_steps.get("tfidf")
            vocab_size = len(getattr(vectorizer, "vocabulary_", {}) or {})
            positive_rate = None
            if positive is not None and len(y_train):
                positive_rate = round(
                    sum(1 for label in y_train if label == positive) / len(y_train), 4
                )
            feature_schema["text_stats"] = {
                "mean_length": round(float(np.mean(lengths)), 2) if lengths else 0.0,
                "p95_length": round(float(np.percentile(lengths, 95)), 2) if lengths else 0.0,
                "vocabulary_size": vocab_size,
                "positive_rate": positive_rate,
                "train_rows": len(y_train),
            }
        payload = {
            "pipeline": pipeline,
            "task": task,
            "algorithm": algorithm,
            "version": version_number,
            "trained_at": datetime.utcnow().isoformat(),
            "dataset_id": dataset.id,
            "feature_schema": feature_schema,
            "metrics": metrics,
        }
        joblib.dump(payload, artifact_path)

        version = MLModelVersion(
            id=version_id,
            name=f"{task}-{algorithm}-v{version_number}",
            task=task,
            algorithm=algorithm,
            version=version_number,
            dataset_id=dataset.id,
            training_run_id=run.id,
            artifact_path=str(artifact_path),
            metrics_json=json.dumps(metrics),
            params_json=run.params_json,
            feature_schema_json=json.dumps(feature_schema),
            status="trained",
            is_active=False,
            created_by=actor_id,
        )
        db.add(version)
        db.flush()
        run.status = "completed"
        run.metrics_json = json.dumps(metrics)
        run.model_version_id = version.id
        run.completed_at = utcnow()
        db.commit()
        return version
    except Exception as exc:  # noqa: BLE001 - stored as run error
        run.status = "failed"
        run.error = str(exc)[:2000]
        run.completed_at = utcnow()
        try:
            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
            stored = db.get(ModelTrainingRun, run.id)
            if stored is not None:
                stored.status = "failed"
                stored.error = str(exc)[:2000]
                stored.completed_at = utcnow()
                db.commit()
        return None


def train_model(
    db,
    dataset: Dataset,
    task: str,
    algorithm: str,
    test_size: float,
    actor_id: str | None,
) -> tuple[ModelTrainingRun, MLModelVersion | None]:
    # End any read transaction before waiting for the lock so SQLite does not
    # hold a read lock while another thread commits its training result.
    db.commit()
    with _TRAIN_LOCK:
        run = ModelTrainingRun(
            task=task,
            dataset_id=dataset.id,
            algorithm=algorithm,
            status="running",
            params_json=json.dumps({"test_size": test_size, "seed": 42}),
            created_by=actor_id,
            started_at=utcnow(),
        )
        db.add(run)
        # Commit the running row before fitting: other requests see that a
        # training run is active, and SQLite releases its write lock.
        db.commit()
        db.refresh(run)
        run_id = run.id
        version = _execute_training(db, run, dataset, task, algorithm, test_size, actor_id)
        stored = db.get(ModelTrainingRun, run_id) or run
        return stored, version


BUNDLED_TASK = "phishing_text"
BUNDLED_VERSION_ID = "bundled-phishing-v1"
BUNDLED_SPECS = (
    {
        "task": "phishing_text",
        "version_id": "bundled-phishing-v1",
        "artifact_setting": "model_artifact",
        "algorithm": "logistic_regression",
    },
    {
        "task": "malicious_url",
        "version_id": "bundled-malicious-url-v1",
        "artifact_setting": "url_model_artifact",
        "algorithm": "logistic_regression",
    },
    {
        "task": "network_flow",
        "version_id": "bundled-network-flow-v1",
        "artifact_setting": "network_model_artifact",
        "algorithm": "random_forest",
    },
    {
        "task": "malware_static",
        "version_id": "bundled-malware-static-v1",
        "artifact_setting": "malware_model_artifact",
        "algorithm": "logistic_regression",
    },
)

BUNDLED_DATASETS = (
    {
        "id": "bundled-dataset-phishing-text",
        "task": "phishing_text",
        "name": "Bundled phishing email dataset",
        "archive": "phishing_text.csv.gz",
        "stored": "bundled_phishing_text.csv",
    },
    {
        "id": "bundled-dataset-malicious-url",
        "task": "malicious_url",
        "name": "Bundled labelled URL dataset",
        "archive": "malicious_url.csv.gz",
        "stored": "bundled_malicious_url.csv",
    },
    {
        "id": "bundled-dataset-network-flow",
        "task": "network_flow",
        "name": "Bundled NSL-KDD network flow dataset",
        "archive": "network_flow.csv.gz",
        "stored": "bundled_network_flow.csv",
    },
    {
        "id": "bundled-dataset-malware-static",
        "task": "malware_static",
        "name": "Bundled static PE malware dataset",
        "archive": "malware_static.csv.gz",
        "stored": "bundled_malware_static.csv",
    },
)


def _bundled_metrics(payload: dict) -> dict:
    """Read held-out metrics for the committed threat-analyser artifact."""
    report = {}
    try:
        if settings.metrics_report.exists():
            report = json.loads(settings.metrics_report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        report = {}
    source = report.get("logistic_regression") or payload.get("test_metrics") or {}
    per_class = source.get("per_class") or {}
    labels = ["legitimate", "phishing"]
    cm = source.get("confusion_matrix") or [[0, 0], [0, 0]]
    supports = [float((per_class.get(label) or {}).get("support", 0) or 0) for label in labels]
    total_support = sum(supports) or 1.0
    weighted = {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    for label, support in zip(labels, supports):
        cls = per_class.get(label) or {}
        for key in weighted:
            weighted[key] += float(cls.get(key, 0.0) or 0.0) * support
    split = report.get("split") or {}
    pos_idx = 1
    tp = int(cm[pos_idx][pos_idx])
    fn = int(sum(cm[pos_idx]) - tp)
    fp = int(sum(cm[row][pos_idx] for row in range(len(cm)) if row != pos_idx))
    tn = int(sum(sum(row) for row in cm) - tp - fn - fp)
    return {
        "accuracy": source.get("accuracy"),
        "precision": round(weighted["precision"] / total_support, 4),
        "recall": round(weighted["recall"] / total_support, 4),
        "f1": round(weighted["f1"] / total_support, 4),
        "precision_positive": source.get("precision_phishing"),
        "recall_positive": source.get("recall_phishing"),
        "f1_positive": source.get("f1_phishing"),
        "false_positive_rate": round(fp / (fp + tn), 4) if (fp + tn) else 0.0,
        "false_negative_rate": round(fn / (fn + tp), 4) if (fn + tp) else 0.0,
        "confusion_matrix": cm,
        "labels": labels,
        "positive_label": "phishing",
        "per_class": per_class,
        "train_rows": int(split.get("train_rows", 0) or 0),
        "validation_rows": 0,
        "test_rows": int(split.get("test_rows", 0) or 0),
        "note": "Held-out metrics from the committed threat-analyser training run.",
    }


def _bundled_phishing_version(payload: dict, artifact: Path, now) -> MLModelVersion:
    """Build the registry row for the committed Threat analyser artifact."""
    text_stats: dict = {}
    try:
        stats_path = Path(artifact).parent / "phishing_text_stats.json"
        if stats_path.exists():
            loaded = json.loads(stats_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                text_stats = loaded
    except (OSError, json.JSONDecodeError):
        text_stats = {}
    schema = {
        "task": BUNDLED_TASK,
        "kind": "text",
        "text_column": "text",
        "feature_columns": [],
        "label_column": "label",
        "labels": ["legitimate", "phishing"],
        "positive_label": "phishing",
        "class_map": {"0": "legitimate", "1": "phishing"},
        "dataset_name": "Phishing_Email.csv",
        "training_stats": {},
        "text_stats": text_stats,
    }
    return MLModelVersion(
        id=BUNDLED_VERSION_ID,
        name="phishing_text-logistic_regression-v1",
        task=BUNDLED_TASK,
        algorithm="logistic_regression",
        version=1,
        artifact_path=str(artifact.resolve()),
        metrics_json=json.dumps(_bundled_metrics(payload)),
        params_json=json.dumps({"test_size": 0.2, "seed": 42, "bundled": True}),
        feature_schema_json=json.dumps(schema),
        status="active",
        is_active=True,
        approved_at=now,
        activated_at=now,
        created_at=now,
    )


def _bundled_dataset_bytes(spec: dict) -> bytes | None:
    archive = Path(settings.bundled_datasets_dir) / spec["archive"]
    if not archive.exists():
        return None
    try:
        return gzip.decompress(archive.read_bytes())
    except (OSError, gzip.BadGzipFile):
        return None


def ensure_bundled_datasets(db) -> int:
    """Create bundled real datasets so bundled models can be retrained in-app.

    The compressed files under ml/bundled_datasets/ are extracted to the
    configured dataset storage directory and registered as normal validated
    Dataset rows. Existing rows are kept as they are; only a missing extracted
    file is restored (for example after an ephemeral-storage restart).
    """
    created = 0
    storage_dir = Path(settings.dataset_storage_dir)
    for spec in BUNDLED_DATASETS:
        row = db.get(Dataset, spec["id"])
        target = storage_dir / spec["stored"]
        if row is not None:
            if not target.exists():
                raw = _bundled_dataset_bytes(spec)
                if raw is not None:
                    storage_dir.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
            continue
        raw = _bundled_dataset_bytes(spec)
        if raw is None:
            continue
        storage_dir.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        try:
            rows, columns = parse_rows(raw, "csv")
        except ValueError:
            continue
        validation = validate_dataset(spec["task"], rows, columns)
        db.add(Dataset(
            id=spec["id"],
            name=spec["name"],
            filename=spec["stored"],
            format="csv",
            task=spec["task"],
            size_bytes=len(raw),
            row_count=len(rows),
            column_count=len(columns),
            columns_json=json.dumps(columns),
            preview_json=json.dumps(rows[:8]),
            validation_json=json.dumps(validation),
            status="validated" if validation["valid"] else "invalid",
            storage_path=str(target.resolve()),
            uploaded_by=None,
            created_at=utcnow(),
        ))
        created += 1
    if created:
        db.commit()
    return created


def ensure_bundled_models(db) -> int:
    """Register the committed detection-lab artifacts when a task has no version.

    One real, locally trained model and one real bundled dataset are registered
    for each of the four detection tasks: phishing_text (the Threat analyser
    model), malicious_url, network_flow and malware_static. Registration is
    skipped when a task already has any registry version, so administrator
    deactivation or replacement is not overwritten on restart. Existing
    bundled version rows without a dataset link get the bundled dataset so
    in-app retraining works after upgrade.
    """
    ensure_bundled_datasets(db)
    dataset_ids = {
        spec["task"]: spec["id"]
        for spec in BUNDLED_DATASETS
        if db.get(Dataset, spec["id"]) is not None
    }
    created = 0
    changed = False
    now = utcnow()
    for spec in BUNDLED_SPECS:
        task = spec["task"]
        existing = db.query(MLModelVersion).filter(MLModelVersion.task == task).first()
        if existing is not None:
            if existing.id == spec["version_id"] and existing.dataset_id is None and task in dataset_ids:
                existing.dataset_id = dataset_ids[task]
                changed = True
            continue
        artifact = Path(getattr(settings, spec["artifact_setting"]))
        if not artifact.exists():
            continue
        try:
            payload = joblib.load(artifact)
        except Exception:  # noqa: BLE001 - keep startup safe with a clear missing model
            continue
        if "pipeline" not in payload:
            continue
        if task == BUNDLED_TASK:
            version = _bundled_phishing_version(payload, artifact, now)
        else:
            schema = payload.get("feature_schema")
            metrics = payload.get("metrics")
            if not isinstance(schema, dict) or not isinstance(metrics, dict):
                continue
            if schema.get("task") != task or not schema.get("labels"):
                continue
            algorithm = str(payload.get("algorithm") or spec["algorithm"])
            version = MLModelVersion(
                id=spec["version_id"],
                name=f"{task}-{algorithm}-v1",
                task=task,
                algorithm=algorithm,
                version=1,
                artifact_path=str(artifact.resolve()),
                metrics_json=json.dumps(metrics),
                params_json=json.dumps({"test_size": 0.2, "seed": 42, "bundled": True}),
                feature_schema_json=json.dumps(schema),
                status="active",
                is_active=True,
                approved_at=now,
                activated_at=now,
                created_at=now,
            )
        version.dataset_id = dataset_ids.get(task)
        db.add(version)
        created += 1
    if created or changed:
        db.commit()
    return created


def load_artifact(version: MLModelVersion) -> dict:
    path = Path(version.artifact_path)
    if not path.exists():
        raise FileNotFoundError("Model artifact is missing from storage.")
    return joblib.load(path)


def artifact_exists(version: MLModelVersion) -> bool:
    return Path(version.artifact_path).exists()


def feature_schema(version: MLModelVersion) -> dict:
    try:
        return json.loads(version.feature_schema_json or "{}")
    except json.JSONDecodeError:
        return {}


def metrics_of(version: MLModelVersion) -> dict:
    try:
        return json.loads(version.metrics_json or "{}")
    except json.JSONDecodeError:
        return {}
