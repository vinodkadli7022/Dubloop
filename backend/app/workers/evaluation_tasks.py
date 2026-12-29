"""Asynchronous content evaluation Celery task."""

from __future__ import annotations

from app.db.session import get_session_factory
from app.services.evaluation_service import evaluate_existing_game
from app.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    max_retries=2,
    soft_time_limit=90,
)
def run_evaluation_task(self, game_id: str) -> dict:
    db = get_session_factory()()
    try:
        run = evaluate_existing_game(db, game_id)
        return {"evaluation_id": run.id, "decision": run.decision, "quality_score": run.quality_score}
    finally:
        db.close()
