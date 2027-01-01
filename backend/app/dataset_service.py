"""Dataset upload, parsing, schema validation and preview helpers.

Supports documented CSV and JSON tabular datasets for four ML tasks. No
external dataset is downloaded automatically; administrators upload files.
"""

from __future__ import annotations

import csv
import io
import json
import re
import uuid
from collections import Counter
from pathlib import Path

from app.config import settings

TEXT_TASKS = {"phishing_text", "malicious_url"}
TABULAR_TASKS = {"network_flow", "malware_static"}
ALL_TASKS = TEXT_TASKS | TABULAR_TASKS

ID_LIKE_COLUMNS = {
    "id", "flow_id", "unnamed: 0", "timestamp", "source_ip", "destination_ip",
    "src_ip", "dst_ip", "src", "dst", "file_hash", "hash", "name",
}

BENIGN_HINTS = ("benign", "normal", "legitimate", "safe", "clean", "goodware", "0")
POSITIVE_HINTS = {
    "phishing_text": ("phishing", "phish", "malicious", "spam", "fraud", "1", "scam"),
    "malicious_url": ("malicious", "phishing", "bad", "unsafe", "scam", "1", "defacement", "malware"),
    "malware_static": ("malware", "malicious", "ransomware", "trojan", "virus", "1", "bad"),
}

TASK_PROFILES: dict[str, dict] = {
    "phishing_text": {
        "description": "Email or SMS text classification into phishing versus legitimate.",
        "supported_formats": ["csv", "json"],
        "required": "A text column (text, message, body, email or content) and a label column.",
        "text_columns": ["text", "message", "body", "email", "content"],
        "label_hints": ["label", "class", "category", "type", "phishing"],
        "minimum_rows": 20,
        "sample_csv": (
            "text,label\n"
            "\"Dear customer, verify your password at https://example.com now\",phishing\n"
            "\"Hi team, the project meeting moved to 3 PM in room 4\",legitimate\n"
        ),
    },
    "malicious_url": {
        "description": "URL text classification into malicious versus benign links.",
        "supported_formats": ["csv", "json"],
        "required": "A URL column (url, link or domain) and a label column.",
        "text_columns": ["url", "link", "domain", "address"],
        "label_hints": ["label", "class", "type", "category"],
        "minimum_rows": 20,
        "sample_csv": (
            "url,label\n"
            "http://login-secure-account.example.net/verify,malicious\n"
            "https://www.example.org/docs/guide,benign\n"
        ),
    },
    "network_flow": {
        "description": "Network-flow intrusion detection from numeric flow features such as duration, protocol, packet and byte counts.",
        "supported_formats": ["csv", "json"],
        "required": "At least two numeric flow-feature columns and a label column (for example benign, DDoS, PortScan, BruteForce).",
        "text_columns": [],
        "label_hints": ["label", "class", "attack", "attack_type", "category"],
        "minimum_rows": 20,
        "sample_csv": (
            "flow_duration,forward_packets,backward_packets,flow_bytes_per_second,flow_packets_per_second,label\n"
            "120,2,1,40.5,0.02,benign\n"
            "980000,40000,0,550000.0,4200.0,DDoS\n"
        ),
    },
    "malware_static": {
        "description": "Static malware classification from pre-extracted numeric features. Cordon never executes uploaded samples.",
        "supported_formats": ["csv", "json"],
        "required": "At least two numeric static-feature columns (for example file size, section entropy, API counts) and a label column.",
        "text_columns": [],
        "label_hints": ["label", "class", "malware", "family", "category"],
        "minimum_rows": 20,
        "sample_csv": (
            "file_size,num_sections,entropy,imported_functions,label\n"
            "20480,3,4.1,12,benign\n"
            "819200,7,7.8,140,malware\n"
        ),
    },
}


def profiles() -> list[dict]:
    return [{"task": task, **profile} for task, profile in TASK_PROFILES.items()]


def normalize_filename(filename: str) -> str:
    name = Path(filename or "dataset").name
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-") or "dataset"
    return stem[:120]


def detect_format(filename: str) -> str | None:
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".csv":
        return "csv"
    if suffix == ".json":
        return "json"
    return None


def _decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("File is not valid UTF-8 or Latin-1 text.")


def parse_rows(raw: bytes, fmt: str) -> tuple[list[dict], list[str]]:
    text = _decode(raw)
    if fmt == "csv":
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")
        columns = [c.strip() for c in reader.fieldnames if c is not None]
        rows: list[dict] = []
        for raw_row in reader:
            row = {str(k).strip(): ("" if v is None else v) for k, v in raw_row.items() if k is not None}
            if any(str(v).strip() for v in row.values()):
                rows.append(row)
        return rows, columns
    if fmt == "json":
        data = json.loads(text)
        if isinstance(data, dict):
            for key in ("items", "data", "rows", "records"):
                if isinstance(data.get(key), list):
                    data = data[key]
                    break
        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise ValueError("JSON must be a list of objects, or an object with an items/data/rows list.")
        columns: list[str] = []
        rows = []
        for record in data:
            row = {}
            for key, value in record.items():
                k = str(key).strip()
                if k and k not in columns:
                    columns.append(k)
                row[k] = value if isinstance(value, (str, int, float, bool)) or value is None else json.dumps(value)
            rows.append(row)
        rows = [r for r in rows if any(str(r.get(c, "")).strip() for c in columns)]
        return rows, columns
    raise ValueError("Unsupported dataset format. Use .csv or .json.")


