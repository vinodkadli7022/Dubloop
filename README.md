# DubLoop — Self-Improving AI Content Engine

DubLoop is an independent engineering prototype demonstrating a **closed-loop AI content engine** that discovers trending topics, grounds facts in retrieved evidence, generates structured interactive games, gates publication through a 6-stage evaluation pipeline, delivers games via a responsive feed, collects idempotent engagement events, and adapts generation strategy allocation via a guarded Thompson Sampling bandit.

> **Honesty notice:** DubLoop is a functional prototype — not a production-proven platform with real users. Without `GEMINI_API_KEY` or `GROQ_API_KEY`, it runs in a clearly labeled **Offline Demonstration Mode** (`provider="fixture"`, `is_fixture=true`). Synthetic simulation events (`scripts/simulate_players.py`) are strictly isolated under `provenance="synthetic"`.

---

## Five Inspectable Questions (Core Product Principle)
Every generated game answers five questions inside **DubLoop Studio** (`/studio/evaluations`):
1. **Why was this game generated?** (Trend source, score breakdown, strategy, concept)
2. **Is its content accurate?** (Cited evidence & per-claim verdict: `supported`, `contradicted`, `insufficient_evidence`, `not_applicable`)
3. **Is it genuinely playable?** (Deterministic game-specific mechanics checks)
4. **How did players respond?** (Real vs synthetic engagement metrics with documented denominators)
5. **What should the system do differently next time?** (Reward estimate & strategy update rationale)

---

## Architecture Overview

```mermaid
flowchart LR
    T["Trend Sources (HN / Wikimedia / RSS / Fixtures)"] --> C["Cluster & Score"]
    C --> G["Generation Orchestrator"]
    G --> E["6-Stage Evaluation Gates"]
    E -->|Pass & >=85| P["PostgreSQL Repository"]
    E -->|Recoverable Fail| G
    E -->|Critical Fail / <70| R["Rejected / Review"]
    P --> F["DubLoop Play Feed"]
    F --> EV["Idempotent Event Batch API"]
    EV --> L["Thompson Sampling Optimizer"]
    L --> G
```

See [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md), [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md), and [ADRs](docs/adr/0001-architecture-decisions.md).

---

## Technology Stack
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript (strict), Tailwind CSS v4, Framer Motion, Recharts, TanStack Query, Zod, React Hook Form, Zustand, Lucide icons, Vitest.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL 16, Redis 7, Celery + Beat, HTTPX, Argon2id, PyJWT, NumPy, Pandas, Scikit-learn, DefusedXML.
- **Infrastructure:** Docker, Docker Compose, GitHub Actions (`frontend-ci`, `backend-ci`, `integration-ci`), Render/Vercel deployment blueprint.

---

## Quick Start (Docker Compose)
```bash
cp .env.example .env
docker compose up --build
```
Services started:
- **DubLoop Play & Studio:** `http://localhost:3000`
- **FastAPI & OpenAPI docs:** `http://localhost:8000/docs`
- **PostgreSQL 16:** `localhost:5432`
- **Redis 7:** `localhost:6379`
- **Celery Worker & Beat:** async ingestion, generation, evaluation, and learning queues

### Local Seeded Accounts (Dev / Demo Only)
- **Operator (Studio + Play):** `operator@dubloop.dev` / `DubLoopOperator!2026`
- **Player (Play only):** `player@dubloop.dev` / `DubLoopPlayer!2026`

*(Self-registration at `/auth/register` always assigns `player` role; `/studio/*` enforces `operator` server-side.)*

---

## Local Development Without Docker (Windows / macOS / Linux)
```bash
# Backend (uses PostgreSQL via DATABASE_URL, or temporary SQLite for local demo)
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
export DATABASE_URL=sqlite:///./dubloop_dev.db
export TASK_EXECUTION_MODE=local
python -m app.scripts.seed_on_boot
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api/v1 npm run dev
```

### Live LLM Provider Configuration
Set either key in `.env` (`LLM_PROVIDER=auto` detects automatically):
- `GEMINI_API_KEY=...` (`GEMINI_MODEL=gemini-2.0-flash`)
- `GROQ_API_KEY=...` (`GROQ_MODEL=llama-3.3-70b-versatile`)

---

## Key Commands
```bash
# Seed curated trends, valid games, rejected demos, and retry comparison
python scripts/seed_data.py

# Run deterministic synthetic player simulation + Thompson Sampling cycle
python scripts/simulate_players.py --players 100 --rounds 10 --seed 42

# Run reproducible held-out AI evaluator & Baseline-vs-Improved benchmark
python scripts/run_evaluation.py

# Run end-to-end API smoke test
python scripts/smoke_test.py --base-url http://127.0.0.1:8000/api/v1

# Run feed latency concurrency check
python scripts/load_test.py --base-url http://127.0.0.1:8000/api/v1 --requests 100 --concurrency 10
```

---

## Latest Offline AI Benchmark Summary
Executed via `python scripts/run_evaluation.py` (deterministic offline fixture mode; full breakdown in [latest_benchmark.md](evaluation/reports/latest_benchmark.md)):

- **Held-out evaluator gate benchmark (12 labeled cases):** `TP=8, FP=0, TN=4, FN=0` — **Precision 100.0%, Recall 100.0%, F1 1.000** (after catching & fixing a real clause-scope negation bug during verification!).
- **Baseline vs Improved pipeline (6 held-out topics):**
  - Publication acceptance rate: **16.7% (Baseline)** → **33.3% (Improved)**
  - Cost: `N/A` (fixture mode; never fabricated)
  - Trade-off: Improved pipeline adds evidence checks & controlled retry latency to block ungrounded/unplayable items before publication.

---

## Documentation Index
- [Product Requirements](docs/PRODUCT_REQUIREMENTS.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Design & ER Diagram](docs/DATABASE_DESIGN.md)
- [API Reference](docs/API_REFERENCE.md)
- [AI Pipeline](docs/AI_PIPELINE.md)
- [Evaluation Methodology](docs/EVALUATION_METHODOLOGY.md)
- [Learning Engine](docs/LEARNING_ENGINE.md)
- [Security Model](docs/SECURITY_MODEL.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Testing Guide](docs/TESTING.md)
- [Engineering Trade-Offs](docs/TRADEOFFS.md)
- [60-Second Demo Script](docs/DEMO_SCRIPT.md)
- [ADRs](docs/adr/0001-architecture-decisions.md)
