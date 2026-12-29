# DubLoop — AI Generation Pipeline

1. **Topic Research (`ai/retrieval/evidence_retriever.py`)**: Fetches operator-supplied URLs via SSRF-safe HTTP client (or Wikimedia summary when live enabled), falling back to clearly labeled offline curated briefs. All retrieved content is truncated and framed inside `<<<UNTRUSTED_EVIDENCE ... UNTRUSTED_EVIDENCE>>>` delimiters.
2. **Concept Generation (`ai/prompts/concept_generation.py`)**: Produces a structured `GameConcept` JSON object specifying audience, objective, difficulty, and required evidence IDs.
3. **Structured Game Generation (`ai/prompts/game_generation.py`)**: Produces validated JSON for one of 4 discriminated union game schemas. Token usage and cost remain `null` when unavailable (e.g. fixture mode or unpriced model).
4. **Validation & 6-Stage Evaluation (`ai/evaluation/pipeline.py`)**: Runs schema, safety, playability, factuality, difficulty, and duplication checks.
5. **Bounded Retry Loop (`ai/generation/orchestrator.py`)**: Failed structural/playability attempts feed explicit defect reasons back into the prompt up to `max_attempts` (hard-capped at 3). Safety failures stop immediately without retrying.
6. **Publication Decision**: Only content passing all mandatory hard gates and meeting the quality threshold publishes to DubLoop Play.
