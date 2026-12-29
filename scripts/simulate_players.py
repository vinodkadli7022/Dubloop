#!/usr/bin/env python3
"""Deterministic synthetic player simulator for validating the DubLoop feedback & bandit loop.

All emitted events are strictly tagged provenance='synthetic'.
They are NEVER presented as real player demand or real-world engagement.
"""

from __future__ import annotations

import argparse
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.db.session import get_session_factory  # noqa: E402
from app.models import Game, GameSession, GuestSession, PlayerEvent  # noqa: E402
from app.services.learning_service import run_learning_cycle  # noqa: E402

PERSONAS = {
    "science_enthusiast": {
        "preferred_categories": {"science", "space", "nature"},
        "preferred_types": {"multiple_choice", "matching"},
        "start_prob": 0.82,
        "complete_prob": 0.86,
        "replay_prob": 0.28,
        "like_prob": 0.52,
    },
    "tech_quick_player": {
        "preferred_categories": {"technology", "science"},
        "preferred_types": {"true_false", "word_scramble"},
        "start_prob": 0.85,
        "complete_prob": 0.88,
        "replay_prob": 0.34,
        "like_prob": 0.56,
    },
    "puzzle_focused": {
        "preferred_categories": {"language", "space", "geography", "nature"},
        "preferred_types": {"word_scramble", "matching"},
        "start_prob": 0.78,
        "complete_prob": 0.82,
        "replay_prob": 0.30,
        "like_prob": 0.45,
    },
    "sports_fan": {
        "preferred_categories": {"sports", "history"},
        "preferred_types": {"multiple_choice", "true_false"},
        "start_prob": 0.76,
        "complete_prob": 0.78,
        "replay_prob": 0.20,
        "like_prob": 0.44,
    },
    "casual_browser": {
        "preferred_categories": {"technology", "history", "sports", "language"},
        "preferred_types": {"true_false"},
        "start_prob": 0.55,
        "complete_prob": 0.62,
        "replay_prob": 0.10,
        "like_prob": 0.22,
    },
}


