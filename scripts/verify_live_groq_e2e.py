#!/usr/bin/env python3
"""Verify live trend ingestion + live Groq generation across ALL 4 game types end-to-end.

Requires GROQ_API_KEY in backend/.env or environment. Never logs or prints the key.
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.session import get_session_factory  # noqa: E402
from app.models import EvidenceSource, Topic  # noqa: E402
from app.services.analytics_service import get_overview_analytics  # noqa: E402
from app.services.game_service import (  # noqa: E402
    complete_game_session,
    start_game_session,
    submit_session_answer,
)
from app.services.generation_service import (  # noqa: E402
    create_generation_job,
    execute_generation_job,
)
from app.services.learning_service import run_learning_cycle  # noqa: E402
from app.services.trend_service import ingest_trends  # noqa: E402


def main() -> None:
    settings = get_settings()
    if settings.resolved_llm_provider != "groq":
        raise SystemExit(
            f"Expected groq provider, got {settings.resolved_llm_provider}. Check backend/.env."
        )
    print(f"Live provider confirmed: {settings.resolved_llm_provider} ({settings.groq_model})")

    db = get_session_factory()()
    try:
        # 1. Live public trend ingestion (HN + Wikimedia + fixtures)
        ing = asyncio.run(ingest_trends(db, include_live=True))
        print("[1] Trend ingest:", ing)

        # Pick 4 rich real/curated topics (prefer non-fixture Wikimedia/HN with substantial evidence excerpts)
        candidates = db.scalars(
            select(Topic)
            .where(~Topic.title.ilike("Smoke Test%"))
            .order_by(Topic.is_fixture.asc(), Topic.trend_score.desc())
            .limit(30)
        ).all()
        rich_topics: list[Topic] = []
        for t in candidates:
            evs = db.scalars(select(EvidenceSource).where(EvidenceSource.topic_id == t.id)).all()
            if any(len((e.excerpt or "").strip()) >= 120 for e in evs):
                rich_topics.append(t)
        if len(rich_topics) < 4:
            rich_topics = candidates[:4]

        game_types = ["multiple_choice", "true_false", "word_scramble", "matching"]
        published_ids: list[str] = []

        for idx, gtype in enumerate(game_types):
            topic = rich_topics[idx % len(rich_topics)]
            job = create_generation_job(
                db,
                params={
                    "topic_id": topic.id,
                    "game_type": gtype,
                    "difficulty": "medium",
                    "question_count": 3,
                    "max_attempts": 2,
                },
            )
            finished = execute_generation_job(db, job.id)
            print(
                f"[2:{gtype}] topic='{topic.title[:50]}' (fixture_topic={topic.is_fixture}) | "
                f"provider={finished.provider} model={finished.model_id} is_fixture={finished.is_fixture} | "
                f"status={finished.status} attempts={finished.attempt_count} decision={finished.final_decision} | "
                f"in={finished.total_input_tokens} out={finished.total_output_tokens} "
                f"cost=${finished.estimated_cost_usd} ms={finished.duration_ms}"
            )
            if finished.error_message:
                print(f"   error={finished.error_category}: {finished.error_message}")
            if finished.final_decision == "PUBLISHED" and finished.game_id:
                published_ids.append(finished.game_id)

        # 3. Play & complete one freshly generated Groq game if published
        if published_ids:
            gid = published_ids[0]
            sess = start_game_session(db, gid, provenance="real")
            content = sess["content"]
            gt = content["game_type"]
            if gt == "multiple_choice":
                item = content["questions"][0]
                submit_session_answer(db, sess["session_id"], item_id=item["id"], answer=0)
            elif gt == "true_false":
                item = content["statements"][0]
                submit_session_answer(db, sess["session_id"], item_id=item["id"], answer=True)
            elif gt == "word_scramble":
                item = content["puzzles"][0]
                submit_session_answer(db, sess["session_id"], item_id=item["id"], answer="TEST")
            else:
                item = content["left_items"][0]
                submit_session_answer(
                    db,
                    sess["session_id"],
                    item_id=item["id"],
                    answer={"right_text": content["right_items"][0]["text"]},
                )
            comp = complete_game_session(db, sess["session_id"], duration_ms=14500)
            print(f"[3] Played live Groq game {gid} ({gt}): score={comp['score']}/{comp['total_questions']}")

        ov = get_overview_analytics(db, provenance="real", days=30)
        print("[4] Real overview:", ov["content_metrics"], ov["engagement_metrics"])
        lc = run_learning_cycle(db, provenance="real", force=False)
        print(f"[5] Real learning cycle #{lc.cycle_number}: events={lc.events_processed}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
