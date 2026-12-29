#!/usr/bin/env python3
"""Generate a balanced catalog of real Groq-powered games through DubLoop's full pipeline.

Uses existing evidence retrieval, 6-stage evaluation gates, duplicate prevention, and
rate-limit-aware pacing. Requires GROQ_API_KEY and DATABASE_URL (e.g., Neon PostgreSQL).
Never logs API keys or database credentials.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.session import get_session_factory  # noqa: E402
from app.models import EvidenceSource, Game, Topic  # noqa: E402
from app.services.generation_service import create_generation_job, execute_generation_job  # noqa: E402
from app.services.trend_service import ingest_trends  # noqa: E402

GAME_TYPES = ["multiple_choice", "true_false", "word_scramble", "matching"]
DIFFICULTIES = ["easy", "medium", "hard"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate evaluated Groq games into the configured database.")
    parser.add_argument("--target", type=int, default=25, help="Target number of newly published games (default: 25)")
    parser.add_argument("--delay-seconds", type=float, default=6.0, help="Pause between jobs to respect Groq TPM limits")
    parser.add_argument("--max-attempts", type=int, default=2, help="Max generation attempts per job (1-3)")
    args = parser.parse_args()

    settings = get_settings()
    if settings.resolved_llm_provider != "groq":
        raise SystemExit(
            f"Expected active Groq provider, got '{settings.resolved_llm_provider}'. Set LLM_PROVIDER=groq and GROQ_API_KEY."
        )

    db = get_session_factory()()
    try:
        print(f"[catalog] Ingesting permitted trend sources (model={settings.groq_model})...")
        ing = asyncio.run(ingest_trends(db, include_live=True))
        print(f"[catalog] Trends ready: {ing}")

        topics = db.scalars(
            select(Topic).order_by(Topic.is_fixture.asc(), Topic.trend_score.desc()).limit(60)
        ).all()
        eligible = []
        for t in topics:
            evs = db.scalars(select(EvidenceSource).where(EvidenceSource.topic_id == t.id)).all()
            if any(len((e.excerpt or "").strip()) >= 80 for e in evs):
                eligible.append(t)
        if not eligible:
            raise SystemExit("No topics with sufficient evidence excerpts found.")

        existing_pairs = {
            (r[0], r[1])
            for r in db.execute(
                select(Game.topic_id, Game.game_type).where(Game.is_fixture.is_(False))
            ).all()
        }

        published = 0
        held_or_rejected = 0
        failed = 0
        idx = 0

        while published < args.target and idx < len(eligible) * len(GAME_TYPES):
            topic = eligible[idx % len(eligible)]
            gtype = GAME_TYPES[idx % len(GAME_TYPES)]
            diff = DIFFICULTIES[idx % len(DIFFICULTIES)]
            idx += 1

            if (topic.id, gtype) in existing_pairs:
                continue
            existing_pairs.add((topic.id, gtype))

            job = create_generation_job(
                db,
                params={
                    "topic_id": topic.id,
                    "game_type": gtype,
                    "difficulty": diff,
                    "question_count": 3 if gtype == "word_scramble" else 4,
                    "max_attempts": max(1, min(3, args.max_attempts)),
                },
            )
            res = execute_generation_job(db, job.id)
            if res.final_decision == "PUBLISHED":
                published += 1
            elif res.status == "FAILED":
                failed += 1
            else:
                held_or_rejected += 1

            print(
                f"[{published}/{args.target} pub] {gtype:15s} | {topic.category:10s} | "
                f"{res.final_decision or res.status:21s} | attempts={res.attempt_count} | "
                f"ms={res.duration_ms} | '{topic.title[:40]}'"
            )
            if args.delay_seconds > 0 and published < args.target:
                time.sleep(args.delay_seconds)

        print(
            f"[catalog] Done: published={published}, held_or_rejected={held_or_rejected}, failed={failed}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
