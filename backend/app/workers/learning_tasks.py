"""Asynchronous learning cycle Celery task."""

from __future__ import annotations

from app.db.session import get_session_factory
from app.services.learning_service import run_learning_cycle
from app.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    max_retries=2,
    soft_time_limit=120,
)
def run_learning_cycle_task(self, provenance: str = "real") -> dict:
    db = get_session_factory()()
    try:
        cycle = run_learning_cycle(db, provenance=provenance)
        return {"cycle_id": cycle.id, "cycle_number": cycle.cycle_number, "events_processed": cycle.events_processed}
    finally:
        db.close()
