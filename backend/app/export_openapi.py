"""Write the OpenAPI schema to docs/openapi.json.

Usage: python -m app.export_openapi
"""

from __future__ import annotations

import json
from pathlib import Path

from app.main import app

DEST = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"


def main() -> None:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {DEST}")


if __name__ == "__main__":
    main()
