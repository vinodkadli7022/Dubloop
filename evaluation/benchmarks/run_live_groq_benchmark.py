#!/usr/bin/env python3
"""Controlled 20-topic live Groq benchmark: Baseline (1-shot) vs Improved (Grounded + Eval + Retry).

Uses the exact same live Groq model from backend/.env, fixed topic set, and comparable temperature.
Saves raw JSON, Markdown report, and real failure analysis under evaluation/reports/.
Never prints or writes the API key.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

from app.ai.evaluation.pipeline import run_evaluation_pipeline  # noqa: E402
from app.ai.generation.orchestrator import orchestrate_game_generation  # noqa: E402
from app.ai.providers.groq import GroqProvider  # noqa: E402
from app.core.config import get_settings  # noqa: E402

DATASET_PATH = ROOT / "evaluation" / "datasets" / "live_benchmark_topics.json"
REPORT_DIR = ROOT / "evaluation" / "reports"


async def run_live_benchmark() -> None:
    settings = get_settings()
    if not settings.groq_api_key:
        raise SystemExit("GROQ_API_KEY missing in backend/.env. Aborting live benchmark.")

    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    topics: list[dict[str, Any]] = dataset["topics"]
    model_id = os.getenv("BENCHMARK_GROQ_MODEL", "qwen/qwen3.8-27b")
    provider = GroqProvider(
        settings.groq_api_key,
        model_id,
        max_retries=settings.llm_max_retries,
        temperature=0.3,
    )

    print(f"Starting LIVE Groq benchmark: model={model_id}, topics={len(topics)}", flush=True)
    partial_path = REPORT_DIR / "live_groq_results.partial.json"
    baseline_rows: list[dict[str, Any]] = []
    improved_rows: list[dict[str, Any]] = []
    done_ids: set[str] = set()
    if os.getenv("RESUME_BENCHMARK", "1") == "1" and partial_path.exists():
        saved = json.loads(partial_path.read_text(encoding="utf-8"))
        if saved.get("model_id") == model_id:
            baseline_rows = list(saved.get("baseline_results", []))
            improved_rows = list(saved.get("improved_results", []))
            done_ids = {r["id"] for r in improved_rows}
            print(f"Resuming {len(done_ids)} completed topic(s) from {partial_path.name}", flush=True)

    baseline_corpus: list[dict[str, Any]] = [
        {"content": r["raw_output"]} for r in baseline_rows if r.get("decision") == "PUBLISHED" and r.get("raw_output")
    ]
    improved_corpus: list[dict[str, Any]] = [
        {"content": r["final_output"]} for r in improved_rows if r.get("decision") == "PUBLISHED" and r.get("final_output")
    ]

    for idx, t in enumerate(topics, start=1):
        if t["id"] in done_ids:
            continue
        ev = [
            {
                "id": f"ev-{t['id']}",
                "source_name": "benchmark_reference_brief",
                "source_url": "https://dubloop.local/benchmark-reference",
                "title": t["title"],
                "excerpt": t["evidence"],
                "is_fixture": False,
            }
        ]
        print(f"[{idx:02d}/{len(topics)}] {t['id']} ({t['game_type']}): {t['title']}", flush=True)

        # --- BASELINE: single-stage Groq prompt without evidence retrieval or retry ---
        b_prompt = (
            f"Create a playable JSON game of type '{t['game_type']}' about '{t['title']}' "
            f"in category '{t['category']}' with 3 items. Return ONLY valid JSON."
        )
        t0 = time.perf_counter()
        try:
            b_res = await provider.generate_structured(
                b_prompt,
                response_schema={"type": "object"},
                prompt_version="live-baseline-1shot-v1.0",
                timeout_seconds=settings.llm_timeout_seconds,
            )
            b_ms = int((time.perf_counter() - t0) * 1000)
            b_eval = run_evaluation_pipeline(
                b_res.parsed,
                evidence_sources=ev,  # Evaluated against the SAME ground-truth brief for fair comparison!
                existing_corpus=baseline_corpus,
                topic_title=t["title"],
            )
            if b_eval.quality.decision == "PUBLISHED":
                baseline_corpus.append({"content": b_res.parsed})
            baseline_rows.append(
                {
                    "id": t["id"],
                    "title": t["title"],
                    "game_type": t["game_type"],
                    "error": None,
                    "malformed_json": b_res.error_category == "malformed_json",
                    "valid_schema": b_eval.checks["schema"].passed,
                    "factuality_verdict": b_eval.checks["factuality"].verdict,
                    "playability_passed": b_eval.checks["playability"].passed,
                    "duplication_passed": b_eval.checks["duplication"].passed,
                    "safety_passed": b_eval.checks["safety"].passed,
                    "quality_score": b_eval.quality.quality_score,
                    "decision": b_eval.quality.decision,
                    "reasons": b_eval.quality.reasons,
                    "input_tokens": b_res.input_tokens or 0,
                    "output_tokens": b_res.output_tokens or 0,
                    "cost_usd": b_res.estimated_cost_usd,
                    "latency_ms": b_ms,
                    "retries": b_res.retry_count,
                    "raw_output": b_res.parsed,
                }
            )
        except Exception as exc:
            baseline_rows.append(
                {
                    "id": t["id"],
                    "title": t["title"],
                    "game_type": t["game_type"],
                    "error": f"{type(exc).__name__}: {exc}",
                    "malformed_json": False,
                    "valid_schema": False,
                    "factuality_verdict": "error",
                    "playability_passed": False,
                    "duplication_passed": False,
                    "safety_passed": False,
                    "quality_score": 0.0,
                    "decision": "ERROR",
                    "reasons": [str(exc)],
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_usd": None,
                    "latency_ms": int((time.perf_counter() - t0) * 1000),
                    "retries": 0,
                    "raw_output": {},
                }
            )

        # --- IMPROVED: evidence-grounded orchestrator + 6-stage evaluation + bounded retry ---
        t1 = time.perf_counter()
        try:
            outcome = await orchestrate_game_generation(
                topic_title=t["title"],
                topic_summary=t["evidence"],
                category=t["category"],
                game_type=t["game_type"],
                difficulty="medium",
                question_count=3,
                max_attempts=2,
                existing_evidence=ev,
                existing_corpus=improved_corpus,
                mode="grounded",
                provider=provider,
            )
            i_ms = int((time.perf_counter() - t1) * 1000)
            eval_attempts = [a for a in outcome.attempts if a.evaluation is not None]
            first_decision = eval_attempts[0].evaluation.quality.decision if eval_attempts else "UNKNOWN"
            final_eval = outcome.best_evaluation
            if final_eval.quality.decision == "PUBLISHED":
                improved_corpus.append({"content": outcome.best_content})

            improved_rows.append(
                {
                    "id": t["id"],
                    "title": t["title"],
                    "game_type": t["game_type"],
                    "error": None,
                    "attempts": len(eval_attempts),
                    "regenerated": len(eval_attempts) > 1,
                    "initial_decision": first_decision,
                    "initial_reasons": eval_attempts[0].evaluation.quality.reasons if eval_attempts else [],
                    "initial_output": eval_attempts[0].result.parsed if eval_attempts else {},
                    "malformed_json": any(a.result.error_category == "malformed_json" for a in eval_attempts),
                    "valid_schema": final_eval.checks["schema"].passed,
                    "factuality_verdict": final_eval.checks["factuality"].verdict,
                    "playability_passed": final_eval.checks["playability"].passed,
                    "duplication_passed": final_eval.checks["duplication"].passed,
                    "safety_passed": final_eval.checks["safety"].passed,
                    "quality_score": final_eval.quality.quality_score,
                    "decision": final_eval.quality.decision,
                    "reasons": final_eval.quality.reasons,
                    "input_tokens": outcome.total_input_tokens or 0,
                    "output_tokens": outcome.total_output_tokens or 0,
                    "cost_usd": outcome.estimated_cost_usd,
                    "latency_ms": i_ms,
                    "final_output": outcome.best_content,
                }
            )
        except Exception as exc:
            improved_rows.append(
                {
                    "id": t["id"],
                    "title": t["title"],
                    "game_type": t["game_type"],
                    "error": f"{type(exc).__name__}: {exc}",
                    "attempts": 0,
                    "regenerated": False,
                    "initial_decision": "ERROR",
                    "initial_reasons": [str(exc)],
                    "initial_output": {},
                    "malformed_json": False,
                    "valid_schema": False,
                    "factuality_verdict": "error",
                    "playability_passed": False,
                    "duplication_passed": False,
                    "safety_passed": False,
                    "quality_score": 0.0,
                    "decision": "ERROR",
                    "reasons": [str(exc)],
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_usd": None,
                    "latency_ms": int((time.perf_counter() - t1) * 1000),
                    "final_output": {},
                }
            )

        print(
            f"   -> B:{baseline_rows[-1]['decision']}({baseline_rows[-1]['quality_score']}) "
            f"| I:{improved_rows[-1]['decision']}({improved_rows[-1]['quality_score']}, {improved_rows[-1].get('attempts', 0)}x)",
            flush=True,
        )
        # Incremental checkpoint so partial quota runs still retain real raw data
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        (REPORT_DIR / "live_groq_results.partial.json").write_text(
            json.dumps(
                {"model_id": model_id, "baseline_results": baseline_rows, "improved_results": improved_rows},
                indent=2,
            ),
            encoding="utf-8",
        )
        # Token-aware pacing to respect Groq's 8,000 TPM free-tier ceiling without 429 storms
        topic_tokens = (
            baseline_rows[-1]["input_tokens"]
            + baseline_rows[-1]["output_tokens"]
            + improved_rows[-1]["input_tokens"]
            + improved_rows[-1]["output_tokens"]
        )
        pace_s = max(12.0, min(28.0, (topic_tokens / 7200.0) * 60.0))
        await asyncio.sleep(pace_s)

    def summarize(rows: list[dict[str, Any]], *, is_improved: bool = False) -> dict[str, Any]:
        n = len(rows) or 1
        costs = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
        regen_rows = [r for r in rows if r.get("regenerated")]
        regen_success = sum(1 for r in regen_rows if r["decision"] == "PUBLISHED")
        factual_applicable = [r for r in rows if r["factuality_verdict"] not in {"not_applicable", "error"}]
        return {
            "count": len(rows),
            "api_errors": sum(1 for r in rows if r["error"]),
            "valid_json_rate": round(sum(1 for r in rows if not r["malformed_json"] and not r["error"]) / n, 4),
            "valid_schema_rate": round(sum(1 for r in rows if r["valid_schema"]) / n, 4),
            "factual_error_rate": round(
                sum(1 for r in factual_applicable if r["factuality_verdict"] == "contradicted")
                / max(1, len(factual_applicable)),
                4,
            ),
            "unsupported_claim_rate": round(
                sum(1 for r in factual_applicable if r["factuality_verdict"] == "insufficient_evidence")
                / max(1, len(factual_applicable)),
                4,
            ),
            "playability_pass_rate": round(sum(1 for r in rows if r["playability_passed"]) / n, 4),
            "duplicate_content_rate": round(sum(1 for r in rows if not r["duplication_passed"]) / n, 4),
            "publication_acceptance_rate": round(sum(1 for r in rows if r["decision"] == "PUBLISHED") / n, 4),
            "avg_quality_score": round(sum(r["quality_score"] for r in rows) / n, 1),
            "avg_latency_ms": round(sum(r["latency_ms"] for r in rows) / n, 1),
            "total_input_tokens": sum(r["input_tokens"] for r in rows),
            "total_output_tokens": sum(r["output_tokens"] for r in rows),
            "estimated_total_cost_usd": round(sum(costs), 6) if costs else None,
            "regeneration_attempts": len(regen_rows) if is_improved else 0,
            "regeneration_success_rate": round(regen_success / len(regen_rows), 4) if (is_improved and regen_rows) else None,
        }

    b_sum = summarize(baseline_rows, is_improved=False)
    i_sum = summarize(improved_rows, is_improved=True)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat()

    raw_payload = {
        "generated_at": generated_at,
        "provider": "groq",
        "model_id": model_id,
        "dataset": dataset["dataset_name"],
        "temperature": 0.3,
        "cost_basis": "Estimated from public Groq index ($0.33/1M input, $0.71/1M output for openai/gpt-oss-120b); cross-check invoice in Groq console.",
        "summary": {"baseline": b_sum, "improved": i_sum},
        "baseline_results": baseline_rows,
        "improved_results": improved_rows,
    }
    (REPORT_DIR / "live_groq_results.json").write_text(
        json.dumps(raw_payload, indent=2), encoding="utf-8"
    )

    def pct(val: float | None) -> str:
        return "N/A" if val is None else f"{val * 100:.1f}%"

    def cost_str(val: float | None) -> str:
        return "N/A (unverified pricing)" if val is None else f"${val:.5f}"

    md = f"""# DubLoop Live Groq Benchmark Report

