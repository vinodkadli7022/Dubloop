# DubLoop — API Reference (`/api/v1`)

Interactive OpenAPI documentation is served live at `GET /docs` and `GET /openapi.json`.

## Authentication & Security
- Cookie-authenticated mutations require header `X-CSRF-Token` matching cookie `dubloop_csrf_token`.
- API clients/tests may pass `Authorization: Bearer <access_token>`.
- All `/studio/*` routes enforce `role == "operator"` server-side (`401` unauthenticated, `403` player).

## Example: Start Gameplay Session (Answers Stripped)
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

## Example: Batch Idempotent Event Ingestion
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

## Endpoint Groups
- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `POST /auth/guest`
- **Player**: `GET /games`, `GET /games/{id}`, `GET /feed`, `POST /games/{id}/sessions`, `POST /sessions/{id}/answers`, `POST /sessions/{id}/complete`, `POST|DELETE /games/{id}/bookmark`, `GET /users/me/history`, `PUT /users/me/preferences`, `DELETE /users/me`, `GET /leaderboard`
- **Trends**: `GET /trends`, `GET /trends/{id}`, `POST /studio/trends/ingest`, `POST /studio/trends/manual`
- **Generation**: `POST /studio/generation/jobs`, `GET /studio/generation/jobs`, `GET /studio/generation/jobs/{id}`, `POST /studio/generation/jobs/{id}/retry`
- **Evaluations & Publication**: `GET /studio/evaluations`, `GET /studio/evaluations/{id}`, `POST /studio/games/{id}/evaluate`, `POST /studio/games/{id}/publish`, `POST /studio/games/{id}/archive`
- **Analytics**: `GET /studio/analytics/{overview,categories,games,funnel,generation}`
- **Experiments**: `GET|POST /studio/experiments`, `GET /studio/experiments/{id}`, `POST /studio/experiments/{id}/{start,pause}`
- **Learning**: `GET /studio/learning/{strategies,cycles}`, `POST /studio/learning/{run,rollback}`
- **Health**: `GET /health/live`, `GET /health/ready`, `GET /studio/system/health`, `GET /metrics`
