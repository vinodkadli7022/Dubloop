#!/usr/bin/env bash
set -euo pipefail

echo "Setting up DubLoop local environment..."
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

echo "Installing backend dependencies..."
python3 -m venv backend/.venv
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -e "backend[dev]"

echo "Installing frontend dependencies..."
(cd frontend && npm ci || npm install)

echo "Done. Start Docker stack with 'docker compose up --build' or run local dev servers."
