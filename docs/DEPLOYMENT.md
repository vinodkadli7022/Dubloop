# DubLoop — Deployment & Render/Vercel Blueprint

This guide covers affordable hosting compatible with DubLoop's modular monolith architecture.

## Frontend (Vercel)
- Root directory: `frontend`
- Build command: `npm run build`
- Environment variables:
  - `NEXT_PUBLIC_API_URL=https://your-api.onrender.com/api/v1`
  - `NEXT_PUBLIC_SITE_URL=https://your-app.vercel.app`

## Backend, Worker & Beat (Render)
Use managed PostgreSQL 16 and managed Redis 7.
- **API Web Service**: Root `backend`, Dockerfile `./Dockerfile`, start command:
  `sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT"`
- **Celery Worker**: Same image, command:
  `celery -A app.workers.celery_app:celery_app worker --loglevel=INFO --concurrency=2 -Q default,ingestion,generation,evaluation,learning`
- **Celery Beat**: Same image, command:
  `celery -A app.workers.celery_app:celery_app beat --loglevel=INFO`

## Required Production Env Vars
- `ENVIRONMENT=production`
- `COOKIE_SECURE=true`
- `TASK_EXECUTION_MODE=celery`
- `JWT_SECRET_KEY` (>=32 random chars)
- `CSRF_SECRET_KEY` (>=32 random chars)
- `DATABASE_URL` (`postgresql+psycopg://...`)
- `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- `CORS_ORIGINS=https://your-app.vercel.app`
- Optional: `GEMINI_API_KEY` or `GROQ_API_KEY` (leave blank to stay in clearly labeled `fixture` mode).
