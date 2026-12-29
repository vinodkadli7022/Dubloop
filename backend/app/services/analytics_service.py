"""Analytics engine with documented denominators, provenance filtering, and sample-size guards."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    EvaluationCheck,
    EvaluationRun,
    Game,
    GameSession,
    GenerationJob,
    LearningCycle,
    PlayerEvent,
)

MIN_SAMPLE_WARNING = 10


def _safe_rate(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 4) if denominator > 0 else 0.0


def _event_filter(provenance: str, since: datetime | None):
    clauses = []
    if provenance in {"real", "synthetic"}:
        clauses.append(PlayerEvent.provenance == provenance)
    if since is not None:
        clauses.append(PlayerEvent.occurred_at >= since)
    return clauses


def get_overview_analytics(db: Session, *, provenance: str = "all", days: int = 30) -> dict:
    since = datetime.now(UTC) - timedelta(days=days) if days > 0 else None

    games_generated = int(db.scalar(select(func.count(Game.id))) or 0)
    published_games = int(db.scalar(select(func.count(Game.id)).where(Game.status == "published")) or 0)
    rejected_games = int(db.scalar(select(func.count(Game.id)).where(Game.status == "rejected")) or 0)
    needs_review_games = int(db.scalar(select(func.count(Game.id)).where(Game.status == "needs_review")) or 0)

    eval_runs = db.scalars(select(EvaluationRun)).all()
    avg_quality = (
        round(sum(e.quality_score for e in eval_runs) / len(eval_runs), 1) if eval_runs else 0.0
    )
    fact_checks = db.scalars(
        select(EvaluationCheck).where(
            EvaluationCheck.check_type == "factuality",
            EvaluationCheck.verdict != "not_applicable",
        )
    ).all()
    fact_pass = sum(1 for c in fact_checks if c.passed)
    factuality_pass_rate = _safe_rate(fact_pass, len(fact_checks))

    # Player events strictly scoped by provenance
    ev_clauses = _event_filter(provenance, since)
    counts_rows = db.execute(
        select(PlayerEvent.event_type, func.count(PlayerEvent.id))
        .where(*ev_clauses)
        .group_by(PlayerEvent.event_type)
    ).all()
    ev_counts = {t: int(c) for t, c in counts_rows}

    impressions = ev_counts.get("game_impression", 0)
    starts = ev_counts.get("game_started", 0)
    # Feed start_rate only counts starts attributed to a feed impression so direct URL plays never exceed 100%.
    attributed_starts = int(
        db.scalar(
            select(func.count(PlayerEvent.id)).where(
                *ev_clauses,
                PlayerEvent.event_type == "game_started",
                PlayerEvent.impression_id.is_not(None),
            )
        )
        or 0
    )
    completions = ev_counts.get("game_completed", 0)
    skips = ev_counts.get("game_skipped", 0)
    abandons = ev_counts.get("game_abandoned", 0)
    replays = ev_counts.get("game_replayed", 0)
    likes = ev_counts.get("game_liked", 0)
    dislikes = ev_counts.get("game_disliked", 0)

    # Also compute exact real vs synthetic split so UI can display clear provenance badges
    prov_counts = dict(
        db.execute(
            select(PlayerEvent.provenance, func.count(PlayerEvent.id)).group_by(PlayerEvent.provenance)
        ).all()
    )

    jobs = db.scalars(select(GenerationJob).order_by(GenerationJob.created_at.desc()).limit(25)).all()
    latencies = [j.duration_ms for j in jobs if j.duration_ms is not None]
    costs = [j.estimated_cost_usd for j in jobs if j.estimated_cost_usd is not None]
    failed_jobs = [
        {"id": j.id, "stage": j.stage, "error_category": j.error_category, "error_message": j.error_message, "created_at": j.created_at.isoformat()}
        for j in jobs
        if j.status == "FAILED"
    ]

    sess_clauses = [GameSession.status == "completed", GameSession.duration_ms.is_not(None)]
    if provenance in {"real", "synthetic"}:
        sess_clauses.append(GameSession.provenance == provenance)
    avg_dur_ms = db.scalar(select(func.avg(GameSession.duration_ms)).where(*sess_clauses)) or 0.0

    latest_cycle = db.scalar(
        select(LearningCycle).order_by(LearningCycle.started_at.desc()).limit(1)
    )

    return {
        "provenance": provenance,
        "date_range_days": days,
        "provenance_breakdown": {
            "real_events": int(prov_counts.get("real", 0)),
            "synthetic_events": int(prov_counts.get("synthetic", 0)),
        },
        "content_metrics": {
            "games_generated": games_generated,
            "published_games": published_games,
            "rejected_games": rejected_games,
            "needs_review_games": needs_review_games,
            "factual_verification_pass_rate": factuality_pass_rate,
            "factual_checks_total": len(fact_checks),
            "avg_quality_score": avg_quality,
            "avg_generation_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else None,
            "estimated_llm_cost_usd": round(sum(costs), 6) if costs else None,
            "cost_note": "Marked null when running offline fixture mode or provider omits pricing.",
        },
        "engagement_metrics": {
            "impressions": impressions,
            "starts": starts,
            "completions": completions,
            "skips": skips,
            "abandons": abandons,
            "replays": replays,
            "likes": likes,
            "dislikes": dislikes,
            "start_rate": _safe_rate(min(attributed_starts, impressions), impressions),
            "completion_rate": _safe_rate(completions, starts),
            "skip_rate": _safe_rate(skips, impressions),
            "replay_rate": _safe_rate(replays, completions),
            "avg_session_duration_ms": round(float(avg_dur_ms), 1),
            "low_sample_warning": starts < MIN_SAMPLE_WARNING,
        },
        "denominators": {
            "start_rate": "impression-attributed starts / eligible impressions",
            "completion_rate": "completed sessions / started sessions",
            "skip_rate": "early skips / eligible impressions",
            "replay_rate": "replays / completed sessions",
            "avg_session_duration_ms": "sum(valid completed duration_ms) / completed sessions",
        },
        "recent_jobs": [
            {
                "id": j.id,
                "status": j.status,
                "stage": j.stage,
                "provider": j.provider,
                "is_fixture": j.is_fixture,
                "final_decision": j.final_decision,
                "duration_ms": j.duration_ms,
                "created_at": j.created_at.isoformat(),
            }
            for j in jobs[:8]
        ],
        "failed_job_alerts": failed_jobs[:5],
        "latest_learning_cycle": None if not latest_cycle else {
            "id": latest_cycle.id,
            "cycle_number": latest_cycle.cycle_number,
            "provenance": latest_cycle.provenance,
            "events_processed": latest_cycle.events_processed,
            "rationale": latest_cycle.rationale,
            "completed_at": latest_cycle.completed_at.isoformat() if latest_cycle.completed_at else None,
        },
    }


def get_category_analytics(db: Session, *, provenance: str = "all", days: int = 30) -> list[dict]:
    since = datetime.now(UTC) - timedelta(days=days) if days > 0 else None
    games = {g.id: g for g in db.scalars(select(Game)).all()}
    ev_clauses = _event_filter(provenance, since)
    events = db.scalars(select(PlayerEvent).where(*ev_clauses)).all()

    buckets: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for ev in events:
        g = games.get(ev.game_id)
        if not g:
            continue
        buckets[g.category][ev.event_type] += 1

    rows = []
    for cat, counts in sorted(buckets.items()):
        imp = counts.get("game_impression", 0)
        starts = counts.get("game_started", 0)
        comps = counts.get("game_completed", 0)
        skips = counts.get("game_skipped", 0)
        likes = counts.get("game_liked", 0)
        rows.append(
            {
                "category": cat,
                "impressions": imp,
                "starts": starts,
                "completions": comps,
                "skips": skips,
                "likes": likes,
                "start_rate": _safe_rate(starts, imp),
                "completion_rate": _safe_rate(comps, starts),
                "skip_rate": _safe_rate(skips, imp),
                "low_sample": starts < MIN_SAMPLE_WARNING,
            }
        )
    rows.sort(key=lambda r: r["completion_rate"], reverse=True)
    return rows


def get_game_analytics(db: Session, *, provenance: str = "all", limit: int = 30) -> list[dict]:
    games = db.scalars(select(Game).order_by(Game.created_at.desc()).limit(limit)).all()
    if not games:
        return []
    gids = [g.id for g in games]
    clauses = [PlayerEvent.game_id.in_(gids)]
    if provenance in {"real", "synthetic"}:
        clauses.append(PlayerEvent.provenance == provenance)
    grouped = db.execute(
        select(PlayerEvent.game_id, PlayerEvent.event_type, func.count(PlayerEvent.id))
        .where(*clauses)
        .group_by(PlayerEvent.game_id, PlayerEvent.event_type)
    ).all()
    by_game: dict[str, dict[str, int]] = defaultdict(dict)
    for gid, etype, cnt in grouped:
        by_game[gid][etype] = int(cnt)

    result = []
    for g in games:
        c = by_game.get(g.id, {})
        imp = c.get("game_impression", 0)
        st = c.get("game_started", 0)
        comp = c.get("game_completed", 0)
        sk = c.get("game_skipped", 0)
        result.append(
            {
                "game_id": g.id,
                "title": g.title,
                "category": g.category,
                "game_type": g.game_type,
                "difficulty": g.difficulty,
                "status": g.status,
                "quality_score": g.quality_score,
                "impressions": imp,
                "starts": st,
                "completions": comp,
                "skips": sk,
                "likes": c.get("game_liked", 0),
                "completion_rate": _safe_rate(comp, st),
                "skip_rate": _safe_rate(sk, imp),
                "low_sample": st < MIN_SAMPLE_WARNING,
            }
        )
    return result


def get_funnel_analytics(db: Session, *, provenance: str = "all") -> dict:
    generated = int(db.scalar(select(func.count(Game.id))) or 0)
    evaluated = int(db.scalar(select(func.count(EvaluationRun.id.distinct()))) or 0)
    passed_gates = int(
        db.scalar(select(func.count(Game.id)).where(Game.status == "published")) or 0
    )
    ev_clauses = _event_filter(provenance, None)
    ev_counts = dict(
        db.execute(
            select(PlayerEvent.event_type, func.count(PlayerEvent.id))
            .where(*ev_clauses)
            .group_by(PlayerEvent.event_type)
        ).all()
    )
    return {
        "provenance": provenance,
        "content_funnel": [
            {"stage": "Generated", "count": generated},
            {"stage": "Evaluated", "count": max(evaluated, passed_gates)},
            {"stage": "Published", "count": passed_gates},
        ],
        "player_funnel": [
            {"stage": "Impressions", "count": int(ev_counts.get("game_impression", 0))},
            {"stage": "Started", "count": int(ev_counts.get("game_started", 0))},
            {"stage": "Completed", "count": int(ev_counts.get("game_completed", 0))},
            {"stage": "Replayed", "count": int(ev_counts.get("game_replayed", 0))},
        ],
    }


def get_generation_analytics(db: Session) -> dict:
    evals = db.scalars(select(EvaluationRun).order_by(EvaluationRun.created_at.asc()).limit(100)).all()
    quality_trend = [
        {
            "date": e.created_at.strftime("%Y-%m-%d"),
            "quality_score": e.quality_score,
            "decision": e.decision,
            "hard_gates_passed": e.hard_gates_passed,
        }
        for e in evals
    ]
    decision_counts: dict[str, int] = defaultdict(int)
    for e in evals:
        decision_counts[e.decision] += 1
    return {
        "quality_trend": quality_trend,
        "decision_breakdown": dict(decision_counts),
        "total_evaluations": len(evals),
    }
