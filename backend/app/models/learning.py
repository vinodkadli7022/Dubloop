"""Generation strategies, bandit stats, learning cycles, snapshots, and experiments."""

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
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, JSONBType, UTCDateTime, new_id, utcnow


class Strategy(Base):
    __tablename__ = "strategies"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(48), default="v1.0", nullable=False)
    game_type: Mapped[str] = mapped_column(String(32), default="multiple_choice", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    target_question_count: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    topic_selection_mode: Mapped[str] = mapped_column(String(48), default="trending", nullable=False)
    constraints: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    current_weight: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    previous_weight: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    human_override_weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class StrategyStatistic(Base):
    """Per-provenance bandit posterior and reward aggregates for a strategy."""

    __tablename__ = "strategy_statistics"
    __table_args__ = (
        UniqueConstraint("strategy_id", "provenance", name="uq_strategy_stats_strat_prov"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    strategy_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False)
    exposures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    observations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reward_sum: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    mean_reward: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    # Conservative Beta prior parameters for Thompson Sampling on normalized [0, 1] rewards.
    alpha_prior: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    beta_prior: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    selection_probability: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    avg_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    last_updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class LearningCycle(Base):
    __tablename__ = "learning_cycles"
    __table_args__ = (Index("ix_learning_cycles_prov_started", "provenance", "started_at"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False)
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="RUNNING", nullable=False)
    algorithm: Mapped[str] = mapped_column(String(48), default="thompson_sampling", nullable=False)
    exploration_rate: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    events_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_event_received_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    before_weights: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    after_weights: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    category_trends: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    guardrails_triggered: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    rolled_back_from_id: Mapped[str | None] = mapped_column(GUID(), nullable=True)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class StrategySnapshot(Base):
    __tablename__ = "strategy_snapshots"
    __table_args__ = (Index("ix_strategy_snapshots_cycle", "learning_cycle_id"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    learning_cycle_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("learning_cycles.id", ondelete="CASCADE"), nullable=False
    )
    strategy_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("strategies.id", ondelete="CASCADE"), nullable=False
    )
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False)
    previous_weight: Mapped[float] = mapped_column(Float, nullable=False)
    new_weight: Mapped[float] = mapped_column(Float, nullable=False)
    mean_reward: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    posterior_mean: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    observations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    hypothesis: Mapped[str] = mapped_column(Text, default="", nullable=False)
    experiment_type: Mapped[str] = mapped_column(
        String(24), default="online", nullable=False
    )  # offline | online
    status: Mapped[str] = mapped_column(String(24), default="draft", nullable=False, index=True)
    primary_metric: Mapped[str] = mapped_column(
        String(64), default="completion_rate", nullable=False
    )
    secondary_metrics: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    guardrail_metrics: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    control_config: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    treatment_config: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    traffic_split: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    min_sample_size: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    results: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    provenance: Mapped[str] = mapped_column(String(16), default="real", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)


class ExperimentAssignment(Base):
    __tablename__ = "experiment_assignments"
    __table_args__ = (
        UniqueConstraint(
            "experiment_id", "participant_key", name="uq_exp_assign_exp_participant"
        ),
        Index("ix_exp_assign_exp_variant", "experiment_id", "variant"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    experiment_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False
    )
    participant_key: Mapped[str] = mapped_column(String(128), nullable=False)
    variant: Mapped[str] = mapped_column(String(24), nullable=False)  # control | treatment
    assigned_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)
