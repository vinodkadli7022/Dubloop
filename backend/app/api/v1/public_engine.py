"""Strictly read-only public API endpoints powering the /engine demonstration view.

No credentials, API keys, private prompts, user PII, or mutating actions are ever exposed here.
"""

from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models import (
    EvaluationRun,
    EvidenceSource,
    Game,
    GameSession,
    GameVersion,
    GenerationJob,
    LearningCycle,
    PlayerEvent,
    Topic,
    TrendObservation,
)
from app.services.analytics_service import (
    get_category_analytics,
    get_funnel_analytics,
    get_generation_analytics,
    get_overview_analytics,
)
from app.services.evaluation_service import serialize_evaluation_run
from app.services.learning_service import list_strategies_with_stats

router = APIRouter(prefix="/public/engine", tags=["public-engine"])

_SOURCE_LABELS: dict[str, str] = {
    "nasa_reference_fixture": "NASA",
    "doe_reference_fixture": "U.S. Department of Energy",
    "noaa_reference_fixture": "NOAA",
    "usgs_reference_fixture": "USGS",
    "wikimedia": "Wikimedia",
    "hacker_news": "Hacker News",
    "rss": "Public News Feed",
    "dubloop_curated_fixture": "DubLoop Curated Reference",
    "history_reference_fixture": "DubLoop Curated Reference",
    "crypto_reference_fixture": "DubLoop Curated Reference",
    "sports_reference_fixture": "DubLoop Curated Reference",
    "manual_operator_brief": "Editorial Brief",
    "manual": "Editorial Topic",
}


def _human_source(source_name: str | None) -> str:
    if not source_name:
        return "Reference Source"
    key = source_name.strip().lower()
    if key in _SOURCE_LABELS:
        return _SOURCE_LABELS[key]
    return source_name.replace("_fixture", "").replace("_reference", "").replace("_", " ").title()


def _enforce_public_limit(request: Request) -> None:
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    check_rate_limit(f"public_engine:{client_host}", limit=settings.rate_limit_default_per_minute)


def _sanitize_evidence_refs(refs: list[dict] | None) -> list[dict]:
    out = []
    for e in refs or []:
        if not isinstance(e, dict):
            continue
        out.append(
            {
                "id": e.get("id", ""),
                "title": e.get("title", "Reference"),
                "source_name": e.get("source_name", ""),
                "publisher": _human_source(e.get("source_name")),
                "source_url": e.get("source_url", ""),
                "excerpt": (e.get("excerpt") or "")[:400],
                "is_fixture": bool(e.get("is_fixture", False)),
            }
        )
    return out


