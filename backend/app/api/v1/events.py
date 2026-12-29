"""Batch player event ingestion endpoint with idempotency and rate limiting."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_guest_session, get_optional_user
from app.core.config import get_settings
from app.core.rate_limit import check_rate_limit
from app.db.session import get_db
from app.models import GuestSession, User
from app.schemas.studio import PlayerEventBatchRequest, PlayerEventBatchResponse
from app.services.event_service import ingest_event_batch, resolve_or_create_guest

router = APIRouter(prefix="/events", tags=["events"])


@router.post("/batch", response_model=PlayerEventBatchResponse)
def ingest_events(
    payload: PlayerEventBatchRequest,
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> PlayerEventBatchResponse:
    settings = get_settings()
    rl_key = f"events:{user.id if user else (guest.id if guest else 'anon')}"
    check_rate_limit(rl_key, limit=settings.rate_limit_events_per_minute)

    active_guest = guest
    if active_guest is None and payload.guest_session_token:
        active_guest = resolve_or_create_guest(db, payload.guest_session_token)

    result = ingest_event_batch(
        db,
        payload.events,
        user_id=user.id if user else None,
        guest_session_id=active_guest.id if active_guest else None,
        provenance="real",  # Public API strictly records provenance='real' (never synthetic spoofing).
    )
    return PlayerEventBatchResponse(**result)
