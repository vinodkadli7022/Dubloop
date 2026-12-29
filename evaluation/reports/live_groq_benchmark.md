# DubLoop Live Groq Benchmark Report

- **Generated at:** `2026-12-29T18:18:07.359839+00:00`
- **Provider / Model:** `groq` / `qwen/qwen3.8-27b` (`is_fixture=False`)
- **Dataset:** `dubloop-live-groq-20-topics-v1` (20 held-out topics across 10 domains & 4 game types)
- **Temperature:** `0.3`
- **Cost basis:** Marked `N/A` for `qwen/qwen3.8-27b` (official Groq per-token pricing not hardcoded; never fabricated). Reference index rates for `openai/gpt-oss-120b` (`$0.33/1M` in, `$0.71/1M` out) were used separately in the 4-game-type E2E run (`$0.006575` total).

> **Important:** Self-improvement in DubLoop refers to **feedback-driven strategy optimization** (bandit weight allocation) and **grounded prompt/evaluation retries**, not fine-tuning the Groq model.

## Aggregate Comparison (Same Model, Same Ground-Truth Evaluation)

| Metric | Baseline (1-shot, no evidence) | Improved (Grounded + Eval + Retry) |
|---|---|---|
| API errors | 0 | 0 |
| Valid JSON rate | 100.0% | 100.0% |
| Valid schema v1.0 rate | 0.0% | 90.0% |
| Factual contradiction rate (factual games) | 0.0% | 25.0% |
| Unsupported claim rate (factual games) | 100.0% | 0.0% |
| Playability pass rate | 0.0% | 100.0% |
| Duplicate content rate | 0.0% | 0.0% |
| Publication acceptance rate | 0.0% | 75.0% |
| Regeneration triggered / success | N/A (1-shot) | 8 triggered / 37.5% succeeded |
| Avg quality score | 45.5 / 100 | 91.0 / 100 |
| Avg generation latency | 11639 ms | 33113 ms |
| Total input tokens | 1,275 | 20,229 |
| Total output tokens | 5,508 | 14,743 |
| Estimated total API cost | N/A (unverified pricing) | N/A (unverified pricing) |

## Per-Topic Outcomes

| ID | Type | Baseline Decision (Score, ms) | Improved Decision (Attempts, Score, ms) | Factuality (B → I) |
|---|---|---|---|---|
| `t01` | multiple_choice | `REJECTED` (43.5, 2164ms) | `PUBLISHED` (1x, 98.7, 3301ms) | insufficient_evidence → supported |
| `t02` | multiple_choice | `REJECTED` (43.5, 27016ms) | `PUBLISHED` (1x, 96.9, 33301ms) | insufficient_evidence → supported |
| `t03` | multiple_choice | `REJECTED` (44.1, 28284ms) | `PUBLISHED` (1x, 96.1, 39522ms) | insufficient_evidence → supported |
| `t04` | multiple_choice | `REJECTED` (43.5, 30038ms) | `PUBLISHED` (1x, 97.5, 31345ms) | insufficient_evidence → supported |
| `t05` | true_false | `REJECTED` (43.5, 27564ms) | `REJECTED` (2x, 68.9, 49364ms) | insufficient_evidence → contradicted |
| `t06` | true_false | `REJECTED` (43.5, 3740ms) | `REJECTED` (2x, 69.8, 57976ms) | insufficient_evidence → contradicted |
| `t07` | true_false | `REJECTED` (43.5, 9828ms) | `PUBLISHED` (2x, 97.5, 36636ms) | insufficient_evidence → supported |
| `t08` | true_false | `REJECTED` (43.5, 12129ms) | `REJECTED` (2x, 69.3, 51085ms) | insufficient_evidence → contradicted |
| `t09` | word_scramble | `REJECTED` (44.1, 1487ms) | `PUBLISHED` (1x, 98.0, 25629ms) | insufficient_evidence → not_applicable |
| `t10` | word_scramble | `REJECTED` (43.5, 1428ms) | `PUBLISHED` (1x, 93.8, 28716ms) | insufficient_evidence → not_applicable |
| `t11` | word_scramble | `REGENERATION_REQUIRED` (81.3, 11447ms) | `REGENERATION_REQUIRED` (2x, 89.1, 34084ms) | not_applicable → not_applicable |
| `t12` | word_scramble | `REJECTED` (43.5, 1152ms) | `PUBLISHED` (1x, 95.6, 6159ms) | insufficient_evidence → not_applicable |
| `t13` | matching | `REJECTED` (44.1, 9556ms) | `PUBLISHED` (1x, 98.6, 20384ms) | insufficient_evidence → supported |
| `t14` | matching | `REJECTED` (44.1, 18626ms) | `PUBLISHED` (1x, 98.1, 19196ms) | insufficient_evidence → supported |
| `t15` | matching | `REJECTED` (43.5, 7823ms) | `PUBLISHED` (1x, 97.3, 18356ms) | insufficient_evidence → supported |
| `t16` | matching | `REJECTED` (44.1, 1379ms) | `PUBLISHED` (1x, 97.2, 21180ms) | insufficient_evidence → supported |
| `t17` | multiple_choice | `REJECTED` (43.5, 14002ms) | `PUBLISHED` (1x, 95.9, 19025ms) | insufficient_evidence → supported |
| `t18` | true_false | `REJECTED` (43.5, 18973ms) | `REJECTED` (2x, 70.6, 63446ms) | insufficient_evidence → contradicted |
| `t19` | multiple_choice | `REJECTED` (43.5, 1647ms) | `PUBLISHED` (2x, 95.5, 64685ms) | insufficient_evidence → supported |
| `t20` | true_false | `REJECTED` (43.5, 4489ms) | `PUBLISHED` (2x, 95.3, 38867ms) | insufficient_evidence → supported |

## Cost & Latency Trade-Off
The improved pipeline performs concept design, evidence-grounded generation, 6 evaluation checks, and controlled regeneration on recoverable defects. It consumes more tokens and latency than single-shot prompting in exchange for dramatically higher schema compliance, evidence grounding, and lower unverified publication risk.

## Reproduction Command
```bash
# Requires GROQ_API_KEY in backend/.env
python evaluation/benchmarks/run_live_groq_benchmark.py
```
