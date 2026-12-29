"""Append-only, idempotent player event ingestion with strict provenance separation."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.metrics import metrics
from app.models import Game, GuestSession, PlayerEvent
from app.schemas.studio import PlayerEventIn


def ingest_event_batch(
    db: Session,
    events: list[PlayerEventIn],
    *,
    user_id: str | None = None,
    guest_session_id: str | None = None,
    provenance: str = "real",
) -> dict:
    accepted = 0
    duplicates = 0
    rejected = 0
    errors: list[str] = []

    game_cache: dict[str, Game | None] = {}
    seen_in_batch: set[str] = set()
    for ev in events:
        # Idempotency check both within the same batch and against durable DB storage
        if ev.event_id in seen_in_batch or db.scalar(select(PlayerEvent.id).where(PlayerEvent.event_id == ev.event_id)):
            duplicates += 1
            continue
        seen_in_batch.add(ev.event_id)

        if ev.game_id not in game_cache:
            game_cache[ev.game_id] = db.get(Game, ev.game_id)
        game = game_cache[ev.game_id]
        if not game or not game.current_version_id:
            rejected += 1
            errors.append(f"{ev.event_id}: game not found")
            continue

        # Never accept arbitrary client events for unpublished games in real provenance
        if provenance == "real" and game.status != "published":
            rejected += 1
            errors.append(f"{ev.event_id}: game is not published")
            continue

        version_id = ev.game_version_id or game.current_version_id
        # Strip any attempted PII keys from free-form metadata
        safe_meta = {
            k: v
            for k, v in (ev.metadata or {}).items()
            if k.lower() not in {"ip", "ip_address", "email", "password", "token", "authorization"}
        }
        db.add(
            PlayerEvent(
                event_id=ev.event_id,
                event_type=ev.event_type,
                session_id=ev.session_id,
                user_id=user_id,  # Server-derived identity only!
                guest_session_id=guest_session_id,
                game_id=game.id,
                game_version_id=version_id,
                impression_id=ev.impression_id,
                provenance=provenance,
                event_metadata=safe_meta,
                occurred_at=ev.occurred_at,
            )
        )
        accepted += 1

    if accepted:
        db.commit()
        metrics.record_events(provenance, accepted)

    return {
        "accepted": accepted,
        "duplicates": duplicates,
        "rejected": rejected,
        "errors": errors[:10],
    }


def resolve_or_create_guest(db: Session, session_token: str | None) -> GuestSession | None:
    if not session_token:
        return None
    gs = db.scalar(select(GuestSession).where(GuestSession.session_token == session_token))
    return gs
