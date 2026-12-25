"""Public learning resources."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ResourceList, ResourcePublic
from app.models import LearningResource

router = APIRouter(prefix="/api/v1/resources", tags=["resources"])


@router.get("", response_model=ResourceList)
def list_resources(category: str | None = None, db: Session = Depends(get_db)):
    query = db.query(LearningResource)
    if category:
        query = query.filter(LearningResource.category == category)
    rows = query.order_by(LearningResource.category, LearningResource.title).all()
    return {"items": rows}


@router.get("/{resource_id}", response_model=ResourcePublic)
def get_resource(resource_id: str, db: Session = Depends(get_db)):
    row = db.query(LearningResource).filter(
        (LearningResource.id == resource_id) | (LearningResource.slug == resource_id)
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RESOURCE_NOT_FOUND", "message": "Resource not found."},
        )
    return row
