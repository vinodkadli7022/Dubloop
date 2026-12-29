# Architecture Decision Records (ADRs)

## ADR-0001: Why FastAPI
FastAPI pairs native Python 3.12 async HTTPX calls and Pydantic v2 validation with auto-generated OpenAPI documentation, matching the AI/ML ecosystem (`numpy`, `pandas`, `scikit-learn`) cleanly in one language.

## ADR-0002: Why a Modular Monolith + Workers
Early-stage systems gain velocity and debuggability from clear in-repo domain boundaries (`models`, `schemas`, `services`, `ai`, `integrations`, `workers`, `api`) instead of network hops, distributed transactions, and multi-repo deployment overhead.

## ADR-0003: Why Asynchronous Processing
Evidence retrieval, LLM generation, multi-stage evaluation, and trend ingestion have variable latency (seconds to tens of seconds) and transient failure modes. Offloading them to Celery workers keeps API latency low and enables durable retries with explicit states (`QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`).

## ADR-0004: Why Structured Game Schemas
Executing LLM-generated HTML/JavaScript introduces XSS and arbitrary code-execution risks and breaks deterministic testing. Discriminated union Pydantic schemas (`multiple_choice`, `true_false`, `word_scramble`, `matching`) drive trusted React renderers and guarantee server-side scoring integrity.

## ADR-0005: Why PostgreSQL as the Source of Truth
PostgreSQL provides relational integrity (FKs, unique constraints, idempotency keys), `JSONB` flexibility for versioned game payloads, immutable `game_versions`, composite indexes, and transactional locking — with Redis used strictly as ephemeral cache, rate limiting, and broker.

## ADR-0006: Why Engagement Optimization Is Separate from Factual Verification
Optimizing click/completion signals directly without hard gates rewards sensational or incorrect content. DubLoop enforces mandatory schema, safety, playability, duplication, and factual gates *before* publication; the bandit optimizer may only adjust allocation among strategies whose outputs pass those gates.

## ADR-0007: Why Thompson Sampling Before Deep RL
Under cold-start and moderate sample sizes, a Beta-posterior Thompson Sampling bandit with conservative priors, exploration floors, shift clipping, and rollback is interpretable, debuggable, sample-efficient, and safer than opaque neural policy networks.
