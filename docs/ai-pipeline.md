# AI Generation & Evaluation Pipeline

DubLoop combines evidence-grounded structured generation with a six-stage evaluation pipeline and bounded feedback-driven retries.

## Generation Workflow

1. **Topic Research (`backend/app/ai/retrieval/evidence_retriever.py`):** Fetches operator-supplied URLs via an SSRF-safe HTTP client (or Wikimedia summaries when live sources are enabled), falling back to labeled offline curated briefs when disabled. Retrieved text is truncated and wrapped inside `<<<UNTRUSTED_EVIDENCE ... UNTRUSTED_EVIDENCE>>>` delimiters.
2. **Concept Generation (`backend/app/ai/prompts/concept_generation.py`):** Produces a structured `GameConcept` specifying audience, objective, difficulty, and required evidence IDs.
3. **Structured Game Generation (`backend/app/ai/prompts/game_generation.py`):** Outputs validated JSON conforming to one of four discriminated union schemas (`multiple_choice`, `true_false`, `word_scramble`, `matching`). Unknown `evidence_id` values are never silently substituted; only exact placeholder IDs issued in that run are remapped to persisted DB records.
4. **Provider Abstraction (`backend/app/ai/providers/`):** Supports `groq` (`openai/gpt-oss-120b` default; bounded retries with exponential backoff, jitter, and `Retry-After` handling), `gemini`, and explicit `fixture` mode. Refuses silent fallback to `fixture` when a live provider is selected without an API key.
5. **Bounded Retry Loop (`backend/app/ai/generation/orchestrator.py`):** Failed schema, playability, or factuality attempts feed concrete defect reasons back into the repair prompt up to `max_attempts` (capped at 3) and within `PER_JOB_MAX_TOKENS`. Safety failures stop immediately without retrying.
6. **Publication Gate:** Only games passing every mandatory hard gate and meeting the quality threshold publish to DubLoop Play. Duplicate published `content_hash` values are blocked (`HTTP 409` / demoted to `NEEDS_REVIEW`).

Token usage and estimated cost are recorded when returned by the provider and verified; unpriced models (such as `qwen/qwen3.8-27b`) and fixtures store `null` / `N/A` rather than fabricated numbers.

## Six-Stage Evaluation Engine

| Stage | Hard Gate? | Checks Performed |
|---|---|---|
| Schema | Yes | Pydantic discriminated union validation, unique item IDs, field bounds, evidence ID integrity |
| Factuality | Yes (contradicted or ≥50% unsupported) | Claim extraction, clause-scoped negation polarity, year/entity mismatch, evidence keyword coverage (`supported`, `contradicted`, `insufficient_evidence`, `not_applicable`) |
| Playability | Yes | Unique normalized options, valid answer index, exact character multiset for word scrambles, non-identity scramble, unique matching pairs, answer-leakage guard, valid timers |
| Difficulty | No (heuristic) | Lexical complexity, long-word ratio, distractor similarity, duration band (flagged heuristic until calibrated with player data) |
| Duplication | Yes | Exact SHA-256 hash + normalized Jaccard + TF-IDF cosine similarity (default threshold `0.82`) |
| Safety | Yes | PII regex (email/SSN/phone/API keys), unsafe terms, script/XSS and prompt-injection residue |

### Quality Scoring Weights (Initial Assumptions)

`Factuality 35% · Playability 25% · Originality 15% · Difficulty 10% · Clarity 10% · Topic Relevance 5%`

For non-factual lexical puzzles (`word_scramble`), factuality is marked `not_applicable` and the remaining weights are renormalized to sum to `1.00`.

### Publication Rules

- Critical failure (safety, schema, playability, duplicate, or factual contradiction): **blocked regardless of numerical score**.
- `insufficient_evidence` is **never** treated as factual support.
- `>= 85` and all hard gates pass → `PUBLISHED`
- `70–84.9` (no critical contradiction/safety failure) → `REGENERATION_REQUIRED` or `NEEDS_REVIEW`
- `< 70` → `REJECTED`

## Reproducible Benchmarks & Verification

Live Groq results and offline fixture benchmarks are kept strictly separate:

- **Live 20-topic Groq benchmark (`qwen/qwen3.8-27b`):** [live_groq_benchmark.md](../evaluation/reports/live_groq_benchmark.md), [live_groq_failure_analysis.md](../evaluation/reports/live_groq_failure_analysis.md), [live_groq_results.json](../evaluation/reports/live_groq_results.json). Reproduce with `python evaluation/benchmarks/run_live_groq_benchmark.py` (requires `GROQ_API_KEY`).
- **Live 4-game-type E2E (`openai/gpt-oss-120b`):** Reproduce with `python scripts/verify_live_groq_e2e.py`.
- **Offline fixture evaluator benchmark (12 labeled cases):** [latest_benchmark.md](../evaluation/reports/latest_benchmark.md), [latest_benchmark.json](../evaluation/reports/latest_benchmark.json). Reproduce with `python scripts/run_evaluation.py` (no API key required; used in CI).
