# DubLoop — Self-Improving AI Content Engine

DubLoop is an independent engineering prototype demonstrating a **closed-loop AI content engine** that discovers trending topics, grounds facts in retrieved evidence, generates structured interactive games via **live Groq LLM inference** (or explicitly labeled offline fixtures), gates publication through a 6-stage evaluation pipeline, delivers games via a responsive feed, collects idempotent engagement events, and adapts generation strategy allocation via a guarded **Thompson Sampling** bandit.

> **Important clarity:**
> - **Not production-proven with real users:** This is a demonstrable engineering prototype.
> - **What "self-improving" means here:** Feedback-driven **generation strategy optimization** (adjusting bandit policy weights across prompt versions, game types, and difficulty) and **feedback-guided retry prompts** — **not** automatic fine-tuning of the Groq model weights.
> - **Strict provenance separation:** Live Groq outputs (`GROQ LIVE`), offline fixtures (`FIXTURE`), and synthetic player simulations (`provenance="synthetic"`) are labeled separately across the database, API, and UI.

---

## Screenshots (Captured from Verified Local Builds)

| DubLoop Play — Mobile (`390×844`) | DubLoop Studio — System Health |
|---|---|
| ![DubLoop Play mobile feed](docs/screenshots/play-mobile.png) | ![DubLoop Studio system health](docs/screenshots/studio-system-health.png) |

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
    T["Live Trends (HN / Wikimedia / RSS / Fixtures)"] --> C["Cluster & Score"]
    C --> G["Generation Orchestrator"]
    G --> LLM["Groq (live) / Gemini / Fixture"]
    LLM --> E["6-Stage Evaluation Gates"]
    E -->|Pass & >=85| P["PostgreSQL Repository"]
    E -->|Recoverable Fail| G
    E -->|Critical Fail / <70| R["Rejected / Review"]
    P --> F["DubLoop Play (Next.js Same-Origin Proxy)"]
    F --> EV["Idempotent Event Batch API"]
    EV --> L["Thompson Sampling Optimizer"]
    L --> G
