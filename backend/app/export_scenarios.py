"""Write the scenario and resource catalogue to docs/SCENARIOS.md.

Usage: python -m app.export_scenarios
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from app.seed import RESOURCES, SCENARIOS
from app.seed_extra import EXTRA_SCENARIOS
from app.seed_platform import PLATFORM_RESOURCES, PLATFORM_SCENARIOS

DEST = Path(__file__).resolve().parents[2] / "docs" / "SCENARIOS.md"


def main() -> None:
    scenarios = SCENARIOS + EXTRA_SCENARIOS + PLATFORM_SCENARIOS
    resources = RESOURCES + PLATFORM_RESOURCES
    diff = Counter(s["difficulty"] for s in scenarios)
    cats = len({s["category"] for s in scenarios})
    lines = [
        "# Scenario catalogue",
        "",
        "Generated from `backend/app/seed.py`, `backend/app/seed_extra.py`, and `backend/app/seed_platform.py` by `python -m app.export_scenarios`.",
        "",
        f"{len(scenarios)} reviewed scenarios across {cats} categories.",
        f"Difficulty split: {diff['beginner']} Easy (`beginner`), {diff['intermediate']} Medium (`intermediate`), {diff['advanced']} Hard (`advanced`).",
        "",
        "All organizations, people, domains, and transactions are fictional. Domains use reserved `example.com`, `example.net`, and `example.org` addresses. The answer key stays on the server and reaches the learner after submission.",
        "",
        "| Title | Category | Difficulty | Warning signs |",
        "| --- | --- | --- | --- |",
    ]
    for s in scenarios:
        signs = ", ".join(x[0] for x in s["indicators"])
        lines.append(
            f"| {s['title']} | {s['category'].replace('_', ' ')} | {s['difficulty']} | {signs} |"
        )
    lines += [
        "",
        "## Learning resources",
        "",
        f"{len(resources)} guides in `backend/app/seed.py` and `backend/app/seed_platform.py`:",
        "",
    ]
    for r in resources:
        lines.append(f"- {r['title']} ({r['category']})")
    DEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {DEST}")


if __name__ == "__main__":
    main()
