"""Administrator dataset management: upload, preview, validate, archive, delete."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import require_admin
from app.models import AdminAuditLog, Dataset, MLModelVersion, ModelTrainingRun, User, utcnow
from app.dataset_service import (
    ALL_TASKS,
    TASK_PROFILES,
    detect_format,
    parse_rows,
    profiles,
    save_dataset_file,
    validate_dataset,
)
from app.schemas import DatasetDetail, DatasetProfileList, DatasetSummary, DatasetValidation

router = APIRouter(prefix="/api/v1/admin/datasets", tags=["datasets"], dependencies=[Depends(require_admin)])

PREVIEW_ROWS = 8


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
        target_type="dataset",
        target_id=target_id,
        detail=json.dumps(detail),
    ))


def _serialize(db: Session, row: Dataset, detail: bool = False) -> DatasetSummary:
    validation = DatasetValidation(**_json(row.validation_json, {})) if row.validation_json else DatasetValidation()
    models = db.query(MLModelVersion).filter(MLModelVersion.dataset_id == row.id).all()
    uploader = db.get(User, row.uploaded_by) if row.uploaded_by else None
    base = dict(
        id=row.id,
        name=row.name,
        filename=row.filename,
        format=row.format,
        task=row.task,
        size_bytes=row.size_bytes,
        row_count=row.row_count,
        column_count=row.column_count,
        columns=_json(row.columns_json, []),
        status=row.status,
        validation=validation,
        created_at=row.created_at,
        uploaded_by=row.uploaded_by,
        uploaded_by_name=uploader.full_name if uploader else None,
        archived_at=row.archived_at,
        used_by_models=len(models),
    )
    if detail:
        runs = (
            db.query(ModelTrainingRun)
            .filter(ModelTrainingRun.dataset_id == row.id)
            .order_by(ModelTrainingRun.started_at.desc())
            .limit(20)
            .all()
        )
        return DatasetDetail(
            **base,
            preview=_json(row.preview_json, []),
            used_by_model_names=[m.name for m in models],
            used_by_runs=[
                {
                    "id": r.id,
                    "task": r.task,
                    "algorithm": r.algorithm,
                    "status": r.status,
                    "created_at": r.started_at.isoformat(),
                }
                for r in runs
            ],
        )
    return DatasetSummary(**base)


def _get(db: Session, dataset_id: str) -> Dataset:
    row = db.get(Dataset, dataset_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DATASET_NOT_FOUND", "message": "Dataset not found."},
        )
    return row


@router.get("/schemas", response_model=DatasetProfileList)
def dataset_schemas():
    return {"items": profiles()}


@router.get("")
def list_datasets(
    task: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = db.query(Dataset)
    if task:
        query = query.filter(Dataset.task == task)
    if status_filter:
        query = query.filter(Dataset.status == status_filter)
    if q and q.strip():
        query = query.filter(Dataset.name.ilike(f"%{q.strip()}%"))
    total = query.count()
    rows = query.order_by(Dataset.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_serialize(db, r).model_dump() for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("", response_model=DatasetDetail, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    task: str = Form(...),
    name: str = Form(default=""),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if task not in ALL_TASKS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_TASK", "message": "Choose a supported ML task."},
        )
    fmt = detect_format(file.filename or "")
    if fmt is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "UNSUPPORTED_FORMAT", "message": "Upload a .csv or .json dataset."},
        )
    raw = await file.read(settings.max_dataset_bytes + 1)
    if len(raw) > settings.max_dataset_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={
                "code": "DATASET_TOO_LARGE",
                "message": f"Dataset exceeds the {settings.max_dataset_bytes // (1024 * 1024)} MB limit.",
            },
        )
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY_FILE", "message": "The uploaded file is empty."},
        )
    try:
        rows, columns = parse_rows(raw, fmt)
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "DATASET_PARSE_ERROR", "message": f"Could not read dataset: {exc}"},
        )
    validation = validate_dataset(task, rows, columns)
    path, stored_name = save_dataset_file(raw, file.filename or f"dataset.{fmt}")
    dataset = Dataset(
        name=(name.strip() or Path(file.filename or "dataset").stem)[:160],
        filename=stored_name,
        format=fmt,
        task=task,
        size_bytes=len(raw),
        row_count=len(rows),
        column_count=len(columns),
        columns_json=json.dumps(columns),
        preview_json=json.dumps(rows[:PREVIEW_ROWS], default=str),
        validation_json=json.dumps(validation),
        status="validated" if validation["valid"] else "invalid",
        storage_path=str(path),
        uploaded_by=admin.id,
    )
    db.add(dataset)
    db.flush()
    _audit(db, admin, "upload_dataset", dataset.id, {
        "name": dataset.name, "task": task, "rows": len(rows), "valid": validation["valid"],
    })
    db.commit()
    db.refresh(dataset)
    return _serialize(db, dataset, detail=True)


@router.get("/{dataset_id}", response_model=DatasetDetail)
def get_dataset(dataset_id: str, db: Session = Depends(get_db)):
    return _serialize(db, _get(db, dataset_id), detail=True)


@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: str,
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    row = _get(db, dataset_id)
    preview = _json(row.preview_json, [])
    return {"columns": _json(row.columns_json, []), "rows": preview[:limit], "preview_available": len(preview)}


@router.post("/{dataset_id}/validate", response_model=DatasetSummary)
def revalidate_dataset(dataset_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get(db, dataset_id)
    if row.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DATASET_ARCHIVED", "message": "Archived datasets cannot be revalidated."},
        )
    path = Path(row.storage_path)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DATASET_FILE_MISSING", "message": "Dataset file is missing from storage."},
        )
    try:
        rows, columns = parse_rows(path.read_bytes(), row.format)
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "DATASET_PARSE_ERROR", "message": f"Could not read dataset: {exc}"},
        )
    validation = validate_dataset(row.task, rows, columns)
    row.columns_json = json.dumps(columns)
    row.row_count = len(rows)
    row.column_count = len(columns)
    row.preview_json = json.dumps(rows[:PREVIEW_ROWS], default=str)
    row.validation_json = json.dumps(validation)
    row.status = "validated" if validation["valid"] else "invalid"
    _audit(db, admin, "validate_dataset", row.id, {"valid": validation["valid"]})
    db.commit()
    db.refresh(row)
    return _serialize(db, row)


@router.post("/{dataset_id}/archive", response_model=DatasetSummary)
def archive_dataset(dataset_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get(db, dataset_id)
    row.status = "archived"
    row.archived_at = utcnow()
    _audit(db, admin, "archive_dataset", row.id, {"name": row.name})
    db.commit()
    db.refresh(row)
    return _serialize(db, row)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: str, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    row = _get(db, dataset_id)
    used_by_models = db.query(MLModelVersion).filter(MLModelVersion.dataset_id == row.id).count()
    referenced_runs = db.query(ModelTrainingRun.id).filter(ModelTrainingRun.dataset_id == row.id).first()
    if used_by_models or referenced_runs is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DATASET_IN_USE",
                "message": "This dataset is linked to training runs or model versions and kept for the audit trail. Archive it instead.",
            },
        )
    path = Path(row.storage_path)
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass
    _audit(db, admin, "delete_dataset", row.id, {"name": row.name, "task": row.task})
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
