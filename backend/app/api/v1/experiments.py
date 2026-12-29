"""Experiments CRUD and lifecycle endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models import Experiment, User
from app.schemas.studio import ExperimentCreateRequest, ExperimentDTO
from app.services.experiment_service import (
    compute_online_experiment_summary,
    transition_experiment_status,
)

router = APIRouter(prefix="/studio/experiments", tags=["experiments"])


def _to_dto(db: Session, exp: Experiment) -> ExperimentDTO:
    results = compute_online_experiment_summary(db, exp) if exp.experiment_type == "online" else (exp.results or {})
    return ExperimentDTO(
        id=exp.id,
        name=exp.name,
        hypothesis=exp.hypothesis,
        experiment_type=exp.experiment_type,
        status=exp.status,
        primary_metric=exp.primary_metric,
        secondary_metrics=list(exp.secondary_metrics or []),
        guardrail_metrics=list(exp.guardrail_metrics or []),
        control_config=dict(exp.control_config or {}),
        treatment_config=dict(exp.treatment_config or {}),
        traffic_split=exp.traffic_split,
        min_sample_size=exp.min_sample_size,
        results=results,
        provenance=exp.provenance,
        started_at=exp.started_at,
        ended_at=exp.ended_at,
        created_at=exp.created_at,
    )


@router.get("", response_model=list[ExperimentDTO])
def list_experiments(_op: User = Depends(require_operator), db: Session = Depends(get_db)) -> list[ExperimentDTO]:
    exps = db.scalars(select(Experiment).order_by(Experiment.created_at.desc())).all()
    return [_to_dto(db, e) for e in exps]


@router.post("", response_model=ExperimentDTO, status_code=201)
def create_experiment(
    payload: ExperimentCreateRequest,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> ExperimentDTO:
    exp = Experiment(**payload.model_dump())
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return _to_dto(db, exp)


@router.get("/{experiment_id}", response_model=ExperimentDTO)
def read_experiment(
    experiment_id: str,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> ExperimentDTO:
    exp = db.get(Experiment, experiment_id)
    if not exp:
        raise NotFoundError("Experiment", experiment_id)
    return _to_dto(db, exp)


@router.post("/{experiment_id}/start", response_model=ExperimentDTO)
def start_experiment(
    experiment_id: str,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> ExperimentDTO:
    exp = transition_experiment_status(db, experiment_id, "running", actor_user_id=operator.id)
    return _to_dto(db, exp)


@router.post("/{experiment_id}/pause", response_model=ExperimentDTO)
def pause_experiment(
    experiment_id: str,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> ExperimentDTO:
    exp = transition_experiment_status(db, experiment_id, "paused", actor_user_id=operator.id)
    return _to_dto(db, exp)
