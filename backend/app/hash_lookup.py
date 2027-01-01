"""SHA-256 hash lookup against administrator-configured sources.

Sources:
- ``MALWARE_HASH_BLOCKLIST``: path to a text file with one hash per line.
  Optional second column (comma or whitespace separated) is a family/label.
  Lines starting with ``#`` are ignored.
- ``HASH_LOOKUP_URL``: optional HTTP(S) JSON endpoint. The placeholder
  ``{sha256}`` is replaced with the hash, or the hash is appended. Optional
  ``HASH_LOOKUP_TOKEN`` is sent as a Bearer token.

A missing match does not prove a file is safe.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from app.config import settings

HEX64 = re.compile(r"^[0-9a-f]{64}$")

MISS_NOTE = "No match in the configured sources. This does not prove the hash or file is safe."


def normalize_sha256(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not HEX64.match(cleaned):
        return None
    return cleaned


def _result(
    sha256: str,
    matched: bool | None,
    sources_configured: list[str],
    checked_sources: list[str],
    note: str,
    source: str | None = None,
    family: str | None = None,
) -> dict:
    return {
        "sha256": sha256,
        "matched": matched,
        "source": source,
        "family": family,
        "sources_configured": sources_configured,
        "checked_sources": checked_sources,
        "note": note,
    }


def _local_lookup(path: Path, sha256: str) -> dict | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = re.split(r"[,\s]+", line, maxsplit=1)
        if parts[0].strip().lower() != sha256:
            continue
        family = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
        return {"source": "local_blocklist", "family": family}
    return None


def _pick_family(mapping: dict) -> str | None:
    for key in ("family", "signature", "malware_family", "label", "classification"):
        value = mapping.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()[:120]
    return None


def _parse_remote(payload) -> tuple[bool, str | None]:
    if isinstance(payload, list):
        if not payload:
            return False, None
        payload = payload[0]
    if not isinstance(payload, dict):
        return False, None

    matched: bool | None = None
    for key in ("matched", "found", "known", "is_malicious"):
        if isinstance(payload.get(key), bool):
            matched = payload[key]
            break
    if matched is None:
        status = str(payload.get("query_status", "")).lower()
        if status in {"ok", "found", "malicious"}:
            matched = True
        elif status in {"no_results", "not_found", "unknown"}:
            matched = False
    if matched is None:
        # Only infer a match from "data" when the source gave no explicit flag.
        data = payload.get("data")
        matched = bool(data) if isinstance(data, (list, dict)) else False

    family = _pick_family(payload)
    if family is None:
        data = payload.get("data")
        if isinstance(data, list) and data and isinstance(data[0], dict):
            family = _pick_family(data[0])
        elif isinstance(data, dict):
            family = _pick_family(data)
    return matched, family


def lookup_hash(sha256: str) -> dict:
    """Look up a normalized SHA-256 hash in the configured sources."""
    raw_path = (settings.malware_hash_blocklist or "").strip()
    remote = (settings.hash_lookup_url or "").strip()
    sources_configured: list[str] = []
    if raw_path:
        sources_configured.append("local_blocklist")
    if remote:
        sources_configured.append("remote_url")

    if not sources_configured:
        return _result(
            sha256,
            None,
            [],
            [],
            "No hash reputation source is configured. Set MALWARE_HASH_BLOCKLIST to a hash list file "
            "and/or HASH_LOOKUP_URL to enable lookups.",
        )

    checked_sources: list[str] = []
    issues: list[str] = []

    if raw_path:
        path = Path(raw_path)
        if path.is_file():
            try:
                hit = _local_lookup(path, sha256)
            except OSError:
                issues.append("The configured local blocklist file could not be read.")
            else:
                checked_sources.append("local_blocklist")
                if hit is not None:
                    return _result(
                        sha256,
                        True,
                        sources_configured,
                        checked_sources,
                        "Hash is listed in the configured blocklist. Treat the file as known-bad and verify with your security team.",
                        source=hit["source"],
                        family=hit["family"],
                    )
        else:
            issues.append("The configured local blocklist file was not found.")

    if remote:
        url = remote.replace("{sha256}", sha256) if "{sha256}" in remote else remote.rstrip("/") + "/" + sha256
        headers = {"Accept": "application/json", "User-Agent": "Cordon-HashLookup/1.0"}
        if settings.hash_lookup_token:
            headers["Authorization"] = f"Bearer {settings.hash_lookup_token}"
        payload = None
        try:
            request = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(request, timeout=settings.hash_lookup_timeout) as response:  # noqa: S310 - admin-configured URL
                raw = response.read(1_000_000)
            payload = json.loads(raw.decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                checked_sources.append("remote_url")
                payload = {}
            else:
                issues.append(f"Remote lookup failed with HTTP {exc.code}.")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            issues.append(f"Remote lookup failed: {type(exc).__name__}.")
        except (json.JSONDecodeError, ValueError):
            issues.append("Remote lookup returned a response that is not valid JSON.")
        if payload is not None:
            if "remote_url" not in checked_sources:
                checked_sources.append("remote_url")
            matched, family = _parse_remote(payload)
            if matched:
                return _result(
                    sha256,
                    True,
                    sources_configured,
                    checked_sources,
                    "The configured remote source reported a match. Treat the file as known-bad and verify with your security team.",
                    source="remote_url",
                    family=family,
                )

    if not checked_sources:
        note = "Hash lookup could not run because no configured source was readable."
        if issues:
            note = f"{note} {' '.join(issues)}"
        return _result(sha256, None, sources_configured, checked_sources, note)

    note = MISS_NOTE
    if issues:
        note = f"{MISS_NOTE} {' '.join(issues)}"
    return _result(sha256, False, sources_configured, checked_sources, note)
