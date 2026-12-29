"""Games, immutable game versions, and normalized question records."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import GUID, Base, JSONBType, UTCDateTime, new_id, utcnow


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (
        Index("ix_games_status_published", "status", "published_at"),
        Index("ix_games_category_type", "category", "game_type"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    game_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(24), default="medium", nullable=False, index=True)
    estimated_duration_seconds: Mapped[int] = mapped_column(Integer, default=45, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False, index=True)
    current_version_id: Mapped[str | None] = mapped_column(GUID(), nullable=True)
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    strategy_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("strategies.id", ondelete="SET NULL"), nullable=True
    )
    generation_reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    versions: Mapped[list[GameVersion]] = relationship(
        back_populates="game", cascade="all, delete-orphan"
    )


class GameVersion(Base):
    """Immutable snapshot of generated game content and provenance."""

    __tablename__ = "game_versions"
    __table_args__ = (
        UniqueConstraint("game_id", "version_number", name="uq_game_versions_game_num"),
        Index("ix_game_versions_content_hash", "content_hash"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    game_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), default="1.0", nullable=False)
    content: Mapped[dict] = mapped_column(JSONBType, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_ids: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="fixture", nullable=False)
    model_id: Mapped[str] = mapped_column(String(80), default="fixture-v1", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(48), default="v1.0", nullable=False)
    strategy_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("strategies.id", ondelete="SET NULL"), nullable=True
    )
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    game: Mapped[Game] = relationship(back_populates="versions")
    questions: Mapped[list[Question]] = relationship(
        back_populates="game_version", cascade="all, delete-orphan"
    )


class Question(Base):
    """Normalized question/item rows for analytics, evaluation claims, and server scoring."""

    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("game_version_id", "item_key", name="uq_questions_version_item"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    game_version_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("game_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_key: Mapped[str] = mapped_column(String(64), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list | None] = mapped_column(JSONBType, nullable=True)
    answer_payload: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_ids: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    game_version: Mapped[GameVersion] = relationship(back_populates="questions")
