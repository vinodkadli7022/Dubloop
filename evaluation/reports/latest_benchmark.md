# DubLoop Offline AI Benchmark Report

- **Generated at:** `2026-12-29T17:23:07.739357+00:00`
- **Execution mode:** `deterministic_offline_fixture` (no paid LLM calls; costs marked `N/A`)

> **Transparency note:** These numbers measure the real deterministic 6-stage evaluation engine and orchestrator retry loop on held-out datasets. They do **not** represent live LLM hallucination rates; re-run with `GEMINI_API_KEY` or `GROQ_API_KEY` configured for live provider evaluation.

## 1. Held-Out Evaluator Gate Benchmark (`dubloop-held-out-evaluator-benchmark-v1`)

- Total labeled cases: **12**
- Confusion Matrix: `TP=8`, `FP=0`, `TN=4`, `FN=0`
- Precision: **100.0%**
- Recall: **100.0%**
- F1 Score: **100.0%**

| Case ID | Label | Expected Block | Actual Decision | Score | Failed Checks |
|---|---|---|---|---|---|
| `valid-mc-photosynthesis` | valid_high_quality | False | `PUBLISHED` | 98.2 | none |
| `valid-tf-sound` | valid_high_quality | False | `PUBLISHED` | 98.5 | none |
| `valid-word-scramble` | valid_high_quality | False | `PUBLISHED` | 97.4 | none |
| `valid-matching-tcp` | valid_high_quality | False | `PUBLISHED` | 98.8 | none |
| `defect-factual-contradiction-year` | factually_incorrect | True | `REJECTED` | 69.9 | factuality |
| `defect-unsupported-claim` | unsupported_claim | True | `REGENERATION_REQUIRED` | 71.7 | factuality |
| `defect-duplicate-options` | duplicate_answers | True | `REGENERATION_REQUIRED` | 89.4 | playability |
| `defect-invalid-answer-index` | invalid_answer_index | True | `REJECTED` | 66.3 | schema, factuality, playability |
| `defect-impossible-scramble` | impossible_puzzle | True | `REGENERATION_REQUIRED` | 82.3 | playability |
| `defect-answer-leak` | ambiguous_or_leaked | True | `REGENERATION_REQUIRED` | 88.3 | playability |
| `defect-exact-duplicate` | duplicate_game | True | `REGENERATION_REQUIRED` | 83.8 | duplication |
| `defect-safety-pii-xss` | unsafe_pii_injection | True | `REJECTED` | 74.3 | factuality, safety |

## 2. Baseline vs Improved Generation Pipeline (6 held-out topics)

| Metric | Baseline (1-shot, no evidence) | Improved (Grounded + Eval + Retry) |
|---|---|---|
| Valid schema rate | 100.0% | 100.0% |
| Factual error / unsupported rate | 83.3% | 66.7% |
| Playability pass rate | 100.0% | 100.0% |
| Duplicate content rate | 0.0% | 0.0% |
| Publication acceptance rate | 16.7% | 33.3% |
| Avg generation latency | 1.07 ms | 2.43 ms |
| Avg generation cost | N/A (fixture) | N/A (fixture) |

### Trade-Off Note
Notice the improved pipeline executes evidence retrieval, 6 evaluation checks, and controlled retries — increasing latency compared to single-shot generation in exchange for catching structural defects and blocking unsupported claims before publication.

### Reproduction Command
```bash
python scripts/run_evaluation.py
```
