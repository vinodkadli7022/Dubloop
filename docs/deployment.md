# Deployment, Local Development & Testing

DubLoop routes browser API calls through a **same-origin Next.js proxy** (`frontend/src/app/api/v1/[...path]/route.ts`) so HTTP-only auth cookies (`dubloop_access_token`, `dubloop_refresh_token`) and double-submit CSRF cookies (`dubloop_csrf_token`) stay first-party.

Both SQLAlchemy and Alembic automatically normalize `postgres://`, `postgresql://`, and `postgresql+psycopg2://` URLs (including Neon and Render strings with `?sslmode=require`) to `postgresql+psycopg://` via `normalize_database_url()` in `backend/app/core/config.py`.

---

## Live Deployments

- **Frontend (Vercel):** `https://dublooop.vercel.app/`
- **Backend API (Render):** `https://dubloop.onrender.com/` (`GET /api/v1/health/ready` reports PostgreSQL connected, `TASK_EXECUTION_MODE=local`, and live `groq` provider active).

> **Note:** The same-origin proxy (`frontend/src/app/api/v1/[...path]/route.ts`) accepts either `https://dubloop.onrender.com` or `https://dubloop.onrender.com/api/v1` for `BACKEND_API_URL` and automatically targets `/api/v1`. Ensure Vercel's **Root Directory** is `frontend` and `NEXT_PUBLIC_API_URL` is **unset**.

---

## Option A — Full Worker Deployment (`render.yaml`)

Provisions PostgreSQL 16 (`dubloop-db`), Render Key Value (`type: keyvalue`, `dubloop-redis`), FastAPI web service (`dubloop-api`), Celery worker (`dubloop-worker`), and Celery Beat (`dubloop-beat`).

