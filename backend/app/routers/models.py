"""ML model registry: training, evaluation, approval, activation and rollback."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.ml_training import (
    ALGORITHMS,
    artifact_exists as _artifact_exists,
    feature_schema as _feature_schema,
    load_artifact,
    metrics_of as _metrics_of,
    train_model,
)
from app.models import AdminAuditLog, Dataset, MLModelVersion, ModelTrainingRun, User, utcnow
from app.schemas import (
    ModelMetricsDetail,
    ModelMonitoringResponse,
    ModelTrainRequest,
    ModelTrainResponse,
    ModelVersionRow,
    TrainingRunRow,
)
from app.models import ThreatDetection
from app.dataset_service import profiles
from app.training_queue import active_run_for_task, queue_run

router = APIRouter(prefix="/api/v1/admin/models", tags=["models"], dependencies=[Depends(require_admin)])
catalog_router = APIRouter(prefix="/api/v1/models", tags=["models"])


def _json(raw: str | None, fallback):
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return fallback


def _audit(db: Session, actor: User, action: str, target_id: str | None, detail: dict) -> None:
    db.add(AdminAuditLog(
        actor_id=actor.id,
        action=action,
        target_type="model_version",
        target_id=target_id,
        detail=json.dumps(detail),
    ))


def _run_row(db: Session, run: ModelTrainingRun) -> TrainingRunRow:
    dataset = db.get(Dataset, run.dataset_id) if run.dataset_id else None
    return TrainingRunRow(
        id=run.id,
        task=run.task,
        dataset_id=run.dataset_id,
        dataset_name=dataset.name if dataset else None,
        algorithm=run.algorithm,
        status=run.status,
        error=run.error,
        params=_json(run.params_json, {}),
        metrics=_json(run.metrics_json, {}),
        model_version_id=run.model_version_id,
        created_at=run.started_at,
        completed_at=run.completed_at,
    )


def _version_row(db: Session, row: MLModelVersion) -> ModelVersionRow:
    dataset = db.get(Dataset, row.dataset_id) if row.dataset_id else None
    approver = db.get(User, row.approved_by) if row.approved_by else None
    metrics = _metrics_of(row)
    try:
        metrics_model = ModelMetricsDetail(**metrics)
    except Exception:  # noqa: BLE001 - tolerate older metric payloads
        metrics_model = ModelMetricsDetail()
    return ModelVersionRow(
        id=row.id,
        name=row.name,
        task=row.task,
        algorithm=row.algorithm,
        version=row.version,
        dataset_id=row.dataset_id,
        dataset_name=dataset.name if dataset else None,
        training_run_id=row.training_run_id,
        metrics=metrics_model,
        params=_json(row.params_json, {}),
        feature_schema=_feature_schema(row),
        status=row.status,
        is_active=bool(row.is_active),
        approved=row.approved_at is not None,
        approved_at=row.approved_at,
        approved_by_name=approver.full_name if approver else None,
        created_at=row.created_at,
        activated_at=row.activated_at,
        artifact_exists=_artifact_exists(row),
    )


def _list_payload(items: list, total: int, page: int, page_size: int) -> dict:
    return {"items": [i.model_dump() for i in items], "total": total, "page": page, "page_size": page_size}


def _training_in_progress(run: ModelTrainingRun) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={
            "code": "TRAINING_IN_PROGRESS",
            "message": "A training run for this task is already queued or running.",
            "run_id": run.id,
        },
    )


@router.get("/algorithms")
def list_algorithms():
    return {
        "algorithms": [{"key": k, "label": v} for k, v in ALGORITHMS.items()],
        "tasks": profiles(),
        "approval_required": True,
        "note": "New versions start inactive. An administrator must approve and then activate a version before it serves detections.",
    }


@router.get("/versions")
def list_versions(
    task: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = db.query(MLModelVersion)
    if task:
        query = query.filter(MLModelVersion.task == task)
    if status_filter:
        query = query.filter(MLModelVersion.status == status_filter)
    if active is not None:
        query = query.filter(MLModelVersion.is_active.is_(active))
    total = query.count()
    rows = (
        query.order_by(MLModelVersion.task, MLModelVersion.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return _list_payload([_version_row(db, r) for r in rows], total, page, page_size)


@router.get("/runs")
def list_runs(
    task: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = db.query(ModelTrainingRun)
    if task:
        query = query.filter(ModelTrainingRun.task == task)
    if status_filter:
        query = query.filter(ModelTrainingRun.status == status_filter)
    total = query.count()
    rows = (
        query.order_by(ModelTrainingRun.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return _list_payload([_run_row(db, r) for r in rows], total, page, page_size)


@router.post("/train", response_model=ModelTrainResponse)
def train_endpoint(
    payload: ModelTrainRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    dataset = db.get(Dataset, payload.dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DATASET_NOT_FOUND", "message": "Dataset not found."},
        )
    if dataset.task != payload.task:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "TASK_MISMATCH",
                "message": f"Dataset '{dataset.name}' is registered for '{dataset.task}', not '{payload.task}'.",
            },
        )
    if dataset.status == "invalid":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "DATASET_INVALID", "message": "Fix the dataset validation errors before training."},
        )
    if dataset.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DATASET_ARCHIVED", "message": "Archived datasets cannot train models."},
        )
    if payload.queue:
        run, existing = queue_run(
            db, dataset, payload.task, payload.algorithm, payload.test_size, admin.id, reason="admin_queued"
        )
        if existing is not None:
            raise _training_in_progress(existing)
        assert run is not None
        _audit(db, admin, "queue_train_model", None, {
            "task": payload.task,
            "algorithm": payload.algorithm,
            "dataset_id": dataset.id,
            "run_id": run.id,
        })
        db.commit()
        db.refresh(run)
        return ModelTrainResponse(run=_run_row(db, run), model_version=None)
    existing = active_run_for_task(db, payload.task)
    if existing is not None:
        raise _training_in_progress(existing)
    run, version = train_model(db, dataset, payload.task, payload.algorithm, payload.test_size, admin.id)
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "TRAINING_FAILED",
                "message": run.error or "Training failed.",
                "run_id": run.id,
            },
        )
    _audit(db, admin, "train_model", version.id, {
        "task": payload.task,
        "algorithm": payload.algorithm,
        "dataset_id": dataset.id,
        "version": version.version,
        "metrics": _metrics_of(version),
    })
    db.commit()
    db.refresh(run)
    db.refresh(version)
    return ModelTrainResponse(run=_run_row(db, run), model_version=_version_row(db, version))


@router.get("/runs/{run_id}", response_model=TrainingRunRow)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.get(ModelTrainingRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RUN_NOT_FOUND", "message": "Training run not found."},
        )
    return _run_row(db, run)


def _get_version(db: Session, version_id: str) -> MLModelVersion:
    row = db.get(MLModelVersion, version_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "MODEL_NOT_FOUND", "message": "Model version not found."},
        )
    return row


@router.post("/{version_id}/retrain", response_model=TrainingRunRow, status_code=status.HTTP_202_ACCEPTED)
def retrain_version(version_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get_version(db, version_id)
    if row.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_ARCHIVED", "message": "Archived model versions cannot be retrained."},
        )
    if not row.dataset_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DATASET_MISSING", "message": "This model version has no dataset to retrain from."},
        )
    dataset = db.get(Dataset, row.dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DATASET_MISSING", "message": "The training dataset no longer exists."},
        )
    if dataset.status == "invalid":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "DATASET_INVALID", "message": "Fix the dataset validation errors before retraining."},
        )
    if dataset.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DATASET_ARCHIVED", "message": "Archived datasets cannot train models."},
        )
    try:
        params = json.loads(row.params_json or "{}")
    except (TypeError, json.JSONDecodeError):
        params = {}
    try:
        test_size = float(params.get("test_size", 0.2))
    except (TypeError, ValueError):
        test_size = 0.2
    test_size = min(0.4, max(0.1, test_size))
    run, existing = queue_run(
        db, dataset, row.task, row.algorithm, test_size, admin.id,
        source_version_id=row.id, reason="admin_retrain",
    )
    if existing is not None:
        raise _training_in_progress(existing)
    assert run is not None
    _audit(db, admin, "retrain_model", row.id, {
        "task": row.task,
        "algorithm": row.algorithm,
        "dataset_id": dataset.id,
        "run_id": run.id,
    })
    db.commit()
    db.refresh(run)
    return _run_row(db, run)


def _activate(db: Session, actor: User, target: MLModelVersion, action: str, detail: dict | None = None) -> ModelVersionRow:
    if not _artifact_exists(target):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ARTIFACT_MISSING", "message": "The model artifact file is missing from storage."},
        )
    if target.approved_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "APPROVAL_REQUIRED", "message": "Approve this model version before activating it."},
        )
    if target.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_ARCHIVED", "message": "Archived model versions cannot be activated."},
        )
    previous = (
        db.query(MLModelVersion)
        .filter(MLModelVersion.task == target.task, MLModelVersion.is_active.is_(True), MLModelVersion.id != target.id)
        .all()
    )
    previous_ids = [p.id for p in previous]
    for p in previous:
        p.is_active = False
        p.status = "inactive"
    target.is_active = True
    target.status = "active"
    target.activated_at = utcnow()
    payload = {"task": target.task, "version": target.version, "previous_active_ids": previous_ids}
    if detail:
        payload.update(detail)
    _audit(db, actor, action, target.id, payload)
    db.commit()
    db.refresh(target)
    return _version_row(db, target)


@router.get("/{version_id}/monitoring", response_model=ModelMonitoringResponse)
def model_monitoring(version_id: str, db: Session = Depends(get_db)):
    row = _get_version(db, version_id)
    dataset = db.get(Dataset, row.dataset_id) if row.dataset_id else None
    detections = (
        db.query(ThreatDetection)
        .filter(ThreatDetection.model_version_id == row.id)
        .order_by(ThreatDetection.created_at.desc())
        .all()
    )
    now = utcnow()
    week_ago = now - timedelta(days=7)
    by_severity: dict[str, int] = {}
    by_status: dict[str, int] = {}
    for d in detections:
        by_severity[d.severity] = by_severity.get(d.severity, 0) + 1
        by_status[d.status] = by_status.get(d.status, 0) + 1
    reviewed = sum(1 for d in detections if d.status in {"confirmed", "false_positive"})
    fp_rate = (
        round(sum(1 for d in detections if d.status == "false_positive") / reviewed, 4)
        if reviewed else None
    )
    recent = [
        {
            "id": d.id,
            "category": d.category,
            "severity": d.severity,
            "label": d.label,
            "confidence": d.confidence,
            "status": d.status,
            "created_at": d.created_at.isoformat(),
        }
        for d in detections[:5]
    ]
    # Previous version comparison (real stored metrics only).
    previous = (
        db.query(MLModelVersion)
        .filter(MLModelVersion.task == row.task, MLModelVersion.version == row.version - 1)
        .first()
    )
    previous_payload = None
    if previous is not None:
        prev_metrics = _metrics_of(previous)
        cur_metrics = _metrics_of(row)
        previous_payload = {
            "id": previous.id,
            "name": previous.name,
            "version": previous.version,
            "accuracy": prev_metrics.get("accuracy"),
            "f1": prev_metrics.get("f1"),
            "accuracy_delta": (
                round((cur_metrics.get("accuracy") or 0) - (prev_metrics.get("accuracy") or 0), 4)
                if cur_metrics.get("accuracy") is not None and prev_metrics.get("accuracy") is not None
                else None
            ),
            "f1_delta": (
                round((cur_metrics.get("f1") or 0) - (prev_metrics.get("f1") or 0), 4)
                if cur_metrics.get("f1") is not None and prev_metrics.get("f1") is not None
                else None
            ),
        }

    schema = _feature_schema(row)
    drift_warnings: list[str] = []
    drift_events = 0
    for d in detections:
        try:
            details = json.loads(d.details_json or "{}")
        except (TypeError, json.JSONDecodeError):
            details = {}
        found = details.get("drift_warnings") if isinstance(details, dict) else None
        if not isinstance(found, list) or not found:
            continue
        drift_events += 1
        for warning in found:
            if isinstance(warning, str) and warning not in drift_warnings:
                drift_warnings.append(warning)
    drift_warnings = drift_warnings[:8]
    if schema.get("kind") == "tabular":
        if schema.get("training_stats"):
            drift_note = (
                "Tabular drift check: each uploaded batch compares feature means and ranges with the stored "
                "training-split statistics and records warnings on the detection. Static malware requests compare "
                "single values with the training mean and 3 standard deviations. These are basic signals, not a "
                f"statistical drift test. Stored drift events for this version: {drift_events}."
            )
        else:
            drift_note = (
                "This version has no stored training statistics, so drift checks cannot run. Retrain from the "
                f"dataset to store baseline statistics. Stored drift events for this version: {drift_events}."
            )
    else:
        if schema.get("text_stats"):
            drift_note = (
                "Text drift check: each text batch compares input length, unseen-token rate and predicted positive "
                "rate with the training-split baseline stored at training time. Warnings are recorded on the "
                "detection and summarised here. This is a basic signal, not a statistical drift test. "
                f"Stored drift events for this version: {drift_events}."
            )
        else:
            drift_note = (
                "This text version has no stored text baseline, so drift checks cannot run. Retrain to store length, "
                f"vocabulary and positive-rate statistics. Stored drift events for this version: {drift_events}."
            )

    age_days = max(0, (now - row.created_at).days)
    high_fp = reviewed >= 3 and (fp_rate or 0.0) >= 0.3
    retrain_reasons: list[str] = []
    if drift_events:
        retrain_reasons.append(f"{drift_events} detection(s) recorded drift warnings")
    if high_fp:
        retrain_reasons.append(f"{round((fp_rate or 0.0) * 100)}% of reviewed findings were false positives")
    if age_days > 90:
        retrain_reasons.append(f"version is {age_days} days old")
    if not detections:
        retrain_note = "No prediction history yet. No retraining signal can be derived until this version serves analyses."
    elif drift_events:
        retrain_note = (
            f"{drift_events} detection(s) recorded input drift warnings. Review the training data and retrain a new "
            "version. The new version stays inactive until an administrator approves and activates it."
        )
    elif high_fp:
        retrain_note = (
            f"Reviewers marked {round((fp_rate or 0.0) * 100)}% of reviewed findings as false positives "
            f"({reviewed} reviewed). Review the dataset and retrain a new version."
        )
    elif age_days > 90:
        retrain_note = f"This version is {age_days} days old. Consider retraining with fresher labelled data."
    else:
        retrain_note = (
            "No retraining signal from stored data. Cordon has no labelled production feedback loop, "
            "so this is not a claim that the model does not need retraining."
        )

    artifact_ok = _artifact_exists(row)
    artifact_size = Path(row.artifact_path).stat().st_size if artifact_ok else None
    return ModelMonitoringResponse(
        model_id=row.id,
        name=row.name,
        task=row.task,
        algorithm=row.algorithm,
        version=row.version,
        is_active=bool(row.is_active),
        approved=row.approved_at is not None,
        artifact_exists=artifact_ok,
        artifact_size_bytes=artifact_size,
        training_date=row.created_at,
        training_age_days=age_days,
        dataset_name=dataset.name if dataset else None,
        predictions_total=len(detections),
        predictions_last_7_days=sum(1 for d in detections if d.created_at >= week_ago),
        last_prediction_at=detections[0].created_at if detections else None,
        detections_by_severity=by_severity,
        detections_by_status=by_status,
        false_positive_rate=fp_rate,
        recent_detections=recent,
        previous_version=previous_payload,
        drift_monitoring=drift_note,
        retraining_note=retrain_note,
        retrain_recommended=bool(retrain_reasons),
        drift_events_total=drift_events,
        recent_drift_warnings=drift_warnings,
        metrics=_version_row(db, row).metrics.model_dump(),
    )


@router.post("/{version_id}/approve", response_model=ModelVersionRow)
def approve_version(version_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get_version(db, version_id)
    if row.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_ARCHIVED", "message": "Archived model versions cannot be approved."},
        )
    row.approved_by = admin.id
    row.approved_at = utcnow()
    _audit(db, admin, "approve_model", row.id, {"task": row.task, "version": row.version})
    db.commit()
    db.refresh(row)
    return _version_row(db, row)


@router.post("/{version_id}/activate", response_model=ModelVersionRow)
def activate_version(version_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get_version(db, version_id)
    return _activate(db, admin, row, "activate_model")


@router.post("/{version_id}/deactivate", response_model=ModelVersionRow)
def deactivate_version(version_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get_version(db, version_id)
    was_active = bool(row.is_active)
    row.is_active = False
    row.status = "inactive"
    _audit(db, admin, "deactivate_model", row.id, {"task": row.task, "version": row.version, "was_active": was_active})
    db.commit()
    db.refresh(row)
    return _version_row(db, row)


@router.post("/{version_id}/rollback", response_model=ModelVersionRow)
def rollback_model(version_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get_version(db, version_id)
    current = (
        db.query(MLModelVersion)
        .filter(MLModelVersion.task == row.task, MLModelVersion.is_active.is_(True))
        .first()
    )
    if current is not None and current.id == row.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ALREADY_ACTIVE", "message": "This model version is already active."},
        )
    if current is not None and row.version >= current.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ROLLBACK_REQUIRES_OLDER", "message": "Rollback must target an older model version."},
        )
    return _activate(db, admin, row, "rollback_model", {"from_version_id": current.id if current else None})


@router.post("/{version_id}/archive", response_model=ModelVersionRow)
def archive_version(version_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get_version(db, version_id)
    if row.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "MODEL_ACTIVE", "message": "Deactivate an active model version before archiving it."},
        )
    row.status = "archived"
    _audit(db, admin, "archive_model", row.id, {"task": row.task, "version": row.version})
    db.commit()
    db.refresh(row)
    return _version_row(db, row)


@catalog_router.get("/catalog")
def model_catalog(db: Session = Depends(get_db)):
    """Public read-only view of active production model versions."""
    rows = (
        db.query(MLModelVersion)
        .filter(MLModelVersion.is_active.is_(True))
        .order_by(MLModelVersion.task, MLModelVersion.version.desc())
        .all()
    )
    items = []
    for row in rows:
        items.append({
            "id": row.id,
            "name": row.name,
            "task": row.task,
            "algorithm": row.algorithm,
            "version": row.version,
            "metrics": _metrics_of(row),
            "feature_schema": _feature_schema(row),
            "activated_at": row.activated_at,
        })
    return {"items": items, "count": len(items)}
