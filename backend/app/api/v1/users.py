"""User profile, preferences, history, leaderboard, and account deletion."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_optional_guest_session, get_optional_user, require_user
from app.db.session import get_db
from app.models import GameSession, GuestSession, User, UserPreference
from app.schemas.auth import UserPreferenceDTO, UserProfileSummary
from app.schemas.common import MessageResponse
from app.services.game_service import build_profile_summary

router = APIRouter(tags=["users"])


@router.get("/users/me/history", response_model=UserProfileSummary)
def my_history(
    user: User | None = Depends(get_optional_user),
    guest: GuestSession | None = Depends(get_optional_guest_session),
    db: Session = Depends(get_db),
) -> UserProfileSummary:
    summary = build_profile_summary(
        db, user=user, guest_session_id=guest.id if guest else None
    )
    return UserProfileSummary(**summary)


@router.put("/users/me/preferences", response_model=UserPreferenceDTO)
def update_preferences(
    payload: UserPreferenceDTO,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
) -> UserPreferenceDTO:
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if not pref:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    pref.preferred_categories = payload.preferred_categories
    pref.preferred_difficulty = payload.preferred_difficulty
    pref.preferred_game_types = payload.preferred_game_types
    pref.sound_enabled = payload.sound_enabled
    pref.reduced_motion = payload.reduced_motion
    db.commit()
    return payload


@router.delete("/users/me", response_model=MessageResponse)
def delete_my_account(
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    # Soft-anonymize PII while preserving aggregate analytical integrity
    user.is_active = False
    user.is_deleted = True
    user.email = f"deleted-{user.id}@anonymized.local"
    user.display_name = "Deleted Player"
    db.commit()
    return MessageResponse(message="Account deleted and personal identifiers anonymized.")


@router.get("/leaderboard")
def get_leaderboard(
    provenance: str = Query("all", pattern="^(real|synthetic|all)$"),
    db: Session = Depends(get_db),
) -> dict:
    clauses = [GameSession.status == "completed", GameSession.user_id.is_not(None)]
    if provenance in {"real", "synthetic"}:
        clauses.append(GameSession.provenance == provenance)
    rows = db.execute(
        select(
            GameSession.user_id,
            func.count(GameSession.id).label("games_completed"),
            func.sum(GameSession.score).label("total_score"),
            func.sum(GameSession.total_questions).label("total_questions"),
        )
        .where(*clauses)
        .group_by(GameSession.user_id)
        .order_by(func.sum(GameSession.score).desc())
        .limit(20)
    ).all()

    user_ids = [r[0] for r in rows if r[0]]
    users_map = {
        u.id: u for u in db.scalars(select(User).where(User.id.in_(user_ids))).all()
    } if user_ids else {}

    entries = []
    for idx, (uid, comp, score_sum, q_sum) in enumerate(rows, start=1):
        u = users_map.get(uid)
        acc = round((int(score_sum or 0) / max(1, int(q_sum or 0))) * 100.0, 1)
        entries.append(
            {
                "rank": idx,
                "display_name": u.display_name if u else "Player",
                "games_completed": int(comp or 0),
                "total_score": int(score_sum or 0),
                "accuracy_pct": acc,
            }
        )
    return {"provenance": provenance, "entries": entries}
