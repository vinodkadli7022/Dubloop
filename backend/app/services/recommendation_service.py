"""Recommendation feed service with Redis cache-aside, impression logging, and reason codes."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.learning.ranking import CandidateGame, rank_games
from app.core.cache import cache_get, cache_set
from app.core.config import get_settings
from app.models import (
    Bookmark,
    Game,
    GameSession,
    GameVersion,
    PlayerEvent,
    RecommendationImpression,
    Topic,
    UserPreference,
)


def get_personalized_feed(
    db: Session,
    *,
    user_id: str | None = None,
    guest_session_id: str | None = None,
    category: str | None = None,
    limit: int = 20,
    seed: str | None = None,
) -> list[dict]:
    settings = get_settings()
    cache_key = f"feed:{user_id or guest_session_id or 'anon'}:{category or 'all'}:{limit}"
    if seed is None:
        cached = cache_get(cache_key)
        if cached is not None:
            # Generate fresh unique impression IDs per eligible exposure even on cached rank order
            for item in cached:
                item["impression_id"] = f"imp-{uuid.uuid4().hex[:16]}"
            return cached

    stmt = select(Game).where(Game.status == "published", Game.is_archived.is_(False))
    if category:
        stmt = stmt.where(Game.category == category.lower())
    games = db.scalars(stmt.limit(100)).all()
    if not games:
        return []

    gids = [g.id for g in games]
    topic_map = {
        t.id: t
        for t in db.scalars(select(Topic).where(Topic.id.in_([g.topic_id for g in games if g.topic_id]))).all()
    }
    ver_map = {
        v.id: v
        for v in db.scalars(
            select(GameVersion).where(
                GameVersion.id.in_([g.current_version_id for g in games if g.current_version_id])
            )
        ).all()
    }

    # Aggregate engagement counts per game (real events preferred; includes all only as neutral fallback count label)
    imp_counts = dict(
        db.execute(
            select(PlayerEvent.game_id, func.count(PlayerEvent.id))
            .where(PlayerEvent.game_id.in_(gids), PlayerEvent.event_type == "game_impression")
            .group_by(PlayerEvent.game_id)
        ).all()
    )
    comp_counts = dict(
        db.execute(
            select(PlayerEvent.game_id, func.count(PlayerEvent.id))
            .where(PlayerEvent.game_id.in_(gids), PlayerEvent.event_type == "game_completed")
            .group_by(PlayerEvent.game_id)
        ).all()
    )
    skip_counts = dict(
        db.execute(
            select(PlayerEvent.game_id, func.count(PlayerEvent.id))
            .where(PlayerEvent.game_id.in_(gids), PlayerEvent.event_type == "game_skipped")
            .group_by(PlayerEvent.game_id)
        ).all()
    )
    like_counts = dict(
        db.execute(
            select(PlayerEvent.game_id, func.count(PlayerEvent.id))
            .where(PlayerEvent.game_id.in_(gids), PlayerEvent.event_type == "game_liked")
            .group_by(PlayerEvent.game_id)
        ).all()
    )

    # Personal preferences and completed history
    prefs: list[str] = []
    completed_by_user: set[str] = set()
    cat_skips: dict[str, int] = {}
    history_count = 0
    bm_ids: set[str] = set()

    if user_id:
        pref_row = db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
        if pref_row:
            prefs = list(pref_row.preferred_categories or [])
        completed_by_user = set(
            db.scalars(
                select(GameSession.game_id).where(
                    GameSession.user_id == user_id, GameSession.status == "completed"
                )
            ).all()
        )
        history_count = int(
            db.scalar(select(func.count(GameSession.id)).where(GameSession.user_id == user_id)) or 0
        )
        bm_ids = set(
            db.scalars(select(Bookmark.game_id).where(Bookmark.user_id == user_id)).all()
        )
    elif guest_session_id:
        completed_by_user = set(
            db.scalars(
                select(GameSession.game_id).where(
                    GameSession.guest_session_id == guest_session_id,
                    GameSession.status == "completed",
                )
            ).all()
        )
        history_count = int(
            db.scalar(
                select(func.count(GameSession.id)).where(
                    GameSession.guest_session_id == guest_session_id
                )
            )
            or 0
        )
        bm_ids = set(
            db.scalars(
                select(Bookmark.game_id).where(Bookmark.guest_session_id == guest_session_id)
            ).all()
        )

    candidates: list[CandidateGame] = []
    game_by_id = {g.id: g for g in games}
    for g in games:
        t = topic_map.get(g.topic_id or "")
        candidates.append(
            CandidateGame(
                game_id=g.id,
                version_id=g.current_version_id or "",
                title=g.title,
                category=g.category,
                game_type=g.game_type,
                difficulty=g.difficulty,
                quality_score=float(g.quality_score or 80.0),
                trend_score=float(t.trend_score if t else 55.0),
                published_at=g.published_at,
                impressions=int(imp_counts.get(g.id, 0)),
                completions=int(comp_counts.get(g.id, 0)),
                skips=int(skip_counts.get(g.id, 0)),
                likes=int(like_counts.get(g.id, 0)),
                is_completed_by_user=g.id in completed_by_user,
            )
        )

    ranked = rank_games(
        candidates,
        preferred_categories=prefs,
        category_skip_counts=cat_skips,
        total_user_history=history_count,
        exploration_fraction=0.15,
        seed=seed or (user_id or guest_session_id or "feed"),
    )[:limit]

    result: list[dict] = []
    for pos, r in enumerate(ranked):
        g = game_by_id[r.candidate.game_id]
        t = topic_map.get(g.topic_id or "")
        gv_obj = ver_map.get(g.current_version_id or "")
        imp_id = f"imp-{uuid.uuid4().hex[:16]}"
        # Store recommendation explanation trace (not counted as a player_event impression until client reports >=60% visibility!)
        db.add(
            RecommendationImpression(
                impression_id=imp_id,
                user_id=user_id,
                guest_session_id=guest_session_id,
                game_id=g.id,
                game_version_id=g.current_version_id or "",
                position=pos,
                score=r.score,
                score_breakdown=r.breakdown,
                reason_codes=r.reasons,
                is_exploration=r.is_exploration,
                provenance="real",
            )
        )
        result.append(
            {
                "id": g.id,
                "slug": g.slug,
                "title": g.title,
                "description": g.description,
                "game_type": g.game_type,
                "category": g.category,
                "difficulty": g.difficulty,
                "estimated_duration_seconds": g.estimated_duration_seconds,
                "status": g.status,
                "quality_score": g.quality_score,
                "is_fixture": g.is_fixture,
                "provider": gv_obj.provider if gv_obj else ("fixture" if g.is_fixture else "manual"),
                "model_id": gv_obj.model_id if gv_obj else None,
                "version_id": g.current_version_id,
                "version_number": gv_obj.version_number if gv_obj else 1,
                "published_at": g.published_at.isoformat() if g.published_at else None,
                "created_at": g.created_at.isoformat(),
                "is_bookmarked": g.id in bm_ids,
                "plays_count": r.candidate.completions,
                "completion_rate": round(
                    r.candidate.completions / max(1, r.candidate.impressions), 3
                )
                if r.candidate.impressions
                else 0.0,
                "impression_id": imp_id,
                "recommendation_score": r.score,
                "recommendation_reasons": r.reasons,
                "score_breakdown": r.breakdown,
                "topic_title": t.title if t else None,
            }
        )

    db.commit()
    if seed is None:
        cache_set(cache_key, result, ttl_seconds=settings.feed_cache_ttl_seconds)
    return result
