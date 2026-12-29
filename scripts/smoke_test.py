#!/usr/bin/env python3
"""End-to-end API smoke test covering the full closed loop and invalid-content rejection path."""

from __future__ import annotations

import argparse
import os
import sys
import time
import uuid
from datetime import UTC, datetime

import httpx


def run_smoke(base_url: str, email: str, password: str) -> None:
    api = base_url.rstrip("/")
    with httpx.Client(timeout=20.0) as client:
        # 1. Health check
        live = client.get(f"{api}/health/live")
        live.raise_for_status()
        print("[OK] /health/live ->", live.json()["llm_provider"])

        # 2. Authenticate as operator
        login = client.post(f"{api}/auth/login", json={"email": email, "password": password})
        login.raise_for_status()
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[OK] Authenticated as operator")

        # 3. Ingest / create manual topic
        topic = client.post(
            f"{api}/studio/trends/manual",
            headers=headers,
            json={
                "title": f"Smoke Test Optics {uuid.uuid4().hex[:6]}",
                "description": "Optical fiber cables use total internal reflection to guide infrared light pulses with low attenuation across long distances.",
                "category": "technology",
            },
        )
        topic.raise_for_status()
        topic_id = topic.json()["id"]
        print("[OK] Created trend topic:", topic_id)

        # 4. Trigger async generation job with retry showcase
        gen = client.post(
            f"{api}/studio/generation/jobs",
            headers=headers,
            json={
                "topic_id": topic_id,
                "game_type": "multiple_choice",
                "difficulty": "medium",
                "question_count": 3,
                "max_attempts": 2,
                "simulate_retry_demo": True,
            },
        )
        assert gen.status_code == 202, f"Expected 202, got {gen.status_code}: {gen.text}"
        job_id = gen.json()["id"]

        job_data = None
        for _ in range(30):
            jr = client.get(f"{api}/studio/generation/jobs/{job_id}", headers=headers)
            jr.raise_for_status()
            job_data = jr.json()
            if job_data["status"] in {"SUCCEEDED", "FAILED"}:
                break
            time.sleep(0.5)
        assert job_data and job_data["status"] == "SUCCEEDED", f"Job did not succeed: {job_data}"
        game_id = job_data["game_id"]
        print(f"[OK] Generation job succeeded: attempts={job_data['attempt_count']} decision={job_data['final_decision']}")

        # 5. Read public feed and start gameplay session (verify answers NOT leaked!)
        feed = client.get(f"{api}/feed")
        feed.raise_for_status()
        assert len(feed.json()) > 0
        pub_game = feed.json()[0]
        play_game_id = pub_game["id"]

        # Verify cookie-authenticated mutation without CSRF header is blocked (403),
        # even when COOKIE_SECURE=true prevents httpx from auto-sending cookies over HTTP.
        csrf_check = client.post(
            f"{api}/games/{play_game_id}/sessions",
            headers={"Cookie": f"dubloop_access_token={token}"},
            json={"impression_id": pub_game["impression_id"]},
        )
        assert csrf_check.status_code == 403, f"Expected 403 CSRF block, got {csrf_check.status_code}"

        sess = client.post(f"{api}/games/{play_game_id}/sessions", headers=headers, json={"impression_id": pub_game["impression_id"]})
        sess.raise_for_status()
        sdata = sess.json()
        session_id = sdata["session_id"]
        content = sdata["content"]
        assert "correct_option_index" not in str(content) and "correct_answer" not in str(content), "Answer leaked!"
        print("[OK] CSRF guard active & session started without leaking answers")

        # 6. Submit an answer and complete
        gtype = content["game_type"]
        if gtype == "multiple_choice":
            ans_res = client.post(f"{api}/sessions/{session_id}/answers", headers=headers, json={"item_id": content["questions"][0]["id"], "answer": 0})
        elif gtype == "true_false":
            ans_res = client.post(f"{api}/sessions/{session_id}/answers", headers=headers, json={"item_id": content["statements"][0]["id"], "answer": True})
        elif gtype == "word_scramble":
            ans_res = client.post(f"{api}/sessions/{session_id}/answers", headers=headers, json={"item_id": content["puzzles"][0]["id"], "answer": "TEST"})
        else:
            ans_res = client.post(f"{api}/sessions/{session_id}/answers", headers=headers, json={"item_id": content["left_items"][0]["id"], "answer": {"right_text": content["right_items"][0]["text"]}})
        ans_res.raise_for_status()

        comp = client.post(f"{api}/sessions/{session_id}/complete", headers=headers, json={"duration_ms": 15000})
        comp.raise_for_status()
        print("[OK] Completed game session; score =", comp.json()["score"])

        # 7. Batch idempotent event ingestion (duplicate event rejected cleanly)
        ev_id = f"smoke-ev-{uuid.uuid4().hex[:12]}"
        batch_payload = {
            "events": [
                {
                    "event_id": ev_id,
                    "event_type": "game_impression",
                    "game_id": play_game_id,
                    "impression_id": pub_game["impression_id"],
                    "occurred_at": datetime.now(UTC).isoformat(),
                },
                {
                    "event_id": ev_id,
                    "event_type": "game_impression",
                    "game_id": play_game_id,
                    "impression_id": pub_game["impression_id"],
                    "occurred_at": datetime.now(UTC).isoformat(),
                },
            ]
        }
        eb = client.post(f"{api}/events/batch", headers=headers, json=batch_payload)
        eb.raise_for_status()
        assert eb.json()["accepted"] == 1 and eb.json()["duplicates"] == 1
        print("[OK] Idempotent event batch verified (1 accepted, 1 duplicate)")

        # 8. Analytics & learning cycle
        ov = client.get(f"{api}/studio/analytics/overview", headers=headers)
        ov.raise_for_status()
        print("[OK] Analytics overview retrieved:", ov.json()["content_metrics"]["published_games"], "published")

        lc = client.post(f"{api}/studio/learning/run", headers=headers, json={"provenance": "real", "force": False})
        lc.raise_for_status()
        print("[OK] Learning cycle executed:", lc.json()["cycle_number"])

        # 9. Verify rejected content cannot be force-published by operator
        evals = client.get(f"{api}/studio/evaluations?decision=REJECTED", headers=headers)
        evals.raise_for_status()
        rejected_list = evals.json()
        if rejected_list and rejected_list[0].get("game_id"):
            rpub = client.post(f"{api}/studio/games/{rejected_list[0]['game_id']}/publish", headers=headers)
            assert rpub.status_code == 409, f"Expected 409 blocking rejected game publish, got {rpub.status_code}"
            print("[OK] Gate enforcement confirmed: rejected game blocked from publishing (409)")

        # Keep mypy/lint quiet
        _ = game_id
        print("\nALL SMOKE CHECKS PASSED.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--email", default=os.getenv("SEED_OPERATOR_EMAIL", "operator@dubloop.dev"))
    parser.add_argument("--password", default=os.getenv("SEED_OPERATOR_PASSWORD", "DubLoopOperator!2026"))
    args = parser.parse_args()
    run_smoke(args.base_url, args.email, args.password)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[SMOKE FAILED] {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
