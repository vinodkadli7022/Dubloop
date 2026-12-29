# DubLoop — Testing Guide

## Backend Tests (15 unit + integration + API tests)
```bash
cd backend
pytest -v
ruff check app tests
```
Covers: schema validation, factuality contradictions & insufficient-evidence handling, playability invariants, word scramble renormalization, safety PII/XSS blocking, trend clustering & non-fabricated growth, bounded rewards, bandit guardrails, diversity ranking, SSRF rejection, RBAC, CSRF enforcement, gameplay answer non-leakage, idempotent batch deduplication, retry showcase, gate-enforced publication (`409`), and deterministic experiment assignment.

## Frontend Checks
```bash
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
```

## Offline AI Benchmark
```bash
python scripts/run_evaluation.py
```

## Synthetic Simulation & End-to-End Smoke Test
```bash
python scripts/seed_data.py
python scripts/simulate_players.py --players 100 --rounds 10 --seed 42
python scripts/smoke_test.py --base-url http://127.0.0.1:8000/api/v1
```
