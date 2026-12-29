# DubLoop

DubLoop is an interactive AI content engine that turns trending topics into playable, verified mini-games and improves what it generates next using player feedback.

## Project overview

Most AI content apps wrap an LLM prompt and publish whatever comes back. DubLoop builds the missing engineering loop around generation: it discovers topics, grounds claims in retrieved evidence, validates structure and playability before publication, tracks player behavior without duplicate counting, and shifts generation strategy weights based on observed engagement.

It is built as an independent engineering prototype supporting four structured game formats — multiple-choice trivia, true/false, word scramble, and matching puzzles — rendered by trusted React components with server-side scoring. No AI-generated HTML or JavaScript is ever executed.

Two boundaries are explicit throughout the codebase, database, and UI:

- **Self-improvement means strategy optimization, not model training.** DubLoop updates bandit allocation weights across versioned strategies (prompt style, game type, difficulty) and feeds defect reasons into bounded retry prompts. It does not fine-tune Groq's model weights.
- **Provenance is never mixed.** Live Groq generations (`GROQ LIVE`), deterministic offline fixtures (`FIXTURE`), and simulated player events (`provenance="synthetic"`) are labeled separately.

## Product preview

| DubLoop Play — mobile feed (`390×844`) | DubLoop Studio — system health (local demo mode) |
|---|---|
| ![DubLoop Play mobile feed](docs/screenshots/play-mobile.png) | ![DubLoop Studio system health](docs/screenshots/studio-system-health.png) |

## How it works

```text
Trend Discovery → Content Generation → AI Evaluation → Publication → Gameplay → Feedback → Strategy Optimization
```

```mermaid
flowchart LR
    T["Trend Sources (HN, Wikimedia, RSS, Fixtures)"] --> C["Cluster & Score"]
    C --> G["Generation Orchestrator"]
    G --> LLM["Groq / Gemini / Fixture"]
    LLM --> E["6-Stage Evaluation Gates"]
    E -->|Pass & >= 85| P["PostgreSQL Repository"]
    E -->|Recoverable Defect| G
    E -->|Critical Fail / < 70| R["Rejected / Review"]
    P --> F["DubLoop Play (Next.js)"]
    F --> EV["Idempotent Event Batch API"]
    EV --> L["Thompson Sampling Optimizer"]
    L --> G
```

Every generated game is inspectable in DubLoop Studio (`/studio/evaluations`) across five questions: why it was generated, whether its claims are supported by evidence, whether it is playable, how players responded, and why strategy allocation changed.

## Core features

- **Live Groq-powered game generation** with provider abstraction (`groq`, `gemini`, and explicit `fixture` mode), bounded retries, exponential backoff, `Retry-After` handling, and token/cost budgets.
- **Evidence-grounded factual verification** framing retrieved sources as untrusted data and classifying claims as `supported`, `contradicted`, `insufficient_evidence`, or `not_applicable`.
- **Automated quality and playability evaluation** across six stages (schema, factuality, playability, heuristic difficulty, exact/TF-IDF deduplication, and safety) with hard publication gates overriding aggregate scores.
- **Feedback-driven regeneration** injecting specific defect explanations into repair prompts up to a bounded retry limit; safety failures halt immediately.
- **Interactive game feed** featuring keyboard and touch navigation, category/difficulty/format filtering, recommendation reason codes, bookmarks, and answer-stripped gameplay sessions scored on the server.
- **Player engagement analytics** backed by an append-only, idempotent batch event API with impression-attributed conversion denominators and `real` vs. `synthetic` isolation.
- **Thompson Sampling-based strategy optimization** using bounded rewards, Beta priors, exploration floors, shift clipping per cycle, quality floors, incremental checkpoints, and provenance-isolated rollback.

## Technology stack