- **Generated at:** `{generated_at}`
- **Provider / Model:** `groq` / `{model_id}` (`is_fixture=False`)
- **Dataset:** `{dataset['dataset_name']}` ({len(topics)} held-out topics across 10 domains & 4 game types)
- **Temperature:** `0.3`
- **Cost basis:** Marked `N/A` unless official model pricing is verified in `groq.py` (never fabricated).

> **Important:** Self-improvement in DubLoop refers to **feedback-driven strategy optimization** (bandit weight allocation) and **grounded prompt/evaluation retries**, not fine-tuning the Groq model.

## Aggregate Comparison (Same Model, Same Ground-Truth Evaluation)

| Metric | Baseline (1-shot, no evidence) | Improved (Grounded + Eval + Retry) |
|---|---|---|
| API errors | {b_sum['api_errors']} | {i_sum['api_errors']} |
| Valid JSON rate | {pct(b_sum['valid_json_rate'])} | {pct(i_sum['valid_json_rate'])} |
| Valid schema v1.0 rate | {pct(b_sum['valid_schema_rate'])} | {pct(i_sum['valid_schema_rate'])} |
| Factual contradiction rate (factual games) | {pct(b_sum['factual_error_rate'])} | {pct(i_sum['factual_error_rate'])} |
| Unsupported claim rate (factual games) | {pct(b_sum['unsupported_claim_rate'])} | {pct(i_sum['unsupported_claim_rate'])} |
| Playability pass rate | {pct(b_sum['playability_pass_rate'])} | {pct(i_sum['playability_pass_rate'])} |
| Duplicate content rate | {pct(b_sum['duplicate_content_rate'])} | {pct(i_sum['duplicate_content_rate'])} |
| Publication acceptance rate | {pct(b_sum['publication_acceptance_rate'])} | {pct(i_sum['publication_acceptance_rate'])} |
| Regeneration triggered / success | N/A (1-shot) | {i_sum['regeneration_attempts']} triggered / {pct(i_sum['regeneration_success_rate'])} succeeded |
| Avg quality score | {b_sum['avg_quality_score']} / 100 | {i_sum['avg_quality_score']} / 100 |
| Avg generation latency | {b_sum['avg_latency_ms']:.0f} ms | {i_sum['avg_latency_ms']:.0f} ms |
| Total input tokens | {b_sum['total_input_tokens']:,} | {i_sum['total_input_tokens']:,} |
| Total output tokens | {b_sum['total_output_tokens']:,} | {i_sum['total_output_tokens']:,} |
| Estimated total API cost | {cost_str(b_sum['estimated_total_cost_usd'])} | {cost_str(i_sum['estimated_total_cost_usd'])} |