```

See [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md), [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md), [SECURITY_MODEL.md](docs/SECURITY_MODEL.md), and [ADRs](docs/adr/0001-architecture-decisions.md).

---

## Live Groq Benchmark Results (20 Held-Out Topics)

Executed via `python evaluation/benchmarks/run_live_groq_benchmark.py` using **`groq` / `qwen/qwen3.8-27b`** (`is_fixture=False`, temperature `0.3`, same ground-truth evaluation across both arms). Full reports: [live_groq_benchmark.md](evaluation/reports/live_groq_benchmark.md) · [live_groq_failure_analysis.md](evaluation/reports/live_groq_failure_analysis.md) · [live_groq_results.json](evaluation/reports/live_groq_results.json).

| Metric | Baseline (1-shot, no evidence) | Improved (Grounded + Eval + Retry) |
|---|---|---|
| API errors | 0 | 0 |
| Valid JSON rate | 100.0% | 100.0% |
| Valid schema v1.0 rate | 0.0% | **90.0%** |
| Factual contradiction rate (factual games) | 0.0% (unextractable) | 25.0% *(incl. T/F negation FPs)* |
| Unsupported claim rate (factual games) | 100.0% | **0.0%** |
| Playability pass rate | 0.0% | **100.0%** |
| Duplicate content rate | 0.0% | 0.0% |
| Publication acceptance rate | 0.0% | **75.0%** (15/20) |
| Regeneration triggered / success | N/A | 8 triggered / **37.5%** succeeded |
| Avg quality score | 45.5 / 100 | **91.0 / 100** |
| Avg latency *(incl. 8k TPM 429 backoff)* | 11.6 s | 33.1 s |
| Total tokens (input / output) | 1,275 / 5,508 | 20,229 / 14,743 |
| Estimated cost | N/A (unverified pricing) | N/A (unverified pricing) |

### Key Failure Insight
In `t05`/`t06`/`t08`, `qwen/qwen3.8-27b` generated factually accurate `true_false` statements that our deterministic clause-negation checker conservatively blocked as `contradicted` (splitting clauses across `"and"` before `"without"`, missing verbs like `"ignoring"`). See [live_groq_failure_analysis.md](evaluation/reports/live_groq_failure_analysis.md) for full details.

### Historical Offline Fixture Benchmark (Kept Separate)
See [latest_benchmark.md](evaluation/reports/latest_benchmark.md) (`python scripts/run_evaluation.py`): held-out evaluator gate benchmark scored **F1 = 1.000** (`TP=8, FP=0, TN=4, FN=0`) on 12 labeled cases.

---

## Live 4-Game-Type Groq E2E Run (`openai/gpt-oss-120b`)
Executed via `python scripts/verify_live_groq_e2e.py` against live Wikimedia trending topics:
- `multiple_choice` (*King (2026 film)*): `PUBLISHED` (`1x`, `4,429 ms`, `$0.001314`)
- `true_false` (*Avengers: Doomsday*): `PUBLISHED` (`1x`, `4,549 ms`, `$0.001289`)
- `word_scramble` (*Harry Potter (TV series)*): `PUBLISHED` (`1x`, `4,055 ms`, `$0.001607`)
- `matching` (*Werwulf*): `NEEDS_REVIEW` (`2x`, retried HTTP 429 cleanly, `$0.002365`)
- Cost basis: `$0.33/1M` input, `$0.71/1M` output (public reference index; verify in Groq billing console).

---

## Quick Start (Local & Docker)

### Docker Compose (Full Stack)
```bash
cp .env.example .env
# Add GROQ_API_KEY=... (optional; omit to run explicit fixture mode)
docker compose up --build
```
- **Web App (Play & Studio):** `http://localhost:3000`
- **FastAPI OpenAPI Docs:** `http://localhost:8000/docs`

### Local Development (Without Docker)
```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
export DATABASE_URL=sqlite:///./dubloop_dev.db
export TASK_EXECUTION_MODE=local
alembic upgrade head
python -m app.scripts.seed_on_boot
uvicorn app.main:app --reload --port 8000

# Frontend (same-origin proxy to :8000)
cd frontend
npm ci
BACKEND_API_URL=http://127.0.0.1:8000/api/v1 npm run dev
```

*(Production deploys refuse hardcoded dev passwords and dev JWT/CSRF secrets; initialize your operator account safely with `python -m app.scripts.init_operator`.)*

---

## Vercel + Render Deployment
- Blueprint: [render.yaml](render.yaml) (PostgreSQL 16 + Redis 7 + FastAPI API + Celery Worker + Celery Beat)
- Vercel config: [frontend/vercel.json](frontend/vercel.json) + same-origin proxy at `frontend/src/app/api/v1/[...path]/route.ts`
- Full guide (both full worker-based and affordable single-service demo hosting): [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

---

## Documentation Index
- [Product Requirements](docs/PRODUCT_REQUIREMENTS.md) · [System Architecture](docs/SYSTEM_ARCHITECTURE.md) · [Database Design & ER Diagram](docs/DATABASE_DESIGN.md)
- [API Reference](docs/API_REFERENCE.md) · [AI Pipeline](docs/AI_PIPELINE.md) · [Evaluation Methodology](docs/EVALUATION_METHODOLOGY.md)
- [Learning Engine](docs/LEARNING_ENGINE.md) · [Security Model](docs/SECURITY_MODEL.md) · [Deployment Guide](docs/DEPLOYMENT.md)
- [Testing Guide](docs/TESTING.md) · [Trade-Offs](docs/TRADEOFFS.md) · [60-Second Demo Script](docs/DEMO_SCRIPT.md) · [ADRs](docs/adr/0001-architecture-decisions.md)
