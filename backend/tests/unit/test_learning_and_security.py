"""Unit tests for trends scoring, ranking, reward calculation, bandit updates, and SSRF guard."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.ai.learning.bandit import BanditArm, compute_next_allocation
from app.ai.learning.ranking import CandidateGame, rank_games
from app.ai.learning.reward import compute_reward
from app.core.exceptions import UnsafeURLError
from app.integrations.trends.base import NormalizedTrendItem
from app.integrations.trends.clustering import cluster_trend_items
from app.integrations.trends.scoring import score_topic_cluster
from app.utils.ssrf import validate_external_url


def test_trend_clustering_and_scoring_without_fake_growth():
    now = datetime.now(UTC)
    items = [
        NormalizedTrendItem("1", "Quantum Computing Error Correction", "Qubits and logical gates improve error rates.", "source_a", None, now - timedelta(hours=2), "science"),
        NormalizedTrendItem("2", "Quantum Computing Error Correction Advances", "Logical qubits reduce error rates further.", "source_b", None, now - timedelta(hours=1), "science"),
        NormalizedTrendItem("3", "Ancient Roman Marine Concrete", "Quicklime clasts heal seawater cracks.", "source_a", None, now - timedelta(hours=10), "history"),
    ]
    clusters = cluster_trend_items(items, similarity_threshold=0.35)
    assert len(clusters) == 2
    res = score_topic_cluster(clusters[0].items, previous_observation_count=0, is_new_topic=True, now=now)
    assert 0.0 <= res.score <= 100.0
    assert res.growth_indicator is None  # Never fabricated when no prior observation exists!
    assert "growth" not in res.components
    assert res.independent_source_count == 2


def test_reward_bounded_and_early_skip_exclusive():
    best = compute_reward(completed=True, replayed=True, liked=True, disliked=False, answer_engagement_ratio=1.0, early_skipped=False)
    assert best.raw_reward == 1.0
    assert best.normalized_reward == 1.0

    skipped = compute_reward(completed=False, replayed=False, liked=False, disliked=False, answer_engagement_ratio=0.0, early_skipped=True)
    assert skipped.raw_reward == -0.30
    assert skipped.normalized_reward == 0.0

    # Completed games ignore early_skip flag
    completed_not_skip = compute_reward(completed=True, replayed=False, liked=False, disliked=False, answer_engagement_ratio=1.0, early_skipped=True)
    assert completed_not_skip.early_skip == 0.0


def test_bandit_respects_min_evidence_and_max_shift_guardrails():
    low_arms = [
        BanditArm("s1", "a", 0.5, 2.0, 2.0, observations=1),
        BanditArm("s2", "b", 0.5, 5.0, 1.0, observations=2),
    ]
    low_res = compute_next_allocation(low_arms, min_evidence=5)
    assert any("MIN_EVIDENCE_NOT_MET" in g for g in low_res.guardrails_triggered)

    rich_arms = [
        BanditArm("s1", "winner", 0.25, 40.0, 4.0, observations=40, avg_quality_score=92.0),
        BanditArm("s2", "loser", 0.25, 5.0, 35.0, observations=36, avg_quality_score=88.0),
        BanditArm("s3", "mid", 0.25, 18.0, 18.0, observations=32, avg_quality_score=89.0),
        BanditArm("s4", "lowq", 0.25, 30.0, 5.0, observations=31, avg_quality_score=65.0),
    ]
    res = compute_next_allocation(rich_arms, min_exploration=0.10, min_evidence=5, max_shift_per_cycle=0.15, quality_floor=75.0)
    assert abs(sum(res.new_weights.values()) - 1.0) < 0.002
    assert any("QUALITY_FLOOR:lowq" in g for g in res.guardrails_triggered)
    assert res.new_weights["s1"] > res.new_weights["s2"]


def test_ranker_applies_diversity_and_reason_codes():
    now = datetime.now(UTC)
    cands = [
        CandidateGame("g1", "v1", "Sci 1", "science", "multiple_choice", "easy", 95, 90, now, impressions=10, completions=9),
        CandidateGame("g2", "v2", "Sci 2", "science", "multiple_choice", "medium", 94, 88, now, impressions=10, completions=8),
        CandidateGame("g3", "v3", "Hist 1", "history", "true_false", "easy", 90, 80, now, impressions=1, completions=1),
    ]
    ranked = rank_games(cands, preferred_categories=["science"], total_user_history=5, seed="r1")
    # First item is science; second should diversify away from science/multiple_choice
    assert ranked[0].candidate.category == "science"
    assert ranked[1].candidate.category == "history"
    assert "CATEGORY_PREFERENCE" in ranked[0].reasons


def test_ssrf_blocks_private_and_metadata_destinations():
    for bad in [
        "file:///etc/passwd",
        "http://localhost:8000/admin",
        "http://127.0.0.1/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "http://192.168.1.1/router",
        "http://user:pass@example.com/",
    ]:
        with pytest.raises(UnsafeURLError):
            validate_external_url(bad)
