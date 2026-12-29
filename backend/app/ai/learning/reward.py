"""Bounded, deduplicated player engagement reward calculation.

Formula (clipped to [-0.30, 1.00]):
  Reward = 0.45 * Completion
         + 0.20 * Replay
         + 0.20 * Explicit Positive Feedback (net of negative, bounded [0, 1])
         + 0.15 * Answer Engagement (fraction of items answered)
         - 0.30 * Early Skip (skip without starting)
"""

from __future__ import annotations

from dataclasses import dataclass

WEIGHT_COMPLETION = 0.45
WEIGHT_REPLAY = 0.20
WEIGHT_EXPLICIT_POSITIVE = 0.20
WEIGHT_ANSWER_ENGAGEMENT = 0.15
WEIGHT_EARLY_SKIP = -0.30

MIN_REWARD = -0.30
MAX_REWARD = 1.00


@dataclass(frozen=True)
class RewardComponents:
    completion: float
    replay: float
    explicit_positive: float
    answer_engagement: float
    early_skip: float
    raw_reward: float
    normalized_reward: float  # mapped into [0.0, 1.0] for Beta-posterior Thompson Sampling


def compute_reward(
    *,
    completed: bool,
    replayed: bool,
    liked: bool,
    disliked: bool,
    answer_engagement_ratio: float,
    early_skipped: bool,
) -> RewardComponents:
    c = 1.0 if completed else 0.0
    r = 1.0 if (replayed and completed) else 0.0
    # Explicit positive signal cannot double-count; dislike cancels like cleanly.
    pos = 1.0 if (liked and not disliked) else 0.0
    ans = max(0.0, min(1.0, float(answer_engagement_ratio)))
    # Early skip only applies when player did NOT start/complete the game.
    skip = 1.0 if (early_skipped and not completed and ans == 0.0) else 0.0

    raw = (
        WEIGHT_COMPLETION * c
        + WEIGHT_REPLAY * r
        + WEIGHT_EXPLICIT_POSITIVE * pos
        + WEIGHT_ANSWER_ENGAGEMENT * ans
        + WEIGHT_EARLY_SKIP * skip
    )
    clipped = max(MIN_REWARD, min(MAX_REWARD, raw))
    normalized = (clipped - MIN_REWARD) / (MAX_REWARD - MIN_REWARD)
    return RewardComponents(
        completion=c,
        replay=r,
        explicit_positive=pos,
        answer_engagement=round(ans, 4),
        early_skip=skip,
        raw_reward=round(clipped, 4),
        normalized_reward=round(normalized, 4),
    )
