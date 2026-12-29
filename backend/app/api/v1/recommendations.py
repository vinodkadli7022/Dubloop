"""Personalized game feed endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_guest_session, get_optional_user
from app.db.session import get_db
from app.models import GuestSession, User
from app.schemas.games import GameCardDTO
from app.services.recommendation_service import get_personalized_feed

router = APIRouter(tags=["recommendations"])


@router.get("/feed", response_model=list[GameCardDTO])
def read_feed(
    category: str | None = None,
    limit: int = Query(default=15, ge=1, le=30),
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> list[GameCardDTO]:
    items = get_personalized_feed(
        db,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
        category=category,
        limit=limit,
    )
    return [GameCardDTO(**item) for item in items]
