"""Player game catalog, detail, server-scored gameplay sessions, and bookmarks."""

from __future__ import annotations

import math

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_guest_session, get_optional_user, require_operator
from app.db.session import get_db
from app.models import GuestSession, User
from app.schemas.common import PageMeta, PaginatedResponse
from app.schemas.games import (
    CompleteSessionRequest,
    CompleteSessionResponse,
    GameCardDTO,
    GameDetailDTO,
    StartSessionRequest,
    StartSessionResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)
from app.services.game_service import (
    complete_game_session,
    get_game_detail,
    list_games,
    start_game_session,
    submit_session_answer,
    toggle_bookmark,
)

router = APIRouter(tags=["games"])


@router.get("/games", response_model=PaginatedResponse[GameCardDTO])
def browse_games(
    category: str | None = None,
    difficulty: str | None = None,
    game_type: str | None = None,
    search: str | None = None,
    max_duration: int | None = Query(default=None, ge=15, le=600),
    sort: str = Query(default="newest", pattern="^(newest|quality|duration)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> PaginatedResponse[GameCardDTO]:
    items, total = list_games(
        db,
        status="published",  # Unpublished games MUST never appear in the public catalog!
        category=category,
        difficulty=difficulty,
        game_type=game_type,
        search=search,
        max_duration=max_duration,
        sort=sort,
        page=page,
        page_size=page_size,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
    )
    return PaginatedResponse(
        items=[GameCardDTO(**item) for item in items],
        meta=PageMeta(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=max(1, math.ceil(total / page_size)),
        ),
    )


@router.get("/games/{game_id}", response_model=GameDetailDTO)
def game_detail(
    game_id: str,
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> GameDetailDTO:
    data = get_game_detail(
        db,
        game_id,
        include_answers=False,  # Correct answers NEVER sent before answer submission!
        allow_unpublished=False,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
    )
    return GameDetailDTO(**data)


@router.get("/studio/games", response_model=PaginatedResponse[GameCardDTO])
def studio_list_all_games(
    status: str = Query(default="all", pattern="^(all|published|draft|needs_review|rejected|archived)$"),
    category: str | None = None,
    game_type: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> PaginatedResponse[GameCardDTO]:
    items, total = list_games(
        db,
        status=status,
        category=category,
        game_type=game_type,
        search=search,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[GameCardDTO(**item) for item in items],
        meta=PageMeta(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=max(1, math.ceil(total / page_size)),
        ),
    )


@router.get("/studio/games/{game_id}/preview", response_model=GameDetailDTO)
def studio_preview_game(
    game_id: str,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> GameDetailDTO:
    data = get_game_detail(db, game_id, include_answers=True, allow_unpublished=True)
    return GameDetailDTO(**data)


@router.post("/games/{game_id}/sessions", response_model=StartSessionResponse, status_code=201)
def start_session(
    game_id: str,
    payload: StartSessionRequest,
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> StartSessionResponse:
    data = start_game_session(
        db,
        game_id,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
        impression_id=payload.impression_id,
        is_replay=payload.is_replay,
        provenance="real",
    )
    return StartSessionResponse(**data)


@router.post("/sessions/{session_id}/answers", response_model=SubmitAnswerResponse)
def submit_answer(
    session_id: str,
    payload: SubmitAnswerRequest,
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> SubmitAnswerResponse:
    data = submit_session_answer(
        db,
        session_id,
        item_id=payload.item_id,
        answer=payload.answer,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
    )
    return SubmitAnswerResponse(**data)


@router.post("/sessions/{session_id}/complete", response_model=CompleteSessionResponse)
def complete_session(
    session_id: str,
    payload: CompleteSessionRequest,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> CompleteSessionResponse:
    data = complete_game_session(
        db,
        session_id,
        duration_ms=payload.duration_ms,
        user_id=user.id if user else None,
    )
    return CompleteSessionResponse(**data)


@router.post("/games/{game_id}/bookmark")
def add_bookmark(
    game_id: str,
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> dict:
    return toggle_bookmark(
        db,
        game_id,
        add=True,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
    )


@router.delete("/games/{game_id}/bookmark")
def remove_bookmark(
    game_id: str,
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> dict:
    return toggle_bookmark(
        db,
        game_id,
        add=False,
        user_id=user.id if user else None,
        guest_session_id=guest.id if guest else None,
    )
