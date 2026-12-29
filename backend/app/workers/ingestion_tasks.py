"""Asynchronous trend ingestion Celery task."""

from __future__ import annotations

import asyncio

from app.db.session import get_session_factory
from app.services.trend_service import ingest_trends
from app.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
    soft_time_limit=120,
)
def run_trend_ingestion_task(self, include_live: bool | None = None) -> dict:
    db = get_session_factory()()
    try:
        return asyncio.run(ingest_trends(db, include_live=include_live))
    finally:
        db.close()
