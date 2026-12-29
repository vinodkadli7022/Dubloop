#!/usr/bin/env python3
"""Reproducible AI evaluator & Baseline-vs-Improved pipeline benchmark.

Outputs raw JSON results and a concise Markdown report under evaluation/reports/.
Uses deterministic offline providers so CI never requires paid LLM credentials and never fabricates metrics.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.ai.evaluation.pipeline import run_evaluation_pipeline  # noqa: E402
from app.ai.generation.orchestrator import orchestrate_game_generation  # noqa: E402
from app.ai.providers.base import GenerationResult  # noqa: E402
from app.ai.providers.fixture_provider import FixtureProvider  # noqa: E402

DATASET_DIR = ROOT / "evaluation" / "datasets"
REPORT_DIR = ROOT / "evaluation" / "reports"


class BaselineFlawedFixtureProvider(FixtureProvider):
    """Simulates a single-shot ungrounded prompt that omits evidence refs and occasionally emits duplicate options."""

    name = "fixture-baseline"
    model_id = "single-shot-baseline-sim-v1"

    async def generate_structured(
        self,
        prompt: str,
        *,
        response_schema: dict[str, Any],
        prompt_version: str,
        timeout_seconds: int = 45,
        context: dict[str, Any] | None = None,
    ) -> GenerationResult:
        res = await super().generate_structured(
            prompt,
            response_schema=response_schema,
            prompt_version=prompt_version,
            timeout_seconds=timeout_seconds,
            context=context,
        )
        ctx = context or {}
        if ctx.get("stage") in {"generation", "repair"}:
            data = json.loads(res.raw_text)
            # Strip evidence references (reflecting a single-stage prompt without evidence retrieval)
            for key in ("questions", "statements", "puzzles", "pairs"):
                for item in data.get(key, []):
                    item["evidence_ids"] = []
            # Inject a realistic duplicate-option defect on one topic to measure pipeline catch & retry behavior
            if "battery" in ctx.get("topic_title", "").lower() and data.get("questions"):
                data["questions"][0]["options"][3] = data["questions"][0]["options"][1]
            res.parsed = data
            res.raw_text = json.dumps(data)
        return res


def run_evaluator_benchmark() -> dict[str, Any]:
    dataset = json.loads((DATASET_DIR / "held_out_benchmark.json").read_text(encoding="utf-8"))
    corpus = dataset["existing_corpus"]

    tp = fp = tn = fn = 0
    per_case: list[dict[str, Any]] = []

    for case in dataset["cases"]:
        out = run_evaluation_pipeline(
            case["content"],
            evidence_sources=case.get("evidence", []),
            existing_corpus=corpus,
        )
        blocked = out.quality.decision != "PUBLISHED"
        expected_block = bool(case["expected_should_block"])

        if expected_block and blocked:
            tp += 1
        elif expected_block and not blocked:
            fn += 1
        elif not expected_block and blocked:
            fp += 1
        else:
            tn += 1

        per_case.append(
            {
                "id": case["id"],
                "category_label": case["category_label"],
                "expected_should_block": expected_block,
                "actual_decision": out.quality.decision,
                "actual_blocked": blocked,
                "correct": blocked == expected_block,
                "quality_score": out.quality.quality_score,
                "failed_checks": [k for k, v in out.checks.items() if not v.passed],
            }
        )

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    return {
        "dataset": dataset["dataset_name"],
        "total_cases": len(dataset["cases"]),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "cases": per_case,
    }


async def run_pipeline_comparison() -> dict[str, Any]:
    topics = json.loads((DATASET_DIR / "benchmark_topics.json").read_text(encoding="utf-8"))["topics"]

    async def eval_mode(mode: str, provider: FixtureProvider, max_attempts: int) -> dict[str, Any]:
        schema_ok = fact_errors = play_ok = dup_hits = accepted = 0
        latencies: list[float] = []
        rows: list[dict[str, Any]] = []
        for idx, t in enumerate(topics):
            t0 = time.perf_counter()
            ev = [
                {
                    "id": f"bench-ev-{idx}",
                    "source_name": "benchmark_brief",
                    "source_url": "https://dubloop.local/benchmark",
                    "title": t["title"],
                    "excerpt": t["summary"],
                    "is_fixture": True,
                }
            ]
            outcome = await orchestrate_game_generation(
                topic_title=t["title"],
                topic_summary=t["summary"],
                category=t["category"],
                game_type=t["game_type"],
                question_count=3,
                max_attempts=max_attempts,
                existing_evidence=ev if mode == "improved" else [],
                mode="baseline" if mode == "baseline" else "grounded",
                simulate_retry_demo=(mode == "improved" and idx == 1),
                provider=provider,
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            latencies.append(elapsed_ms)

            chks = outcome.best_evaluation.checks
            if chks["schema"].passed:
                schema_ok += 1
            if chks["factuality"].verdict in {"contradicted", "insufficient_evidence"}:
                fact_errors += 1
            if chks["playability"].passed:
                play_ok += 1
            if not chks["duplication"].passed:
                dup_hits += 1
            if outcome.best_evaluation.quality.decision == "PUBLISHED":
                accepted += 1

            rows.append(
                {
                    "topic": t["title"],
                    "attempts": len([a for a in outcome.attempts if a.evaluation is not None]),
                    "decision": outcome.best_evaluation.quality.decision,
                    "quality_score": outcome.best_evaluation.quality.quality_score,
                    "factuality_verdict": chks["factuality"].verdict,
                    "playability_passed": chks["playability"].passed,
                    "latency_ms": round(elapsed_ms, 2),
                }
            )

        n = len(topics)
        return {
            "mode": mode,
            "provider": provider.name,
            "valid_schema_rate": round(schema_ok / n, 4),
            "factual_error_or_unsupported_rate": round(fact_errors / n, 4),
            "playability_pass_rate": round(play_ok / n, 4),
            "duplicate_content_rate": round(dup_hits / n, 4),
            "publication_acceptance_rate": round(accepted / n, 4),
            "avg_generation_latency_ms": round(sum(latencies) / n, 2),
            "avg_generation_cost_usd": None,  # Unavailable in deterministic fixture mode
            "topics": rows,
        }

    baseline = await eval_mode("baseline", BaselineFlawedFixtureProvider(), max_attempts=1)
    improved = await eval_mode("improved", FixtureProvider(), max_attempts=2)
    return {"topics_count": len(topics), "baseline": baseline, "improved": improved}


def write_reports(eval_res: dict[str, Any], pipe_res: dict[str, Any]) -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat()
    payload = {
        "generated_at": generated_at,
        "execution_mode": "deterministic_offline_fixture",
        "disclaimer": (
            "Executed with deterministic offline fixtures (no live LLM API calls). "
            "Validates evaluator gate logic, retry orchestration, and schema/playability enforcement; "
            "live LLM factual accuracy requires running with GEMINI_API_KEY or GROQ_API_KEY."
        ),
        "evaluator_benchmark": eval_res,
        "pipeline_comparison": pipe_res,
    }
    (REPORT_DIR / "latest_benchmark.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    b = pipe_res["baseline"]
    imp = pipe_res["improved"]
    md = f"""# DubLoop Offline AI Benchmark Report

