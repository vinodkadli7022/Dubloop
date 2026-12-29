# Contributing to DubLoop

Thank you for contributing to DubLoop.

## Principles
- Keep domain logic separate from HTTP routers, database adapters, and external API clients.
- Never commit API keys, secrets, or real user data.
- Never bypass mandatory evaluation gates (schema, safety, playability, factual verification).
- Keep real and synthetic event provenance strictly separated.
- Add or update unit/integration tests for any behavioral change.

## Local Workflow
1. Backend checks: `cd backend && ruff check app tests && pytest -q`
2. Frontend checks: `cd frontend && npm run lint && npm run typecheck && npm test`
3. Pull requests must pass CI using deterministic fixture providers (no live paid LLM calls required).

## Commit & PR Hygiene
- Write concise, descriptive commits explaining *why* a change was made.
- Update relevant ADRs in [docs/architecture.md](docs/architecture.md#architecture-decisions) for architectural changes.
- Update `CHANGELOG.md` for user-visible additions or breaking API changes.
