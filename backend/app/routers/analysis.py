"""ML-assisted message analysis, model metrics and opt-in history."""

from __future__ import annotations

import json
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.limiter import limiter
from app.ml_service import ml_service
from app.models import AnalysisHistory, ThreatDetection, User, utcnow
from app.schemas import AnalysisList, AnalysisRequest, AnalysisResponse, ModelCatalogResponse

router = APIRouter(prefix="/api/v1/analysis", tags=["analysis"])
RETENTION_DAYS = 30


@router.get("/models", response_model=ModelCatalogResponse)
def list_models():
    """Public read-only model evaluation metrics from the held-out dataset split."""
    return ml_service.model_catalog()


@router.post("", response_model=AnalysisResponse)
@limiter.limit(settings.rate_limit_analysis)
def analyse(
    request: Request,
    payload: AnalysisRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not ml_service.available:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "MODEL_UNAVAILABLE", "message": ml_service.error or "Model is not loaded."},
        )
    result = ml_service.analyse(
        payload.message_body,
        payload.sender_display,
        payload.subject,
        model_choice=payload.model_choice,
    )
    # Record a metadata-only threat finding for the administrator workspace.
    # Message text is never stored in threat_detections.
    severity = result.risk_level if result.classification != "likely_legitimate" else "low"
    detection = ThreatDetection(
        user_id=user.id,
        category="phishing",
        severity=severity,
        label=result.classification,
        confidence=result.model_score,
        source="analyser",
        indicators_json=json.dumps([h.model_dump() for h in result.indicators]),
        explanation=result.explanation,
        details_json=json.dumps({
            "model_name": result.model_name,
            "risk_score": result.risk_score,
            "risk_level": result.risk_level,
            "indicator_count": len(result.indicators),
        }),
        status="open",
        created_at=utcnow(),
    )
    db.add(detection)
    if not payload.save_to_history:
        db.commit()
    if payload.save_to_history:
        row = AnalysisHistory(
            user_id=user.id,
            classification=result.classification,
            model_name=result.model_name,
            model_score=result.model_score,
            risk_score=result.risk_score,
            risk_level=result.risk_level,
            indicators=json.dumps([h.model_dump() for h in result.indicators]),
            # Never store submitted message text unless the user explicitly opted in to BOTH flags.
            consented_message=payload.message_body if payload.consent_save_message else None,
            created_at=utcnow(),
            expires_at=utcnow() + timedelta(days=RETENTION_DAYS),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        result.saved_history_id = row.id
    return result


@router.get("/me", response_model=AnalysisList)
def my_analysis_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(AnalysisHistory).filter(
        AnalysisHistory.user_id == user.id,
        AnalysisHistory.expires_at > utcnow(),
    )
    total = query.count()
    rows = query.order_by(AnalysisHistory.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [
        {
            "id": r.id,
            "classification": r.classification,
            "model_name": r.model_name or "logistic_regression",
            "model_score": r.model_score,
            "risk_score": r.risk_score or 0,
            "risk_level": r.risk_level or "low",
            "indicators": json.loads(r.indicators),
            "created_at": r.created_at,
            "expires_at": r.expires_at,
        }
        for r in rows
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.delete("/me/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(analysis_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(AnalysisHistory).filter(
        AnalysisHistory.id == analysis_id,
        AnalysisHistory.user_id == user.id,
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ANALYSIS_NOT_FOUND", "message": "Saved analysis not found."},
        )
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
