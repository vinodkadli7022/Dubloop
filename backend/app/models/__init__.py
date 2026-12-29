"""SQLAlchemy model registry (29 normalized tables covering all DubLoop domains)."""

from app.models.engagement import Bookmark, GameSession, PlayerEvent, RecommendationImpression
from app.models.games import Game, GameVersion, Question
from app.models.generation import EvaluationCheck, EvaluationRun, GenerationAttempt, GenerationJob
from app.models.learning import (
    Experiment,
    ExperimentAssignment,
    LearningCycle,
    Strategy,
    StrategySnapshot,
    StrategyStatistic,
)
from app.models.operations import AuditLog, DailyMetric, DistributedLock
from app.models.trends import EvidenceSource, Topic, TrendObservation, TrendSnapshot, TrendSource
from app.models.users import GuestSession, RefreshToken, User, UserPreference

__all__ = [
    "AuditLog",
    "Bookmark",
    "DailyMetric",
    "DistributedLock",
    "EvaluationCheck",
    "EvaluationRun",
    "EvidenceSource",
    "Experiment",
    "ExperimentAssignment",
    "Game",
    "GameSession",
    "GameVersion",
    "GenerationAttempt",
    "GenerationJob",
    "GuestSession",
    "LearningCycle",
    "PlayerEvent",
    "Question",
    "RecommendationImpression",
    "RefreshToken",
    "Strategy",
    "StrategySnapshot",
    "StrategyStatistic",
    "Topic",
    "TrendObservation",
    "TrendSnapshot",
    "TrendSource",
    "User",
    "UserPreference",
]
