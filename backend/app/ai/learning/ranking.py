"""Explainable content recommendation, cold-start handling, diversity re-ranking, and exploration."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import UTC, datetime

W_INTEREST = 0.25
W_ENGAGEMENT = 0.25
W_QUALITY = 0.20
W_TREND = 0.15
W_FRESHNESS = 0.15


@dataclass
class CandidateGame:
    game_id: str
    version_id: str
    title: str
    category: str
    game_type: str
    difficulty: str
    quality_score: float  # 0..100
    trend_score: float  # 0..100
    published_at: datetime | None
    impressions: int = 0
    completions: int = 0
    skips: int = 0
    likes: int = 0
    is_completed_by_user: bool = False


@dataclass
class RankedCandidate:
    candidate: CandidateGame
    score: float
    breakdown: dict[str, float]
    reasons: list[str] = field(default_factory=list)
    is_exploration: bool = False


def wilson_lower_bound(successes: int, total: int, z: float = 1.28) -> float:
    """Bayesian/Wilson conservative smoothed engagement rate (z=1.28 ~ 80% one-sided)."""
    if total <= 0:
        return 0.50  # neutral cold-start prior
    p = max(0.0, min(1.0, successes / total))
    denom = 1.0 + (z * z) / total
    center = p + (z * z) / (2.0 * total)
    margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)
    return max(0.0, min(1.0, (center - margin) / denom))


def compute_freshness(published_at: datetime | None, *, now: datetime | None = None) -> float:
    if published_at is None:
        return 0.5
    ref = now or datetime.now(UTC)
    if published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=UTC)
    age_hours = max(0.0, (ref - published_at).total_seconds() / 3600.0)
    # Smooth exponential half-life of 7 days (168h)
    return round(math.exp(-age_hours / 168.0), 4)


def rank_games(
    candidates: list[CandidateGame],
    *,
    preferred_categories: list[str] | None = None,
    category_skip_counts: dict[str, int] | None = None,
    total_user_history: int = 0,
    exploration_fraction: float = 0.15,
    seed: str = "dubloop",
    now: datetime | None = None,
) -> list[RankedCandidate]:
    if not candidates:
        return []

    prefs = {c.lower() for c in (preferred_categories or [])}
    skips_map = {k.lower(): v for k, v in (category_skip_counts or {}).items()}
    is_cold_start = total_user_history < 3 and not prefs

    scored: list[RankedCandidate] = []
    for cand in candidates:
        cat = cand.category.lower()
        # 1. Personal interest [0, 1]
        if is_cold_start:
            interest = 0.50
        else:
            interest = 0.85 if cat in prefs else 0.40
            skip_penalty = min(0.30, skips_map.get(cat, 0) * 0.08)
            if cand.is_completed_by_user:
                interest -= 0.25
            interest = max(0.05, min(1.0, interest - skip_penalty))

        # 2. Smoothed engagement [0, 1]
        eng_total = max(cand.impressions, cand.completions + cand.skips)
        eng_success = cand.completions + int(0.5 * cand.likes)
        smoothed_eng = wilson_lower_bound(min(eng_success, eng_total), eng_total)

        # 3. Quality [0, 1]
        quality = max(0.0, min(1.0, cand.quality_score / 100.0))

        # 4. Trend relevance [0, 1]
        trend = max(0.0, min(1.0, cand.trend_score / 100.0))

        # 5. Freshness [0, 1]
        freshness = compute_freshness(cand.published_at, now=now)

        total_score = (
            W_INTEREST * interest
            + W_ENGAGEMENT * smoothed_eng
            + W_QUALITY * quality
            + W_TREND * trend
            + W_FRESHNESS * freshness
        )

        reasons: list[str] = []
        if not is_cold_start and cat in prefs:
            reasons.append("CATEGORY_PREFERENCE")
        if quality >= 0.88:
            reasons.append("HIGH_QUALITY")
        if trend >= 0.70:
            reasons.append("TRENDING_TOPIC")
        if freshness >= 0.75:
            reasons.append("FRESH_CONTENT")
        if not reasons:
            reasons.append("QUALITY_BALANCED")

        scored.append(
            RankedCandidate(
                candidate=cand,
                score=round(total_score, 4),
                breakdown={
                    "personal_interest": round(interest, 3),
                    "smoothed_engagement": round(smoothed_eng, 3),
                    "content_quality": round(quality, 3),
                    "trend_relevance": round(trend, 3),
                    "freshness": round(freshness, 3),
                },
                reasons=reasons,
            )
        )

    scored.sort(key=lambda r: r.score, reverse=True)

    # Diversity re-ranking: avoid consecutive items sharing the exact same category or game type when alternatives exist.
    diversified: list[RankedCandidate] = []
    remaining = list(scored)
    while remaining:
        if not diversified:
            diversified.append(remaining.pop(0))
            continue
        prev_cat = diversified[-1].candidate.category.lower()
        prev_type = diversified[-1].candidate.game_type.lower()
        pick_idx = 0
        for idx, item in enumerate(remaining):
            if (
                item.candidate.category.lower() != prev_cat
                and item.candidate.game_type.lower() != prev_type
            ):
                pick_idx = idx
                break
        else:
            for idx, item in enumerate(remaining):
                if item.candidate.category.lower() != prev_cat:
                    pick_idx = idx
                    break
        diversified.append(remaining.pop(pick_idx))

    # Reserve configurable fraction of feed slots for exploring newer/low-impression items.
    rng = random.Random(seed)
    low_exposure = [item for item in diversified[2:] if item.candidate.impressions < 5]
    n_explore = max(0, int(round(len(diversified) * exploration_fraction)))
    if n_explore > 0 and low_exposure:
        picks = rng.sample(low_exposure, k=min(n_explore, len(low_exposure)))
        for p in picks:
            p.is_exploration = True
            if "EXPLORATION" not in p.reasons:
                p.reasons.append("EXPLORATION")
            diversified.remove(p)
            insert_pos = min(len(diversified), rng.randint(1, max(1, min(4, len(diversified)))))
            diversified.insert(insert_pos, p)

    return diversified
