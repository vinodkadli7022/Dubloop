# API Reference & Database Design

Interactive OpenAPI documentation is served live at `/docs` and `/openapi.json`.

## REST API (`/api/v1`)

### Authentication & Authorization
- Cookie-authenticated mutations require header `X-CSRF-Token` matching cookie `dubloop_csrf_token`.
- Non-browser API clients and tests may pass `Authorization: Bearer <access_token>`.
- All `/studio/*` routes enforce `role == "operator"` server-side (`401` unauthenticated, `403` non-operator).

### Example: Start Gameplay Session (Answers Stripped)
```http
POST /api/v1/games/{game_id}/sessions
Content-Type: application/json

{"impression_id": "imp-abc123", "is_replay": false}
```
Response (`201`):
```json
{
  "session_id": "uuid",
  "game_id": "uuid",
  "game_version_id": "uuid",
  "total_questions": 4,
  "content": {
    "game_type": "multiple_choice",
    "questions": [{"id": "q1", "question": "...", "options": ["A", "B", "C", "D"]}]
  },
  "started_at": "2026-12-29T17:00:00Z"
}
```

### Example: Batch Idempotent Event Ingestion
```http
POST /api/v1/events/batch
Content-Type: application/json

{
  "events": [
    {
      "event_id": "evt-001",
      "event_type": "game_impression",
      "game_id": "uuid",
      "impression_id": "imp-abc123",
      "occurred_at": "2026-12-29T17:00:05Z",
      "metadata": {}
    }
  ]
}
```
Response (`200`): `{"accepted": 1, "duplicates": 0, "rejected": 0, "errors": []}`

### Endpoint Groups
- **Auth:** `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `POST /auth/guest`
- **Player:** `GET /games`, `GET /games/{id}`, `GET /feed`, `POST /games/{id}/sessions`, `POST /sessions/{id}/answers`, `POST /sessions/{id}/complete`, `POST|DELETE /games/{id}/bookmark`, `GET /users/me/history`, `PUT /users/me/preferences`, `DELETE /users/me`, `GET /leaderboard`
- **Trends:** `GET /trends`, `GET /trends/{id}`, `POST /studio/trends/ingest`, `POST /studio/trends/manual`
- **Generation:** `POST /studio/generation/jobs`, `GET /studio/generation/jobs`, `GET /studio/generation/jobs/{id}`, `POST /studio/generation/jobs/{id}/retry`
- **Evaluations & Publication:** `GET /studio/evaluations`, `GET /studio/evaluations/{id}`, `POST /studio/games/{id}/evaluate`, `POST /studio/games/{id}/publish`, `POST /studio/games/{id}/archive`
- **Analytics:** `GET /studio/analytics/{overview,categories,games,funnel,generation}`
- **Experiments:** `GET|POST /studio/experiments`, `GET /studio/experiments/{id}`, `POST /studio/experiments/{id}/{start,pause}`
- **Learning:** `GET /studio/learning/{strategies,cycles}`, `POST /studio/learning/{run,rollback}`
- **Health:** `GET /health/live`, `GET /health/ready`, `GET /studio/system/health`, `GET /metrics`

---

## Database Schema (29 Normalized Tables)

PostgreSQL 16 is the durable source of truth (native `JSONB`, UTC `TIMESTAMPTZ`, UUID strings, foreign keys, unique constraints, and composite indexes). SQLite compatibility is preserved solely for isolated unit tests.

```mermaid
erDiagram
    USERS ||--o| USER_PREFERENCES : has
    USERS ||--o{ REFRESH_TOKENS : owns
    USERS ||--o{ GAME_SESSIONS : plays
    USERS ||--o{ BOOKMARKS : saves
    TOPICS ||--o{ TREND_OBSERVATIONS : aggregates
    TOPICS ||--o{ TREND_SNAPSHOTS : tracks
    TOPICS ||--o{ EVIDENCE_SOURCES : cites
    TOPICS ||--o{ GAMES : inspires
    STRATEGIES ||--o{ GAMES : guides
    STRATEGIES ||--o{ STRATEGY_STATISTICS : measures
    STRATEGIES ||--o{ STRATEGY_SNAPSHOTS : records
    LEARNING_CYCLES ||--o{ STRATEGY_SNAPSHOTS : emits
    GAMES ||--o{ GAME_VERSIONS : versions
    GAME_VERSIONS ||--o{ QUESTIONS : contains
    GENERATION_JOBS ||--o{ GENERATION_ATTEMPTS : executes
    GENERATION_JOBS ||--o{ EVALUATION_RUNS : triggers
    GAME_VERSIONS ||--o{ EVALUATION_RUNS : evaluated_by
    EVALUATION_RUNS ||--o{ EVALUATION_CHECKS : details
    GAME_VERSIONS ||--o{ GAME_SESSIONS : played_in
    GAME_VERSIONS ||--o{ PLAYER_EVENTS : receives
    GAME_VERSIONS ||--o{ RECOMMENDATION_IMPRESSIONS : ranked_in
    EXPERIMENTS ||--o{ EXPERIMENT_ASSIGNMENTS : assigns
```

### Key Indexes & Constraints
- `games(status, published_at)` — public feed and catalog queries (unpublished drafts never exposed).
- `player_events(event_id)` UNIQUE — idempotent append-only ingestion.
- `player_events(game_version_id, occurred_at)` and `(user_id, session_id, occurred_at)` — version-accurate analytics.
- `trend_observations(source, external_id)` UNIQUE — idempotent repeated ingestion.
- `game_versions(game_id, version_number)` UNIQUE — immutable content snapshots.
- `experiment_assignments(experiment_id, participant_key)` UNIQUE — stable deterministic A/B assignment.
- `generation_jobs(status, created_at)` and `idempotency_key` UNIQUE — atomic job claims and safe retries.
- `distributed_locks(lock_name)` PK — DB fallback mutex preventing overlapping learning cycles without Redis.
