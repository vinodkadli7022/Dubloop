# DubLoop — Database Design (29 Normalized Tables)

PostgreSQL 16 is the durable source of truth (using native `JSONB`, UTC `TIMESTAMPTZ`, canonical UUID strings, foreign keys, unique constraints, and composite indexes). SQLite compatibility is preserved solely for isolated unit tests via dialect type variants.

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

## Key Indexes & Constraints
- `games(status, published_at)` — public catalog & feed queries (unpublished content never leaked).
- `player_events(event_id)` UNIQUE — idempotent append-only ingestion.
- `player_events(game_version_id, occurred_at)` & `(user_id, session_id, occurred_at)` — version-accurate analytics.
- `trend_observations(source, external_id)` UNIQUE — idempotent repeated ingestion.
- `game_versions(game_id, version_number)` UNIQUE — immutable content snapshots.
- `experiment_assignments(experiment_id, participant_key)` UNIQUE — stable deterministic A/B assignment.
- `generation_jobs(status, created_at)` & `idempotency_key` UNIQUE — safe retry & job inspection.
- `distributed_locks(lock_name)` PK — DB fallback mutex preventing overlapping learning cycles without Redis.
