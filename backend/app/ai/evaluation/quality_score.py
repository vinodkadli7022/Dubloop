"""Weighted interpretable quality scoring and hard-gate publication decision engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.ai.evaluation.schema_validator import CheckResult
from app.core.config import get_settings
from app.utils.text import extract_keywords, normalize_text

# Initial documented engineering weights (sum = 1.00).
BASE_WEIGHTS = {
    "factuality": 0.35,
    "playability": 0.25,
    "originality": 0.15,
    "difficulty": 0.10,
    "clarity": 0.10,
    "topic_relevance": 0.05,
}


@dataclass
class QualityDecision:
    quality_score: float
    dimension_scores: dict[str, float]
    applied_weights: dict[str, float]
    hard_gates_passed: bool
    decision: str  # PUBLISHED | REGENERATION_REQUIRED | NEEDS_REVIEW | REJECTED
    reasons: list[str]
    summary: str


def _score_clarity(content: dict[str, Any]) -> float:
    title = str(content.get("title", "")).strip()
    desc = str(content.get("description", "")).strip()
    score = 72.0
    if 6 <= len(title) <= 90:
        score += 10.0
    if len(desc) >= 20:
        score += 6.0
    gtype = content.get("game_type")
    items = (
        content.get("questions", [])
        if gtype == "multiple_choice"
        else content.get("statements", [])
        if gtype == "true_false"
        else content.get("puzzles", [])
        if gtype == "word_scramble"
        else content.get("pairs", [])
    )
    if items:
        with_expl = sum(1 for i in items if len(str(i.get("explanation", "")).strip()) >= 12)
        score += 12.0 * (with_expl / len(items))
    return round(min(100.0, score), 1)


def _score_topic_relevance(content: dict[str, Any], topic_title: str | None) -> float:
    if not topic_title:
        return 85.0
    t_kw = set(extract_keywords(topic_title, max_keywords=8))
    if not t_kw:
        return 85.0
    body = normalize_text(f"{content.get('title', '')} {content.get('description', '')}")
    hits = sum(1 for k in t_kw if k in body)
    return round(min(100.0, 55.0 + 45.0 * (hits / len(t_kw))), 1)


def compute_quality_decision(
    checks: dict[str, CheckResult],
    content: dict[str, Any],
    *,
    topic_title: str | None = None,
    publish_threshold: float | None = None,
    review_threshold: float | None = None,
) -> QualityDecision:
    settings = get_settings()
    pub_thresh = publish_threshold if publish_threshold is not None else settings.quality_publish_threshold
    rev_thresh = review_threshold if review_threshold is not None else settings.quality_review_threshold

    clarity = _score_clarity(content)
    relevance = _score_topic_relevance(content, topic_title)

    raw_scores: dict[str, float | None] = {
        "factuality": checks["factuality"].score if "factuality" in checks else None,
        "playability": checks["playability"].score if "playability" in checks else 0.0,
        "originality": checks["duplication"].score if "duplication" in checks else 0.0,
        "difficulty": checks["difficulty"].score if "difficulty" in checks else 75.0,
        "clarity": clarity,
        "topic_relevance": relevance,
    }

    # Renormalize weights cleanly across applicable dimensions (e.g., word_scramble omits factuality).
    applicable = {k: BASE_WEIGHTS[k] for k, v in raw_scores.items() if v is not None}
    weight_sum = sum(applicable.values()) or 1.0
    applied_weights = {k: round(w / weight_sum, 4) for k, w in applicable.items()}

    dimension_scores = {k: round(float(v), 1) for k, v in raw_scores.items() if v is not None}
    quality_score = round(
        sum(dimension_scores[k] * applied_weights[k] for k in applied_weights), 1
    )

    # Hard gates ALWAYS override numeric quality scores.
    critical_failures: list[str] = []
    review_flags: list[str] = []
    for name in ("safety", "schema", "playability", "duplication", "factuality"):
        chk = checks.get(name)
        if not chk:
            continue
        if name == "factuality" and chk.verdict == "not_applicable":
            continue
        if not chk.passed:
            if name in ("safety", "schema", "playability", "duplication"):
                critical_failures.append(f"{name}: {chk.explanation}")
            elif name == "factuality" and chk.verdict == "contradicted":
                critical_failures.append(f"factuality: {chk.explanation}")
            elif name == "factuality" and chk.verdict == "insufficient_evidence":
                if chk.is_hard_gate:
                    critical_failures.append(f"factuality: {chk.explanation}")
                else:
                    review_flags.append(f"factuality: {chk.explanation}")

    hard_gates_passed = len(critical_failures) == 0 and len(review_flags) == 0

    if critical_failures:
        # Distinguish recoverable structural/playability failures from hard safety/contradiction rejections
        has_safety_or_contradiction = any(
            r.startswith("safety:") or "contradicted" in r.lower() for r in critical_failures
        )
        decision = "REJECTED" if has_safety_or_contradiction or quality_score < rev_thresh else "REGENERATION_REQUIRED"
        reasons = critical_failures
        summary = f"Blocked by mandatory gate(s) ({len(critical_failures)} critical failure(s)); score {quality_score}/100 cannot override."
    elif review_flags:
        decision = "NEEDS_REVIEW"
        reasons = review_flags
        summary = f"Held for human review due to partial evidence uncertainty ({quality_score}/100)."
    elif quality_score >= pub_thresh:
        decision = "PUBLISHED"
        reasons = [f"All mandatory gates passed and quality score {quality_score} >= {pub_thresh}."]
        summary = f"Approved for publication ({quality_score}/100, all hard gates passed)."
    elif quality_score >= rev_thresh:
        decision = "REGENERATION_REQUIRED"
        reasons = [f"Quality score {quality_score} between {rev_thresh} and {pub_thresh} threshold."]
        summary = f"Borderline quality ({quality_score}/100); regenerate or review before publishing."
    else:
        decision = "REJECTED"
        reasons = [f"Quality score {quality_score} below minimum threshold {rev_thresh}."]
        summary = f"Rejected due to low overall quality score ({quality_score}/100)."

    return QualityDecision(
        quality_score=quality_score,
        dimension_scores=dimension_scores,
        applied_weights=applied_weights,
        hard_gates_passed=hard_gates_passed,
        decision=decision,
        reasons=reasons,
        summary=summary,
    )
