"""Six-stage AI evaluation pipeline orchestrator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.ai.evaluation.difficulty import evaluate_difficulty
from app.ai.evaluation.duplication import evaluate_duplication
from app.ai.evaluation.factuality import evaluate_factuality
from app.ai.evaluation.playability import evaluate_playability
from app.ai.evaluation.quality_score import QualityDecision, compute_quality_decision
from app.ai.evaluation.safety import evaluate_safety
from app.ai.evaluation.schema_validator import CheckResult, validate_schema
from app.core.config import get_settings
from app.core.metrics import metrics


@dataclass
class EvaluationOutput:
    checks: dict[str, CheckResult]
    quality: QualityDecision
    rule_version: str
    evaluator_mode: str = "deterministic"


def run_evaluation_pipeline(
    content: dict[str, Any],
    *,
    evidence_sources: list[dict[str, Any]] | None = None,
    existing_corpus: list[dict[str, Any]] | None = None,
    topic_title: str | None = None,
    publish_threshold: float | None = None,
    review_threshold: float | None = None,
    duplicate_threshold: float | None = None,
) -> EvaluationOutput:
    """Execute schema, factuality, playability, difficulty, duplication, and safety checks."""
    settings = get_settings()
    ev_list = evidence_sources or []
    known_ev_ids = {str(e["id"]) for e in ev_list if e.get("id")}

    schema_chk = validate_schema(content, known_evidence_ids=known_ev_ids or None)
    safety_chk = evaluate_safety(content)

    # Always run remaining checks when payload is dict-like so Studio can show complete diagnostics.
    if isinstance(content, dict) and content:
        playability_chk = evaluate_playability(content)
        factuality_chk = evaluate_factuality(content, ev_list)
        difficulty_chk = evaluate_difficulty(content)
        duplication_chk = evaluate_duplication(
            content, existing_corpus or [], threshold=duplicate_threshold
        )
    else:
        playability_chk = CheckResult(
            "playability", False, True, 0.0, "fail", "Skipped: invalid payload."
        )
        factuality_chk = CheckResult(
            "factuality", False, True, 0.0, "insufficient_evidence", "Skipped: invalid payload."
        )
        difficulty_chk = CheckResult(
            "difficulty", False, False, 0.0, "fail", "Skipped: invalid payload."
        )
        duplication_chk = CheckResult(
            "duplication", True, True, 100.0, "pass", "Skipped: invalid payload."
        )

    checks = {
        "schema": schema_chk,
        "factuality": factuality_chk,
        "playability": playability_chk,
        "difficulty": difficulty_chk,
        "duplication": duplication_chk,
        "safety": safety_chk,
    }
    quality = compute_quality_decision(
        checks,
        content if isinstance(content, dict) else {},
        topic_title=topic_title,
        publish_threshold=publish_threshold,
        review_threshold=review_threshold,
    )
    metrics.record_evaluation(quality.decision)
    return EvaluationOutput(
        checks=checks,
        quality=quality,
        rule_version=settings.evaluation_rule_version,
        evaluator_mode="deterministic",
    )
