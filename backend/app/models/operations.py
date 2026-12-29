"""Operational audit logs, daily metric rollups, and distributed job locks."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, JSONBType, UTCDateTime, new_id, utcnow


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_action_created", "action", "created_at"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    actor_user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(48), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class DailyMetric(Base):
    __tablename__ = "daily_metrics"
    __table_args__ = (
        UniqueConstraint(
            "metric_date", "provenance", "dimension", "dimension_value",
            name="uq_daily_metrics_key",
        ),
        Index("ix_daily_metrics_date_prov", "metric_date", "provenance"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False)
    dimension: Mapped[str] = mapped_column(String(32), default="overall", nullable=False)
    dimension_value: Mapped[str] = mapped_column(String(64), default="all", nullable=False)
    impressions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    starts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skips: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    abandons: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    replays: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    likes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dislikes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_duration_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class DistributedLock(Base):
    """DB-backed fallback lock ensuring learning cycles cannot overlap without Redis."""

    __tablename__ = "distributed_locks"

    lock_name: Mapped[str] = mapped_column(String(96), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False)
    note: Mapped[str] = mapped_column(Text, default="", nullable=False)
