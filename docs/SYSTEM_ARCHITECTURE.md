# DubLoop — System Architecture

```mermaid
flowchart TD
    A["External Public Trend Sources (HN, Wikimedia, RSS, Fixtures)"] --> B["Trend Ingestion Workers"]
    B --> C["Normalization, Clustering & Explainable Scoring"]
    C --> D["PostgreSQL Topics & Evidence Store"]
    D --> E["Content Generation Orchestrator"]
    E --> F["Provider Abstraction (Gemini / Groq / Fixture)"]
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
- `backend/app/core/`: Settings, Argon2id/JWT/CSRF security, JSON logging, metrics, rate limiting, Redis cache-aside with degraded fallback.
- `backend/app/models/`: 29 normalized SQLAlchemy 2.0 ORM tables.
- `backend/app/schemas/`: Pydantic v2 DTOs including discriminated union `GameContent` and answer-stripped `strip_answers_for_player()`.
- `backend/app/ai/`: Providers, versioned anti-injection prompts, SSRF-safe evidence retrieval, generation orchestrator, 6-stage evaluation engine, reward/ranking/bandit learning engine.
- `backend/app/integrations/trends/`: Fixtures, Hacker News, Wikimedia, RSS (`defusedxml`), clustering, scoring.
- `backend/app/services/`: Domain orchestration separating business logic from HTTP handlers.
- `backend/app/workers/`: Celery Beat + dedicated queues (`ingestion`, `generation`, `evaluation`, `learning`) + local dev thread fallback dispatcher.
- `frontend/src/`: Next.js 15 App Router (strict TypeScript), TanStack Query, Zod, React Hook Form, Zustand, Recharts, Framer Motion.
