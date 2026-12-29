"""Trend sources, observations, clustered topics, snapshots, and evidence records."""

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


class TrendSource(Base):
    __tablename__ = "trend_sources"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # rss, hn, wikimedia, fixture, manual
    base_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    quality_weight: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_ingested_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    config: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (Index("ix_topics_category_score", "category", "trend_score"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    category: Mapped[str] = mapped_column(String(48), default="general", nullable=False, index=True)
    keywords: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    language: Mapped[str] = mapped_column(String(12), default="en", nullable=False)
    trend_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    score_components: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    independent_source_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    observation_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    growth_indicator: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    observations: Mapped[list[TrendObservation]] = relationship(back_populates="topic")
    snapshots: Mapped[list[TrendSnapshot]] = relationship(
        back_populates="topic", cascade="all, delete-orphan"
    )
    evidence_sources: Mapped[list[EvidenceSource]] = relationship(back_populates="topic")


class TrendObservation(Base):
    __tablename__ = "trend_observations"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_trend_obs_source_external"),
        Index("ix_trend_obs_topic_observed", "topic_id", "observed_at"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    source_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("trend_sources.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(320), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    category: Mapped[str] = mapped_column(String(48), default="general", nullable=False)
    language: Mapped[str] = mapped_column(String(12), default="en", nullable=False)
    source_metrics: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    extra_metadata: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, index=True)
    ingested_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    topic: Mapped[Topic | None] = relationship(back_populates="observations")


class TrendSnapshot(Base):
    __tablename__ = "trend_snapshots"
    __table_args__ = (Index("ix_trend_snapshots_topic_time", "topic_id", "captured_at"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    topic_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    trend_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_components: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    observation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    independent_source_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    topic: Mapped[Topic] = relationship(back_populates="snapshots")


class EvidenceSource(Base):
    __tablename__ = "evidence_sources"
    __table_args__ = (Index("ix_evidence_topic_hash", "topic_id", "content_hash"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    title: Mapped[str] = mapped_column(String(320), nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_metadata: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    topic: Mapped[Topic | None] = relationship(back_populates="evidence_sources")
