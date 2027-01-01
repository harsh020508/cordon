"""Administrator threat intelligence workspace backed by stored detection findings."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import AdminAuditLog, ThreatDetection, User, utcnow
from app.schemas import DetectionFinding, DetectionFindingList, ProgressPoint, ThreatStatusUpdate, ThreatSummary

router = APIRouter(prefix="/api/v1/admin/threats", tags=["threats"], dependencies=[Depends(require_admin)])

CATEGORIES = ["phishing", "network_intrusion", "malware"]
SEVERITIES = ["low", "medium", "high"]
STATUSES = ["open", "confirmed", "false_positive"]


def _safe(raw: str, fallback):
    try:
        return json.loads(raw or "")
    except (TypeError, json.JSONDecodeError):
        return fallback


def _finding(row: ThreatDetection) -> DetectionFinding:
    return DetectionFinding(
        id=row.id,
        category=row.category,
        severity=row.severity,
        label=row.label,
        confidence=row.confidence,
        source=row.source,
        model_version_id=row.model_version_id,
        indicators=_safe(row.indicators_json, []),
        explanation=row.explanation,
        details=_safe(row.details_json, {}),
        status=row.status,
        created_at=row.created_at,
        reviewed_at=row.reviewed_at,
    )


def _parse_date(value: str | None, end: bool = False) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_DATE", "message": "Use an ISO date such as 2026-12-24."},
        )
    return dt.replace(hour=23, minute=59, second=59) if end and len(value) == 10 else dt


@router.get("", response_model=DetectionFindingList)
def list_threats(
    category: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = db.query(ThreatDetection)
    if category:
        query = query.filter(ThreatDetection.category == category)
    if severity:
        query = query.filter(ThreatDetection.severity == severity)
    if status_filter:
        query = query.filter(ThreatDetection.status == status_filter)
    start, end = _parse_date(date_from), _parse_date(date_to, end=True)
    if start:
        query = query.filter(ThreatDetection.created_at >= start)
    if end:
        query = query.filter(ThreatDetection.created_at <= end)
    total = query.count()
    rows = (
        query.order_by(ThreatDetection.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {"items": [_finding(r).model_dump() for r in rows], "total": total, "page": page, "page_size": page_size}


@router.get("/summary", response_model=ThreatSummary)
def threat_summary(
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(ThreatDetection)
    start, end = _parse_date(date_from), _parse_date(date_to, end=True)
    if start:
        query = query.filter(ThreatDetection.created_at >= start)
    if end:
        query = query.filter(ThreatDetection.created_at <= end)
    rows = query.all()
    today = utcnow().date()
    days = 14
    day_start = today - timedelta(days=days - 1)
    counts = {day_start + timedelta(days=i): 0 for i in range(days)}
    for r in rows:
        d = r.created_at.date()
        if d in counts:
            counts[d] += 1
    return ThreatSummary(
        total=len(rows),
        open=sum(1 for r in rows if r.status == "open"),
        confirmed=sum(1 for r in rows if r.status == "confirmed"),
        false_positive=sum(1 for r in rows if r.status == "false_positive"),
        by_category=dict(Counter(r.category for r in rows)),
        by_severity=dict(Counter(r.severity for r in rows)),
        by_status=dict(Counter(r.status for r in rows)),
        daily=[ProgressPoint(date=d.isoformat(), completed=counts[d], correct=0) for d in sorted(counts)],
    )


@router.patch("/{finding_id}", response_model=DetectionFinding)
def update_threat_status(
    finding_id: str,
    payload: ThreatStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    row = db.get(ThreatDetection, finding_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DETECTION_NOT_FOUND", "message": "Detection finding not found."},
        )
    previous = row.status
    row.status = payload.status
    row.reviewed_by = admin.id
    row.reviewed_at = utcnow()
    db.add(AdminAuditLog(
        actor_id=admin.id,
        action="review_detection",
        target_type="threat_detection",
        target_id=row.id,
        detail=json.dumps({"from": previous, "to": payload.status, "category": row.category}),
    ))
    db.commit()
    db.refresh(row)
    return _finding(row)
