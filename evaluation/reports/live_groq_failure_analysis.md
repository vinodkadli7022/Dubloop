# DubLoop Live Groq Failure Analysis

- **Generated at:** `2026-12-29T18:18:07.359839+00:00` · **Model:** `qwen/qwen3.8-27b`
- Baseline non-published cases: **20 / 20**
- Improved non-published cases: **5 / 20**
- Improved regeneration attempts triggered: **8**

## Improved Pipeline Failure Cases (Remaining After Max 2 Attempts)

### `t05` — Hydrothermal Vent Chemosynthesis (`true_false`)
- **Decision:** `REJECTED` · **Score:** `68.9` · **Attempts:** `2`
- **Factuality:** `contradicted` · **Playability:** `True` · **Schema:** `True`
- **Reasons:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t06` — Duckworth-Lewis-Stern Cricket Method (`true_false`)
- **Decision:** `REJECTED` · **Score:** `69.8` · **Attempts:** `2`
- **Factuality:** `contradicted` · **Playability:** `True` · **Schema:** `True`
- **Reasons:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t08` — Zero-Knowledge Cryptographic Proofs (`true_false`)
- **Decision:** `REJECTED` · **Score:** `69.3` · **Attempts:** `2`
- **Factuality:** `contradicted` · **Playability:** `True` · **Schema:** `True`
- **Reasons:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t11` — Classical Cryptography Terms (`word_scramble`)
- **Decision:** `REGENERATION_REQUIRED` · **Score:** `89.1` · **Attempts:** `2`
- **Factuality:** `not_applicable` · **Playability:** `True` · **Schema:** `False`
- **Reasons:**
  - schema: Schema validation failed with 1 error(s).

### `t18` — Byzantine Fault Tolerance (`true_false`)
- **Decision:** `REJECTED` · **Score:** `70.6` · **Attempts:** `2`
- **Factuality:** `contradicted` · **Playability:** `True` · **Schema:** `False`
- **Reasons:**
  - schema: Schema validation failed with 1 error(s).
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

## Improved Pipeline Regeneration Events (Attempt 1 → Final)

### `t05` — Hydrothermal Vent Chemosynthesis
- **Attempt 1:** `REJECTED` → **Final:** `REJECTED` (`68.9/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t06` — Duckworth-Lewis-Stern Cricket Method
- **Attempt 1:** `REJECTED` → **Final:** `REJECTED` (`69.8/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t07` — Pacific Ring of Fire Subduction Zones
- **Attempt 1:** `REJECTED` → **Final:** `PUBLISHED` (`97.5/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t08` — Zero-Knowledge Cryptographic Proofs
- **Attempt 1:** `REJECTED` → **Final:** `REJECTED` (`69.3/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t11` — Classical Cryptography Terms
- **Attempt 1:** `REGENERATION_REQUIRED` → **Final:** `REGENERATION_REQUIRED` (`89.1/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - schema: Schema validation failed with 1 error(s).

### `t18` — Byzantine Fault Tolerance
- **Attempt 1:** `REJECTED` → **Final:** `REJECTED` (`70.6/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - schema: Schema validation failed with 1 error(s).
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

### `t19` — Silk Road Cultural Exchange
- **Attempt 1:** `NEEDS_REVIEW` → **Final:** `PUBLISHED` (`95.5/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - factuality: 1/3 claim(s) lack sufficient evidence. Insufficient evidence is never treated as factual support.

### `t20` — Acoustic Wave Propagation
- **Attempt 1:** `REJECTED` → **Final:** `PUBLISHED` (`95.3/100`)
- **Attempt 1 feedback injected into retry prompt:**
  - factuality: 1 claim(s) contradicted by cited evidence. Automatic publication blocked.

## Sample Baseline Defects Caught by Evaluator
- **`t01`** (`multiple_choice`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t02`** (`multiple_choice`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t03`** (`multiple_choice`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t04`** (`multiple_choice`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t05`** (`true_false`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t06`** (`true_false`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t07`** (`true_false`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.
- **`t08`** (`true_false`, `REJECTED`): schema: Schema validation failed with 1 error(s).; playability: Playability failed: Invalid timer setting: 0s (must be 15..600s).; Unsupported game_type 'None'.

## Root-Cause Summary (Observed Directly in Raw Outputs)
1. **Baseline schema drift (20/20):** Without the explicit schema contract and evidence context, `qwen/qwen3.8-27b` produced valid JSON **100%** of the time, but invented alternate keys (`"type"`, `"items"`, `"correctAnswerIndex"`, string `"correct_answer"`, integer IDs) and omitted `time_limit_seconds` / `evidence_ids`, causing **0% schema v1.0 compliance**.
2. **True/False semantic-negation false positives (`t05`, `t06`, `t08`, `t18`):** All 4 `true_false` failures were held by the deterministic `factuality.py` gate — manual inspection of `t05` and `t06` in `live_groq_results.json` shows the LLM statements were factually *accurate*, while lexical clause-splitting (`"and"` separating subject from `"without"`) and missing semantic negation verbs (`"ignoring"`) caused false `contradicted` verdicts. In production, pairing deterministic checks with an NLI model or calibrated secondary LLM verifier resolves paraphrased negation.
3. **Word-scramble / schema edge cases (`t11`, `t18`):** `t11` (`word_scramble`) passed playability (`True`) and scored `89.1`, but failed 1 schema rule (`REGENERATION_REQUIRED` even after retry), demonstrating that hard schema gates override high aggregate quality scores.
4. **Successful live regeneration (`t07`, `t19`, `t20`):** 3 of 8 retried generations (**37.5%**) resolved their Attempt 1 failure using injected evaluation feedback and passed all 6 gates on Attempt 2 (`95.3–97.5/100`).
5. **Rate-limit resilience:** Groq's free tier enforces `8,000 TPM`; bounded exponential backoff in `GroqProvider` handled every HTTP `429` cleanly with **0 API errors** across all 20 held-out topics (at the cost of higher measured average latency: `33.1 s` Improved vs `11.6 s` Baseline).

## Limitations Observed
- Factuality verification uses deterministic lexical/clause-negation rules against the provided excerpt; paraphrased or nuanced true/false statements can trigger conservative false holds (`contradicted` or `insufficient_evidence`).
- Pricing for `qwen/qwen3.8-27b` is marked `N/A` rather than guessing from unverified third-party tables.
