"""Task dispatcher routing to Celery when configured or safe local background threads in dev."""

from __future__ import annotations

import threading

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.session import get_session_factory
from app.services.generation_service import execute_generation_job

logger = get_logger(__name__)


def dispatch_generation_job(job_id: str) -> str:
    """Enqueue a generation job via Celery or run cleanly in a local worker thread/sync mode."""
    settings = get_settings()
    if settings.task_execution_mode == "sync":
        db = get_session_factory()()
        try:
            execute_generation_job(db, job_id)
        finally:
            db.close()
        return "sync"

    if settings.task_execution_mode == "celery":
        try:
            from app.workers.generation_tasks import run_generation_job_task

            run_generation_job_task.delay(job_id)
            return "celery"
        except Exception as exc:
            logger.warning(
                "celery_dispatch_failed_falling_back_to_local_thread",
                extra={"structured": {"job_id": job_id, "error": str(exc)}},
            )

    # Local dev daemon thread executes asynchronously so HTTP POST returns 202 immediately.
    def _runner() -> None:
        db = get_session_factory()()
        try:
            execute_generation_job(db, job_id)
        finally:
            db.close()

    t = threading.Thread(target=_runner, name=f"dubloop-gen-{job_id[:8]}", daemon=True)
    t.start()
    return "local_thread"


def check_worker_status() -> dict:
    settings = get_settings()
    if settings.task_execution_mode in {"local", "sync"}:
        return {
            "status": "local_mode",
            "mode": settings.task_execution_mode,
            "workers_online": 0,
            "note": "Running in-process/thread task dispatcher (Redis/Celery worker optional in local demo mode).",
        }
    try:
        from app.workers.celery_app import celery_app

        inspect = celery_app.control.inspect(timeout=1.0)
        pings = inspect.ping() if inspect else None
        count = len(pings) if isinstance(pings, dict) else 0
        return {
            "status": "ok" if count > 0 else "degraded",
            "mode": "celery",
            "workers_online": count,
        }
    except Exception as exc:
        return {
            "status": "degraded",
            "mode": "celery",
            "workers_online": 0,
            "error": str(exc),
        }
