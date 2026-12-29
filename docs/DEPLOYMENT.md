# DubLoop — Production Deployment Guide (Vercel + Render)

DubLoop uses a **same-origin Next.js API proxy** (`frontend/src/app/api/v1/[...path]/route.ts`) so HTTP-only authentication cookies (`dubloop_access_token`, `dubloop_refresh_token`) and double-submit CSRF cookies (`dubloop_csrf_token`) stay strictly first-party in browsers.

Both SQLAlchemy and Alembic automatically normalize Render PostgreSQL URLs (`postgres://...`, `postgresql://...`, `postgresql+psycopg2://...`) to `postgresql+psycopg://...` for `psycopg` v3 (`normalize_database_url` in `backend/app/core/config.py`).

---

## Option A — Full Worker-Based Deployment (`render.yaml`)

Uses **Vercel** (frontend) + **Render** (PostgreSQL 16, Render Key Value `type: keyvalue`, FastAPI web service, Celery worker, Celery Beat). All Docker services use `dockerCommand` (never `startCommand`), and `dubloop-api` runs `python -m app.scripts.start_production` (the Dockerfile's default `CMD`), which executes `alembic upgrade head` and idempotent `seed_on_boot` without a shell before `os.execv`'ing Uvicorn on `0.0.0.0:$PORT` (default `8000`).

### 1. Backend on Render
1. Push repository to GitHub (never commit `.env` or API keys).
2. In Render Dashboard → **New → Blueprint** → select `vinodkadli7022/Dubloop` (`render.yaml` is validated against `https://render.com/schema/render.yaml.json`).
3. Set the `sync: false` secrets in Render:
   - `GROQ_API_KEY` (your rotated key from `https://console.groq.com/keys`)
   - `CORS_ORIGINS` (`https://your-project.vercel.app`)
   - Copy `JWT_SECRET_KEY` and `CSRF_SECRET_KEY` generated on `dubloop-api` onto `dubloop-worker` and `dubloop-beat` so all services share identical signing keys.
4. On boot, `python -m app.scripts.start_production` automatically runs:
   - `alembic upgrade head` (fails fast if migrations error)
   - `python -m app.scripts.seed_on_boot` (idempotent; in `ENVIRONMENT=production` creates **0 default user accounts**, evaluates starter curated games through the real 6-stage pipeline: `7` published across all 4 game types, `2` `needs_review`, `2` `rejected` evaluation demos)
   - `uvicorn app.main:app --host 0.0.0.0 --port $PORT` via `os.execv`
5. Initialize your production operator account safely in Render Shell on `dubloop-api` (use a valid domain email, not reserved `.test`, and a password ≥ 12 chars):
   ```bash
   python -m app.scripts.init_operator
   ```
   (Or pass `OPERATOR_EMAIL` and `OPERATOR_PASSWORD` temporarily via secret env vars, run the command, then remove `OPERATOR_PASSWORD`.)

### 2. Frontend on Vercel
1. In Vercel Dashboard → **Add New Project** → import `vinodkadli7022/Dubloop`.
2. Set **Root Directory** to `frontend` (`frontend/vercel.json` sets build commands and security headers automatically).
3. Set **Environment Variables** in Vercel:
   - `BACKEND_API_URL=https://dubloop-api.onrender.com/api/v1` (adjust to your actual Render service URL)
   - `NEXT_PUBLIC_SITE_URL=https://your-project.vercel.app`
   - Leave `NEXT_PUBLIC_API_URL` **unset** so all browser traffic routes through the same-origin proxy at `/api/v1/[...path]`.
4. Deploy and verify `https://your-project.vercel.app/api/v1/health/ready` returns `status: "ok"`, `database.dialect: "postgresql"`, `redis.status: "ok"`, `worker.status: "ok"`, and `llm_provider.configured: "groq"`.

---

## Option B — Lightweight Render Hosting (`TASK_EXECUTION_MODE=local`) + Vercel

To avoid paying for Render Key Value, Celery worker, and Celery Beat during demos, deploy **only** Render PostgreSQL + one Render Docker Web Service (`dubloop-api`) + Vercel.

### 1. Create Render PostgreSQL (`dubloop-db`)
- **Dashboard → New → PostgreSQL**
- **Name:** `dubloop-db`, **Database:** `dubloop`, **User:** `dubloop`, **PostgreSQL Version:** `16`, **Plan:** `Free` (note: free Postgres has a 1 GB cap and expires after 30 days) or `Basic-256mb`+.
- Copy its **Internal Database URL** (Render provides `postgresql://...`; DubLoop automatically normalizes it to `postgresql+psycopg://...`).

### 2. Create Render Docker Web Service (`dubloop-api`)
- **Dashboard → New → Web Service** → connect `vinodkadli7022/Dubloop`.
- **Runtime:** `Docker`
- **Root Directory:** `backend`
- **Dockerfile Path:** `./Dockerfile`
- **Health Check Path:** `/api/v1/health/live`
- **Docker Command:** Leave blank (uses Dockerfile `CMD ["python", "-m", "app.scripts.start_production"]`) or set `python -m app.scripts.start_production`. Works identically on both **Free** and **Starter** plans with no shell chaining or quoting.
- **Pre-Deploy Command:** Leave blank (migrations and idempotent seeding run automatically in `start_production.py` and abort startup immediately if either step fails).
- **Environment Variables:**

| Key | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `APP_VERSION` | `0.1.0` |
| `DEBUG` | `false` |
| `LOG_LEVEL` | `INFO` |
| `DATABASE_URL` | *(Paste Internal Database URL from `dubloop-db`)* |
| `TASK_EXECUTION_MODE` | `local` |
| `LLM_PROVIDER` | `groq` |
| `GROQ_MODEL` | `openai/gpt-oss-120b` |
| `GROQ_API_KEY` | *(Your rotated Groq API key)* |
| `JWT_SECRET_KEY` | *(Generate distinct random 32+ char secret, e.g. `python -c "import secrets; print(secrets.token_urlsafe(32))"`)* |
| `CSRF_SECRET_KEY` | *(Generate a second distinct random 32+ char secret)* |
| `COOKIE_SECURE` | `true` |
| `COOKIE_SAMESITE` | `lax` |
| `CORS_ORIGINS` | `https://your-project.vercel.app` *(exact Vercel origin, no trailing slash)* |
| `ENABLE_LIVE_TREND_SOURCES` | `true` |
| `DAILY_GENERATION_BUDGET` | `50` |
| `PER_JOB_MAX_TOKENS` | `16000` |

*(Do **not** set `REDIS_URL`, `CELERY_BROKER_URL`, or `CELERY_RESULT_BACKEND` — DubLoop transparently runs with `redis: degraded (in-memory-fallback)` and `worker: local_mode (local)`. Scheduled Beat jobs do not run automatically; trigger ingestion/generation/learning directly from Studio.)*

### 3. Initialize Operator & Deploy Vercel
1. Once `dubloop-api` is live, open **Render Shell** on `dubloop-api` and run:
   ```bash
   python -m app.scripts.init_operator
   ```
   *(If on Free tier without Shell access, temporarily set `OPERATOR_EMAIL` and `OPERATOR_PASSWORD` in env, run via a one-off local command using the database's External Database URL — remember `DATABASE_URL` accepts Render's `postgresql://` string directly — then immediately clear `OPERATOR_PASSWORD`.)*
2. Deploy `frontend` on Vercel identically to Option A:
   - **Root Directory:** `frontend`
   - `BACKEND_API_URL=https://<your-render-service>.onrender.com/api/v1`
   - `NEXT_PUBLIC_SITE_URL=https://<your-project>.vercel.app`
   - Leave `NEXT_PUBLIC_API_URL` **unset**.
3. Verify:
   - `https://<your-project>.vercel.app/api/v1/health/ready` → `status: "ok"`, `database.dialect: "postgresql"`, `worker.status: "local_mode"`, `llm_provider.configured: "groq"`.
   - `/play` loads starter games immediately across all 4 game types (`multiple_choice`, `true_false`, `word_scramble`, `matching`).
   - `/auth/login` hides development quick-fill buttons and accepts your new operator account.

---

## Production Safety Checklist
- [ ] `GROQ_API_KEY` rotated after any chat/log exposure and stored only in Render/env secret manager.
- [ ] `ENVIRONMENT=production` (hides dev quick-fill buttons on `/auth/login` and refuses weak secrets or hardcoded seed passwords).
- [ ] `JWT_SECRET_KEY` and `CSRF_SECRET_KEY` are distinct, 32+ random characters.
- [ ] `COOKIE_SECURE=true` enforced over HTTPS.
- [ ] `CORS_ORIGINS` restricted to the exact Vercel production origin.
- [ ] Operator account initialized via `python -m app.scripts.init_operator` (password ≥ 12 chars, non-reserved email domain).
- [ ] `DAILY_GENERATION_BUDGET` and `PER_JOB_MAX_TOKENS` configured to prevent API abuse.
- [ ] `.env` and `backend/.env` excluded from Git (`git check-ignore`).
- [ ] Note: Render Free Postgres expires after 30 days; upgrade before long-running public use.