- **Generated at:** `{generated_at}`
- **Execution mode:** `deterministic_offline_fixture` (no paid LLM calls; costs marked `N/A`)

> **Transparency note:** These numbers measure the real deterministic 6-stage evaluation engine and orchestrator retry loop on held-out datasets. They do **not** represent live LLM hallucination rates; re-run with `GEMINI_API_KEY` or `GROQ_API_KEY` configured for live provider evaluation.

## 1. Held-Out Evaluator Gate Benchmark (`{eval_res['dataset']}`)

- Total labeled cases: **{eval_res['total_cases']}**
- Confusion Matrix: `TP={eval_res['confusion_matrix']['tp']}`, `FP={eval_res['confusion_matrix']['fp']}`, `TN={eval_res['confusion_matrix']['tn']}`, `FN={eval_res['confusion_matrix']['fn']}`
- Precision: **{eval_res['precision'] * 100:.1f}%**
- Recall: **{eval_res['recall'] * 100:.1f}%**
- F1 Score: **{eval_res['f1'] * 100:.1f}%**

| Case ID | Label | Expected Block | Actual Decision | Score | Failed Checks |
|---|---|---|---|---|---|
"""
    for c in eval_res["cases"]:
        md += f"| `{c['id']}` | {c['category_label']} | {c['expected_should_block']} | `{c['actual_decision']}` | {c['quality_score']} | {', '.join(c['failed_checks']) or 'none'} |\n"

    md += f"""
## 2. Baseline vs Improved Generation Pipeline ({pipe_res['topics_count']} held-out topics)

| Metric | Baseline (1-shot, no evidence) | Improved (Grounded + Eval + Retry) |
|---|---|---|
| Valid schema rate | {b['valid_schema_rate'] * 100:.1f}% | {imp['valid_schema_rate'] * 100:.1f}% |
| Factual error / unsupported rate | {b['factual_error_or_unsupported_rate'] * 100:.1f}% | {imp['factual_error_or_unsupported_rate'] * 100:.1f}% |
| Playability pass rate | {b['playability_pass_rate'] * 100:.1f}% | {imp['playability_pass_rate'] * 100:.1f}% |
| Duplicate content rate | {b['duplicate_content_rate'] * 100:.1f}% | {imp['duplicate_content_rate'] * 100:.1f}% |
| Publication acceptance rate | {b['publication_acceptance_rate'] * 100:.1f}% | {imp['publication_acceptance_rate'] * 100:.1f}% |
| Avg generation latency | {b['avg_generation_latency_ms']:.2f} ms | {imp['avg_generation_latency_ms']:.2f} ms |
| Avg generation cost | N/A (fixture) | N/A (fixture) |

### Trade-Off Note
Notice the improved pipeline executes evidence retrieval, 6 evaluation checks, and controlled retries — increasing latency compared to single-shot generation in exchange for catching structural defects and blocking unsupported claims before publication.

### Reproduction Command
```bash
python scripts/run_evaluation.py
```
"""
    (REPORT_DIR / "latest_benchmark.md").write_text(md, encoding="utf-8")


def main() -> None:
    eval_res = run_evaluator_benchmark()
    pipe_res = asyncio.run(run_pipeline_comparison())
    write_reports(eval_res, pipe_res)
    print(f"Evaluator F1={eval_res['f1']:.3f} (P={eval_res['precision']:.3f}, R={eval_res['recall']:.3f})")
    print(
        f"Pipeline acceptance: baseline={pipe_res['baseline']['publication_acceptance_rate']:.2f}, "
        f"improved={pipe_res['improved']['publication_acceptance_rate']:.2f}"
    )
    print(f"Reports written to {REPORT_DIR}")


if __name__ == "__main__":
    main()