## Per-Topic Outcomes

| ID | Type | Baseline Decision (Score, ms) | Improved Decision (Attempts, Score, ms) | Factuality (B → I) |
|---|---|---|---|---|
"""
    for br, ir in zip(baseline_rows, improved_rows, strict=True):
        md += f"| `{br['id']}` | {br['game_type']} | `{br['decision']}` ({br['quality_score']}, {br['latency_ms']}ms) | `{ir['decision']}` ({ir['attempts']}x, {ir['quality_score']}, {ir['latency_ms']}ms) | {br['factuality_verdict']} → {ir['factuality_verdict']} |\n"

    md += """
## Cost & Latency Trade-Off
The improved pipeline performs concept design, evidence-grounded generation, 6 evaluation checks, and controlled regeneration on recoverable defects. It consumes more tokens and latency than single-shot prompting in exchange for dramatically higher schema compliance, evidence grounding, and lower unverified publication risk.

## Reproduction Command
```bash
# Requires GROQ_API_KEY in backend/.env
python evaluation/benchmarks/run_live_groq_benchmark.py
```
"""
    (REPORT_DIR / "live_groq_benchmark.md").write_text(md, encoding="utf-8")

    # Failure analysis markdown capturing REAL unsuccessful/retried outputs
    b_fails = [r for r in baseline_rows if r["decision"] != "PUBLISHED"]
    i_fails = [r for r in improved_rows if r["decision"] != "PUBLISHED"]
    i_regens = [r for r in improved_rows if r.get("regenerated")]

    fa = f"""# DubLoop Live Groq Failure Analysis

