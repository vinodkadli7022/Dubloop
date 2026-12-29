"""Regression tests for production security, rollback isolation, and evidence integrity."""

from __future__ import annotations

import pytest
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import select

from app.core.config import Settings
from app.core.exceptions import ConflictError, GateRejectedError
from app.core.security import hash_password
from app.models import LearningCycle, StrategyStatistic, User, UserPreference
from app.services.evaluation_service import persist_evaluation, publish_game_with_gates
from app.services.game_service import create_game_with_version
from app.services.learning_service import ensure_default_strategies, rollback_learning_cycle


def test_production_settings_reject_dev_secrets_and_missing_groq_key():
    with pytest.raises(PydanticValidationError):
        Settings(
            environment="production",
            cookie_secure=True,
            jwt_secret_key="dev-only-insecure-secret-change-in-production-min-32-chars",
            csrf_secret_key="x" * 40,
        )

    with pytest.raises(PydanticValidationError):
        Settings(
            environment="development",
            llm_provider="groq",
            groq_api_key="",
        )

    with pytest.raises(PydanticValidationError):
        Settings(
            environment="production",
            cookie_secure=False,
            jwt_secret_key="a" * 40,
            csrf_secret_key="b" * 40,
        )


def test_synthetic_rollback_never_mutates_real_strategy_weights(db_session):
    strategies = ensure_default_strategies(db_session)
    target = strategies[0]
    target.current_weight = 0.42
    target.previous_weight = 0.30

    st_real = db_session.scalar(
        select(StrategyStatistic).where(
            StrategyStatistic.strategy_id == target.id, StrategyStatistic.provenance == "real"
        )
    )
    st_syn = db_session.scalar(
        select(StrategyStatistic).where(
            StrategyStatistic.strategy_id == target.id, StrategyStatistic.provenance == "synthetic"
        )
    )
    st_real.selection_probability = 0.42
    st_syn.selection_probability = 0.65

    syn_cycle = LearningCycle(
        cycle_number=1,
        provenance="synthetic",
        status="SUCCEEDED",
        algorithm="thompson_sampling",
        before_weights={target.code: 0.25},
        after_weights={target.code: 0.65},
    )
    db_session.add(syn_cycle)
    db_session.commit()

    # Cross-provenance rollback must be refused
    with pytest.raises(ConflictError):
        rollback_learning_cycle(db_session, cycle_id=syn_cycle.id, provenance="real")

    # Rolling back synthetic restores ONLY synthetic statistic, leaving real global weights untouched!
    rollback_learning_cycle(db_session, cycle_id=syn_cycle.id, provenance="synthetic")
    db_session.refresh(target)
    db_session.refresh(st_real)
    db_session.refresh(st_syn)
    assert target.current_weight == 0.42
    assert st_real.selection_probability == 0.42
    assert st_syn.selection_probability == 0.25


def test_refresh_token_reuse_revokes_all_sessions(client, db_session):
    user = User(
        email="reuse@dubloop.dev",
        display_name="Reuse Test",
        password_hash=hash_password("StrongPassword123!"),
        role="player",
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(UserPreference(user_id=user.id))
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login", json={"email": "reuse@dubloop.dev", "password": "StrongPassword123!"}
    )
    assert login.status_code == 200
    old_refresh = login.cookies.get("dubloop_refresh_token")
    assert old_refresh

    # First refresh rotates cleanly
    r1 = client.post("/api/v1/auth/refresh")
    assert r1.status_code == 200
    new_refresh = r1.cookies.get("dubloop_refresh_token")
    assert new_refresh and new_refresh != old_refresh

    # Re-presenting the old revoked token triggers reuse detection (401) and revokes new_refresh too!
    client.cookies.set("dubloop_refresh_token", old_refresh, path="/api/v1/auth")
    r2 = client.post("/api/v1/auth/refresh")
    assert r2.status_code == 401

    client.cookies.set("dubloop_refresh_token", new_refresh, path="/api/v1/auth")
    r3 = client.post("/api/v1/auth/refresh")
    assert r3.status_code == 401


def test_duplicate_content_hash_blocked_from_double_publication(db_session):
    from app.ai.evaluation.pipeline import run_evaluation_pipeline

    content = {
        "schema_version": "1.0",
        "game_type": "word_scramble",
        "title": "Unique Optics Sprint",
        "description": "Unscramble astronomy words.",
        "category": "space",
        "difficulty": "easy",
        "estimated_duration_seconds": 30,
        "time_limit_seconds": 60,
        "puzzles": [
            {"id": "w1", "answer": "ORBIT", "scrambled": "BITRO", "hint": "Path around planet.", "explanation": "Gravity.", "evidence_ids": []},
            {"id": "w2", "answer": "LASER", "scrambled": "SRLAE", "hint": "Focused light beam.", "explanation": "Optics.", "evidence_ids": []},
        ],
    }
    ev = run_evaluation_pipeline(content)
    g1, gv1 = create_game_with_version(db_session, content, status="published", quality_score=ev.quality.quality_score)
    persist_evaluation(db_session, ev, content=content, evidence_refs=[], game_id=g1.id, game_version_id=gv1.id)

    g2, gv2 = create_game_with_version(db_session, content, status="draft", quality_score=ev.quality.quality_score)
    persist_evaluation(db_session, ev, content=content, evidence_refs=[], game_id=g2.id, game_version_id=gv2.id)
    db_session.commit()

    with pytest.raises(GateRejectedError):
        publish_game_with_gates(db_session, g2.id)