@router.get("/overview")
def public_engine_overview(
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    _enforce_public_limit(request)
    settings = get_settings()

    topics_count = int(db.scalar(select(func.count(Topic.id))) or 0)
    obs_count = int(db.scalar(select(func.count(TrendObservation.id))) or 0)
    games_total = int(db.scalar(select(func.count(Game.id))) or 0)
    published_count = int(db.scalar(select(func.count(Game.id)).where(Game.status == "published")) or 0)
    ai_published_count = int(
        db.scalar(
            select(func.count(Game.id))
            .join(GameVersion, Game.current_version_id == GameVersion.id)
            .where(
                Game.status == "published",
                Game.is_fixture.is_(False),
                GameVersion.provider.in_(["groq", "gemini"]),
            )
        )
        or 0
    )
    rejected_count = int(db.scalar(select(func.count(Game.id)).where(Game.status == "rejected")) or 0)
    review_count = int(db.scalar(select(func.count(Game.id)).where(Game.status == "needs_review")) or 0)
    eval_runs_count = int(db.scalar(select(func.count(EvaluationRun.id))) or 0)
    jobs_count = int(db.scalar(select(func.count(GenerationJob.id))) or 0)
    cycles_count = int(db.scalar(select(func.count(LearningCycle.id))) or 0)

    prov_counts = dict(
        db.execute(
            select(PlayerEvent.provenance, func.count(PlayerEvent.id)).group_by(PlayerEvent.provenance)
        ).all()
    )
    real_events = int(prov_counts.get("real", 0))
    synthetic_events = int(prov_counts.get("synthetic", 0))

    avg_quality = db.scalar(select(func.avg(EvaluationRun.quality_score)))
    latest_cycle = db.scalar(
        select(LearningCycle).order_by(LearningCycle.started_at.desc()).limit(1)
    )

    return {
        "read_only": True,
        "provider": {
            "active": settings.resolved_llm_provider,
            "model": settings.groq_model if settings.resolved_llm_provider == "groq" else (
                settings.gemini_model if settings.resolved_llm_provider == "gemini" else "deterministic-fixture"
            ),
            "is_live": not settings.is_demo_mode,
        },
        "pipeline_counts": {
            "trend_observations": obs_count,
            "topics_clustered": topics_count,
            "generation_jobs": jobs_count,
            "games_total": games_total,
            "games_published": published_count,
            "ai_generated_published": ai_published_count,
            "curated_published": max(0, published_count - ai_published_count),
            "games_rejected": rejected_count,
            "games_needs_review": review_count,
            "evaluation_runs": eval_runs_count,
            "real_events": real_events,
            "synthetic_events": synthetic_events,
            "learning_cycles": cycles_count,
        },
        "avg_quality_score": round(float(avg_quality), 1) if avg_quality is not None else None,
        "latest_learning_cycle": None
        if not latest_cycle
        else {
            "id": latest_cycle.id,
            "cycle_number": latest_cycle.cycle_number,
            "provenance": latest_cycle.provenance,
            "algorithm": latest_cycle.algorithm,
            "events_processed": latest_cycle.events_processed,
            "rationale": latest_cycle.rationale,
            "completed_at": latest_cycle.completed_at.isoformat() if latest_cycle.completed_at else None,
        },
    }


@router.get("/trends")
def public_engine_trends(
    request: Request,
    category: str | None = Query(default=None),
    source: str | None = Query(default=None),
    limit: int = Query(default=40, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[dict]:
    _enforce_public_limit(request)
    stmt = select(Topic).order_by(Topic.trend_score.desc(), Topic.last_seen_at.desc()).limit(limit)
    if category and category != "all":
        stmt = stmt.where(Topic.category == category)
    topics = db.scalars(stmt).all()
    if not topics:
        return []

    tids = [t.id for t in topics]
    obs_rows = db.scalars(select(TrendObservation).where(TrendObservation.topic_id.in_(tids))).all()
    sources_by_topic: dict[str, set[str]] = defaultdict(set)
    for o in obs_rows:
        sources_by_topic[o.topic_id].add(o.source)

    game_counts = dict(
        db.execute(
            select(Game.topic_id, func.count(Game.id))
            .where(Game.topic_id.in_(tids))
            .group_by(Game.topic_id)
        ).all()
    )

    out = []
    for t in topics:
        raw_sources = sorted(sources_by_topic.get(t.id, set()))
        if source and source != "all" and source not in raw_sources:
            continue
        out.append(
            {
                "id": t.id,
                "title": t.title,
                "summary": t.summary,
                "category": t.category,
                "keywords": (t.keywords or [])[:8],
                "trend_score": t.trend_score,
                "score_components": t.score_components or {},
                "confidence": t.confidence,
                "sources": raw_sources,
                "source_labels": [_human_source(s) for s in raw_sources],
                "independent_source_count": t.independent_source_count,
                "observation_count": t.observation_count,
                "generated_games_count": int(game_counts.get(t.id, 0)),
                "is_fixture": t.is_fixture,
                "first_seen_at": t.first_seen_at.isoformat(),
                "last_seen_at": t.last_seen_at.isoformat(),
            }
        )
    return out


@router.get("/games")
def public_engine_games(
    request: Request,
    status: str | None = Query(default=None),
    game_type: str | None = Query(default=None),
    category: str | None = Query(default=None),
    provenance: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=50),
    db: Session = Depends(get_db),
) -> dict:
    _enforce_public_limit(request)
    clauses = []
    if status and status != "all":
        clauses.append(Game.status == status)
    if game_type and game_type != "all":
        clauses.append(Game.game_type == game_type)
    if category and category != "all":
        clauses.append(Game.category == category)
    if provenance == "ai":
        clauses.append(Game.is_fixture.is_(False))
    elif provenance == "curated":
        clauses.append(Game.is_fixture.is_(True))

    total = int(db.scalar(select(func.count(Game.id)).where(*clauses)) or 0)
    games = db.scalars(
        select(Game)
        .where(*clauses)
        .order_by(Game.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    tids = [g.topic_id for g in games if g.topic_id]
    topics = {t.id: t for t in db.scalars(select(Topic).where(Topic.id.in_(tids))).all()} if tids else {}

    items = []
    for g in games:
        gv = db.get(GameVersion, g.current_version_id) if g.current_version_id else None
        ev_refs = []
        if gv and gv.evidence_ids:
            evs = db.scalars(select(EvidenceSource).where(EvidenceSource.id.in_(gv.evidence_ids))).all()
            ev_refs = [
                {
                    "id": e.id,
                    "title": e.title,
                    "source_name": e.source_name,
                    "publisher": _human_source(e.source_name),
                    "source_url": e.source_url,
                    "excerpt": (e.excerpt or "")[:280],
                    "is_fixture": e.is_fixture,
                }
                for e in evs
            ]
        latest_eval = (
            db.scalar(
                select(EvaluationRun)
                .where(EvaluationRun.game_version_id == gv.id)
                .order_by(EvaluationRun.created_at.desc())
                .limit(1)
            )
            if gv
            else None
        )
        topic = topics.get(g.topic_id) if g.topic_id else None
        items.append(
            {
                "id": g.id,
                "title": g.title,
                "description": g.description,
                "topic_title": topic.title if topic else None,
                "game_type": g.game_type,
                "category": g.category,
                "difficulty": g.difficulty,
                "provider": gv.provider if gv else ("fixture" if g.is_fixture else "unknown"),
                "model_id": gv.model_id if gv else None,
                "is_fixture": g.is_fixture,
                "status": g.status,
                "quality_score": g.quality_score,
                "version_number": gv.version_number if gv else 1,
                "estimated_duration_seconds": g.estimated_duration_seconds,
                "created_at": g.created_at.isoformat(),
                "published_at": g.published_at.isoformat() if g.published_at else None,
                "evidence_summary": ev_refs,
                "latest_evaluation": None
                if not latest_eval
                else {
                    "id": latest_eval.id,
                    "decision": latest_eval.decision,
                    "hard_gates_passed": latest_eval.hard_gates_passed,
                    "quality_score": latest_eval.quality_score,
                    "reasons": latest_eval.decision_reasons or [],
                },
            }
        )

    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "items": items,
        "meta": {"total": total, "page": page, "page_size": page_size, "total_pages": total_pages},
    }


@router.get("/evaluations")
def public_engine_evaluations(
    request: Request,
    decision: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=60),
    db: Session = Depends(get_db),
) -> list[dict]:
    _enforce_public_limit(request)
    stmt = select(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(limit)
    if decision and decision != "all":
        stmt = stmt.where(EvaluationRun.decision == decision)
    runs = db.scalars(stmt).all()
    out = []
    for run in runs:
        row = serialize_evaluation_run(db, run, include_details=False)
        row["evidence_count"] = len(run.evidence_refs or [])
        row["created_at"] = run.created_at.isoformat()
        row["has_retry_comparison"] = bool(
            run.generation_job_id
            and (
                db.scalar(
                    select(func.count(EvaluationRun.id)).where(
                        EvaluationRun.generation_job_id == run.generation_job_id
                    )
                )
                or 0
            )
            >= 2
        )
        out.append(row)
    return out


@router.get("/evaluations/{eval_id}")
def public_engine_evaluation_detail(
    eval_id: str,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    _enforce_public_limit(request)
    run = db.get(EvaluationRun, eval_id)
    if not run:
        raise NotFoundError("EvaluationRun", eval_id)
    detail = serialize_evaluation_run(db, run, include_details=True)
    detail["created_at"] = run.created_at.isoformat()
    detail["evidence_refs"] = _sanitize_evidence_refs(detail.get("evidence_refs"))
    # Strip any internal raw identifiers/emails if present; five_questions only exposes aggregate counts.
    return detail


@router.get("/learning")
def public_engine_learning(
    request: Request,
    provenance: str = Query(default="all", pattern="^(all|real|synthetic)$"),
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> dict:
    _enforce_public_limit(request)
    overview = get_overview_analytics(db, provenance=provenance, days=days)
    categories = get_category_analytics(db, provenance=provenance, days=days)
    funnel = get_funnel_analytics(db, provenance=provenance)
    gen = get_generation_analytics(db)

    # Breakdown by game format and difficulty (strictly scoped by provenance)
    sess_clauses = []
    if provenance in {"real", "synthetic"}:
        sess_clauses.append(GameSession.provenance == provenance)
    sessions = db.scalars(select(GameSession).where(*sess_clauses)).all()
    games_map = {g.id: g for g in db.scalars(select(Game)).all()}

    by_format: dict[str, dict] = defaultdict(lambda: {"plays": 0, "completions": 0, "acc_sum": 0.0, "acc_cnt": 0})
    by_diff: dict[str, dict] = defaultdict(lambda: {"plays": 0, "completions": 0, "acc_sum": 0.0, "acc_cnt": 0})
    total_acc_sum = 0.0
    total_acc_cnt = 0
    for s in sessions:
        g = games_map.get(s.game_id)
        if not g:
            continue
        by_format[g.game_type]["plays"] += 1
        by_diff[g.difficulty]["plays"] += 1
        if s.status == "completed":
            by_format[g.game_type]["completions"] += 1
            by_diff[g.difficulty]["completions"] += 1
            if s.total_questions and s.total_questions > 0:
                acc = (s.score / s.total_questions) * 100.0
                by_format[g.game_type]["acc_sum"] += acc
                by_format[g.game_type]["acc_cnt"] += 1
                by_diff[g.difficulty]["acc_sum"] += acc
                by_diff[g.difficulty]["acc_cnt"] += 1
                total_acc_sum += acc
                total_acc_cnt += 1

    format_rows = [
        {
            "game_type": k,
            "plays": v["plays"],
            "completions": v["completions"],
            "completion_rate": round(v["completions"] / v["plays"], 4) if v["plays"] else 0.0,
            "avg_accuracy_pct": round(v["acc_sum"] / v["acc_cnt"], 1) if v["acc_cnt"] else None,
        }
        for k, v in sorted(by_format.items())
    ]
    diff_rows = [
        {
            "difficulty": k,
            "plays": v["plays"],
            "completions": v["completions"],
            "completion_rate": round(v["completions"] / v["plays"], 4) if v["plays"] else 0.0,
            "avg_accuracy_pct": round(v["acc_sum"] / v["acc_cnt"], 1) if v["acc_cnt"] else None,
        }
        for k, v in sorted(by_diff.items())
    ]

    strategies_real = list_strategies_with_stats(db, provenance="real")
    strategies_synthetic = list_strategies_with_stats(db, provenance="synthetic")

    cycle_clauses = []
    if provenance in {"real", "synthetic"}:
        cycle_clauses.append(LearningCycle.provenance == provenance)
    cycles = db.scalars(
        select(LearningCycle)
        .where(*cycle_clauses)
        .order_by(LearningCycle.started_at.desc())
        .limit(12)
    ).all()

    return {
        "provenance": provenance,
        "provenance_breakdown": overview["provenance_breakdown"],
        "engagement_metrics": {
            **overview["engagement_metrics"],
            "avg_accuracy_pct": round(total_acc_sum / total_acc_cnt, 1) if total_acc_cnt else None,
        },
        "denominators": overview["denominators"],
        "content_metrics": {
            "games_generated": overview["content_metrics"]["games_generated"],
            "published_games": overview["content_metrics"]["published_games"],
            "rejected_games": overview["content_metrics"]["rejected_games"],
            "needs_review_games": overview["content_metrics"]["needs_review_games"],
            "factual_verification_pass_rate": overview["content_metrics"]["factual_verification_pass_rate"],
            "avg_quality_score": overview["content_metrics"]["avg_quality_score"],
        },
        "categories": categories,
        "by_format": format_rows,
        "by_difficulty": diff_rows,
        "funnel": funnel,
        "generation": gen,
        "strategies": {
            "real": strategies_real,
            "synthetic": strategies_synthetic,
        },
        "cycles": [
            {
                "id": c.id,
                "cycle_number": c.cycle_number,
                "provenance": c.provenance,
                "algorithm": c.algorithm,
                "exploration_rate": c.exploration_rate,
                "events_processed": c.events_processed,
                "before_weights": c.before_weights or {},
                "after_weights": c.after_weights or {},
                "rationale": c.rationale,
                "guardrails_triggered": c.guardrails_triggered or [],
                "completed_at": c.completed_at.isoformat() if c.completed_at else None,
            }
            for c in cycles
        ],
    }
