.PHONY: help up down logs migrate seed simulate benchmark test test-backend test-frontend lint build smoke

help:
	@echo "DubLoop Developer Commands:"
	@echo "  make up             Start full Docker Compose stack"
	@echo "  make down           Stop Docker Compose stack"
	@echo "  make logs           Tail stack logs"
	@echo "  make migrate        Run Alembic migrations"
	@echo "  make seed           Seed curated demo data"
	@echo "  make simulate       Run deterministic synthetic player simulation"
	@echo "  make benchmark      Run offline AI evaluation & pipeline benchmark"
	@echo "  make test           Run backend and frontend tests"
	@echo "  make lint           Run ruff and frontend lint/typecheck"
	@echo "  make build          Build production frontend and backend images"
	@echo "  make smoke          Run end-to-end API smoke test"

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f

migrate:
	cd backend && alembic upgrade head

seed:
	python scripts/seed_data.py

simulate:
	python scripts/simulate_players.py --players 100 --rounds 10 --seed 42

benchmark:
	python scripts/run_evaluation.py

test-backend:
	cd backend && pytest -q

test-frontend:
	cd frontend && npm test

test: test-backend test-frontend

lint:
	cd backend && ruff check app tests
	cd frontend && npm run lint && npm run typecheck

build:
	cd frontend && npm run build
	docker compose build

smoke:
	python scripts/smoke_test.py
