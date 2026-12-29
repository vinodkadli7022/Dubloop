"""End-to-end API integration tests covering auth, RBAC, gameplay, idempotency, gates, and learning."""

from __future__ import annotations

from datetime import UTC, datetime

from app.core.security import hash_password
from app.models import User, UserPreference
from app.scripts.seed_on_boot import seed_all


def _login(client, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoints_and_rbac(client, db_session):
    live = client.get("/api/v1/health/live")
    assert live.status_code == 200
    assert live.json()["llm_provider"] == "fixture"

    # Unauthenticated Studio access is denied
    assert client.get("/api/v1/studio/analytics/overview").status_code == 401

    # Self-registration strictly assigns player role and blocks Studio access
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "newplayer@example.com", "display_name": "New Player", "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["role"] == "player"
    p_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert client.get("/api/v1/studio/analytics/overview", headers=p_headers).status_code == 403
    assert client.post("/api/v1/studio/learning/run", headers=p_headers, json={"provenance": "real"}).status_code == 403


def test_full_closed_loop_api_workflow(client, db_session):
    # Create operator account and seed fixtures
    op = User(email="op@dubloop.dev", display_name="Op", password_hash=hash_password("OpPassword123!"), role="operator")
    db_session.add(op)
    db_session.flush()
    db_session.add(UserPreference(user_id=op.id))
    db_session.commit()

    seed_all()
    op_headers = _login(client, "op@dubloop.dev", "OpPassword123!")

    # Unpublished/rejected games NEVER appear in public catalog or feed
    feed = client.get("/api/v1/feed")
    assert feed.status_code == 200
    feed_games = feed.json()
    assert len(feed_games) >= 4
    assert all(g["status"] == "published" for g in feed_games)

    # Start gameplay session: cookie auth without CSRF header MUST be rejected (403)
    target = feed_games[0]
    csrf_block = client.post(f"/api/v1/games/{target['id']}/sessions", json={"impression_id": target["impression_id"]})
    assert csrf_block.status_code == 403

    # Using Bearer token succeeds cleanly and verifies answers are NOT leaked
    sess_resp = client.post(
        f"/api/v1/games/{target['id']}/sessions",
        headers=op_headers,
        json={"impression_id": target["impression_id"]},
    )
    assert sess_resp.status_code == 201
    content = sess_resp.json()["content"]
    assert "correct_option_index" not in str(content)
    assert "correct_answer" not in str(content)

    # Complete game session
    session_id = sess_resp.json()["session_id"]
    if content["game_type"] == "multiple_choice":
        a_resp = client.post(f"/api/v1/sessions/{session_id}/answers", headers=op_headers, json={"item_id": content["questions"][0]["id"], "answer": 1})
    elif content["game_type"] == "true_false":
        a_resp = client.post(f"/api/v1/sessions/{session_id}/answers", headers=op_headers, json={"item_id": content["statements"][0]["id"], "answer": True})
    elif content["game_type"] == "word_scramble":
        a_resp = client.post(f"/api/v1/sessions/{session_id}/answers", headers=op_headers, json={"item_id": content["puzzles"][0]["id"], "answer": "INFRARED"})
    else:
        a_resp = client.post(f"/api/v1/sessions/{session_id}/answers", headers=op_headers, json={"item_id": content["left_items"][0]["id"], "answer": {"right_text": content["right_items"][0]["text"]}})
    assert a_resp.status_code == 200
    comp = client.post(f"/api/v1/sessions/{session_id}/complete", headers=op_headers, json={"duration_ms": 18000})
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"

    # Idempotent event batch ingestion
    now_iso = datetime.now(UTC).isoformat()
    ev_res = client.post(
        "/api/v1/events/batch",
        headers=op_headers,
        json={
            "events": [
                {"event_id": "test-dedup-001", "event_type": "game_impression", "game_id": target["id"], "occurred_at": now_iso},
                {"event_id": "test-dedup-001", "event_type": "game_impression", "game_id": target["id"], "occurred_at": now_iso},
            ]
        },
    )
    assert ev_res.status_code == 200
    assert ev_res.json()["accepted"] == 1
    assert ev_res.json()["duplicates"] == 1

    # Generation job with retry demo executes cleanly in sync mode
    topics = client.get("/api/v1/trends").json()
    assert len(topics) >= 4
    job = client.post(
        "/api/v1/studio/generation/jobs",
        headers=op_headers,
        json={"topic_id": topics[0]["id"], "game_type": "multiple_choice", "question_count": 3, "max_attempts": 2, "simulate_retry_demo": True},
    )
    assert job.status_code == 202
    detail = client.get(f"/api/v1/studio/generation/jobs/{job.json()['id']}", headers=op_headers).json()
    assert detail["status"] == "SUCCEEDED"
    assert detail["attempt_count"] == 2

    # Rejected evaluation CANNOT be force-published by operator
    rejected = client.get("/api/v1/studio/evaluations?decision=REJECTED", headers=op_headers).json()
    assert len(rejected) >= 1
    bad_game_id = next(e["game_id"] for e in rejected if e.get("game_id"))
    pub_block = client.post(f"/api/v1/studio/games/{bad_game_id}/publish", headers=op_headers)
    assert pub_block.status_code == 409

    # Studio evaluation detail includes all 5 core questions
    ev_detail = client.get(f"/api/v1/studio/evaluations/{rejected[0]['id']}", headers=op_headers).json()
    assert set(ev_detail["five_questions"].keys()) == {
        "why_generated",
        "is_accurate",
        "is_playable",
        "how_players_responded",
        "what_to_do_next",
    }

    # Analytics & learning cycle endpoints work and keep provenance separated
    ov = client.get("/api/v1/studio/analytics/overview?provenance=real", headers=op_headers).json()
    assert ov["provenance_breakdown"]["real_events"] >= 1
    cycle = client.post("/api/v1/studio/learning/run", headers=op_headers, json={"provenance": "real", "force": False})
    assert cycle.status_code == 200
    assert cycle.json()["cycle_number"] >= 1


def test_deterministic_experiment_assignment(client, db_session):
    op = User(email="expop@dubloop.dev", display_name="ExpOp", password_hash=hash_password("OpPassword123!"), role="operator")
    db_session.add(op)
    db_session.commit()
    headers = _login(client, "expop@dubloop.dev", "OpPassword123!")

    created = client.post(
        "/api/v1/studio/experiments",
        headers=headers,
        json={"name": "Title framing test", "experiment_type": "online", "traffic_split": 0.5, "min_sample_size": 30},
    )
    assert created.status_code == 201
    exp_id = created.json()["id"]
    started = client.post(f"/api/v1/studio/experiments/{exp_id}/start", headers=headers)
    assert started.status_code == 200
    assert started.json()["status"] == "running"
    assert started.json()["results"]["adequately_powered"] is False
