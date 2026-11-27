"""API routes. All endpoints return JSON and are backend-agnostic (see providers.py)."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from .providers import get_provider

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/meta")
def meta():
    return get_provider().meta()


@router.get("/kpis")
def kpis():
    return get_provider().kpis()


@router.get("/spend/by-category")
def spend_by_category():
    return get_provider().spend_by_category()


@router.get("/spend/by-business-unit")
def spend_by_business_unit():
    return get_provider().spend_by_business_unit()


@router.get("/spend/by-supplier")
def spend_by_supplier():
    return get_provider().spend_by_supplier()


@router.get("/spend/by-application")
def spend_by_application():
    return get_provider().spend_by_application()


@router.get("/spend/monthly")
def spend_monthly():
    return get_provider().spend_monthly()


@router.get("/suppliers")
def suppliers():
    return get_provider().suppliers()


@router.get("/contracts/expiry")
def contracts_expiry():
    return get_provider().contracts_expiry()


@router.get("/risk/summary")
def risk_summary():
    return get_provider().risk_summary()


@router.get("/ai/value")
def ai_value():
    return get_provider().ai_value()


@router.get("/forecast")
def forecast(group_type: str | None = None, group_value: str | None = None):
    return get_provider().forecast(group_type, group_value)


class AskRequest(BaseModel):
    question: str


@router.post("/genie/ask")
def genie_ask(req: AskRequest):
    return get_provider().ask(req.question)
