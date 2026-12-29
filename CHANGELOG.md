# Changelog

All notable changes to DubLoop are documented in this file.

## [0.1.0] — 2026-12-29
### Added
- Initial DubLoop monorepo with modular FastAPI backend, Celery workers, PostgreSQL/Alembic schema (29 tables), Redis cache/rate limiter, and Next.js App Router frontend (Play & Studio).
- Four structured, server-scored interactive game renderers: Multiple-Choice Trivia, True/False, Word Scramble, and Matching Puzzle.
- Trend Intelligence Engine with permitted public sources (RSS, Hacker News, Wikimedia), offline fixture mode, clustering, and explainable scoring.
- Multi-stage AI Content Generation Orchestrator with provider abstraction (`gemini`, `groq`, `fixture`), SSRF-safe evidence retrieval, and bounded retries.
- Six-stage AI Evaluation Pipeline (Schema, Factuality, Playability, Difficulty, Semantic Duplication, Safety) with hard publication gates and attempt comparison.
- Append-only idempotent Player Event ingestion with strict `real` vs `synthetic` provenance separation.
- Explainable Recommendation Engine (Wilson/Bayesian smoothing, cold start, diversity re-ranking, exploration quota).
- Thompson Sampling Multi-Armed Bandit Learning Engine with exploration/shift/evidence guardrails, checkpoints, and rollback.
- Deterministic Player Simulation CLI and held-out AI Quality Benchmark comparing Baseline vs Improved pipelines.
- Complete DubLoop Studio (9 operator views), CI workflows, Docker Compose stack, ADRs, and documentation.