All Docker services use `dockerCommand` (never `startCommand`). `dubloop-api` runs `python -m app.scripts.start_production` (the Dockerfile's default `CMD`), which executes `alembic upgrade head` and idempotent `seed_on_boot` without a shell before `os.execv`'ing Uvicorn on `0.0.0.0:$PORT` (default `8000`). If migrations or seeding fail, startup aborts immediately.

1. In Render Dashboard → **New → Blueprint** → select `vinodkadli7022/Dubloop` (`render.yaml` validates cleanly against `https://render.com/schema/render.yaml.json`).
2. Set the `sync: false` secrets in Render:
   - `GROQ_API_KEY` (use a rotated key from `https://console.groq.com/keys`)
   - `CORS_ORIGINS` (`https://dublooop.vercel.app` or your custom domain)
   - Copy the generated `JWT_SECRET_KEY` and `CSRF_SECRET_KEY` from `dubloop-api` onto `dubloop-worker` and `dubloop-beat`.
3. Create your production operator account safely (password ≥ 12 chars, non-reserved email domain):
   ```bash
   python -m app.scripts.init_operator
   ```
   In `ENVIRONMENT=production`, `seed_on_boot` creates **0 default user accounts** and evaluates starter curated games through the real 6-stage pipeline (`7` published across all 4 game types, `2` `needs_review`, `2` `rejected` evaluation demos).

---

## Option B — Lightweight Render Hosting (`TASK_EXECUTION_MODE=local`) + Vercel

To run without Redis, Celery worker, or Beat:

1. **Database:** Create Render PostgreSQL 16 (note: Free tier expires after 30 days, 1 GB cap) **or** use Neon PostgreSQL (`postgresql://...`).
2. **Backend Web Service on Render:**
   - **Runtime:** `Docker` · **Root Directory:** `backend` · **Dockerfile Path:** `./Dockerfile`
   - **Health Check Path:** `/api/v1/health/live`
   - **Docker Command / Pre-Deploy Command:** Leave both blank (Dockerfile `CMD` runs `python -m app.scripts.start_production` identically on Free and Starter plans).
   - **Environment Variables:**

| Key | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `APP_VERSION` | `0.1.0` |
| `DEBUG` | `false` |
| `LOG_LEVEL` | `INFO` |
| `DATABASE_URL` | *(Render Internal DB URL or Neon URL; auto-normalized)* |
| `TASK_EXECUTION_MODE` | `local` |
| `LLM_PROVIDER` | `groq` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_API_KEY` | *(Secret from Groq Console)* |
| `JWT_SECRET_KEY` | *(Distinct random 32+ char string)* |
| `CSRF_SECRET_KEY` | *(Second distinct random 32+ char string)* |
| `COOKIE_SECURE` | `true` |
| `COOKIE_SAMESITE` | `lax` |
| `CORS_ORIGINS` | `https://your-project.vercel.app` |
| `ENABLE_LIVE_TREND_SOURCES` | `true` |
| `DAILY_GENERATION_BUDGET` | `50` |
| `PER_JOB_MAX_TOKENS` | `16000` |

Do not set `REDIS_URL`, `CELERY_BROKER_URL`, or `CELERY_RESULT_BACKEND`; the API reports `redis: degraded (in-memory-fallback)` and `worker: local_mode (local)` transparently.

3. **Operator Initialization:** Run `python -m app.scripts.init_operator` in Render Shell (or once locally against the database's external URL using `OPERATOR_EMAIL` and `OPERATOR_PASSWORD`, then clear `OPERATOR_PASSWORD`).
4. **Frontend on Vercel:**
   - **Root Directory:** `frontend` (`frontend/vercel.json` configures headers and build commands)
   - `BACKEND_API_URL=https://dubloop.onrender.com/api/v1`
   - `NEXT_PUBLIC_SITE_URL=https://dublooop.vercel.app`
   - Leave `NEXT_PUBLIC_API_URL` **unset**.

---

## Local Development

### Docker Compose
```bash
cp .env.example .env
# Optional: set GROQ_API_KEY to enable live inference; omit for explicit fixture mode
docker compose up --build
```
- Play & Studio: `http://localhost:3000` · OpenAPI: `http://localhost:8000/docs`

### Without Docker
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

# Frontend
cd frontend
npm ci
BACKEND_API_URL=http://127.0.0.1:8000/api/v1 npm run dev
```

---

## Testing & Verification

```bash
# Backend lint + tests
cd backend && ruff check app tests && pytest -q

# Frontend checks + production build
cd frontend && npm run typecheck && npm run lint && npm test && npm run build

# Offline evaluator benchmark (no API key required)
python scripts/run_evaluation.py

# Deterministic synthetic simulation
python scripts/simulate_players.py --players 100 --rounds 10 --seed 42

# End-to-end API smoke test
python scripts/smoke_test.py --base-url http://127.0.0.1:8000/api/v1
```

---

## 60-Second Walkthrough

1. **0–8s (`/play`):** Show playable cards across all four game types with provenance badges and reason codes.
2. **8–18s (`/studio/trends`):** Select a trend and inspect normalized score components (`growth` shows `N/A` when unmeasured).
3. **18–32s (`/studio/generator`):** Launch a generation job and watch the live pipeline timeline.
4. **32–42s (`/studio/evaluations`):** Inspect a `REJECTED` draft blocked from publishing (`HTTP 409`), the attempt retry diff, and the five core questions.
5. **42–52s (`/play/[gameId]` → `/studio/analytics`):** Complete a verified game and view `real` vs. `synthetic` metrics.
6. **52–60s (`/studio/learning`):** Review Thompson Sampling weight shifts, guardrails, and cycle rationale.

---

## Production Safety Checklist

- [ ] `GROQ_API_KEY` rotated after any chat/log exposure and stored only in host secret managers.
- [ ] `ENVIRONMENT=production` (hides dev quick-fill buttons on `/auth/login`, rejects weak secrets and hardcoded seed passwords).
- [ ] Distinct 32+ char `JWT_SECRET_KEY` and `CSRF_SECRET_KEY`; `COOKIE_SECURE=true`.
- [ ] `CORS_ORIGINS` restricted to the exact production frontend origin.
- [ ] Operator account created via `python -m app.scripts.init_operator`.
- [ ] `DAILY_GENERATION_BUDGET` and `PER_JOB_MAX_TOKENS` configured.
