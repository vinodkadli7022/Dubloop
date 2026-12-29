# DubLoop — Production Deployment Guide (Vercel + Render)

DubLoop uses a **same-origin Next.js API proxy** (`frontend/src/app/api/v1/[...path]/route.ts`) so HTTP-only authentication cookies (`dubloop_access_token`, `dubloop_refresh_token`) and double-submit CSRF cookies (`dubloop_csrf_token`) stay strictly first-party in browsers.

---

## Option A — Full Worker-Based Deployment (`render.yaml`)

Uses **Vercel** (frontend) + **Render** (PostgreSQL 16, Redis 7, FastAPI web service, Celery worker, Celery Beat).

### 1. Backend on Render
1. Push repository to GitHub (never commit `.env` or API keys).
2. In Render Dashboard → **New → Blueprint** → select `vinodkadli7022/Dubloop` (`render.yaml` is auto-detected).
3. Set the `sync: false` secrets in Render:
   - `GROQ_API_KEY` (your rotated key from `https://console.groq.com/keys`)
   - `CORS_ORIGINS` (`https://your-project.vercel.app`)
   - Copy `JWT_SECRET_KEY` and `CSRF_SECRET_KEY` generated on `dubloop-api` onto `dubloop-worker` and `dubloop-beat` so all services share identical signing keys.
4. Confirm `preDeployCommand: alembic upgrade head` runs cleanly on deploy.
5. Initialize your production operator account safely (never uses hardcoded dev passwords):
   In Render Shell on `dubloop-api`:
   ```bash
   python -m app.scripts.init_operator
   ```
   (Or run `OPERATOR_EMAIL=you@domain.com OPERATOR_PASSWORD='...' python -m app.scripts.init_operator` via secret env vars, then remove `OPERATOR_PASSWORD`.)

### 2. Frontend on Vercel
1. In Vercel Dashboard → **Add New Project** → import `vinodkadli7022/Dubloop`.
2. Set **Root Directory** to `frontend` (`vercel.json` sets headers and build commands automatically).
3. Set **Environment Variables** in Vercel:
   - `BACKEND_API_URL=https://dubloop-api.onrender.com/api/v1` (adjust to your actual Render URL)
   - `NEXT_PUBLIC_SITE_URL=https://your-project.vercel.app`
   - Leave `NEXT_PUBLIC_API_URL` **unset** so all browser traffic routes through the same-origin proxy at `/api/v1/[...path]`.
4. Deploy and verify `https://your-project.vercel.app/api/v1/health/ready` returns `status: "ok"` and `llm_provider.configured: "groq"`.

---

## Option B — Affordable Lightweight Demonstration Hosting

To avoid paying for Redis + separate worker + Beat services during demos:
1. Deploy **only** `dubloop-db` (PostgreSQL free/starter) and `dubloop-api` (Render web service).
2. On `dubloop-api`, set:
   - `TASK_EXECUTION_MODE=local`
   - `LLM_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-120b`, `GROQ_API_KEY=<secret>`
   - `ENVIRONMENT=production`, `COOKIE_SECURE=true`, strong unique 32+ char `JWT_SECRET_KEY` & `CSRF_SECRET_KEY`
   - `ENABLE_LIVE_TREND_SOURCES=true`, `DAILY_GENERATION_BUDGET=50`, `PER_JOB_MAX_TOKENS=16000`
3. Deploy the Vercel frontend identically (pointing `BACKEND_API_URL` to your Render API).
4. Note: In lightweight mode, `/studio/system` transparently reports `redis: degraded (in-memory-fallback)` and `worker: local_mode (local)` — scheduled Beat jobs do not run automatically unless triggered via Studio or Render Cron.

---

## Production Safety Checklist
- [ ] `GROQ_API_KEY` rotated after any chat/log exposure and stored only in Render/env secret manager.
- [ ] `ENVIRONMENT=production` (hides dev quick-fill buttons on `/auth/login` and refuses weak secrets or hardcoded seed passwords).
- [ ] `JWT_SECRET_KEY` and `CSRF_SECRET_KEY` are distinct, 32+ random characters.
- [ ] `COOKIE_SECURE=true` enforced over HTTPS.
- [ ] `CORS_ORIGINS` restricted to the exact Vercel production origin.
- [ ] Operator account initialized via `python -m app.scripts.init_operator`.
- [ ] `DAILY_GENERATION_BUDGET` and `PER_JOB_MAX_TOKENS` configured to prevent API abuse.
- [ ] `.env` and `backend/.env` excluded from Git (`git check-ignore`).
