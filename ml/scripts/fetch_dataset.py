"""Download the documented Phishing Email Dataset used by Cordon's ML pipeline."""

from __future__ import annotations

import hashlib
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "data" / "Phishing_Email.csv"
URL = (
    "https://huggingface.co/datasets/zefang-liu/phishing-email-dataset/"
    "resolve/main/Phishing_Email.csv"
)
EXPECTED_SHA256 = "18ef4fff1acb8986f0ab01e83ede6025420c829656af5a377560fce17e153b97"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    if DEST.exists():
        digest = sha256(DEST)
        print(f"Already present: {DEST} sha256={digest}")
        if digest != EXPECTED_SHA256:
            print("Warning: checksum differs from ml/DATASET.md")
        return
    DEST.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {URL}")
    with requests.get(URL, stream=True, timeout=120) as r:
        r.raise_for_status()
        with DEST.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    digest = sha256(DEST)
    print(f"Saved {DEST} ({DEST.stat().st_size} bytes), sha256={digest}")
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"Checksum mismatch: expected {EXPECTED_SHA256}")


if __name__ == "__main__":
    main()
