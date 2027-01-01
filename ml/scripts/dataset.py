"""Shared dataset loading, cleaning and leakage-safe splitting."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "Phishing_Email.csv"
ARTIFACTS = ROOT / "artifacts"
SEED = 42
TEST_SIZE = 0.20

LABEL_MAP = {"Safe Email": 0, "Phishing Email": 1}
CLASS_NAMES = {0: "legitimate", 1: "phishing"}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def normalise_key(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def load_clean_dataset(path: Path = DATA_PATH) -> tuple[pd.DataFrame, dict]:
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset missing at {path}. Run: python ml/scripts/fetch_dataset.py"
        )
    raw = pd.read_csv(path)
    report: dict = {
        "source_file": path.name,
        "sha256": file_sha256(path),
        "raw_rows": int(len(raw)),
    }

    if "Email Text" not in raw.columns or "Email Type" not in raw.columns:
        raise ValueError("Expected columns 'Email Text' and 'Email Type'")

    df = raw[["Email Text", "Email Type"]].copy()
    report["missing_text"] = int(df["Email Text"].isna().sum())
    df = df.dropna(subset=["Email Text", "Email Type"])
    df["text"] = df["Email Text"].astype(str).str.strip()
    df = df[df["text"].str.len() >= 20]
    df["label"] = df["Email Type"].map(LABEL_MAP)
    report["unknown_labels"] = int(df["label"].isna().sum())
    df = df.dropna(subset=["label"])
    df["label"] = df["label"].astype(int)

    # Exact and whitespace/case-normalised duplicates removed before splitting so
    # the same message cannot appear in both train and test.
    df["_key"] = df["text"].map(normalise_key)
    before = len(df)
    df = df.drop_duplicates(subset=["_key"], keep="first")
    report["duplicates_removed"] = before - len(df)
    report["clean_rows"] = int(len(df))
    report["class_distribution"] = {
        CLASS_NAMES[int(k)]: int(v) for k, v in df["label"].value_counts().items()
    }
    return df[["text", "label"]].reset_index(drop=True), report


def stratified_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    train, test = train_test_split(
        df,
        test_size=TEST_SIZE,
        random_state=SEED,
        stratify=df["label"],
    )
    return train.reset_index(drop=True), test.reset_index(drop=True)