- **Frontend:** Next.js 15 (App Router), React 19, TypeScript (strict), Tailwind CSS, Radix UI, Framer Motion, Recharts, TanStack Query, Zod, React Hook Form, Zustand, Vitest.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Celery, HTTPX, Argon2id, PyJWT, Ruff, Pytest.
- **Database & Cache:** PostgreSQL 16 (29 normalized tables, `JSONB`, UTC timestamps) and Redis 7 (optional in single-service mode with transparent in-memory fallback).
- **AI & ML:** Groq API (`openai/gpt-oss-120b` default), optional Gemini provider, NumPy, Pandas, scikit-learn (TF-IDF deduplication).
- **Infrastructure:** Docker, Docker Compose, GitHub Actions, Vercel (frontend + same-origin `/api/v1` proxy), Render / Neon (API, PostgreSQL, optional Redis/Celery workers).

## Evaluation results

### Live Groq benchmark (20 held-out topics)

Same model (`groq` / `qwen/qwen3.8-27b`, temperature `0.3`, `is_fixture=False`) evaluated identically across both arms:

| Metric | Baseline (1-shot, no evidence) | Improved (grounded + eval + retry) |
|---|---|---|
| API errors | 0 | 0 |
| Valid JSON rate | 100.0% | 100.0% |
| Valid schema v1.0 rate | 0.0% | 90.0% |
| Unsupported claim rate (factual games) | 100.0% | 0.0% |
| Factual contradiction rate (factual games) | 0.0% | 25.0% |
| Playability pass rate | 0.0% | 100.0% |
| Publication acceptance rate | 0.0% | 75.0% (15/20) |
| Avg quality score | 45.5 / 100 | 91.0 / 100 |
| Avg latency *(incl. 8k TPM 429 backoff)* | 11.6 s | 33.1 s |
| Total tokens (in / out) | 1,275 / 5,508 | 20,229 / 14,743 |
| Estimated cost | N/A (unverified pricing) | N/A (unverified pricing) |

**Methodology & limitations:** Sample size is 20 topics across 10 domains and all four game types; treat these figures as an engineering diagnostic rather than a statistically powered estimate. On four `true_false` items (`t05`, `t06`, `t08`, `t18`), `qwen/qwen3.8-27b` produced accurate statements that the deterministic clause-negation checker conservatively flagged as `contradicted` (splitting clauses on `"and"` and missing negation verbs such as `"ignoring"`). Grounding and retries also increase token usage and latency roughly 3× versus single-shot prompting. See the full [live benchmark report](evaluation/reports/live_groq_benchmark.md), [failure analysis](evaluation/reports/live_groq_failure_analysis.md), and [raw results](evaluation/reports/live_groq_results.json).

Separately, a deterministic offline evaluator benchmark (12 labeled valid and defective cases, no LLM calls) checks hard-gate behavior in CI: [latest_benchmark.md](evaluation/reports/latest_benchmark.md).

## Getting started

### Docker Compose

```bash
cp .env.example .env
# Optional: add GROQ_API_KEY=... for live inference; omit for explicit fixture mode
docker compose up --build
```

- App (Play & Studio): `http://localhost:3000`
- OpenAPI docs: `http://localhost:8000/docs`

### Local development (without Docker)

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

# Frontend (separate terminal)
cd frontend
npm ci
BACKEND_API_URL=http://127.0.0.1:8000/api/v1 npm run dev
```

For production hosting on Vercel + Render/Neon (including full Celery worker and lightweight single-service modes, plus testing commands), see [docs/deployment.md](docs/deployment.md).

## Live demo

- **Web app (Vercel):** https://dublooop.vercel.app/
- **API (Render):** https://dubloop.onrender.com/ (health: `/api/v1/health/ready`, OpenAPI: `/docs`)

## Documentation

- [Architecture & ADRs](docs/architecture.md)
- [AI Generation & Evaluation Pipeline](docs/ai-pipeline.md)
- [Learning Engine & Strategy Optimization](docs/learning-engine.md)
- [API Reference & Database Schema](docs/api-and-database.md)
- [Deployment, Local Dev & Testing](docs/deployment.md)
- [Security Model](docs/security.md)

## License

[MIT](LICENSE)
