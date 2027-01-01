"""Defensive education modules for Web Application Security and IoT Security."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.schemas import EducationModule, EducationModuleList
from app.security_modules import list_modules, module_by_domain

router = APIRouter(prefix="/api/v1/modules", tags=["modules"])


@router.get("", response_model=EducationModuleList)
def get_modules():
    return {"items": list_modules()}


@router.get("/{domain}", response_model=EducationModule)
def get_module(domain: str):
    module = module_by_domain(domain)
    if module is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "MODULE_NOT_FOUND", "message": "Education module not found."},
        )
    return module
