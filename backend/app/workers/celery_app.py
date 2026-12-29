"""Celery application configuration with Beat schedules and dedicated queues."""

from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "dubloop",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.workers.ingestion_tasks",
        "app.workers.generation_tasks",
        "app.workers.evaluation_tasks",
        "app.workers.learning_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_default_queue="default",
    task_routes={
        "app.workers.ingestion_tasks.*": {"queue": "ingestion"},
        "app.workers.generation_tasks.*": {"queue": "generation"},
        "app.workers.evaluation_tasks.*": {"queue": "evaluation"},
        "app.workers.learning_tasks.*": {"queue": "learning"},
    },
    beat_schedule={
        "ingest-trends-periodic": {
            "task": "app.workers.ingestion_tasks.run_trend_ingestion_task",
            "schedule": crontab(minute=f"*/{max(5, settings.trend_ingestion_interval_minutes)}"),
            "args": [None],
        },
        "learning-cycle-periodic": {
            "task": "app.workers.learning_tasks.run_learning_cycle_task",
            "schedule": crontab(minute=0, hour=f"*/{max(1, settings.learning_interval_minutes // 60)}"),
            "args": ["real"],
        },
    },
)