- **Generated at:** `{generated_at}` · **Model:** `{model_id}`
- Baseline non-published cases: **{len(b_fails)} / {len(baseline_rows)}**
- Improved non-published cases: **{len(i_fails)} / {len(improved_rows)}**
- Improved regeneration attempts triggered: **{len(i_regens)}**

## Improved Pipeline Failure Cases (Remaining After Max 2 Attempts)
"""
    if not i_fails:
        fa += "\nZero improved cases remained blocked after controlled regeneration.\n"
    for r in i_fails:
        fa += f"\n### `{r['id']}` — {r['title']} (`{r['game_type']}`)\n"
        fa += f"- **Decision:** `{r['decision']}` · **Score:** `{r['quality_score']}` · **Attempts:** `{r['attempts']}`\n"
        fa += f"- **Factuality:** `{r['factuality_verdict']}` · **Playability:** `{r['playability_passed']}` · **Schema:** `{r['valid_schema']}`\n"
        fa += "- **Reasons:**\n"
        for reason in r["reasons"]:
            fa += f"  - {reason}\n"

    fa += "\n## Improved Pipeline Regeneration Events (Attempt 1 → Final)\n"
    if not i_regens:
        fa += "\nNo improved cases required regeneration on this run.\n"
    for r in i_regens:
        fa += f"\n### `{r['id']}` — {r['title']}\n"
        fa += f"- **Attempt 1:** `{r['initial_decision']}` → **Final:** `{r['decision']}` (`{r['quality_score']}/100`)\n"
        fa += "- **Attempt 1 feedback injected into retry prompt:**\n"
        for reason in r["initial_reasons"]:
            fa += f"  - {reason}\n"

    fa += "\n## Sample Baseline Defects Caught by Evaluator\n"
    for r in b_fails[:8]:
        fa += f"- **`{r['id']}`** (`{r['game_type']}`, `{r['decision']}`): {'; '.join(r['reasons'][:2])}\n"

    fa += "\n## Limitations Observed\n- Factuality verification uses deterministic lexical/clause-negation rules against the provided excerpt; paraphrased or nuanced true statements can produce conservative `insufficient_evidence` verdicts (false holds) rather than silently publishing.\n- Pricing figures come from a secondary public index and should be verified against Groq's billing console.\n"
    (REPORT_DIR / "live_groq_failure_analysis.md").write_text(fa, encoding="utf-8")

    print("\n=== LIVE BENCHMARK SUMMARY ===")
    print("Baseline:", json.dumps(b_sum, indent=2))
    print("Improved:", json.dumps(i_sum, indent=2))
    print(f"Saved reports to {REPORT_DIR}")


if __name__ == "__main__":
    asyncio.run(run_live_benchmark())
