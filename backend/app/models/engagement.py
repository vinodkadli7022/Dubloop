"""Gameplay sessions, append-only player events, bookmarks, and feed impressions."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, JSONBType, UTCDateTime, new_id, utcnow


class GameSession(Base):
    """Server-authoritative gameplay session preventing client-side score spoofing."""

    __tablename__ = "game_sessions"
    __table_args__ = (
        Index("ix_game_sessions_game_ver_started", "game_version_id", "started_at"),
        Index("ix_game_sessions_user_started", "user_id", "started_at"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    game_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="CASCADE"), nullable=False
    )
    game_version_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("game_versions.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    guest_session_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("guest_sessions.id", ondelete="SET NULL"), nullable=True
    )
    impression_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="in_progress", nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    submitted_answers: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_replay: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class PlayerEvent(Base):
    """Append-only, idempotent engagement event log with strict provenance."""

    __tablename__ = "player_events"
    __table_args__ = (
        UniqueConstraint("event_id", name="uq_player_events_event_id"),
        Index("ix_player_events_version_time", "game_version_id", "occurred_at"),
        Index("ix_player_events_user_session_time", "user_id", "session_id", "occurred_at"),
        Index("ix_player_events_prov_type", "provenance", "event_type", "received_at"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    event_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    guest_session_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("guest_sessions.id", ondelete="SET NULL"), nullable=True
    )
    game_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="CASCADE"), nullable=False, index=True
    )
    game_version_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("game_versions.id", ondelete="CASCADE"), nullable=False
    )
    impression_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False, index=True)
    event_metadata: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    received_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (
        UniqueConstraint("user_id", "game_id", name="uq_bookmarks_user_game"),
        Index("ix_bookmarks_guest_game", "guest_session_id", "game_id"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    guest_session_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("guest_sessions.id", ondelete="CASCADE"), nullable=True
    )
    game_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class RecommendationImpression(Base):
    """Stores feed exposure provenance, ranking breakdown, and reason codes."""

    __tablename__ = "recommendation_impressions"
    __table_args__ = (
        UniqueConstraint("impression_id", name="uq_rec_impressions_impression_id"),
        Index("ix_rec_impressions_game_created", "game_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    impression_id: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    guest_session_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("guest_sessions.id", ondelete="SET NULL"), nullable=True
    )
    game_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="CASCADE"), nullable=False
    )
    game_version_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("game_versions.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    reason_codes: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    is_exploration: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