def simulate(players: int = 100, rounds: int = 10, seed: int = 42, run_learning: bool = True) -> dict:
    rng = random.Random(seed)
    db = get_session_factory()()
    try:
        games = db.scalars(select(Game).where(Game.status == "published")).all()
        if not games:
            print("No published games found. Run scripts/seed_data.py first.")
            return {"events_created": 0}

        persona_names = list(PERSONAS.keys())
        base_time = datetime.now(UTC) - timedelta(days=7)
        events_created = 0
        sessions_created = 0

        for p_idx in range(players):
            p_name = persona_names[p_idx % len(persona_names)]
            profile = PERSONAS[p_name]
            gs_token = f"sim-{seed}-p{p_idx}"
            gs = db.scalar(select(GuestSession).where(GuestSession.session_token == gs_token))
            if not gs:
                gs = GuestSession(
                    session_token=gs_token,
                    preferred_categories=sorted(profile["preferred_categories"]),
                    is_synthetic=True,
                    persona=p_name,
                )
                db.add(gs)
                db.flush()

            for r_idx in range(rounds):
                game = rng.choice(games)
                if not game.current_version_id:
                    continue
                affinity = 1.0
                if game.category in profile["preferred_categories"]:
                    affinity += 0.35
                if game.game_type in profile["preferred_types"]:
                    affinity += 0.25
                else:
                    affinity -= 0.20

                ts = base_time + timedelta(minutes=rng.randint(10, 60 * 24 * 6))
                imp_id = f"sim-imp-{seed}-{p_idx}-{r_idx}"
                sess_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))

                db.add(
                    PlayerEvent(
                        event_id=f"sim-ev-imp-{seed}-{p_idx}-{r_idx}",
                        event_type="game_impression",
                        session_id=sess_id,
                        guest_session_id=gs.id,
                        game_id=game.id,
                        game_version_id=game.current_version_id,
                        impression_id=imp_id,
                        provenance="synthetic",
                        event_metadata={"persona": p_name, "seed": seed},
                        occurred_at=ts,
                    )
                )
                events_created += 1

                if rng.random() > min(0.96, max(0.12, profile["start_prob"] * affinity)):
                    db.add(
                        PlayerEvent(
                            event_id=f"sim-ev-skip-{seed}-{p_idx}-{r_idx}",
                            event_type="game_skipped",
                            session_id=sess_id,
                            guest_session_id=gs.id,
                            game_id=game.id,
                            game_version_id=game.current_version_id,
                            impression_id=imp_id,
                            provenance="synthetic",
                            event_metadata={"persona": p_name, "seed": seed},
                            occurred_at=ts + timedelta(seconds=2),
                        )
                    )
                    events_created += 1
                    continue

                # Started session
                completed = rng.random() < min(0.96, max(0.15, profile["complete_prob"] * affinity))
                duration_ms = rng.randint(22000, 62000)
                total_q = 4
                score = rng.randint(2, total_q) if completed else rng.randint(0, 2)

                db.add(
                    GameSession(
                        id=sess_id,
                        game_id=game.id,
                        game_version_id=game.current_version_id,
                        guest_session_id=gs.id,
                        impression_id=imp_id,
                        status="completed" if completed else "abandoned",
                        score=score,
                        total_questions=total_q,
                        duration_ms=duration_ms,
                        provenance="synthetic",
                        started_at=ts + timedelta(seconds=3),
                        completed_at=(ts + timedelta(milliseconds=3000 + duration_ms)) if completed else None,
                    )
                )
                sessions_created += 1

                db.add(
                    PlayerEvent(
                        event_id=f"sim-ev-start-{seed}-{p_idx}-{r_idx}",
                        event_type="game_started",
                        session_id=sess_id,
                        guest_session_id=gs.id,
                        game_id=game.id,
                        game_version_id=game.current_version_id,
                        impression_id=imp_id,
                        provenance="synthetic",
                        event_metadata={"persona": p_name},
                        occurred_at=ts + timedelta(seconds=3),
                    )
                )
                events_created += 1

                answered_n = total_q if completed else rng.randint(1, 2)
                for a_idx in range(answered_n):
                    db.add(
                        PlayerEvent(
                            event_id=f"sim-ev-ans-{seed}-{p_idx}-{r_idx}-{a_idx}",
                            event_type="question_answered",
                            session_id=sess_id,
                            guest_session_id=gs.id,
                            game_id=game.id,
                            game_version_id=game.current_version_id,
                            impression_id=imp_id,
                            provenance="synthetic",
                            event_metadata={"item_idx": a_idx},
                            occurred_at=ts + timedelta(seconds=8 + a_idx * 7),
                        )
                    )
                    events_created += 1

                if completed:
                    db.add(
                        PlayerEvent(
                            event_id=f"sim-ev-comp-{seed}-{p_idx}-{r_idx}",
                            event_type="game_completed",
                            session_id=sess_id,
                            guest_session_id=gs.id,
                            game_id=game.id,
                            game_version_id=game.current_version_id,
                            impression_id=imp_id,
                            provenance="synthetic",
                            event_metadata={"duration_ms": duration_ms, "score": score, "total_questions": total_q},
                            occurred_at=ts + timedelta(milliseconds=3000 + duration_ms),
                        )
                    )
                    events_created += 1
                    if rng.random() < profile["replay_prob"] * affinity:
                        db.add(
                            PlayerEvent(
                                event_id=f"sim-ev-rep-{seed}-{p_idx}-{r_idx}",
                                event_type="game_replayed",
                                session_id=sess_id,
                                guest_session_id=gs.id,
                                game_id=game.id,
                                game_version_id=game.current_version_id,
                                impression_id=imp_id,
                                provenance="synthetic",
                                occurred_at=ts + timedelta(milliseconds=5000 + duration_ms),
                            )
                        )
                        events_created += 1
                    if rng.random() < profile["like_prob"] * affinity:
                        db.add(
                            PlayerEvent(
                                event_id=f"sim-ev-like-{seed}-{p_idx}-{r_idx}",
                                event_type="game_liked",
                                session_id=sess_id,
                                guest_session_id=gs.id,
                                game_id=game.id,
                                game_version_id=game.current_version_id,
                                impression_id=imp_id,
                                provenance="synthetic",
                                occurred_at=ts + timedelta(milliseconds=4000 + duration_ms),
                            )
                        )
                        events_created += 1
                else:
                    db.add(
                        PlayerEvent(
                            event_id=f"sim-ev-abn-{seed}-{p_idx}-{r_idx}",
                            event_type="game_abandoned",
                            session_id=sess_id,
                            guest_session_id=gs.id,
                            game_id=game.id,
                            game_version_id=game.current_version_id,
                            impression_id=imp_id,
                            provenance="synthetic",
                            occurred_at=ts + timedelta(seconds=22),
                        )
                    )
                    events_created += 1

        db.commit()
        cycle_info = None
        if run_learning:
            cycle = run_learning_cycle(db, provenance="synthetic", force=True)
            cycle_info = {
                "cycle_number": cycle.cycle_number,
                "before_weights": cycle.before_weights,
                "after_weights": cycle.after_weights,
                "rationale": cycle.rationale,
            }
        print(
            f"[SYNTHETIC SIMULATION] players={players} rounds={rounds} seed={seed} "
            f"sessions={sessions_created} events={events_created}"
        )
        if cycle_info:
            print(f"Learning cycle #{cycle_info['cycle_number']} updated weights:")
            for k in cycle_info["after_weights"]:
                print(f"  {k}: {cycle_info['before_weights'].get(k):.4f} -> {cycle_info['after_weights'][k]:.4f}")
        return {"events_created": events_created, "sessions_created": sessions_created, "learning_cycle": cycle_info}
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulate deterministic synthetic players for DubLoop.")
    parser.add_argument("--players", type=int, default=100)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-learning", action="store_true")
    args = parser.parse_args()
    simulate(players=args.players, rounds=args.rounds, seed=args.seed, run_learning=not args.no_learning)


if __name__ == "__main__":
    main()
