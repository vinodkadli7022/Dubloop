"""Asynchronous game generation Celery task."""

from __future__ import annotations

from app.db.session import get_session_factory
from app.services.generation_service import execute_generation_job
from app.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=2,
    soft_time_limit=180,
)
def run_generation_job_task(self, job_id: str) -> dict:
    db = get_session_factory()()
    try:
        job = execute_generation_job(db, job_id)
        return {"job_id": job.id, "status": job.status, "final_decision": job.final_decision}
    finally:
        db.close()
