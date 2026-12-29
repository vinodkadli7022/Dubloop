"""Schemas for trends, generation jobs, evaluations, events, experiments, and learning."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl

from app.schemas.common import DifficultyType, GameTypeLiteral, ProvenanceType


# ---- Trends ----
class ManualTrendRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(default="", max_length=1000)
    category: str = Field(default="technology", max_length=48)
    source_url: HttpUrl | None = None
    keywords: list[str] = Field(default_factory=list, max_length=10)


class TrendTopicDTO(BaseModel):
    id: str
    slug: str
    title: str
    summary: str
    category: str
    keywords: list[str]
    trend_score: float
    score_components: dict[str, float]
    confidence: float
    independent_source_count: int
    observation_count: int
    growth_indicator: float | None
    is_fixture: bool
    generated_games_count: int = 0
    first_seen_at: datetime
    last_seen_at: datetime


class TrendDetailDTO(TrendTopicDTO):
    observations: list[dict[str, Any]]
    evidence_sources: list[dict[str, Any]]


# ---- Generation ----
class GenerationJobCreateRequest(BaseModel):
    topic_id: str | None = None
    topic_title: str | None = Field(default=None, min_length=3, max_length=200)
    game_type: GameTypeLiteral | None = None
    target_audience: str = Field(default="curious general players", max_length=120)
    difficulty: DifficultyType = "medium"
    question_count: int = Field(default=4, ge=2, le=6)
    num_games: int = Field(default=1, ge=1, le=3)
    max_attempts: int = Field(default=2, ge=1, le=3)
    strategy_id: str | None = None
    source_urls: list[HttpUrl] = Field(default_factory=list, max_length=5)
    simulate_retry_demo: bool = False


class GenerationJobDTO(BaseModel):
    id: str
    topic_id: str | None
    strategy_id: str | None
    game_id: str | None
    game_version_id: str | None
    status: str
    stage: str
    timeline: list[dict[str, Any]]
    params: dict[str, Any]
    provider: str | None
    model_id: str | None
    is_fixture: bool
    attempt_count: int
    max_attempts: int
    total_input_tokens: int | None
    total_output_tokens: int | None
    estimated_cost_usd: float | None
    duration_ms: int | None
    final_decision: str | None
    error_category: str | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    attempts: list[dict[str, Any]] = Field(default_factory=list)


# ---- Evaluations ----
class EvaluationCheckDTO(BaseModel):
    id: str
    check_type: str
    passed: bool
    is_hard_gate: bool
    score: float | None
    verdict: str
    explanation: str
    details: dict[str, Any]


class EvaluationRunDTO(BaseModel):
    id: str
    game_id: str | None
    game_title: str | None = None
    game_version_id: str | None
    generation_job_id: str | None
    attempt_number: int
    rule_version: str
    quality_score: float
    dimension_scores: dict[str, float]
    applied_weights: dict[str, float]
    hard_gates_passed: bool
    decision: str
    decision_reasons: list[str]
    summary: str
    evaluator_mode: str
    created_at: datetime
    checks: list[EvaluationCheckDTO] = Field(default_factory=list)


class EvaluationDetailDTO(EvaluationRunDTO):
    evaluated_content: dict[str, Any]
    evidence_refs: list[dict[str, Any]]
    five_questions: dict[str, Any]
    attempt_comparison: dict[str, Any] | None = None


# ---- Player Events ----
ALLOWED_EVENT_TYPES = Literal[
    "game_impression",
    "game_started",
    "question_answered",
    "game_completed",
    "game_skipped",
    "game_abandoned",
    "game_replayed",
    "game_liked",
    "game_disliked",
    "game_bookmarked",
    "game_shared",
]


class PlayerEventIn(BaseModel):
    event_id: str = Field(min_length=8, max_length=64)
    event_type: ALLOWED_EVENT_TYPES
    session_id: str | None = Field(default=None, max_length=64)
    game_id: str = Field(min_length=8, max_length=64)
    game_version_id: str | None = Field(default=None, max_length=64)
    impression_id: str | None = Field(default=None, max_length=64)
    occurred_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class PlayerEventBatchRequest(BaseModel):
    events: list[PlayerEventIn] = Field(min_length=1, max_length=100)
    guest_session_token: str | None = None


class PlayerEventBatchResponse(BaseModel):
    accepted: int
    duplicates: int
    rejected: int
    errors: list[str] = Field(default_factory=list)


# ---- Experiments ----
class ExperimentCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    hypothesis: str = Field(default="", max_length=1000)
    experiment_type: Literal["offline", "online"] = "online"
    primary_metric: str = Field(default="completion_rate", max_length=64)
    secondary_metrics: list[str] = Field(default_factory=lambda: ["skip_rate", "avg_score"])
    guardrail_metrics: list[str] = Field(default_factory=lambda: ["factuality_pass_rate", "safety_pass_rate"])
    control_config: dict[str, Any] = Field(default_factory=dict)
    treatment_config: dict[str, Any] = Field(default_factory=dict)
    traffic_split: float = Field(default=0.5, gt=0.0, lt=1.0)
    min_sample_size: int = Field(default=30, ge=5, le=10000)
    provenance: ProvenanceType = "real"


class ExperimentDTO(BaseModel):
    id: str
    name: str
    hypothesis: str
    experiment_type: str
    status: str
    primary_metric: str
    secondary_metrics: list[str]
    guardrail_metrics: list[str]
    control_config: dict[str, Any]
    treatment_config: dict[str, Any]
    traffic_split: float
    min_sample_size: int
    results: dict[str, Any]
    provenance: str
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime


# ---- Learning ----
class RunLearningCycleRequest(BaseModel):
    provenance: ProvenanceType = "synthetic"
    force: bool = False


class RollbackLearningRequest(BaseModel):
    cycle_id: str | None = None
    provenance: ProvenanceType = "synthetic"


class StrategyDTO(BaseModel):
    id: str
    code: str
    name: str
    description: str
    prompt_version: str
    game_type: str
    difficulty: str
    target_question_count: int
    topic_selection_mode: str
    constraints: dict[str, Any]
    current_weight: float
    previous_weight: float
    is_active: bool
    human_override_weight: float | None
    version: int
    stats: dict[str, Any] = Field(default_factory=dict)
