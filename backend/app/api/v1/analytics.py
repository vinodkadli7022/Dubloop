"""Studio analytics endpoints with explicit provenance filtering."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.db.session import get_db
from app.models import User
from app.services.analytics_service import (
    get_category_analytics,
    get_funnel_analytics,
    get_game_analytics,
    get_generation_analytics,
    get_overview_analytics,
)

router = APIRouter(prefix="/studio/analytics", tags=["analytics"])


@router.get("/overview")
def overview(
    provenance: str = Query(default="all", pattern="^(real|synthetic|all)$"),
    days: int = Query(default=30, ge=0, le=365),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    return get_overview_analytics(db, provenance=provenance, days=days)


@router.get("/categories")
def categories(
    provenance: str = Query(default="all", pattern="^(real|synthetic|all)$"),
    days: int = Query(default=30, ge=0, le=365),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> list[dict]:
    return get_category_analytics(db, provenance=provenance, days=days)


@router.get("/games")
def games(
    provenance: str = Query(default="all", pattern="^(real|synthetic|all)$"),
    limit: int = Query(default=30, ge=1, le=100),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> list[dict]:
    return get_game_analytics(db, provenance=provenance, limit=limit)


@router.get("/funnel")
def funnel(
    provenance: str = Query(default="all", pattern="^(real|synthetic|all)$"),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    return get_funnel_analytics(db, provenance=provenance)


@router.get("/generation")
def generation(_op: User = Depends(require_operator), db: Session = Depends(get_db)) -> dict:
    return get_generation_analytics(db)
