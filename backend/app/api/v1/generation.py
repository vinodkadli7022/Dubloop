"""Async game generation job API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models import GenerationJob, User
from app.schemas.studio import GenerationJobCreateRequest, GenerationJobDTO
from app.services.generation_service import create_generation_job, serialize_job
from app.workers.dispatcher import dispatch_generation_job

router = APIRouter(prefix="/studio/generation", tags=["generation"])


@router.post("/jobs", response_model=GenerationJobDTO, status_code=202)
def enqueue_generation_job(
    payload: GenerationJobCreateRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> GenerationJobDTO:
    settings = get_settings()
    check_rate_limit(f"gen:{operator.id}", limit=settings.rate_limit_generation_per_minute)
    params = payload.model_dump(mode="json")
    job = create_generation_job(
        db,
        params=params,
        requested_by_user_id=operator.id,
        idempotency_key=idempotency_key,
    )
    if job.status == "QUEUED":
        dispatch_generation_job(job.id)
    return GenerationJobDTO(**serialize_job(db, job))


@router.get("/jobs", response_model=list[GenerationJobDTO])
def list_generation_jobs(
    limit: int = 30,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> list[GenerationJobDTO]:
    jobs = db.scalars(
        select(GenerationJob).order_by(GenerationJob.created_at.desc()).limit(min(limit, 100))
    ).all()
    return [GenerationJobDTO(**serialize_job(db, j)) for j in jobs]


@router.get("/jobs/{job_id}", response_model=GenerationJobDTO)
def read_generation_job(
    job_id: str,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> GenerationJobDTO:
    job = db.get(GenerationJob, job_id)
    if not job:
        raise NotFoundError("GenerationJob", job_id)
    return GenerationJobDTO(**serialize_job(db, job, include_attempts=True))


@router.post("/jobs/{job_id}/retry", response_model=GenerationJobDTO, status_code=202)
def retry_generation_job(
    job_id: str,
    operator: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> GenerationJobDTO:
    job = db.get(GenerationJob, job_id)
    if not job:
        raise NotFoundError("GenerationJob", job_id)
    new_job = create_generation_job(
        db,
        params=dict(job.params or {}),
        requested_by_user_id=operator.id,
    )
    dispatch_generation_job(new_job.id)
    return GenerationJobDTO(**serialize_job(db, new_job))
