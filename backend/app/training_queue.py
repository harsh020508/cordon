"""In-process background training queue and retraining helpers.

Training jobs are stored in the database with status ``queued`` and are
processed one at a time by a single worker thread. Queue state is visible
through the training-run endpoints so administrators can poll progress. New
model versions are never approved or activated automatically.
"""

from __future__ import annotations

import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.ml_training import execute_training
from app.models import AdminAuditLog, Dataset, MLModelVersion, ModelTrainingRun, utcnow

logger = logging.getLogger("cordon.training")

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="cordon-train")
_queue_lock = threading.Lock()


def active_run_for_task(db: Session, task: str) -> ModelTrainingRun | None:
    return (
        db.query(ModelTrainingRun)
        .filter(
            ModelTrainingRun.task == task,
            ModelTrainingRun.status.in_(["queued", "running"]),
        )
        .order_by(ModelTrainingRun.started_at.desc())
        .first()
    )


def queue_run(
    db: Session,
    dataset: Dataset,
    task: str,
    algorithm: str,
    test_size: float,
    actor_id: str | None,
    source_version_id: str | None = None,
    reason: str | None = None,
    after_version: MLModelVersion | None = None,
) -> tuple[ModelTrainingRun | None, ModelTrainingRun | None]:
    """Queue one run for a task. Returns ``(run, existing)``.

    Only one queued or running run per task is allowed. The lock closes the
    gap between checking for an active run and inserting the new one in this
    process. When ``after_version`` is given, the run is skipped if a newer
    non-archived version exists for the same task.
    """
    with _queue_lock:
        existing = active_run_for_task(db, task)
        if existing is not None:
            return None, existing
        if after_version is not None:
            newer = (
                db.query(MLModelVersion)
                .filter(
                    MLModelVersion.task == after_version.task,
                    MLModelVersion.version > after_version.version,
                    MLModelVersion.status != "archived",
                )
                .first()
            )
            if newer is not None:
                return None, None
        run = ModelTrainingRun(
            task=task,
            dataset_id=dataset.id,
            algorithm=algorithm,
            status="queued",
            params_json=json.dumps({
                "test_size": test_size,
                "seed": 42,
                "queued": True,
                "retrain_of": source_version_id,
                "reason": reason,
            }),
            created_by=actor_id,
            started_at=utcnow(),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        enqueue_run(run.id, db.get_bind())
        return run, None


def _engine_of(bind):
    return getattr(bind, "engine", bind)


def enqueue_run(run_id: str, bind=None) -> None:
    if bind is None:
        from app.database import engine

        bind = engine
    _executor.submit(_process_run, run_id, _engine_of(bind))


def _process_run(run_id: str, engine) -> None:
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = SessionLocal()
    try:
        run = db.get(ModelTrainingRun, run_id)
        if run is None or run.status != "queued":
            return
        run.status = "running"
        db.commit()
        dataset = db.get(Dataset, run.dataset_id) if run.dataset_id else None
        if dataset is None:
            run.status = "failed"
            run.error = "Dataset not found."
            run.completed_at = utcnow()
            db.commit()
            return
        try:
            params = json.loads(run.params_json or "{}")
        except (TypeError, json.JSONDecodeError):
            params = {}
        try:
            test_size = float(params.get("test_size", 0.2))
        except (TypeError, ValueError):
            test_size = 0.2
        test_size = min(0.4, max(0.1, test_size))
        # End the read transaction before the CPU-heavy fit so other requests
        # are not blocked on SQLite locks.
        db.commit()
        version = execute_training(db, run, dataset, run.task, run.algorithm, test_size, run.created_by)
        if version is not None:
            db.add(AdminAuditLog(
                actor_id=run.created_by,
                action="complete_queued_training",
                target_type="model_version",
                target_id=version.id,
                detail=json.dumps({
                    "run_id": run.id,
                    "task": run.task,
                    "algorithm": run.algorithm,
                    "version": version.version,
                }),
            ))
            db.commit()
    except Exception as exc:  # noqa: BLE001 - background job must never crash the worker
        logger.exception("Queued training run %s failed", run_id)
        try:
            db.rollback()
            stored = db.get(ModelTrainingRun, run_id)
            if stored is not None and stored.status in {"queued", "running"}:
                stored.status = "failed"
                stored.error = str(exc)[:2000]
                stored.completed_at = utcnow()
                db.commit()
        except Exception:  # noqa: BLE001
            logger.exception("Could not record failure for training run %s", run_id)
    finally:
        db.close()


def recover_pending_runs(engine=None) -> None:
    """Resume queued runs and mark interrupted runs after a process restart."""
    if engine is None:
        from app.database import engine as default_engine

        engine = default_engine
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    db = SessionLocal()
    try:
        running = db.query(ModelTrainingRun).filter(ModelTrainingRun.status == "running").all()
        for run in running:
            run.status = "failed"
            run.error = "Training was interrupted by a server restart. Start the training again."
            run.completed_at = utcnow()
        queued = db.query(ModelTrainingRun).filter(ModelTrainingRun.status == "queued").all()
        queued_ids = [run.id for run in queued]
        db.commit()
    except Exception:  # noqa: BLE001 - e.g. tables not created yet
        db.rollback()
        queued_ids = []
    finally:
        db.close()
    for run_id in queued_ids:
        enqueue_run(run_id, engine)


def maybe_queue_retrain(
    db: Session,
    version,
    warnings: list[str],
    actor_id: str | None = None,
) -> ModelTrainingRun | None:
    """Queue a retraining run when drift is detected and auto-retrain is enabled.

    The new version stays unapproved and inactive until an administrator
    reviews and activates it. A newer non-archived version for the same task
    suppresses another automatic run, so an active drifted model does not
    queue a new job on every request.
    """
    if not settings.auto_retrain_on_drift or not warnings:
        return None
    if version is None or not version.dataset_id:
        return None
    dataset = db.get(Dataset, version.dataset_id)
    if dataset is None or dataset.status in {"invalid", "archived"}:
        return None
    try:
        params = json.loads(version.params_json or "{}")
    except (TypeError, json.JSONDecodeError):
        params = {}
    try:
        test_size = float(params.get("test_size", 0.2))
    except (TypeError, ValueError):
        test_size = 0.2
    test_size = min(0.4, max(0.1, test_size))
    reason = warnings[0][:400]
    run, existing = queue_run(
        db,
        dataset,
        version.task,
        version.algorithm,
        test_size,
        actor_id,
        source_version_id=version.id,
        reason="auto_drift",
        after_version=version,
    )
    if run is None or existing is not None:
        return None
    db.add(AdminAuditLog(
        actor_id=actor_id,
        action="auto_retrain_model",
        target_type="model_version",
        target_id=version.id,
        detail=json.dumps({
            "run_id": run.id,
            "task": version.task,
            "reason": reason,
            "trigger": "drift_warning",
        }),
    ))
    db.commit()
    return run
