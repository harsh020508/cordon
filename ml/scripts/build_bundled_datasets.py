"""Build the compact real datasets bundled for in-app retraining.

The backend registers these files as normal validated datasets when a fresh
database is seeded or the API starts, so an administrator can retrain any
bundled model from the admin console without uploading a file first.

Outputs (gzip-compressed CSV) in ml/bundled_datasets/:
- phishing_text.csv.gz    6000 real cleaned emails (3000 per class, text cut to 1200 chars)
- malicious_url.csv.gz    120000 real labelled URLs (60000 per class)
- network_flow.csv.gz     148517 real labelled NSL-KDD records (KDDTrain+ + KDDTest+)
- malware_static.csv.gz   1156 real static PE feature rows
- manifest.json            row counts, sizes and SHA-256 hashes

Raw data must exist in ml/data/:
- python ml/scripts/fetch_dataset.py
- python ml/scripts/fetch_detection_datasets.py

Usage: python ml/scripts/build_bundled_datasets.py
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

import pandas as pd

from dataset import SEED, load_clean_dataset
from train_detection_models import (
    MALWARE_DROP_COLUMNS,
    MALWARE_LABEL,
    URL_SAMPLE_PER_CLASS,
    _combined_nsl_kdd,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "bundled_datasets"

PHISHING_PER_CLASS = 3000
PHISHING_MAX_CHARS = 1200


def _write_csv_gz(path: Path, header: list[str], rows: list[list[str]]) -> dict:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    writer.writerows(rows)
    raw = buf.getvalue().encode("utf-8")
    payload = gzip.compress(raw, compresslevel=9, mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return {
        "file": path.name,
        "rows": len(rows),
        "raw_bytes": len(raw),
        "gz_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def build_phishing_text() -> dict:
    df, _ = load_clean_dataset()
    sampled = (
        df.groupby("label", group_keys=False)
        .sample(n=PHISHING_PER_CLASS, random_state=SEED)
        .sample(frac=1.0, random_state=SEED)
        .reset_index(drop=True)
    )
    names = {0: "legitimate", 1: "phishing"}
    rows = [
        [str(text)[:PHISHING_MAX_CHARS], names[int(label)]]
        for text, label in zip(sampled["text"], sampled["label"])
    ]
    return _write_csv_gz(OUT / "phishing_text.csv.gz", ["text", "label"], rows)


def build_malicious_url() -> dict:
    records = json.loads((DATA / "urls.json").read_text(encoding="utf-8"))
    rows: list[tuple[str, str]] = []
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
    frame = pd.DataFrame(rows, columns=["text", "label"])
    per_class = min(URL_SAMPLE_PER_CLASS, int(frame["label"].value_counts().min()))
    sampled = (
        frame.groupby("label", group_keys=False)
        .sample(n=per_class, random_state=SEED)
        .sample(frac=1.0, random_state=SEED)
        .reset_index(drop=True)
    )
    return _write_csv_gz(
        OUT / "malicious_url.csv.gz",
        ["url", "label"],
        [[text, label] for text, label in zip(sampled["text"], sampled["label"])],
    )


def build_network_flow() -> dict:
    X, y, features, _, _ = _combined_nsl_kdd()
    rows = [
        ["" if value != value else format(value, ".15g") for value in values] + [label]
        for values, label in zip(X.tolist(), y)
    ]
    return _write_csv_gz(OUT / "network_flow.csv.gz", features + ["label"], rows)


def build_malware_static() -> dict:
    path = DATA / "Malware_and_benign_recognition.csv"
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as fh:
        reader = csv.DictReader(fh)
        columns = list(reader.fieldnames or [])
        features = [c for c in columns if c not in MALWARE_DROP_COLUMNS]
        rows = []
        for record in reader:
            label = "malware" if str(record.get(MALWARE_LABEL, "")).strip() in {"1", "1.0", "true", "True"} else "benign"
            rows.append([str(record.get(f, "")).strip() for f in features] + [label])
    return _write_csv_gz(OUT / "malware_static.csv.gz", features + ["label"], rows)


def main() -> None:
    manifest = {
        "phishing_text": build_phishing_text(),
        "malicious_url": build_malicious_url(),
        "network_flow": build_network_flow(),
        "malware_static": build_malware_static(),
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    for task, info in manifest.items():
        print(f"{task}: {info['rows']} rows, {info['gz_bytes']} bytes gz, sha256 {info['sha256']}")


if __name__ == "__main__":
    main()
