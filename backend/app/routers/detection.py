"""Multi-domain detection endpoints: network-flow analysis and static malware analysis.

All results are model outputs or clearly labelled supporting indicators. Cordon
never inspects live traffic, never scans external systems and never executes
uploaded files.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.limiter import limiter
from app.dataset_service import parse_rows, profiles
from app.hash_lookup import lookup_hash, normalize_sha256
from app.ml_training import feature_schema, load_artifact
from app.models import MLModelVersion, ThreatDetection, User, utcnow
from app.schemas import (
    DetectionFinding,
    DetectionSchemaList,
    FlowPredictionRow,
    HashAnalysisResponse,
    HashLookupRequest,
    MalwareAnalysisResponse,
    MalwareFeatureRequest,
    NetworkAnalysisResponse,
    TextAnalysisResponse,
    TextDetectionRequest,
    TextPredictionRow,
)
from app.training_queue import maybe_queue_retrain

router = APIRouter(prefix="/api/v1/detect", tags=["detection"])

BENIGN_PATTERNS = {"benign", "normal", "legitimate", "safe", "clean", "goodware", "0"}
MAX_NETWORK_BYTES = 2 * 1024 * 1024
MAX_RESULT_ROWS = 100

NETWORK_DISCLAIMER = (
    "This analysis classifies uploaded network-flow records with a locally trained model. "
    "It is not live packet capture, real-time monitoring or automatic blocking. Treat flagged rows as leads for review."
)
MALWARE_DISCLAIMER = (
    "Static-feature model estimate only. Cordon never executes uploaded files or samples and cannot confirm "
    "that a file is malware. Use the indicators with endpoint protection and analyst review."
)
HASH_DISCLAIMER = (
    "Hash lookup against administrator-configured sources only. Cordon hashes the uploaded bytes in memory and "
    "does not store or execute the file. A missing match does not prove the file is safe."
)
TEXT_DISCLAIMER = (
    "This analysis classifies caller-supplied text with a locally trained model. Only metadata and aggregate "
    "statistics are stored; raw text is not saved in threat findings."
)
MAX_TEXT_CHARS = 10000
MAX_TEXT_BATCH_CHARS = 200000


def _active_version(db: Session, task: str) -> MLModelVersion | None:
    return (
        db.query(MLModelVersion)
        .filter(MLModelVersion.task == task, MLModelVersion.is_active.is_(True))
        .order_by(MLModelVersion.version.desc())
        .first()
    )


def _model_unavailable(task: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "code": "MODEL_UNAVAILABLE",
            "message": f"No active {task} model. An administrator must upload a dataset, train, approve and activate a model version first.",
        },
    )


def _is_benign(label: str) -> bool:
    low = label.lower().strip()
    return low in BENIGN_PATTERNS or any(h in low for h in ("benign", "normal"))


def _pattern_for(label: str) -> str:
    low = label.lower()
    if _is_benign(label):
        return "Benign traffic"
    if "ddos" in low:
        return "Distributed denial of service (DDoS)"
    if "dos" in low:
        return "Denial of service (DoS)"
    if "port" in low and "scan" in low or low in {"scan", "portscan", "nmap"}:
        return "Port scanning"
    if "brute" in low or "patator" in low or "password" in low:
        return "Brute-force attempt"
    if "bot" in low:
        return "Botnet activity"
    if "infiltration" in low:
        return "Infiltration attempt"
    if "web" in low or "sql" in low or "xss" in low:
        return "Web attack"
    if "heartbleed" in low:
        return "Heartbleed exploit"
    if "remote" in low or low in {"r2l", "remoteaccess"}:
        return "Remote-to-local access attempt"
    if "privilege" in low or low in {"u2r", "rootkit", "privesc"}:
        return "Privilege escalation attempt"
    if "probe" in low:
        return "Port scanning"
    return "Suspicious traffic"


def _parse_numeric(value, feature: str, row_number: int) -> float:
    if value is None or str(value).strip() == "":
        return float("nan")
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_FEATURES",
                "message": f"Row {row_number}: column '{feature}' must be numeric.",
            },
        )


def _finding(db: Session, row: ThreatDetection) -> DetectionFinding:
    def safe(raw: str, fallback):
        try:
            return json.loads(raw or "")
        except (TypeError, json.JSONDecodeError):
            return fallback
    return DetectionFinding(
        id=row.id,
        category=row.category,
        severity=row.severity,
        label=row.label,
        confidence=row.confidence,
        source=row.source,
        model_version_id=row.model_version_id,
        indicators=safe(row.indicators_json, []),
        explanation=row.explanation,
        details=safe(row.details_json, {}),
        status=row.status,
        created_at=row.created_at,
        reviewed_at=row.reviewed_at,
    )


@router.get("/schemas", response_model=DetectionSchemaList)
def detection_schemas():
    wanted = {"network_flow", "malware_static"}
    return {"items": [p for p in profiles() if p["task"] in wanted]}


@router.post("/network", response_model=NetworkAnalysisResponse)
@limiter.limit(settings.rate_limit_detection)
async def analyse_network(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _active_version(db, "network_flow")
    if version is None:
        raise _model_unavailable("network_flow")
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "UNSUPPORTED_FORMAT", "message": "Upload network flows as a .csv file."},
        )
    raw = await file.read(MAX_NETWORK_BYTES + 1)
    if len(raw) > MAX_NETWORK_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "FILE_TOO_LARGE", "message": "Network CSV exceeds the 2 MB limit."},
        )
    try:
        rows, columns = parse_rows(raw, "csv")
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "DATASET_PARSE_ERROR", "message": f"Could not read CSV: {exc}"},
        )
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY_FILE", "message": "The CSV has no data rows."},
        )
    if len(rows) > settings.max_detection_rows:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "TOO_MANY_ROWS",
                "message": f"Upload at most {settings.max_detection_rows} flow rows per analysis.",
            },
        )
    schema = feature_schema(version)
    features: list[str] = schema.get("feature_columns", [])
    if not features:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_SCHEMA_MISSING", "message": "Active model has no feature schema."},
        )
    missing_columns = [c for c in features if c not in columns]
    if missing_columns:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "MISSING_FEATURES",
                "message": "CSV is missing required feature columns: " + ", ".join(missing_columns),
            },
        )
    matrix = np.array(
        [[_parse_numeric(r.get(f), f, idx + 1) for f in features] for idx, r in enumerate(rows)],
        dtype=float,
    )
    # Basic data-quality / drift check against the training split statistics.
    drift_warnings: list[str] = []
    training_stats = schema.get("training_stats") or {}
    for idx, feature in enumerate(features):
        stats = training_stats.get(feature)
        if not stats:
            continue
        column = matrix[:, idx]
        finite = column[np.isfinite(column)]
        if finite.size == 0:
            continue
        batch_mean = float(np.mean(finite))
        train_mean = float(stats.get("mean", 0.0))
        train_std = float(stats.get("std", 0.0))
        train_min = float(stats.get("min", train_mean))
        train_max = float(stats.get("max", train_mean))
        margin = 0.1 * max(1e-9, train_max - train_min)
        if batch_mean < train_min - margin or batch_mean > train_max + margin:
            drift_warnings.append(
                f"Possible data drift: feature '{feature}' batch mean {batch_mean:.4g} is outside the "
                f"training range [{train_min:.4g}, {train_max:.4g}]."
            )
        elif train_std > 1e-9 and abs(batch_mean - train_mean) > 2 * train_std:
            z = abs(batch_mean - train_mean) / train_std
            drift_warnings.append(
                f"Possible data drift: feature '{feature}' batch mean {batch_mean:.4g} is {z:.1f} "
                f"training standard deviations from the training mean {train_mean:.4g}."
            )
        if len(drift_warnings) >= 5:
            break
    try:
        payload = load_artifact(version)
        pipeline = payload["pipeline"]
        predictions = pipeline.predict(matrix)
        probas = pipeline.predict_proba(matrix) if hasattr(pipeline, "predict_proba") else None
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "MODEL_UNAVAILABLE", "message": "Active model artifact is missing from storage."},
        )

    label_counts: dict[str, int] = {}
    pattern_counts: dict[str, int] = {}
    result_rows: list[FlowPredictionRow] = []
    flagged = 0
    confidences: list[float] = []
    for idx, raw_label in enumerate(predictions):
        label = str(raw_label)
        confidence = None
        if probas is not None:
            confidence = round(float(max(probas[idx])), 4)
            if not _is_benign(label):
                confidences.append(confidence)
        benign = _is_benign(label)
        pattern = _pattern_for(label)
        label_counts[label] = label_counts.get(label, 0) + 1
        if benign:
            risk = "low"
        else:
            flagged += 1
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
            risk = "high" if confidence is None or confidence >= 0.8 else "medium"
        if idx < MAX_RESULT_ROWS:
            result_rows.append(FlowPredictionRow(
                row=idx + 1,
                label=label,
                confidence=confidence,
                suggested_pattern=pattern,
                risk=risk,
            ))

    rows_analysed = len(rows)
    benign_count = rows_analysed - flagged
    flagged_ratio = round(flagged / rows_analysed, 4) if rows_analysed else 0.0
    if flagged == 0:
        severity = "low"
        summary = "The model labelled every uploaded flow as benign. This does not prove the capture is safe; review context before closing."
    elif flagged_ratio >= 0.3 or flagged >= 20:
        severity = "high"
        summary = f"{flagged} of {rows_analysed} flows were flagged as non-benign. Isolate or review the involved hosts."
    else:
        severity = "medium"
        summary = f"{flagged} of {rows_analysed} flows were flagged as non-benign. Review the flagged rows and related logs."
    top_patterns = sorted(pattern_counts.items(), key=lambda kv: -kv[1])
    label_text = top_patterns[0][0] if top_patterns else "Benign traffic"
    avg_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None
    indicators = [
        {"code": "model_pattern", "label": pattern, "detail": f"{count} flow(s) classified as {pattern}.", "count": count}
        for pattern, count in top_patterns
    ]
    recommended = [
        "Verify flagged flows against firewall, IDS and endpoint logs before taking action.",
        "Block or isolate a source host only after confirming it is not an approved scanner or service.",
        "Treat model labels as estimates; this module does not capture live traffic or block packets.",
    ]
    detection = ThreatDetection(
        user_id=user.id,
        category="network_intrusion",
        severity=severity,
        label=label_text,
        confidence=avg_confidence,
        source="network_detector",
        model_version_id=version.id,
        indicators_json=json.dumps(indicators),
        explanation=summary,
        details_json=json.dumps({
            "filename": file.filename,
            "rows_analysed": rows_analysed,
            "flagged_count": flagged,
            "label_counts": label_counts,
            "drift_warnings": drift_warnings,
        }),
        status="open",
        created_at=utcnow(),
    )
    db.add(detection)
    db.commit()
    db.refresh(detection)
    if drift_warnings:
        maybe_queue_retrain(db, version, drift_warnings)

    return NetworkAnalysisResponse(
        engine=f"{version.name} ({version.algorithm})",
        model_name=version.name,
        model_version_id=version.id,
        model_confidence_note="Confidence values are uncalibrated model scores, not certainty.",
        rows_analysed=rows_analysed,
        flagged_count=flagged,
        benign_count=benign_count,
        flagged_ratio=flagged_ratio,
        label_counts=label_counts,
        detected_patterns=[p for p, _ in top_patterns],
        severity=severity,
        summary=summary,
        rows=result_rows,
        rows_truncated=rows_analysed > MAX_RESULT_ROWS,
        validation_warnings=drift_warnings,
        detection_id=detection.id,
        recommended_actions=recommended,
        disclaimer=NETWORK_DISCLAIMER,
    )


@router.post("/malware", response_model=MalwareAnalysisResponse)
@limiter.limit(settings.rate_limit_detection)
def analyse_malware(
    request: Request,
    payload: MalwareFeatureRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _active_version(db, "malware_static")
    if version is None:
        raise _model_unavailable("malware_static")
    schema = feature_schema(version)
    features: list[str] = schema.get("feature_columns", [])
    labels: list[str] = schema.get("labels", [])
    if not features:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_SCHEMA_MISSING", "message": "Active model has no feature schema."},
        )
    supplied = payload.features or {}
    converted: list[float] = []
    used = 0
    for feature in features:
        if feature not in supplied or str(supplied[feature]).strip() == "":
            converted.append(float("nan"))
            continue
        try:
            converted.append(float(str(supplied[feature]).strip()))
            used += 1
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "code": "INVALID_FEATURES",
                    "message": f"Feature '{feature}' must be numeric.",
                },
            )
    if used == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_FEATURES",
                "message": "Provide at least one numeric feature from the active model schema: " + ", ".join(features[:12]),
            },
        )
    ignored = sorted(k for k in supplied.keys() if k not in features)
    supplied_hash = normalize_sha256(payload.sha256) if payload.sha256 else None
    if payload.sha256 and supplied_hash is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_HASH", "message": "sha256 must be 64 hexadecimal characters."},
        )
    hash_result = lookup_hash(supplied_hash) if supplied_hash else None
    try:
        loaded = load_artifact(version)
        pipeline = loaded["pipeline"]
        matrix = np.array([converted], dtype=float)
        predicted = str(pipeline.predict(matrix)[0])
        confidence = None
        if hasattr(pipeline, "predict_proba"):
            confidence = round(float(max(pipeline.predict_proba(matrix)[0])), 4)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "MODEL_UNAVAILABLE", "message": "Active model artifact is missing from storage."},
        )

    malicious = not _is_benign(predicted)
    positive = schema.get("positive_label")
    positive_probability = None
    if confidence is not None and positive and hasattr(pipeline, "predict_proba"):
        try:
            classes = [str(c) for c in pipeline.classes_]
            if positive in classes:
                positive_probability = round(float(pipeline.predict_proba(matrix)[0][classes.index(positive)]), 4)
        except Exception:  # noqa: BLE001
            positive_probability = None
    hash_matched = bool(hash_result and hash_result.get("matched"))
    risk_level = "high" if malicious or hash_matched else "low"
    training_stats = schema.get("training_stats") or {}
    ood_warnings: list[str] = []
    ood_caveats: list[str] = []
    for feature, value in zip(features, converted):
        stats = training_stats.get(feature)
        if not stats or not np.isfinite(value):
            continue
        train_mean = float(stats.get("mean", 0.0))
        train_std = float(stats.get("std", 0.0))
        if train_std > 1e-9 and abs(value - train_mean) > 3 * train_std:
            z = abs(value - train_mean) / train_std
            warning = (
                f"Feature '{feature}' value {value:.4g} is {z:.1f} training standard deviations "
                f"from the training mean {train_mean:.4g} (possible out-of-distribution input)."
            )
            ood_warnings.append(warning)
            ood_caveats.append(warning)
            if len(ood_warnings) >= 4:
                break
    indicators = [
        {
            "code": "model_prediction",
            "label": "Model-predicted class: " + predicted,
            "detail": (
                f"Positive-class score {positive_probability}" if positive_probability is not None else "Class from static features."
            ),
        },
        {
            "code": "static_only",
            "label": "Static features only",
            "detail": f"{used} of {len(features)} expected features supplied; missing values are median-imputed by the pipeline.",
        },
    ]
    if ignored:
        indicators.append({
            "code": "ignored_features",
            "label": "Some supplied features are not in the active model schema",
            "detail": "Ignored: " + ", ".join(ignored[:10]),
        })
    if hash_result is not None:
        indicators.append({
            "code": "hash_lookup",
            "label": "Hash matched a configured source" if hash_result.get("matched") else "Hash lookup completed",
            "detail": (
                f"Source: {hash_result.get('source')}; family: {hash_result.get('family') or 'not supplied'}. "
                if hash_result.get("matched")
                else ""
            ) + hash_result.get("note", ""),
        })
    if ood_warnings:
        indicators.append({
            "code": "out_of_distribution",
            "label": "Input differs strongly from the training data",
            "detail": " ".join(ood_warnings),
        })
    caveats = [
        "This is a model estimate over static features, not a verified malware identification.",
        "Cordon did not execute or open any file or sample.",
        "Missing features were imputed, which lowers confidence in the result.",
    ]
    caveats.extend(ood_caveats)
    if hash_result is not None:
        if hash_result.get("matched"):
            caveats.append("The risk level is raised because the hash matched a configured source, not because of the model.")
        else:
            caveats.append("No hash match was found in configured sources; this does not prove the file is safe.")
    explanation = (
        f"The active static-feature model labelled this sample as '{predicted}'"
        + (f" with confidence {confidence}." if confidence is not None else ".")
        + (
            " The supplied SHA-256 hash matched a configured source, so treat the file as known-bad."
            if hash_matched
            else " Treat it as potentially malicious until verified with endpoint protection."
            if malicious
            else " This does not prove the file is safe."
        )
    )
    recommended = (
        ["Do not execute the file. Quarantine it, run an endpoint scan and escalate for analyst review."]
        if malicious or hash_matched
        else ["Keep endpoint protection active and verify the file source before opening it."]
    )
    detection = ThreatDetection(
        user_id=user.id,
        category="malware",
        severity=risk_level,
        label=predicted,
        confidence=confidence,
        source="malware_detector",
        model_version_id=version.id,
        indicators_json=json.dumps(indicators),
        explanation=explanation,
        details_json=json.dumps({
            "filename": payload.filename,
            "file_size_bytes": payload.file_size_bytes,
            "sha256": supplied_hash or payload.sha256,
            "used_features": used,
            "ignored_features": ignored[:20],
            "drift_warnings": ood_warnings,
            "hash_lookup": hash_result,
        }),
        status="open",
        created_at=utcnow(),
    )
    db.add(detection)
    db.commit()
    db.refresh(detection)
    if ood_warnings:
        maybe_queue_retrain(db, version, ood_warnings)
    return MalwareAnalysisResponse(
        engine=f"{version.name} ({version.algorithm})",
        model_name=version.name,
        model_version_id=version.id,
        filename=payload.filename,
        sha256=supplied_hash or payload.sha256,
        label=predicted,
        confidence=confidence,
        risk_level=risk_level,
        indicators=indicators,
        explanation=explanation,
        caveats=caveats,
        detection_id=detection.id,
        hash_lookup=hash_result,
        recommended_actions=recommended,
        disclaimer=MALWARE_DISCLAIMER,
    )


def _record_hash_detection(
    db: Session,
    user: User,
    sha256: str,
    result: dict,
    filename: str | None = None,
    size_bytes: int | None = None,
) -> str:
    matched = bool(result.get("matched"))
    label = result.get("family") or ("known_bad_hash" if matched else "unknown_hash")
    indicators = [{
        "code": "hash_lookup",
        "label": "Hash matched a configured source" if matched else "No match in configured sources",
        "detail": result.get("note", ""),
    }]
    detection = ThreatDetection(
        user_id=user.id,
        category="malware",
        severity="high" if matched else "low",
        label=label,
        confidence=None,
        source="hash_lookup",
        model_version_id=None,
        indicators_json=json.dumps(indicators),
        explanation=result.get("note", ""),
        details_json=json.dumps({
            "filename": filename,
            "file_size_bytes": size_bytes,
            "lookup": result,
        }),
        status="open",
        created_at=utcnow(),
    )
    db.add(detection)
    db.commit()
    db.refresh(detection)
    return detection.id


@router.post("/hash/lookup", response_model=HashAnalysisResponse)
@limiter.limit(settings.rate_limit_detection)
def lookup_hash_endpoint(
    request: Request,
    payload: HashLookupRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sha = normalize_sha256(payload.sha256)
    if sha is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_HASH", "message": "sha256 must be 64 hexadecimal characters."},
        )
    result = lookup_hash(sha)
    detection_id = _record_hash_detection(db, user, sha, result)
    matched = bool(result.get("matched"))
    recommended = (
        ["Treat the file as known-bad, quarantine it and escalate to the security team."]
        if matched
        else ["No match was found. Keep endpoint protection active and verify the file source."]
    )
    return HashAnalysisResponse(
        sha256=sha,
        lookup=result,
        detection_id=detection_id,
        recommended_actions=recommended,
        disclaimer=HASH_DISCLAIMER,
    )


@router.post("/hash", response_model=HashAnalysisResponse)
@limiter.limit(settings.rate_limit_detection)
async def analyse_hash_file(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    limit = min(settings.max_hash_file_bytes, settings.max_body_bytes)
    raw = await file.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={
                "code": "FILE_TOO_LARGE",
                "message": f"File exceeds the {limit} byte limit for hashing.",
            },
        )
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY_FILE", "message": "The uploaded file is empty."},
        )
    sha = hashlib.sha256(raw).hexdigest()
    result = lookup_hash(sha)
    detection_id = _record_hash_detection(db, user, sha, result, file.filename, len(raw))
    matched = bool(result.get("matched"))
    recommended = (
        ["Do not execute the file. Quarantine it and escalate to the security team."]
        if matched
        else ["No match was found. Do not execute unknown files; verify the source and use endpoint protection."]
    )
    return HashAnalysisResponse(
        sha256=sha,
        size_bytes=len(raw),
        lookup=result,
        detection_id=detection_id,
        recommended_actions=recommended,
        disclaimer=HASH_DISCLAIMER,
    )


@router.post("/text", response_model=TextAnalysisResponse)
@limiter.limit(settings.rate_limit_detection)
def analyse_text(
    request: Request,
    payload: TextDetectionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    version = _active_version(db, payload.task)
    if version is None:
        raise _model_unavailable(payload.task)
    schema = feature_schema(version)
    if schema.get("kind") != "text":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_SCHEMA_MISMATCH", "message": "Active model for this task is not a text model."},
        )
    clean_texts: list[str] = []
    for idx, raw in enumerate(payload.texts):
        text = (raw or "").strip()
        if not text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "EMPTY_TEXT", "message": f"Text {idx + 1} is empty."},
            )
        if len(text) > MAX_TEXT_CHARS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "TEXT_TOO_LONG", "message": f"Text {idx + 1} exceeds {MAX_TEXT_CHARS} characters."},
            )
        clean_texts.append(text)
    if sum(len(t) for t in clean_texts) > MAX_TEXT_BATCH_CHARS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "TEXT_TOO_LONG", "message": "The batch exceeds the total text size limit."},
        )
    try:
        loaded = load_artifact(version)
        pipeline = loaded["pipeline"]
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "MODEL_UNAVAILABLE", "message": "Active model artifact is missing from storage."},
        )
    try:
        predictions = pipeline.predict(clean_texts)
        probas = pipeline.predict_proba(clean_texts) if hasattr(pipeline, "predict_proba") else None
    except Exception as exc:  # noqa: BLE001 - model failure reported clearly
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "ANALYSIS_FAILED", "message": f"The active model could not classify the text: {type(exc).__name__}"},
        )

    positive = schema.get("positive_label")
    class_map = schema.get("class_map") or {}
    mapped_predictions = [str(class_map.get(str(p), str(p))) for p in predictions]
    label_counts: dict[str, int] = {}
    result_rows: list[TextPredictionRow] = []
    flagged = 0
    confidences: list[float] = []
    for idx, raw_label in enumerate(mapped_predictions):
        label = raw_label
        confidence = round(float(max(probas[idx])), 4) if probas is not None else None
        benign = _is_benign(label)
        if not benign:
            flagged += 1
            if confidence is not None:
                confidences.append(confidence)
        label_counts[label] = label_counts.get(label, 0) + 1
        risk = "low" if benign else ("high" if confidence is None or confidence >= 0.8 else "medium")
        result_rows.append(TextPredictionRow(index=idx + 1, label=label, confidence=confidence, risk=risk))

    total = len(clean_texts)
    lengths = [len(t) for t in clean_texts]
    mean_length = round(sum(lengths) / len(lengths), 2) if lengths else 0.0
    batch_positive_rate = None
    if positive:
        batch_positive_rate = round(sum(1 for p in mapped_predictions if p == positive) / total, 4) if total else None
    oov_rate = None
    token_count = 0
    try:
        vectorizer = pipeline.named_steps.get("tfidf") if hasattr(pipeline, "named_steps") else None
        if vectorizer is not None:
            analyzer = vectorizer.build_analyzer()
            vocab = getattr(vectorizer, "vocabulary_", {}) or {}
            tokens: list[str] = []
            for text in clean_texts:
                tokens.extend(analyzer(text))
            token_count = len(tokens)
            if tokens:
                oov_rate = round(sum(1 for tok in tokens if tok not in vocab) / len(tokens), 4)
    except Exception:  # noqa: BLE001 - drift statistic is optional
        oov_rate = None

    input_stats = {
        "mean_length": mean_length,
        "max_length": max(lengths) if lengths else 0,
        "unseen_token_rate": oov_rate,
        "tokens_analysed": token_count,
        "predicted_positive_rate": batch_positive_rate,
    }
    drift_warnings: list[str] = []
    text_stats = schema.get("text_stats") or {}
    if text_stats:
        base_mean = float(text_stats.get("mean_length", 0.0) or 0.0)
        if base_mean > 0 and (mean_length > 2 * base_mean or mean_length < 0.5 * base_mean):
            drift_warnings.append(
                f"Possible text drift: average input length {mean_length:.1f} characters differs strongly from "
                f"the training average {base_mean:.1f}."
            )
        base_positive = text_stats.get("positive_rate")
        if total >= 5 and base_positive is not None and batch_positive_rate is not None:
            if abs(batch_positive_rate - float(base_positive)) >= 0.25:
                drift_warnings.append(
                    f"Possible prediction-mix drift: {batch_positive_rate * 100:.0f}% of this batch was labelled "
                    f"'{positive}', compared with {float(base_positive) * 100:.0f}% of the training split."
                )
        if oov_rate is not None and token_count >= 3 and oov_rate >= 0.5:
            drift_warnings.append(
                f"Possible text drift: {oov_rate * 100:.0f}% of input tokens are not in the training vocabulary."
            )

    flagged_ratio = round(flagged / total, 4) if total else 0.0
    if flagged == 0:
        severity = "low"
        summary = "The model labelled every submitted text as benign. This does not prove the messages are safe; review context before closing."
    elif flagged_ratio >= 0.3 or flagged >= 5:
        severity = "high"
        summary = f"{flagged} of {total} texts were labelled non-benign. Verify the sender and links through trusted channels."
    else:
        severity = "medium"
        summary = f"{flagged} of {total} texts were labelled non-benign. Review the flagged items before acting."
    avg_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None
    top_labels = sorted(label_counts.items(), key=lambda kv: -kv[1])
    label_text = top_labels[0][0] if top_labels else (positive or "unknown")
    indicators = [{
        "code": "model_pattern",
        "label": label,
        "detail": f"{count} text(s) classified as {label}.",
    } for label, count in top_labels]
    indicators.append({
        "code": "input_stats",
        "label": "Batch input statistics",
        "detail": json.dumps(input_stats),
    })
    recommended = [
        "Verify unexpected requests through a known phone number or official app, never through links in the message.",
        "Do not share passwords, one-time codes or payment details based on messages classified as suspicious.",
        "Treat model labels as estimates; combine them with header, sender and context checks.",
    ]
    detection = ThreatDetection(
        user_id=user.id,
        category="phishing" if payload.task == "phishing_text" else "malicious_url",
        severity=severity,
        label=label_text,
        confidence=avg_confidence,
        source="text_detector",
        model_version_id=version.id,
        indicators_json=json.dumps(indicators),
        explanation=summary,
        details_json=json.dumps({
            "task": payload.task,
            "texts_analysed": total,
            "flagged_count": flagged,
            "label_counts": label_counts,
            "input_stats": input_stats,
            "drift_warnings": drift_warnings,
        }),
        status="open",
        created_at=utcnow(),
    )
    db.add(detection)
    db.commit()
    db.refresh(detection)
    if drift_warnings:
        maybe_queue_retrain(db, version, drift_warnings)
    return TextAnalysisResponse(
        engine=f"{version.name} ({version.algorithm})",
        model_name=version.name,
        model_version_id=version.id,
        model_confidence_note="Confidence values are uncalibrated model scores, not certainty. Raw text is not stored.",
        texts_analysed=total,
        flagged_count=flagged,
        benign_count=total - flagged,
        label_counts=label_counts,
        severity=severity,
        summary=summary,
        predictions=result_rows,
        drift_warnings=drift_warnings,
        input_stats=input_stats,
        detection_id=detection.id,
        recommended_actions=recommended,
        disclaimer=TEXT_DISCLAIMER,
    )


@router.get("/history/me")
def my_detection_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ThreatDetection).filter(ThreatDetection.user_id == user.id)
    total = query.count()
    rows = (
        query.order_by(ThreatDetection.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [_finding(db, r).model_dump() for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
