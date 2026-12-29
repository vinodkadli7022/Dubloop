"""Thompson Sampling multi-armed bandit with conservative priors and safety guardrails."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class BanditArm:
    strategy_id: str
    code: str
    current_weight: float
    alpha: float
    beta: float
    observations: int
    avg_quality_score: float | None = None
    human_override_weight: float | None = None


@dataclass
class BanditAllocationResult:
    new_weights: dict[str, float]
    posterior_means: dict[str, float]
    guardrails_triggered: list[str]
    rationale: list[str]


def compute_next_allocation(
    arms: list[BanditArm],
    *,
    min_exploration: float = 0.10,
    min_evidence: int = 5,
    max_shift_per_cycle: float = 0.15,
    quality_floor: float = 75.0,
    mc_samples: int = 2000,
    seed: int = 42,
) -> BanditAllocationResult:
    """Compute bounded next generation strategy weights via Monte Carlo Thompson Sampling."""
    if not arms:
        return BanditAllocationResult({}, {}, [], ["No active strategies available."])

    n = len(arms)
    guardrails: list[str] = []
    rationale: list[str] = []

    posterior_means = {
        arm.strategy_id: round(arm.alpha / max(1e-9, arm.alpha + arm.beta), 4)
        for arm in arms
    }

    # If total observations across arms are below min_evidence threshold, keep allocation conservative.
    eligible = [a for a in arms if a.observations >= min_evidence]
    if not eligible:
        guardrails.append(
            f"MIN_EVIDENCE_NOT_MET: No strategy has >= {min_evidence} observations; holding balanced allocation."
        )
        even = round(1.0 / n, 4)
        weights = {a.strategy_id: even for a in arms}
        # Normalize rounding residual
        residual = round(1.0 - sum(weights.values()), 4)
        weights[arms[0].strategy_id] = round(weights[arms[0].strategy_id] + residual, 4)
        return BanditAllocationResult(
            new_weights=weights,
            posterior_means=posterior_means,
            guardrails_triggered=guardrails,
            rationale=["Insufficient evidence for aggressive shift; maintained conservative weights."],
        )

    rng = np.random.default_rng(seed)
    alphas = np.array([max(1.0, a.alpha) for a in arms], dtype=np.float64)
    betas = np.array([max(1.0, a.beta) for a in arms], dtype=np.float64)

    # Quality floor guardrail: cap strategies whose generated quality falls below floor.
    quality_blocked = set()
    for idx, arm in enumerate(arms):
        if arm.avg_quality_score is not None and arm.avg_quality_score < quality_floor:
            quality_blocked.add(idx)
            guardrails.append(
                f"QUALITY_FLOOR:{arm.code} avg_quality {arm.avg_quality_score:.1f} < {quality_floor:.1f}; capped."
            )

    samples = rng.beta(alphas[:, None], betas[:, None], size=(n, mc_samples))
    for idx in quality_blocked:
        samples[idx, :] *= 0.25

    winners = np.argmax(samples, axis=0)
    win_probs = np.bincount(winners, minlength=n).astype(np.float64) / float(mc_samples)

    # Apply minimum exploration floor (epsilon-mix with uniform distribution)
    uniform = np.full(n, 1.0 / n, dtype=np.float64)
    raw_target = (1.0 - min_exploration) * win_probs + min_exploration * uniform

    # Clip per-cycle allocation shift relative to current weights
    prev = np.array([max(0.0, a.current_weight) for a in arms], dtype=np.float64)
    if prev.sum() <= 0:
        prev = uniform.copy()
    else:
        prev = prev / prev.sum()

    clipped = prev.copy()
    shifted_any = False
    for idx in range(n):
        delta = raw_target[idx] - prev[idx]
        if abs(delta) > max_shift_per_cycle:
            delta = max_shift_per_cycle if delta > 0 else -max_shift_per_cycle
            shifted_any = True
        clipped[idx] = max(min_exploration / n, prev[idx] + delta)

    if shifted_any:
        guardrails.append(f"MAX_SHIFT_CLIPPED: Allocation change capped at ±{max_shift_per_cycle:.2f} per cycle.")

    # Apply human overrides if configured
    for idx, arm in enumerate(arms):
        if arm.human_override_weight is not None:
            clipped[idx] = max(0.0, float(arm.human_override_weight))
            guardrails.append(f"HUMAN_OVERRIDE:{arm.code} pinned to {arm.human_override_weight:.2f}.")

    total = float(clipped.sum()) or 1.0
    final_vec = clipped / total
    new_weights = {arms[i].strategy_id: round(float(final_vec[i]), 4) for i in range(n)}
    residual = round(1.0 - sum(new_weights.values()), 4)
    new_weights[arms[0].strategy_id] = round(new_weights[arms[0].strategy_id] + residual, 4)

    for _i, arm in enumerate(arms):
        delta = new_weights[arm.strategy_id] - arm.current_weight
        direction = "increased" if delta > 0.005 else "decreased" if delta < -0.005 else "held"
        rationale.append(
            f"{arm.code}: {direction} ({arm.current_weight:.2f} -> {new_weights[arm.strategy_id]:.2f}) "
            f"[obs={arm.observations}, posterior={posterior_means[arm.strategy_id]:.3f}]"
        )

    return BanditAllocationResult(
        new_weights=new_weights,
        posterior_means=posterior_means,
        guardrails_triggered=guardrails,
        rationale=rationale,
    )
