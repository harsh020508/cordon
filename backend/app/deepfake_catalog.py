"""Unified catalog loader for Cordon's Multilingual Audio Deepfake Awareness Lab."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.deepfake_audios import AUDIO_CASES
from app.deepfake_languages import DEEPFAKE_LANGUAGES, LANGUAGE_BY_CODE, PRIORITY_LANGUAGES

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = PROJECT_ROOT / "frontend" / "public" / "media" / "deepfake" / "manifest.json"

ALL_DEEPFAKE_CASES: list[dict[str, Any]] = list(AUDIO_CASES)


def load_media_manifest() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        return {"languages": {}, "cases": {}}
    try:
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"languages": {}, "cases": {}}


def get_case_media_map(slug: str, manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    data = manifest if manifest is not None else load_media_manifest()
    return data.get("cases", {}).get(slug, {})


def get_supported_languages_from_db(db_cases: list[Any]) -> list[dict[str, Any]]:
    """Build honest language availability directly from seeded audio cases' verified media manifests."""
    counts: dict[str, int] = {lang["code"]: 0 for lang in DEEPFAKE_LANGUAGES}
    for row in db_cases:
        if row.media_type != "voice":
            continue
        try:
            avail = json.loads(row.available_languages_json or "[]")
        except (TypeError, json.JSONDecodeError):
            avail = []
        for code in avail:
            if code in counts:
                counts[code] += 1

    result: list[dict[str, Any]] = []
    for lang in DEEPFAKE_LANGUAGES:
        code = lang["code"]
        voice_count = counts[code]
        result.append({
            "code": code,
            "name": lang["name"],
            "native_name": lang["native_name"],
            "group": lang["group"],
            "direction": lang["direction"],
            "voice_support": bool(lang["voice_support"]),
            "available": voice_count > 0,
            "voice_count": voice_count,
            "total_count": voice_count,
            "status": "available" if voice_count > 0 else ("planned" if lang["voice_support"] else "pending_tts"),
            "note": lang.get("note"),
        })
    return result


__all__ = [
    "ALL_DEEPFAKE_CASES",
    "DEEPFAKE_LANGUAGES",
    "LANGUAGE_BY_CODE",
    "PRIORITY_LANGUAGES",
    "MANIFEST_PATH",
    "load_media_manifest",
    "get_case_media_map",
    "get_supported_languages_from_db",
]
