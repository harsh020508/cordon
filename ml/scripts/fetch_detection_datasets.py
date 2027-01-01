"""Download the documented public datasets used by the detection-lab models.

Sources and checksums are documented in ml/DATASET.md. Raw datasets stay out of
git; this script downloads them into ml/data/ and verifies each SHA-256.

Usage: python ml/scripts/fetch_detection_datasets.py
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

FILES = [
    {
        "name": "URL dataset (ealvaradob/phishing-dataset urls.json)",
        "url": "https://huggingface.co/datasets/ealvaradob/phishing-dataset/resolve/main/urls.json",
        "dest": DATA / "urls.json",
        "sha256": "32cfba42892c915b041a3f0ca6ffd0f484b2590c4c2ca91b13d3ea1330b2c9bd",
    },
    {
        "name": "NSL-KDD KDDTrain+",
        "url": "https://raw.githubusercontent.com/defcom17/NSL_KDD/master/KDDTrain%2B.txt",
        "dest": DATA / "NSL_KDD" / "KDDTrain+.txt",
        "sha256": "1b86d2f957b33082081bba410fe129b475efebcc13c9014c3f447c8271aadf95",
    },
    {
        "name": "NSL-KDD KDDTest+",
        "url": "https://raw.githubusercontent.com/defcom17/NSL_KDD/master/KDDTest%2B.txt",
        "dest": DATA / "NSL_KDD" / "KDDTest+.txt",
        "sha256": "fa46b0935342616aa83b7c2578db355b6a7aaabbc492248172c7a1e8b7ab8f84",
    },
    {
        "name": "Static PE malware features",
        "url": "https://huggingface.co/datasets/jason1966/aashishzzz_malware-detection-dataset-with-new-malware-info/resolve/main/Malware_and_benign_recognition.csv",
        "dest": DATA / "Malware_and_benign_recognition.csv",
        "sha256": "a0923ac3953115d70937c094304469ef15f169958fb092e6265abe10379a5a8b",
    },
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    for item in FILES:
        dest: Path = item["dest"]
        if dest.exists():
            digest = sha256(dest)
            if digest == item["sha256"]:
                print(f"Already present and verified: {dest}")
                continue
            print(f"Checksum differs for existing {dest}; downloading again")
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {item['name']}: {item['url']}")
        with requests.get(item["url"], stream=True, timeout=300) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        digest = sha256(dest)
        if digest != item["sha256"]:
            raise SystemExit(
                f"Checksum mismatch for {dest}: expected {item['sha256']}, got {digest}"
            )
        print(f"Saved {dest} ({dest.stat().st_size} bytes), sha256 verified")


if __name__ == "__main__":
    main()
