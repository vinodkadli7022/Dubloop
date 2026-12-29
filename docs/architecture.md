# DubLoop Architecture

DubLoop is a modular monolith backed by PostgreSQL and optional Redis/Celery workers, paired with a Next.js App Router frontend. Domain logic is kept separate from HTTP routers, database adapters, and external API clients.

## Core Product Principle: Five Inspectable Questions

Every generated game answers five questions inside DubLoop Studio (`/studio/evaluations`):

1. **Why was this game generated?** Trend source, normalized score breakdown, generation strategy, and concept.
2. **Is its content accurate?** Cited evidence excerpts and per-claim verdict (`supported`, `contradicted`, `insufficient_evidence`, `not_applicable`).
3. **Is it genuinely playable?** Deterministic game-type invariants verified before publication.
4. **How did players respond?** Real vs. synthetic engagement metrics using documented denominators.
5. **What should the system do differently next time?** Bounded reward estimate and bandit allocation rationale.

## System Flow

```mermaid
flowchart TD
    A["Public Trend Sources (HN, Wikimedia, RSS, Fixtures)"] --> B["Trend Ingestion Workers"]
    B --> C["Normalization, Clustering & Explainable Scoring"]
    C --> D["PostgreSQL Topics & Evidence Store"]
    D --> E["Content Generation Orchestrator"]
    E --> F["Provider Abstraction (Groq / Gemini / Fixture)"]
    F --> G["6-Stage AI Evaluation Pipeline"]
    G --> H{"Hard Gates & Quality Threshold"}
    H -- "Score >= 85 & Gates Pass" --> I["Published Content Repository"]
    H -- "70-84 or Recoverable Fail" --> E
    H -- "Critical Fail or < 70" --> J["Quarantine / Rejected"]
    I --> K["Recommendation & Diversity Ranker"]
    K --> L["DubLoop Play Feed (Next.js)"]
    L --> M["Idempotent Player Events Batch API"]
    M --> N["Analytics & Experimentation Engine"]
    N --> O["Thompson Sampling Learning Optimizer"]
    O --> E
```

## Module Boundaries

- `backend/app/core/` — Environment validation, `normalize_database_url()`, Argon2id/JWT/CSRF security, structured JSON logging, Prometheus metrics, sliding-window rate limiting, and Redis cache-aside with degraded in-memory fallback.
- `backend/app/models/` — 29 normalized SQLAlchemy 2.0 ORM tables.
- `backend/app/schemas/` — Pydantic v2 DTOs including the discriminated union `GameContent` and `strip_answers_for_player()`.
- `backend/app/ai/` — LLM provider adapters (`groq`, `gemini`, `fixture`), versioned anti-injection prompts, SSRF-safe evidence retrieval, bounded-retry generation orchestrator, 6-stage evaluation pipeline, and reward/ranking/bandit optimizer.
- `backend/app/integrations/trends/` — Curated fixtures, Hacker News, Wikimedia, RSS (`defusedxml`), clustering, and explainable trend scoring.
- `backend/app/services/` — Domain orchestration decoupled from FastAPI route handlers.
- `backend/app/workers/` — Celery Beat + dedicated queues (`ingestion`, `generation`, `evaluation`, `learning`), plus in-process local thread dispatcher when `TASK_EXECUTION_MODE=local`.
- `backend/app/scripts/` — Shell-free production startup (`start_production.py`), idempotent seeding (`seed_on_boot.py`), and safe operator initialization (`init_operator.py`).
- `frontend/src/` — Next.js 15 App Router (strict TypeScript), TanStack Query, Zod, React Hook Form, Zustand, Recharts, Framer Motion, and same-origin `/api/v1/[...path]` proxy.

## Two Experiences

- **DubLoop Play** (consumer, mobile-first): Landing (`/`), vertically navigable Feed (`/play`), Active Gameplay (`/play/[gameId]`), Discover (`/discover`), Leaderboard (`/leaderboard`), Profile (`/profile`), Auth (`/auth/*`).
- **DubLoop Studio** (operator, RBAC-protected): Overview, Trend Intelligence, Content Generator, Content Library, AI Evaluations, Experiments, Player Analytics, Learning Engine, System Health.

## Non-Goals & Integrity Constraints

- Zero execution of AI-generated JavaScript or HTML.
- Zero fabricated search volumes, live LLM costs, user counts, or benchmark wins.
- Strict separation between live LLM outputs (`GROQ LIVE`, `GEMINI LIVE`), offline fixtures (`FIXTURE`), and simulated player events (`provenance="synthetic"`).

## Architecture Decisions

- **ADR-0001 (FastAPI):** Native Python 3.12 async HTTPX and Pydantic v2 validation with automatic OpenAPI docs, aligned with Python's ML stack (`numpy`, `pandas`, `scikit-learn`).
- **ADR-0002 (Modular monolith + workers):** Strong in-repo boundaries without distributed transaction overhead or multi-repo operational cost.
- **ADR-0003 (Async job processing):** Variable-latency LLM generation, retrieval, and evaluation run on Celery queues with explicit job states (`QUEUED`, `RUNNING`, `RETRYING`, `SUCCEEDED`, `FAILED`).
- **ADR-0004 (Structured game schemas):** Discriminated union Pydantic schemas (`multiple_choice`, `true_false`, `word_scramble`, `matching`) drive trusted React renderers and guarantee server-side scoring integrity.
- **ADR-0005 (PostgreSQL as source of truth):** Relational integrity, `JSONB` payloads, immutable `game_versions`, idempotency keys, and transactional locks; Redis is strictly ephemeral cache, rate limiting, and broker.
- **ADR-0006 (Separate engagement from factuality):** Hard schema, safety, playability, duplication, and factual gates execute *before* publication; bandit optimization only reallocates among strategies that pass those gates.
- **ADR-0007 (Thompson Sampling before deep RL):** Under cold-start and moderate sample sizes, Beta-posterior Thompson Sampling with conservative priors, exploration floors, shift clipping, and rollback is interpretable and safer than opaque neural policies.

## Engineering Trade-Offs

- **Deterministic evaluator vs. live NLI/LLM judge:** Zero-cost, reproducible CI and offline verification, at the cost of conservative false holds/contradictions on paraphrased statements (documented in [live_groq_failure_analysis.md](../evaluation/reports/live_groq_failure_analysis.md)).
- **TF-IDF cosine vs. sentence-transformers:** Millisecond execution with no PyTorch runtime overhead; `sentence-transformers` + `pgvector` remain an optional `[ml]` extra.
- **Local thread fallback vs. mandatory Redis:** Enables affordable single-service hosting (`TASK_EXECUTION_MODE=local`) while transparently reporting `redis: degraded (in-memory-fallback)` instead of masking missing infrastructure.
- **Heuristic difficulty scoring:** Lexical and distractor metrics are explicitly flagged as heuristic until calibrated against real player accuracy curves.
