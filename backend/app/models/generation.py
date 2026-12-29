"""Generation jobs, LLM attempts, evaluation runs, and per-check verdicts."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import GUID, Base, JSONBType, UTCDateTime, new_id, utcnow


class GenerationJob(Base):
    __tablename__ = "generation_jobs"
    __table_args__ = (
        Index("ix_generation_jobs_status_created", "status", "created_at"),
        Index("ix_generation_jobs_idempotency", "idempotency_key"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    topic_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    strategy_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("strategies.id", ondelete="SET NULL"), nullable=True
    )
    game_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="SET NULL"), nullable=True
    )
    game_version_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("game_versions.id", ondelete="SET NULL"), nullable=True
    )
    requested_by_user_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(24), default="QUEUED", nullable=False, index=True)
    stage: Mapped[str] = mapped_column(String(48), default="Queued", nullable=False)
    timeline: Mapped[list[dict]] = mapped_column(JSONBType, default=list, nullable=False)
    params: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    model_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    total_input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    final_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    error_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    attempts: Mapped[list[GenerationAttempt]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )
    evaluations: Mapped[list[EvaluationRun]] = relationship(back_populates="generation_job")


class GenerationAttempt(Base):
    __tablename__ = "generation_attempts"
    __table_args__ = (Index("ix_gen_attempts_job_num", "job_id", "attempt_number"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(48), nullable=False)  # concept, generation, repair
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model_id: Mapped[str] = mapped_column(String(80), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(48), nullable=False)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_output: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    feedback_applied: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="succeeded", nullable=False)
    error_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    job: Mapped[GenerationJob] = relationship(back_populates="attempts")


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    __table_args__ = (
        Index("ix_eval_runs_game_version", "game_version_id", "created_at"),
        Index("ix_eval_runs_decision", "decision"),
    )

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    game_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("games.id", ondelete="SET NULL"), nullable=True
    )
    game_version_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("game_versions.id", ondelete="SET NULL"), nullable=True
    )
    generation_job_id: Mapped[str | None] = mapped_column(
        GUID(), ForeignKey("generation_jobs.id", ondelete="SET NULL"), nullable=True
    )
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rule_version: Mapped[str] = mapped_column(String(32), default="eval-rules-v1.0", nullable=False)
    evaluated_content: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    evidence_refs: Mapped[list[dict]] = mapped_column(JSONBType, default=list, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    dimension_scores: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    applied_weights: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    hard_gates_passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    decision_reasons: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evaluator_mode: Mapped[str] = mapped_column(String(32), default="deterministic", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    generation_job: Mapped[GenerationJob | None] = relationship(back_populates="evaluations")
    checks: Mapped[list[EvaluationCheck]] = relationship(
        back_populates="evaluation_run", cascade="all, delete-orphan"
    )


class EvaluationCheck(Base):
    __tablename__ = "evaluation_checks"
    __table_args__ = (Index("ix_eval_checks_run_type", "evaluation_run_id", "check_type"),)

    id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    evaluation_run_id: Mapped[str] = mapped_column(
        GUID(), ForeignKey("evaluation_runs.id", ondelete="CASCADE"), nullable=False
    )
    check_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # schema, factuality, playability, difficulty, duplication, safety
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    is_hard_gate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    verdict: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # supported, contradicted, insufficient_evidence, not_applicable, pass, fail, warn
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    details: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, nullable=False)

    evaluation_run: Mapped[EvaluationRun] = relationship(back_populates="checks")
