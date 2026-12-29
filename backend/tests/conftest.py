"""Pytest fixtures configuring an isolated SQLite DB and FastAPI TestClient."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Configure deterministic test environment before importing app modules
os.environ["ENVIRONMENT"] = "test"
os.environ["TASK_EXECUTION_MODE"] = "sync"
os.environ["LLM_PROVIDER"] = "fixture"
os.environ["ENABLE_LIVE_TREND_SOURCES"] = "false"
os.environ["REDIS_URL"] = "redis://127.0.0.1:1/0"  # Fast fail to in-memory fallback in unit tests

from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import configure_database, get_engine, get_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def db_session(tmp_path):
    db_file = tmp_path / "test_dubloop.db"
    url = f"sqlite:///{db_file.as_posix()}"
    get_settings.cache_clear()
    os.environ["DATABASE_URL"] = url
    configure_database(url)
    Base.metadata.drop_all(bind=get_engine())
    Base.metadata.create_all(bind=get_engine())
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session):
    app = create_app()
    with TestClient(app) as tc:
        yield tc
