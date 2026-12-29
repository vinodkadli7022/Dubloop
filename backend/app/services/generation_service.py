"""Generation job lifecycle service orchestrating AI generation, persistence, and publication."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.ai.generation.orchestrator import orchestrate_game_generation
from app.core.cache import cache_delete_prefix
from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.core.logging import get_logger, job_id_var
from app.models import (
    EvidenceSource,
    GameVersion,
    GenerationAttempt,
    GenerationJob,
    Strategy,
    Topic,
)
from app.services.evaluation_service import persist_evaluation
from app.services.game_service import create_game_with_version
from app.utils.text import sha256_text

logger = get_logger(__name__)


def _pick_strategy(db: Session, requested_strategy_id: str | None) -> Strategy | None:
    if requested_strategy_id:
        return db.get(Strategy, requested_strategy_id)
    strategies = db.scalars(
        select(Strategy).where(Strategy.is_active.is_(True)).order_by(Strategy.current_weight.desc())
    ).all()
    if not strategies:
        return None
    import random

    weights = [max(0.01, s.human_override_weight if s.human_override_weight is not None else s.current_weight) for s in strategies]
    return random.choices(strategies, weights=weights, k=1)[0]


def create_generation_job(
    db: Session,
    *,
    params: dict,
    requested_by_user_id: str | None = None,
    idempotency_key: str | None = None,
) -> GenerationJob:
    settings = get_settings()
    if idempotency_key:
        existing = db.scalar(
            select(GenerationJob).where(GenerationJob.idempotency_key == idempotency_key)
        )
        if existing:
            return existing

    # Daily generation budget guardrail
    day_ago = datetime.now(UTC) - timedelta(days=1)
    recent_count = db.scalar(
        select(func.count(GenerationJob.id)).where(GenerationJob.created_at >= day_ago)
    ) or 0
    if recent_count >= settings.daily_generation_budget:
        raise ConflictError(
            f"Daily generation budget reached ({settings.daily_generation_budget} jobs/24h)."
        )

    strategy = _pick_strategy(db, params.get("strategy_id"))
    topic_id = params.get("topic_id")
    if topic_id and not db.get(Topic, topic_id):
        raise NotFoundError("Topic", topic_id)

    job = GenerationJob(
        idempotency_key=idempotency_key,
        topic_id=topic_id,
        strategy_id=strategy.id if strategy else None,
        requested_by_user_id=requested_by_user_id,
        status="QUEUED",
        stage="Queued",
        timeline=[
            {
                "stage": "Queued",
                "status": "completed",
                "timestamp": datetime.now(UTC).isoformat(),
                "note": "Job created and waiting for worker.",
            }
        ],
        params=params,
        max_attempts=max(1, min(int(params.get("max_attempts", 2)), 3)),
        is_fixture=settings.is_demo_mode,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def execute_generation_job(db: Session, job_id: str) -> GenerationJob:
    """Run generation orchestration synchronously inside a worker thread/Celery task."""
    job = db.get(GenerationJob, job_id)
    if not job:
        raise NotFoundError("GenerationJob", job_id)
    if job.status == "SUCCEEDED":
        return job

    # Atomic conditional claim prevents two concurrent workers executing the same job twice.
    claim = db.execute(
        update(GenerationJob)
        .where(GenerationJob.id == job_id, GenerationJob.status.in_(["QUEUED", "RETRYING"]))
        .values(status="RUNNING", started_at=datetime.now(UTC))
    )
    db.commit()
    if claim.rowcount == 0:
        db.refresh(job)
        return job
    db.refresh(job)

    token = job_id_var.set(job.id)
    try:

        topic = db.get(Topic, job.topic_id) if job.topic_id else None
        strategy = db.get(Strategy, job.strategy_id) if job.strategy_id else None
        params = job.params or {}

        topic_title = (topic.title if topic else None) or params.get("topic_title") or "Space Exploration"
        topic_summary = topic.summary if topic else f"Curated topic brief on {topic_title}."
        category = topic.category if topic else params.get("category", "science")
        game_type = params.get("game_type") or (strategy.game_type if strategy else "multiple_choice")
        difficulty = params.get("difficulty") or (strategy.difficulty if strategy else "medium")
        question_count = int(params.get("question_count") or (strategy.target_question_count if strategy else 4))
        source_urls = [str(u) for u in (params.get("source_urls") or [])]

        existing_ev = []
        if topic:
            ev_rows = db.scalars(
                select(EvidenceSource).where(EvidenceSource.topic_id == topic.id)
            ).all()
            existing_ev = [
                {
                    "id": e.id,
                    "source_name": e.source_name,
                    "source_url": e.source_url,
                    "title": e.title,
                    "excerpt": e.excerpt,
                    "content_hash": e.content_hash,
                    "is_fixture": e.is_fixture,
                }
                for e in ev_rows
            ]

        existing_versions = db.scalars(
            select(GameVersion).where(GameVersion.status == "published").limit(120)
        ).all()
        corpus = [{"content": gv.content, "content_hash": gv.content_hash} for gv in existing_versions]

        def _on_stage(stage_name: str, timeline: list[dict]) -> None:
            job.stage = stage_name
            job.timeline = list(timeline)
            db.commit()

        def _run_coro(coro):
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                return asyncio.run(coro)
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(asyncio.run, coro).result()

        outcome = _run_coro(
            orchestrate_game_generation(
                topic_title=topic_title,
                topic_summary=topic_summary,
                category=category,
                game_type=game_type,
                difficulty=difficulty,
                target_audience=params.get("target_audience", "curious general players"),
                question_count=question_count,
                max_attempts=job.max_attempts,
                source_urls=source_urls,
                existing_evidence=existing_ev,
                existing_corpus=corpus,
                simulate_retry_demo=bool(params.get("simulate_retry_demo", False)),
                on_stage=_on_stage,
            )
        )

        # Persist newly fetched evidence sources and track ONLY exact placeholder->UUID mappings.
        # NEVER silently substitute an unknown/hallucinated evidence_id with an unrelated source!
        persisted_ev_ids: list[str] = []
        placeholder_to_db_id: dict[str, str] = {}
        for ev in outcome.evidence_sources:
            ev_id = ev.get("id")
            if ev_id and db.get(EvidenceSource, ev_id):
                persisted_ev_ids.append(ev_id)
                placeholder_to_db_id[ev_id] = ev_id
                continue
            row = EvidenceSource(
                topic_id=topic.id if topic else None,
                source_name=ev.get("source_name", "retrieved"),
                source_url=ev.get("source_url", "https://dubloop.local/evidence"),
                title=ev.get("title", topic_title)[:320],
                excerpt=ev.get("excerpt", ""),
                content_hash=ev.get("content_hash") or sha256_text(ev.get("excerpt", "")),
                is_fixture=bool(ev.get("is_fixture", outcome.is_fixture)),
                source_metadata=ev.get("source_metadata", {}),
            )
            db.add(row)
            db.flush()
            if ev_id:
                placeholder_to_db_id[str(ev_id)] = row.id
            ev["id"] = row.id
            persisted_ev_ids.append(row.id)

        # Remap strictly exact placeholder IDs issued during this run; leave unknown refs untouched for audit.
        for coll_key in ("questions", "statements", "puzzles", "pairs"):
            for item in outcome.best_content.get(coll_key, []):
                refs = item.get("evidence_ids") or []
                item["evidence_ids"] = [placeholder_to_db_id.get(r, r) for r in refs]

        decision = outcome.best_evaluation.quality.decision
        # Prevent duplicate publication at DB persistence boundary too
        if decision == "PUBLISHED":
            from app.ai.evaluation.duplication import compute_content_hash

            cand_hash = compute_content_hash(outcome.best_content)
            dup_exists = db.scalar(
                select(GameVersion.id).where(
                    GameVersion.content_hash == cand_hash,
                    GameVersion.status == "published",
                )
            )
            if dup_exists:
                decision = "NEEDS_REVIEW"

        game_status = (
            "published"
            if decision == "PUBLISHED"
            else "needs_review"
            if decision in {"NEEDS_REVIEW", "REGENERATION_REQUIRED"}
            else "rejected"
        )
        reason_text = (
            f"Generated from topic '{topic_title}'"
            + (f" (trend score {topic.trend_score}/100)" if topic else "")
            + (f" using strategy {strategy.code}." if strategy else ".")
        )
        game, gv = create_game_with_version(
            db,
            outcome.best_content,
            topic_id=topic.id if topic else None,
            strategy_id=strategy.id if strategy else None,
            generation_reason=reason_text,
            evidence_ids=persisted_ev_ids,
            provider=outcome.provider,
            model_id=outcome.model_id,
            prompt_version=outcome.attempts[-1].result.prompt_version if outcome.attempts else "v1.0",
            is_fixture=outcome.is_fixture,
            status=game_status,
            quality_score=outcome.best_evaluation.quality.quality_score,
        )

        # Persist attempts and per-attempt evaluation runs (for Attempt 1 vs Improved Attempt 2 comparison!)
        gen_attempts_count = 0
        for rec in outcome.attempts:
            db.add(
                GenerationAttempt(
                    job_id=job.id,
                    attempt_number=rec.attempt_number,
                    stage=rec.stage,
                    provider=rec.result.provider,
                    model_id=rec.result.model_id,
                    prompt_version=rec.result.prompt_version,
                    is_fixture=rec.result.is_fixture,
                    input_tokens=rec.result.input_tokens,
                    output_tokens=rec.result.output_tokens,
                    duration_ms=rec.result.duration_ms,
                    estimated_cost_usd=rec.result.estimated_cost_usd,
                    raw_output=rec.result.parsed,
                    feedback_applied=rec.feedback_applied,
                    status="failed" if rec.result.error_category else "succeeded",
                    error_category=rec.result.error_category,
                )
            )
            if rec.evaluation is not None:
                gen_attempts_count += 1
                persist_evaluation(
                    db,
                    rec.evaluation,
                    content=rec.result.parsed,
                    evidence_refs=outcome.evidence_sources,
                    game_id=game.id,
                    game_version_id=gv.id,
                    generation_job_id=job.id,
                    attempt_number=rec.attempt_number,
                )

        job.game_id = game.id
        job.game_version_id = gv.id
        job.provider = outcome.provider
        job.model_id = outcome.model_id
        job.is_fixture = outcome.is_fixture
        job.attempt_count = gen_attempts_count
        job.total_input_tokens = outcome.total_input_tokens
        job.total_output_tokens = outcome.total_output_tokens
        job.estimated_cost_usd = outcome.estimated_cost_usd
        job.duration_ms = outcome.total_duration_ms
        job.final_decision = decision
        job.timeline = outcome.timeline
        job.stage = "Completed"
        job.status = "SUCCEEDED"
        job.completed_at = datetime.now(UTC)
        db.commit()

        if game_status == "published":
            cache_delete_prefix("feed:")
        db.refresh(job)
        return job

    except Exception as exc:
        logger.exception("generation_job_failed", extra={"structured": {"job_id": job_id}})
        job.status = "FAILED"
        job.stage = "Failed"
        job.error_category = type(exc).__name__
        job.error_message = str(exc)[:1000]
        job.completed_at = datetime.now(UTC)
        tl = list(job.timeline or [])
        tl.append(
            {
                "stage": "Failed",
                "status": "failed",
                "timestamp": datetime.now(UTC).isoformat(),
                "note": str(exc)[:240],
            }
        )
        job.timeline = tl
        db.commit()
        db.refresh(job)
        return job
    finally:
        job_id_var.reset(token)


def serialize_job(db: Session, job: GenerationJob, *, include_attempts: bool = False) -> dict:
    data = {
        "id": job.id,
        "topic_id": job.topic_id,
        "strategy_id": job.strategy_id,
        "game_id": job.game_id,
        "game_version_id": job.game_version_id,
        "status": job.status,
        "stage": job.stage,
        "timeline": job.timeline or [],
        "params": job.params or {},
        "provider": job.provider,
        "model_id": job.model_id,
        "is_fixture": job.is_fixture,
        "attempt_count": job.attempt_count,
        "max_attempts": job.max_attempts,
        "total_input_tokens": job.total_input_tokens,
        "total_output_tokens": job.total_output_tokens,
        "estimated_cost_usd": job.estimated_cost_usd,
        "duration_ms": job.duration_ms,
        "final_decision": job.final_decision,
        "error_category": job.error_category,
        "error_message": job.error_message,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
        "created_at": job.created_at,
        "attempts": [],
    }
    if include_attempts:
        rows = db.scalars(
            select(GenerationAttempt)
            .where(GenerationAttempt.job_id == job.id)
            .order_by(GenerationAttempt.attempt_number.asc(), GenerationAttempt.created_at.asc())
        ).all()
        data["attempts"] = [
            {
                "id": a.id,
                "attempt_number": a.attempt_number,
                "stage": a.stage,
                "provider": a.provider,
                "model_id": a.model_id,
                "prompt_version": a.prompt_version,
                "is_fixture": a.is_fixture,
                "input_tokens": a.input_tokens,
                "output_tokens": a.output_tokens,
                "duration_ms": a.duration_ms,
                "estimated_cost_usd": a.estimated_cost_usd,
                "raw_output": a.raw_output,
                "feedback_applied": a.feedback_applied,
                "status": a.status,
                "error_category": a.error_category,
            }
            for a in rows
        ]
    return data
