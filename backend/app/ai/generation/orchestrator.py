"""Multi-stage AI content generation orchestrator with bounded retries and full auditability."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from app.ai.evaluation.pipeline import EvaluationOutput, run_evaluation_pipeline
from app.ai.prompts.concept_generation import PROMPT_VERSION as CONCEPT_PROMPT_VERSION
from app.ai.prompts.concept_generation import build_concept_prompt
from app.ai.prompts.game_generation import build_game_generation_prompt
from app.ai.providers.base import GenerationResult, LLMProvider
from app.ai.providers.factory import get_llm_provider
from app.ai.retrieval.evidence_retriever import retrieve_evidence_for_topic
from app.core.config import get_settings
from app.schemas.games import GameConcept


@dataclass
class AttemptRecord:
    attempt_number: int
    stage: str
    result: GenerationResult
    evaluation: EvaluationOutput | None = None
    feedback_applied: list[str] = field(default_factory=list)


@dataclass
class OrchestrationOutcome:
    concept: dict[str, Any]
    evidence_sources: list[dict[str, Any]]
    attempts: list[AttemptRecord]
    best_content: dict[str, Any]
    best_evaluation: EvaluationOutput
    timeline: list[dict[str, str]]
    provider: str
    model_id: str
    is_fixture: bool
    total_duration_ms: int
    total_input_tokens: int | None
    total_output_tokens: int | None
    estimated_cost_usd: float | None


def _now_iso() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).isoformat()


async def orchestrate_game_generation(
    *,
    topic_title: str,
    topic_summary: str,
    category: str,
    game_type: str,
    difficulty: str = "medium",
    target_audience: str = "curious general players",
    question_count: int = 4,
    max_attempts: int = 2,
    source_urls: list[str] | None = None,
    existing_evidence: list[dict[str, Any]] | None = None,
    existing_corpus: list[dict[str, Any]] | None = None,
    mode: str = "grounded",
    simulate_retry_demo: bool = False,
    provider: LLMProvider | None = None,
    on_stage=None,
) -> OrchestrationOutcome:
    """Execute evidence retrieval -> concept -> structured generation -> 6-stage evaluation -> bounded retry."""
    started = time.perf_counter()
    llm = provider or get_llm_provider()
    timeline: list[dict[str, str]] = []
    attempts: list[AttemptRecord] = []

    def mark(stage: str, status: str = "completed", note: str = "") -> None:
        entry = {"stage": stage, "status": status, "timestamp": _now_iso(), "note": note}
        timeline.append(entry)
        if on_stage:
            on_stage(stage, timeline)

    mark("Queued", "completed", "Generation request accepted.")

    # Stage 1: Evidence Retrieval
    mark("Retrieving evidence", "running")
    if mode == "baseline":
        evidence = list(existing_evidence or [])
    else:
        evidence = await retrieve_evidence_for_topic(
            topic_title,
            topic_summary,
            category=category,
            source_urls=source_urls,
            existing_evidence=existing_evidence,
        )
    # Assign stable ids if not present yet
    for idx, ev in enumerate(evidence):
        if not ev.get("id"):
            ev["id"] = f"evidence-{idx + 1}"
    mark("Retrieving evidence", "completed", f"Loaded {len(evidence)} evidence source(s).")

    # Stage 2: Concept Generation
    mark("Generating concept", "running")
    concept_prompt = build_concept_prompt(
        topic_title=topic_title,
        category=category,
        game_type=game_type,
        difficulty=difficulty,
        audience=target_audience,
        evidence_blocks=evidence,
    )
    concept_res = await llm.generate_structured(
        concept_prompt,
        response_schema=GameConcept.model_json_schema(),
        prompt_version=CONCEPT_PROMPT_VERSION,
        context={
            "stage": "concept",
            "topic_title": topic_title,
            "category": category,
            "game_type": game_type,
            "difficulty": difficulty,
            "target_audience": target_audience,
            "evidence": evidence,
        },
    )
    concept = concept_res.parsed or {
        "topic": topic_title,
        "title": f"{topic_title[:56]} Challenge",
        "game_type": game_type,
        "category": category,
        "audience": target_audience,
        "difficulty": difficulty,
        "estimated_duration_seconds": 45,
        "objective": f"Interactive {game_type} about {topic_title}.",
        "required_evidence_ids": [e["id"] for e in evidence[:3]],
    }
    concept["game_type"] = game_type
    concept["category"] = category
    concept["difficulty"] = difficulty
    concept.setdefault("topic", topic_title)
    attempts.append(AttemptRecord(attempt_number=0, stage="concept", result=concept_res))
    mark("Generating concept", "completed", f"Concept '{concept.get('title', topic_title)}'.")

    # Stage 3-5: Bounded Generate -> Schema -> Factuality -> Playability -> Quality Loop
    settings = get_settings()
    bounded_max = max(1, min(int(max_attempts), 3))
    retry_feedback: list[str] = []
    best_content: dict[str, Any] = {}
    best_eval: EvaluationOutput | None = None
    tokens_used_so_far = concept_res.input_tokens or 0
    tokens_used_so_far += concept_res.output_tokens or 0

    for attempt_num in range(1, bounded_max + 1):
        if attempt_num > 1 and tokens_used_so_far >= settings.per_job_max_tokens:
            mark(
                "Evaluating quality",
                "completed",
                f"Per-job token budget reached ({tokens_used_so_far}/{settings.per_job_max_tokens}); stopping retries.",
            )
            break
        mark("Generating game", "running", f"Attempt {attempt_num}/{bounded_max}.")
        gen_prompt, prompt_ver = build_game_generation_prompt(
            concept=concept,
            question_count=question_count,
            evidence_blocks=evidence,
            retry_feedback=retry_feedback if retry_feedback else None,
            mode=mode,
        )
        gen_res = await llm.generate_structured(
            gen_prompt,
            response_schema={"type": "object"},
            prompt_version=prompt_ver,
            timeout_seconds=settings.llm_timeout_seconds,
            context={
                "stage": "generation" if attempt_num == 1 else "repair",
                "topic_title": topic_title,
                "category": category,
                "game_type": game_type,
                "difficulty": difficulty,
                "question_count": question_count,
                "evidence": evidence,
                "attempt_number": attempt_num,
                "simulate_retry_demo": simulate_retry_demo,
                "retry_feedback": list(retry_feedback),
            },
        )
        tokens_used_so_far += (gen_res.input_tokens or 0) + (gen_res.output_tokens or 0)
        candidate = gen_res.parsed if isinstance(gen_res.parsed, dict) else {}

        mark("Validating schema", "completed", f"Attempt {attempt_num} schema check executed.")
        mark("Verifying facts", "running", f"Checking claims against {len(evidence)} source(s).")
        mark("Evaluating quality", "running", f"Scoring attempt {attempt_num}.")

        eval_out = run_evaluation_pipeline(
            candidate,
            evidence_sources=evidence,
            existing_corpus=existing_corpus,
            topic_title=topic_title,
        )
        attempts.append(
            AttemptRecord(
                attempt_number=attempt_num,
                stage="generation" if attempt_num == 1 else "repair",
                result=gen_res,
                evaluation=eval_out,
                feedback_applied=list(retry_feedback),
            )
        )

        # Keep the highest-scoring attempt (preferring hard-gate passes over failures)
        if best_eval is None or (
            (eval_out.quality.hard_gates_passed and not best_eval.quality.hard_gates_passed)
            or (
                eval_out.quality.hard_gates_passed == best_eval.quality.hard_gates_passed
                and eval_out.quality.quality_score > best_eval.quality.quality_score
            )
        ):
            best_content = candidate
            best_eval = eval_out

        if eval_out.quality.decision == "PUBLISHED":
            mark("Verifying facts", "completed", f"Verdict: {eval_out.checks['factuality'].verdict}.")
            mark("Evaluating quality", "completed", f"Score {eval_out.quality.quality_score}/100.")
            break

        # Collect actionable feedback for next controlled retry if eligible
        retry_feedback = list(eval_out.quality.reasons)
        if eval_out.checks["safety"].passed is False:
            # Never silently retry safety-blocked content; stop immediately for audit.
            mark("Verifying facts", "completed", f"Verdict: {eval_out.checks['factuality'].verdict}.")
            mark("Evaluating quality", "completed", "Blocked by safety hard gate.")
            break
        if attempt_num < bounded_max:
            mark(
                "Evaluating quality",
                "retrying",
                f"Attempt {attempt_num} decision={eval_out.quality.decision}; retrying with feedback.",
            )
        else:
            mark("Verifying facts", "completed", f"Verdict: {eval_out.checks['factuality'].verdict}.")
            mark("Evaluating quality", "completed", f"Final score {best_eval.quality.quality_score}/100.")

    assert best_eval is not None
    mark(
        "Publishing or rejecting",
        "completed",
        f"Decision: {best_eval.quality.decision} ({best_eval.quality.summary})",
    )
    mark("Completed", "completed", "Generation and evaluation pipeline finished.")

    # Aggregate token/cost strictly when providers actually reported them (never fabricate!).
    in_toks = [a.result.input_tokens for a in attempts if a.result.input_tokens is not None]
    out_toks = [a.result.output_tokens for a in attempts if a.result.output_tokens is not None]
    costs = [a.result.estimated_cost_usd for a in attempts if a.result.estimated_cost_usd is not None]

    total_ms = max(1, int((time.perf_counter() - started) * 1000))
    return OrchestrationOutcome(
        concept=concept,
        evidence_sources=evidence,
        attempts=attempts,
        best_content=best_content,
        best_evaluation=best_eval,
        timeline=timeline,
        provider=llm.name,
        model_id=llm.model_id,
        is_fixture=llm.is_fixture,
        total_duration_ms=total_ms,
        total_input_tokens=sum(in_toks) if in_toks else None,
        total_output_tokens=sum(out_toks) if out_toks else None,
        estimated_cost_usd=round(sum(costs), 6) if costs else None,
    )
