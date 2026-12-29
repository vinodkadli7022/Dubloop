"""Evaluation persistence, 5-question inspection builder, retry diff, and gate-enforced publishing."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.evaluation.pipeline import EvaluationOutput, run_evaluation_pipeline
from app.core.cache import cache_delete_prefix
from app.core.exceptions import GateRejectedError, NotFoundError
from app.models import (
    AuditLog,
    EvaluationCheck,
    EvaluationRun,
    EvidenceSource,
    Game,
    GameSession,
    GameVersion,
    PlayerEvent,
    Strategy,
    Topic,
)


def persist_evaluation(
    db: Session,
    eval_out: EvaluationOutput,
    *,
    content: dict[str, Any],
    evidence_refs: list[dict[str, Any]],
    game_id: str | None = None,
    game_version_id: str | None = None,
    generation_job_id: str | None = None,
    attempt_number: int = 1,
) -> EvaluationRun:
    run = EvaluationRun(
        game_id=game_id,
        game_version_id=game_version_id,
        generation_job_id=generation_job_id,
        attempt_number=attempt_number,
        rule_version=eval_out.rule_version,
        evaluated_content=content,
        evidence_refs=evidence_refs,
        quality_score=eval_out.quality.quality_score,
        dimension_scores=eval_out.quality.dimension_scores,
        applied_weights=eval_out.quality.applied_weights,
        hard_gates_passed=eval_out.quality.hard_gates_passed,
        decision=eval_out.quality.decision,
        decision_reasons=eval_out.quality.reasons,
        summary=eval_out.quality.summary,
        evaluator_mode=eval_out.evaluator_mode,
    )
    db.add(run)
    db.flush()

    for chk in eval_out.checks.values():
        db.add(
            EvaluationCheck(
                evaluation_run_id=run.id,
                check_type=chk.check_type,
                passed=chk.passed,
                is_hard_gate=chk.is_hard_gate,
                score=chk.score,
                verdict=chk.verdict,
                explanation=chk.explanation,
                details=chk.details,
            )
        )
    db.flush()
    return run


def evaluate_existing_game(db: Session, game_id: str) -> EvaluationRun:
    game = db.get(Game, game_id)
    if not game or not game.current_version_id:
        raise NotFoundError("Game", game_id)
    gv = db.get(GameVersion, game.current_version_id)
    if not gv:
        raise NotFoundError("GameVersion", str(game.current_version_id))

    ev_rows = []
    if game.topic_id:
        ev_rows = db.scalars(
            select(EvidenceSource).where(EvidenceSource.topic_id == game.topic_id)
        ).all()
    ev_dicts = [
        {"id": e.id, "title": e.title, "excerpt": e.excerpt, "source_url": e.source_url, "source_name": e.source_name, "is_fixture": e.is_fixture}
        for e in ev_rows
    ]
    # Also attach any evidence referenced directly by ID
    for eid in gv.evidence_ids or []:
        if not any(d["id"] == eid for d in ev_dicts):
            e = db.get(EvidenceSource, eid)
            if e:
                ev_dicts.append({"id": e.id, "title": e.title, "excerpt": e.excerpt, "source_url": e.source_url, "source_name": e.source_name, "is_fixture": e.is_fixture})

    other_versions = db.scalars(
        select(GameVersion).where(GameVersion.game_id != game.id, GameVersion.status == "published").limit(100)
    ).all()
    corpus = [{"content": ov.content, "content_hash": ov.content_hash} for ov in other_versions]

    topic = db.get(Topic, game.topic_id) if game.topic_id else None
    eval_out = run_evaluation_pipeline(
        gv.content,
        evidence_sources=ev_dicts,
        existing_corpus=corpus,
        topic_title=topic.title if topic else None,
    )
    run = persist_evaluation(
        db,
        eval_out,
        content=gv.content,
        evidence_refs=ev_dicts,
        game_id=game.id,
        game_version_id=gv.id,
    )
    game.quality_score = eval_out.quality.quality_score
    gv.quality_score = eval_out.quality.quality_score
    db.commit()
    db.refresh(run)
    return run


def publish_game_with_gates(db: Session, game_id: str, *, actor_user_id: str | None = None) -> Game:
    game = db.get(Game, game_id)
    if not game or not game.current_version_id:
        raise NotFoundError("Game", game_id)
    gv = db.get(GameVersion, game.current_version_id)
    if not gv:
        raise NotFoundError("GameVersion", str(game.current_version_id))

    latest_eval = db.scalar(
        select(EvaluationRun)
        .where(EvaluationRun.game_version_id == gv.id)
        .order_by(EvaluationRun.created_at.desc())
        .limit(1)
    )
    if not latest_eval:
        latest_eval = evaluate_existing_game(db, game.id)

    # Operators CANNOT bypass critical safety, schema, playability, or factual contradiction gates!
    if not latest_eval.hard_gates_passed:
        raise GateRejectedError(
            "Publication blocked: mandatory validation gates must pass before publishing.",
            reasons=latest_eval.decision_reasons,
        )

    # Prevent duplicate publication of identical content across distinct games
    dup_pub = db.scalar(
        select(GameVersion.id).where(
            GameVersion.content_hash == gv.content_hash,
            GameVersion.status == "published",
            GameVersion.game_id != game.id,
        )
    )
    if dup_pub:
        raise GateRejectedError(
            "Publication blocked: identical game content is already published.",
            reasons=["duplication: exact content_hash matches an existing published version"],
        )

    game.status = "published"
    game.published_at = game.published_at or datetime.now(UTC)
    game.quality_score = latest_eval.quality_score
    gv.status = "published"
    gv.quality_score = latest_eval.quality_score
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action="game.published",
            resource_type="game",
            resource_id=game.id,
            details={"evaluation_run_id": latest_eval.id, "quality_score": latest_eval.quality_score},
        )
    )
    db.commit()
    cache_delete_prefix("feed:")
    db.refresh(game)
    return game


def archive_game(db: Session, game_id: str, *, actor_user_id: str | None = None) -> Game:
    game = db.get(Game, game_id)
    if not game:
        raise NotFoundError("Game", game_id)
    game.status = "archived"
    game.is_archived = True
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action="game.archived",
            resource_type="game",
            resource_id=game.id,
        )
    )
    db.commit()
    cache_delete_prefix("feed:")
    db.refresh(game)
    return game


def _build_five_questions(db: Session, run: EvaluationRun, checks_by_type: dict[str, EvaluationCheck]) -> dict[str, Any]:
    game = db.get(Game, run.game_id) if run.game_id else None
    topic = db.get(Topic, game.topic_id) if (game and game.topic_id) else None
    strategy = db.get(Strategy, game.strategy_id) if (game and game.strategy_id) else None

    fact_chk = checks_by_type.get("factuality")
    play_chk = checks_by_type.get("playability")

    # Gather player response grouped transparently by provenance
    player_response = {"real": {"plays": 0, "completions": 0, "skips": 0}, "synthetic": {"plays": 0, "completions": 0, "skips": 0}}
    if game:
        for prov in ("real", "synthetic"):
            plays = db.scalar(
                select(func.count(GameSession.id)).where(
                    GameSession.game_id == game.id, GameSession.provenance == prov
                )
            ) or 0
            comps = db.scalar(
                select(func.count(GameSession.id)).where(
                    GameSession.game_id == game.id,
                    GameSession.provenance == prov,
                    GameSession.status == "completed",
                )
            ) or 0
            skips = db.scalar(
                select(func.count(PlayerEvent.id)).where(
                    PlayerEvent.game_id == game.id,
                    PlayerEvent.provenance == prov,
                    PlayerEvent.event_type == "game_skipped",
                )
            ) or 0
            player_response[prov] = {
                "plays": int(plays),
                "completions": int(comps),
                "skips": int(skips),
                "completion_rate": round(comps / plays, 3) if plays else 0.0,
            }

    if not run.hard_gates_passed:
        next_step = "Do not publish. Fix flagged gate issues or supply stronger primary evidence before regeneration."
    elif player_response["real"]["plays"] >= 5 and player_response["real"]["completion_rate"] < 0.45:
        next_step = "Review difficulty heuristic against actual player completion drop-off and test a shorter variant."
    elif player_response["synthetic"]["plays"] >= 5:
        next_step = "Monitor real player traffic to confirm patterns observed in synthetic simulations before shifting strategy heavily."
    else:
        next_step = "Collect eligible real player impressions and feed outcomes into the next Thompson Sampling learning cycle."

    return {
        "why_generated": {
            "topic": topic.title if topic else (game.title if game else "Ad-hoc generation"),
            "trend_score": topic.trend_score if topic else None,
            "strategy": strategy.code if strategy else "default",
            "reason": game.generation_reason if game else "Operator evaluation run.",
        },
        "is_accurate": {
            "verdict": fact_chk.verdict if fact_chk else "unknown",
            "explanation": fact_chk.explanation if fact_chk else "No factuality check recorded.",
            "evidence_count": len(run.evidence_refs or []),
        },
        "is_playable": {
            "passed": play_chk.passed if play_chk else False,
            "verdict": play_chk.verdict if play_chk else "unknown",
            "explanation": play_chk.explanation if play_chk else "No playability check recorded.",
        },
        "how_players_responded": player_response,
        "what_to_do_next": next_step,
    }


def serialize_evaluation_run(db: Session, run: EvaluationRun, *, include_details: bool = False) -> dict[str, Any]:
    checks = db.scalars(
        select(EvaluationCheck).where(EvaluationCheck.evaluation_run_id == run.id)
    ).all()
    checks_by_type = {c.check_type: c for c in checks}
    game = db.get(Game, run.game_id) if run.game_id else None

    data: dict[str, Any] = {
        "id": run.id,
        "game_id": run.game_id,
        "game_title": game.title if game else run.evaluated_content.get("title"),
        "game_version_id": run.game_version_id,
        "generation_job_id": run.generation_job_id,
        "attempt_number": run.attempt_number,
        "rule_version": run.rule_version,
        "quality_score": run.quality_score,
        "dimension_scores": run.dimension_scores or {},
        "applied_weights": run.applied_weights or {},
        "hard_gates_passed": run.hard_gates_passed,
        "decision": run.decision,
        "decision_reasons": run.decision_reasons or [],
        "summary": run.summary,
        "evaluator_mode": run.evaluator_mode,
        "created_at": run.created_at,
        "checks": [
            {
                "id": c.id,
                "check_type": c.check_type,
                "passed": c.passed,
                "is_hard_gate": c.is_hard_gate,
                "score": c.score,
                "verdict": c.verdict,
                "explanation": c.explanation,
                "details": c.details or {},
            }
            for c in checks
        ],
    }
    if include_details:
        data["evaluated_content"] = run.evaluated_content or {}
        data["evidence_refs"] = run.evidence_refs or []
        data["five_questions"] = _build_five_questions(db, run, checks_by_type)
        # Include attempt comparison when an actual retry happened in the same generation job
        comparison = None
        if run.generation_job_id:
            siblings = db.scalars(
                select(EvaluationRun)
                .where(EvaluationRun.generation_job_id == run.generation_job_id)
                .order_by(EvaluationRun.attempt_number.asc())
            ).all()
            if len(siblings) >= 2:
                first, last = siblings[0], siblings[-1]
                comparison = {
                    "initial_attempt": {
                        "attempt_number": first.attempt_number,
                        "quality_score": first.quality_score,
                        "decision": first.decision,
                        "hard_gates_passed": first.hard_gates_passed,
                        "reasons": first.decision_reasons,
                        "content": first.evaluated_content,
                    },
                    "improved_attempt": {
                        "attempt_number": last.attempt_number,
                        "quality_score": last.quality_score,
                        "decision": last.decision,
                        "hard_gates_passed": last.hard_gates_passed,
                        "reasons": last.decision_reasons,
                        "content": last.evaluated_content,
                    },
                    "score_delta": round(last.quality_score - first.quality_score, 1),
                }
        data["attempt_comparison"] = comparison
    return data
