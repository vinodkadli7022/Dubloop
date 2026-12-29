"""Explainable trend scoring model.

Never fabricates search volume or growth rates when a source does not provide them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime

from app.integrations.trends.base import NormalizedTrendItem

SOURCE_QUALITY_PRIORS = {
    "wikimedia": 0.90,
    "hacker_news": 0.72,
    "rss": 0.78,
    "manual": 0.85,
    "dubloop_curated_fixture": 0.80,
}


@dataclass
class TrendScoreResult:
    score: float  # 0..100
    components: dict[str, float]  # normalized [0, 1] per component
    confidence: float  # 0..1
    independent_source_count: int
    growth_indicator: float | None


def score_topic_cluster(
    items: list[NormalizedTrendItem],
    *,
    previous_observation_count: int = 0,
    is_new_topic: bool = True,
    now: datetime | None = None,
) -> TrendScoreResult:
    ref = now or datetime.now(UTC)
    if not items:
        return TrendScoreResult(0.0, {}, 0.0, 0, None)

    latest = max(
        (i.observed_at if i.observed_at.tzinfo else i.observed_at.replace(tzinfo=UTC))
        for i in items
    )
    age_hours = max(0.0, (ref - latest).total_seconds() / 3600.0)
    # Recency: exponential decay with 36-hour characteristic scale
    recency = math.exp(-age_hours / 36.0)

    sources = {i.source for i in items}
    indep_count = len(sources)
    source_diversity = min(1.0, indep_count / 3.0)

    # Growth is only computed when we actually observed prior records!
    growth: float | None = None
    if previous_observation_count > 0:
        growth_raw = (len(items) - previous_observation_count) / float(previous_observation_count)
        growth = round(max(-1.0, min(5.0, growth_raw)), 3)
        growth_norm = max(0.0, min(1.0, (growth_raw + 0.5) / 2.5))
    else:
        growth_norm = None

    qualities = [SOURCE_QUALITY_PRIORS.get(s, 0.65) for s in sources]
    source_quality = sum(qualities) / len(qualities)

    novelty = 0.90 if is_new_topic else 0.45

    # Re-normalize weights explicitly if growth_norm is unavailable (do NOT invent growth!).
    weights = {
        "recency": 0.30,
        "independent_sources": 0.25,
        "source_quality": 0.20,
        "novelty": 0.15,
    }
    vals = {
        "recency": recency,
        "independent_sources": source_diversity,
        "source_quality": source_quality,
        "novelty": novelty,
    }
    if growth_norm is not None:
        weights["growth"] = 0.10
        vals["growth"] = growth_norm

    w_sum = sum(weights.values())
    combined = sum((weights[k] / w_sum) * vals[k] for k in weights)
    score = round(max(0.0, min(100.0, combined * 100.0)), 1)

    confidence = round(min(1.0, 0.45 + 0.18 * indep_count + 0.15 * source_quality), 2)
    components = {k: round(v, 3) for k, v in vals.items()}
    return TrendScoreResult(
        score=score,
        components=components,
        confidence=confidence,
        independent_source_count=indep_count,
        growth_indicator=growth,
    )