def save_dataset_file(raw: bytes, filename: str) -> tuple[Path, str]:
    safe = normalize_filename(filename)
    stored = f"{uuid.uuid4().hex}_{safe}"
    directory: Path = settings.dataset_storage_dir
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / stored
    path.write_bytes(raw)
    return path, stored


def _find_column(columns: list[str], hints: list[str]) -> str | None:
    lowered = {c.lower().strip(): c for c in columns}
    for hint in hints:
        if hint in lowered:
            return lowered[hint]
    for lower, original in lowered.items():
        for hint in hints:
            if hint in lower:
                return original
    return None


def _is_number(value) -> bool:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return True
    if value is None:
        return False
    try:
        float(str(value).strip())
        return True
    except (TypeError, ValueError):
        return False


def validate_dataset(task: str, rows: list[dict], columns: list[str]) -> dict:
    profile = TASK_PROFILES.get(task)
    errors: list[str] = []
    warnings: list[str] = []
    if profile is None:
        return {"valid": False, "errors": ["Unsupported task."], "warnings": [], "feature_columns": []}
    if not rows:
        return {"valid": False, "errors": ["Dataset has no data rows."], "warnings": [], "feature_columns": []}
    if len(rows) < profile["minimum_rows"]:
        errors.append(f"At least {profile['minimum_rows']} data rows are required; found {len(rows)}.")

    label_column = _find_column(columns, profile["label_hints"])
    missing_values: dict[str, int] = {}
    for col in columns:
        missing = sum(1 for r in rows if r.get(col) is None or str(r.get(col)).strip() == "")
        if missing:
            missing_values[col] = missing
    duplicate_rows = len(rows) - len({tuple(str(r.get(c, "")) for c in columns) for r in rows})

    text_column = _find_column(columns, profile["text_columns"]) if task in TEXT_TASKS else None
    classes: dict[str, int] = {}
    feature_columns: list[str] = []

    if label_column is None:
        errors.append("No label column found. Use a column named label, class or category.")
    else:
        missing_labels = missing_values.get(label_column, 0)
        if missing_labels:
            errors.append(f"Label column '{label_column}' has {missing_labels} missing values.")
        counts = Counter(str(r.get(label_column, "")).strip() for r in rows if str(r.get(label_column, "")).strip())
        classes = dict(counts.most_common(30))
        if len(classes) < 2:
            errors.append("Label column must contain at least two classes.")
        if len(classes) > 20:
            errors.append("Label column has more than 20 classes. Use a clearer attack or category label.")

    if task in TEXT_TASKS:
        if text_column is None:
            errors.append("No text column found. Use text, message, body, email, content, url or link.")
        else:
            text_missing = missing_values.get(text_column, 0)
            if text_missing:
                errors.append(f"Text column '{text_column}' has {text_missing} missing values.")
            short = sum(1 for r in rows if len(str(r.get(text_column, "")).strip()) < 2)
            if short:
                warnings.append(f"{short} rows have very short text (under 2 characters).")
    else:
        excluded = {c for c in (label_column,) if c}
        feature_columns = [c for c in columns if c not in excluded and c.lower().strip() not in ID_LIKE_COLUMNS]
        numeric_columns: list[str] = []
        for col in feature_columns:
            present = [r.get(col) for r in rows if str(r.get(col, "")).strip() != ""]
            if present and all(_is_number(v) for v in present):
                numeric_columns.append(col)
        missing_text_cols = [c for c in feature_columns if c not in numeric_columns]
        if missing_text_cols:
            warnings.append(
                "Non-numeric columns are ignored for training: " + ", ".join(missing_text_cols[:8])
            )
        feature_columns = numeric_columns
        if len(feature_columns) < 2:
            errors.append("At least two numeric feature columns are required.")
        elif len(feature_columns) > 200:
            errors.append("Too many feature columns (maximum 200).")
        for col in feature_columns:
            if missing_values.get(col):
                warnings.append(f"Column '{col}' has {missing_values[col]} missing values; the pipeline imputes the median.")
        if missing_values.get(label_column or "", 0):
            pass

    class_imbalance_ratio = None
    if classes:
        smallest, largest = min(classes.values()), max(classes.values())
        class_imbalance_ratio = round(largest / max(1, smallest), 2)
        if class_imbalance_ratio >= 10:
            warnings.append(
                f"Class imbalance ratio is {class_imbalance_ratio}:1. Minority-class recall may be weak."
            )
    if duplicate_rows:
        warnings.append(f"{duplicate_rows} duplicate rows detected. Duplicates are kept but can inflate scores.")
    if errors:
        warnings.append(f"{len(errors)} blocking validation error(s) found.")

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "label_column": label_column,
        "text_column": text_column,
        "feature_columns": feature_columns,
        "classes": classes,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "class_imbalance_ratio": class_imbalance_ratio,
        "numeric_feature_count": len(feature_columns),
    }
