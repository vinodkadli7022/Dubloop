"""Evaluation inspection and gate-enforced publication API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models import EvaluationRun, User
from app.schemas.studio import EvaluationDetailDTO, EvaluationRunDTO
from app.services.evaluation_service import (
    archive_game,
    evaluate_existing_game,
    publish_game_with_gates,
    serialize_evaluation_run,
)

router = APIRouter(prefix="/studio", tags=["evaluations"])


@router.get("/evaluations", response_model=list[EvaluationRunDTO])
def list_evaluations(
    decision: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> list[EvaluationRunDTO]:
    stmt = select(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(limit)
    if decision:
        stmt = stmt.where(EvaluationRun.decision == decision)
    runs = db.scalars(stmt).all()
    return [EvaluationRunDTO(**serialize_evaluation_run(db, r)) for r in runs]


@router.get("/evaluations/{evaluation_id}", response_model=EvaluationDetailDTO)
def read_evaluation_detail(
    evaluation_id: str,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> EvaluationDetailDTO:
    run = db.get(EvaluationRun, evaluation_id)
    if not run:
        raise NotFoundError("EvaluationRun", evaluation_id)
    return EvaluationDetailDTO(**serialize_evaluation_run(db, run, include_details=True))


@router.post("/games/{game_id}/evaluate", response_model=EvaluationDetailDTO)
def trigger_game_evaluation(
    game_id: str,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> EvaluationDetailDTO:
    run = evaluate_existing_game(db, game_id)
    return EvaluationDetailDTO(**serialize_evaluation_run(db, run, include_details=True))


@router.post("/games/{game_id}/publish")
def publish_game(
    game_id: str,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    game = publish_game_with_gates(db, game_id, actor_user_id=operator.id)
    return {
        "game_id": game.id,
        "status": game.status,
        "quality_score": game.quality_score,
        "published_at": game.published_at.isoformat() if game.published_at else None,
    }


@router.post("/games/{game_id}/archive")
def archive_game_endpoint(
    game_id: str,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    game = archive_game(db, game_id, actor_user_id=operator.id)
    return {"game_id": game.id, "status": game.status, "is_archived": game.is_archived}
