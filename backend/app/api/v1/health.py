"""Liveness, readiness, operational status, audit logs, and Prometheus metrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.core.cache import redis_status
from app.core.config import get_settings
from app.core.metrics import metrics
from app.db.session import check_db_connectivity, get_db
from app.models import AuditLog, GenerationJob, User
from app.workers.dispatcher import check_worker_status

router = APIRouter(tags=["health"])


@router.get("/health/live")
def liveness() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "dubloop-api",
        "version": settings.app_version,
        "environment": settings.environment,
        "demo_mode": settings.is_demo_mode,
        "llm_provider": settings.resolved_llm_provider,
    }


@router.get("/health/ready")
def readiness() -> dict:
    settings = get_settings()
    db_check = check_db_connectivity()
    r_check = redis_status()
    w_check = check_worker_status()
    overall = "ok" if db_check["connected"] else "error"
    return {
        "status": overall,
        "version": settings.app_version,
        "environment": settings.environment,
        "database": db_check,
        "redis": r_check,
        "worker": w_check,
        "llm_provider": {
            "configured": settings.resolved_llm_provider,
            "is_fixture_mode": settings.is_demo_mode,
            "gemini_key_present": bool(settings.gemini_api_key),
            "groq_key_present": bool(settings.groq_api_key),
        },
        "metrics": metrics.snapshot(),
    }


@router.get("/studio/system/health")
def studio_system_health(
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    base = readiness()
    queued = int(db.scalar(select(func.count(GenerationJob.id)).where(GenerationJob.status == "QUEUED")) or 0)
    running = int(db.scalar(select(func.count(GenerationJob.id)).where(GenerationJob.status == "RUNNING")) or 0)
    failed = int(db.scalar(select(func.count(GenerationJob.id)).where(GenerationJob.status == "FAILED")) or 0)
    recent_failures = db.scalars(
        select(GenerationJob)
        .where(GenerationJob.status == "FAILED")
        .order_by(GenerationJob.created_at.desc())
        .limit(10)
    ).all()
    audits = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(20)).all()
    base["queue"] = {"queued_jobs": queued, "running_jobs": running, "failed_jobs": failed}
    base["recent_failures"] = [
        {
            "id": f.id,
            "stage": f.stage,
            "error_category": f.error_category,
            "error_message": f.error_message,
            "created_at": f.created_at.isoformat(),
        }
        for f in recent_failures
    ]
    base["audit_logs"] = [
        {
            "id": a.id,
            "action": a.action,
            "resource_type": a.resource_type,
            "resource_id": a.resource_id,
            "details": a.details,
            "created_at": a.created_at.isoformat(),
        }
        for a in audits
    ]
    return base


@router.get("/metrics")
def prometheus_metrics() -> Response:
    return Response(content=metrics.render_prometheus(), media_type="text/plain; version=0.0.4")
