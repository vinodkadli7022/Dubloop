"""Offline & online experimentation service with deterministic assignment and uncertainty checks."""

from __future__ import annotations

import hashlib
import math
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import AuditLog, Experiment, ExperimentAssignment, PlayerEvent


def assign_variant_deterministic(
    db: Session, experiment_id: str, participant_key: str
) -> str:
    """Consistently assign participant to control or treatment using SHA-256 hash bucket."""
    existing = db.scalar(
        select(ExperimentAssignment).where(
            ExperimentAssignment.experiment_id == experiment_id,
            ExperimentAssignment.participant_key == participant_key,
        )
    )
    if existing:
        return existing.variant

    exp = db.get(Experiment, experiment_id)
    if not exp:
        raise NotFoundError("Experiment", experiment_id)

    digest = hashlib.sha256(f"{experiment_id}:{participant_key}".encode()).hexdigest()
    bucket = int(digest[:8], 16) / float(0xFFFFFFFF)
    variant = "treatment" if bucket < exp.traffic_split else "control"

    db.add(
        ExperimentAssignment(
            experiment_id=experiment_id,
            participant_key=participant_key,
            variant=variant,
        )
    )
    db.commit()
    return variant


def _two_proportion_uncertainty(c_succ: int, c_n: int, t_succ: int, t_n: int, min_n: int) -> dict:
    p_c = c_succ / c_n if c_n > 0 else 0.0
    p_t = t_succ / t_n if t_n > 0 else 0.0
    delta = p_t - p_c
    se_c = math.sqrt((p_c * (1 - p_c)) / c_n) if c_n > 0 else 0.0
    se_t = math.sqrt((p_t * (1 - p_t)) / t_n) if t_n > 0 else 0.0
    adequately_powered = c_n >= min_n and t_n >= min_n
    return {
        "control_rate": round(p_c, 4),
        "treatment_rate": round(p_t, 4),
        "absolute_delta": round(delta, 4),
        "control_ci95": [round(max(0.0, p_c - 1.96 * se_c), 4), round(min(1.0, p_c + 1.96 * se_c), 4)],
        "treatment_ci95": [round(max(0.0, p_t - 1.96 * se_t), 4), round(min(1.0, p_t + 1.96 * se_t), 4)],
        "adequately_powered": adequately_powered,
        "uncertainty_note": (
            "Minimum sample reached; verify practical significance alongside guardrails."
            if adequately_powered
            else f"Insufficient sample size (control={c_n}, treatment={t_n}, min={min_n}). Do not treat as statistically conclusive."
        ),
    }


def compute_online_experiment_summary(db: Session, exp: Experiment) -> dict:
    if exp.experiment_type == "offline":
        return exp.results or {"note": "Offline benchmark experiment; see evaluation/reports/."}

    assignments = db.scalars(
        select(ExperimentAssignment).where(ExperimentAssignment.experiment_id == exp.id)
    ).all()
    if not assignments:
        return {
            "control_n": 0,
            "treatment_n": 0,
            "adequately_powered": False,
            "uncertainty_note": f"No participant exposures yet (min={exp.min_sample_size} per arm).",
        }

    by_variant = {"control": set(), "treatment": set()}
    for a in assignments:
        by_variant.setdefault(a.variant, set()).add(a.participant_key)

    def _stats(keys: set[str]) -> tuple[int, int]:
        if not keys:
            return 0, 0
        evs = db.scalars(
            select(PlayerEvent).where(
                PlayerEvent.provenance == exp.provenance,
                PlayerEvent.user_id.in_(keys) | PlayerEvent.guest_session_id.in_(keys),
            )
        ).all()
        starts = sum(1 for e in evs if e.event_type == "game_started")
        comps = sum(1 for e in evs if e.event_type == "game_completed")
        return comps, starts

    c_comp, c_starts = _stats(by_variant["control"])
    t_comp, t_starts = _stats(by_variant["treatment"])
    summary = _two_proportion_uncertainty(c_comp, c_starts, t_comp, t_starts, exp.min_sample_size)
    summary["control_n"] = len(by_variant["control"])
    summary["treatment_n"] = len(by_variant["treatment"])
    summary["control_starts"] = c_starts
    summary["treatment_starts"] = t_starts
    return summary


def transition_experiment_status(
    db: Session, experiment_id: str, new_status: str, *, actor_user_id: str | None = None
) -> Experiment:
    exp = db.get(Experiment, experiment_id)
    if not exp:
        raise NotFoundError("Experiment", experiment_id)
    now = datetime.now(UTC)
    exp.status = new_status
    if new_status == "running" and exp.started_at is None:
        exp.started_at = now
    if new_status == "paused":
        exp.ended_at = now
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=f"experiment.{new_status}",
            resource_type="experiment",
            resource_id=exp.id,
        )
    )
    db.commit()
    db.refresh(exp)
    return exp
