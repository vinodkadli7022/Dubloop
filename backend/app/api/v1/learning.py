"""Learning Engine API endpoints: strategies, cycle history, manual run, and rollback."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.core.config import get_settings
from app.db.session import get_db
from app.models import LearningCycle, User
from app.schemas.studio import RollbackLearningRequest, RunLearningCycleRequest, StrategyDTO
from app.services.learning_service import (
    list_strategies_with_stats,
    rollback_learning_cycle,
    run_learning_cycle,
)

router = APIRouter(prefix="/studio/learning", tags=["learning"])


@router.get("/strategies", response_model=list[StrategyDTO])
def read_strategies(
    provenance: str = Query(default="synthetic", pattern="^(real|synthetic)$"),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> list[StrategyDTO]:
    return [StrategyDTO(**s) for s in list_strategies_with_stats(db, provenance=provenance)]


@router.get("/cycles")
def read_cycles(
    provenance: str | None = Query(default=None, pattern="^(real|synthetic)$"),
    limit: int = Query(default=20, ge=1, le=50),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    settings = get_settings()
    stmt = select(LearningCycle).order_by(LearningCycle.started_at.desc()).limit(limit)
    if provenance:
        stmt = stmt.where(LearningCycle.provenance == provenance)
    cycles = db.scalars(stmt).all()
    return {
        "guardrails": {
            "min_exploration": settings.learning_min_exploration,
            "min_evidence": settings.learning_min_evidence,
            "max_shift_per_cycle": settings.learning_max_shift_per_cycle,
            "quality_floor": settings.learning_quality_floor,
            "interval_minutes": settings.learning_interval_minutes,
        },
        "cycles": [
            {
                "id": c.id,
                "cycle_number": c.cycle_number,
                "provenance": c.provenance,
                "status": c.status,
                "algorithm": c.algorithm,
                "exploration_rate": c.exploration_rate,
                "events_processed": c.events_processed,
                "before_weights": c.before_weights,
                "after_weights": c.after_weights,
                "rationale": c.rationale,
                "category_trends": c.category_trends,
                "guardrails_triggered": c.guardrails_triggered,
                "rolled_back_from_id": c.rolled_back_from_id,
                "started_at": c.started_at.isoformat(),
                "completed_at": c.completed_at.isoformat() if c.completed_at else None,
            }
            for c in cycles
        ],
    }


@router.post("/run")
def trigger_learning_cycle(
    payload: RunLearningCycleRequest,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    cycle = run_learning_cycle(
        db,
        provenance=payload.provenance,
        force=payload.force,
        actor_user_id=operator.id,
    )
    return {
        "id": cycle.id,
        "cycle_number": cycle.cycle_number,
        "provenance": cycle.provenance,
        "events_processed": cycle.events_processed,
        "before_weights": cycle.before_weights,
        "after_weights": cycle.after_weights,
        "rationale": cycle.rationale,
        "guardrails_triggered": cycle.guardrails_triggered,
    }


@router.post("/rollback")
def rollback_cycle(
    payload: RollbackLearningRequest,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    cycle = rollback_learning_cycle(
        db,
        cycle_id=payload.cycle_id,
        provenance=payload.provenance,
        actor_user_id=operator.id,
    )
    return {
        "id": cycle.id,
        "after_weights": cycle.after_weights,
        "rationale": cycle.rationale,
    }
