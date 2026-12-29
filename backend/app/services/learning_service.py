"""Self-improving learning engine service: locked, incremental, checkpointed bandit updates."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.learning.bandit import BanditArm, compute_next_allocation
from app.ai.learning.reward import compute_reward
from app.core.cache import get_redis_client
from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError
from app.models import (
    AuditLog,
    DistributedLock,
    Game,
    LearningCycle,
    PlayerEvent,
    Strategy,
    StrategySnapshot,
    StrategyStatistic,
)

LOCK_NAME = "dubloop_learning_cycle"


def _acquire_lock(db: Session, owner: str, ttl_seconds: int = 120) -> bool:
    r = get_redis_client()
    if r is not None:
        try:
            return bool(r.set(f"dubloop:lock:{LOCK_NAME}", owner, nx=True, ex=ttl_seconds))
        except Exception:
            pass
    now = datetime.now(UTC)
    existing = db.get(DistributedLock, LOCK_NAME)
    if existing:
        exp = existing.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=UTC)
        if exp > now:
            return False
        existing.owner_id = owner
        existing.expires_at = now + timedelta(seconds=ttl_seconds)
        db.commit()
        return True
    db.add(
        DistributedLock(
            lock_name=LOCK_NAME,
            owner_id=owner,
            expires_at=now + timedelta(seconds=ttl_seconds),
            note="learning cycle mutex",
        )
    )
    db.commit()
    return True


def _release_lock(db: Session, owner: str) -> None:
    r = get_redis_client()
    if r is not None:
        try:
            cur = r.get(f"dubloop:lock:{LOCK_NAME}")
            if cur == owner:
                r.delete(f"dubloop:lock:{LOCK_NAME}")
        except Exception:
            pass
    existing = db.get(DistributedLock, LOCK_NAME)
    if existing and existing.owner_id == owner:
        db.delete(existing)
        db.commit()


def ensure_default_strategies(db: Session) -> list[Strategy]:
    existing = db.scalars(select(Strategy).order_by(Strategy.code.asc())).all()
    if existing:
        return list(existing)

    defaults = [
        Strategy(
            code="strat-a-trending-trivia",
            name="Strategy A: Trending Trivia",
            description="Standard 4-question evidence-grounded multiple choice drawn from top-scoring trends.",
            prompt_version="game-grounded-v1.1",
            game_type="multiple_choice",
            difficulty="medium",
            target_question_count=4,
            topic_selection_mode="trending",
            constraints={"require_evidence": True},
            current_weight=0.25,
            previous_weight=0.25,
        ),
        Strategy(
            code="strat-b-quick-tf",
            name="Strategy B: Rapid Fact/Myth",
            description="Fast 4-statement true/false challenges built for quick mobile completion.",
            prompt_version="game-grounded-v1.1",
            game_type="true_false",
            difficulty="easy",
            target_question_count=4,
            topic_selection_mode="trending",
            constraints={"require_evidence": True, "max_duration_seconds": 40},
            current_weight=0.25,
            previous_weight=0.25,
        ),
        Strategy(
            code="strat-c-deep-matching",
            name="Strategy C: Concept Match",
            description="Higher-reasoning 4-pair concept matching games exploring core relationships.",
            prompt_version="game-grounded-v1.1",
            game_type="matching",
            difficulty="hard",
            target_question_count=4,
            topic_selection_mode="novel",
            constraints={"require_evidence": True},
            current_weight=0.25,
            previous_weight=0.25,
        ),
        Strategy(
            code="strat-d-word-sprint",
            name="Strategy D: Word Scramble Sprint",
            description="Deterministic lexical scramble puzzles built for fast replayable sessions.",
            prompt_version="game-grounded-v1.1",
            game_type="word_scramble",
            difficulty="medium",
            target_question_count=3,
            topic_selection_mode="diverse",
            constraints={"strict_multiset": True},
            current_weight=0.25,
            previous_weight=0.25,
        ),
    ]
    for s in defaults:
        db.add(s)
    db.flush()
    for s in defaults:
        for prov in ("real", "synthetic"):
            db.add(
                StrategyStatistic(
                    strategy_id=s.id,
                    provenance=prov,
                    exposures=0,
                    observations=0,
                    reward_sum=0.0,
                    mean_reward=0.0,
                    alpha_prior=2.0,
                    beta_prior=2.0,
                    selection_probability=0.25,
                )
            )
    db.commit()
    return defaults


def run_learning_cycle(
    db: Session,
    *,
    provenance: str = "synthetic",
    force: bool = False,
    actor_user_id: str | None = None,
) -> LearningCycle:
    """Execute one locked, incremental, checkpointed Thompson Sampling update cycle."""
    owner = uuid.uuid4().hex
    if not _acquire_lock(db, owner):
        raise ConflictError("Another learning cycle is currently running.")

    try:
        settings = get_settings()
        strategies = ensure_default_strategies(db)

        last_cycle = db.scalar(
            select(LearningCycle)
            .where(LearningCycle.provenance == provenance, LearningCycle.status == "SUCCEEDED")
            .order_by(LearningCycle.cycle_number.desc())
            .limit(1)
        )
        cycle_number = (last_cycle.cycle_number + 1) if last_cycle else 1
        checkpoint = None if force else (last_cycle.last_event_received_at if last_cycle else None)
        if checkpoint is not None and checkpoint.tzinfo is None:
            checkpoint = checkpoint.replace(tzinfo=UTC)

        ev_stmt = select(PlayerEvent).where(PlayerEvent.provenance == provenance)
        if checkpoint is not None:
            ev_stmt = ev_stmt.where(PlayerEvent.received_at > checkpoint)
        events = db.scalars(ev_stmt.order_by(PlayerEvent.received_at.asc())).all()

        games_map = {g.id: g for g in db.scalars(select(Game)).all()}

        # Group events by (strategy_id, game_id, session_or_impression_key) to avoid double counting.
        episodes: dict[tuple[str, str, str], dict] = {}
        category_signals: dict[str, dict[str, int]] = defaultdict(lambda: {"completed": 0, "skipped": 0, "total": 0})
        max_received = checkpoint

        for ev in events:
            ev_recv = ev.received_at if ev.received_at.tzinfo else ev.received_at.replace(tzinfo=UTC)
            if max_received is None or ev_recv > max_received:
                max_received = ev_recv
            game = games_map.get(ev.game_id)
            if not game:
                continue
            category_signals[game.category]["total"] += 1
            if ev.event_type == "game_completed":
                category_signals[game.category]["completed"] += 1
            elif ev.event_type == "game_skipped":
                category_signals[game.category]["skipped"] += 1

            strat_id = game.strategy_id
            if not strat_id:
                continue
            ep_key = ev.session_id or ev.impression_id or ev.user_id or ev.guest_session_id or ev.event_id
            key = (strat_id, game.id, str(ep_key))
            ep = episodes.setdefault(
                key,
                {
                    "completed": False,
                    "replayed": False,
                    "liked": False,
                    "disliked": False,
                    "answers": 0,
                    "early_skipped": False,
                },
            )
            if ev.event_type == "game_completed":
                ep["completed"] = True
            elif ev.event_type == "game_replayed":
                ep["replayed"] = True
            elif ev.event_type == "game_liked":
                ep["liked"] = True
            elif ev.event_type == "game_disliked":
                ep["disliked"] = True
            elif ev.event_type == "question_answered":
                ep["answers"] += 1
            elif ev.event_type == "game_skipped":
                ep["early_skipped"] = True

        # Ensure stats rows exist for each strategy + provenance
        stats_map: dict[str, StrategyStatistic] = {}
        for s in strategies:
            st = db.scalar(
                select(StrategyStatistic).where(
                    StrategyStatistic.strategy_id == s.id,
                    StrategyStatistic.provenance == provenance,
                )
            )
            if not st:
                st = StrategyStatistic(
                    strategy_id=s.id,
                    provenance=provenance,
                    alpha_prior=2.0,
                    beta_prior=2.0,
                    selection_probability=s.current_weight,
                )
                db.add(st)
                db.flush()
            if force:
                st.exposures = 0
                st.observations = 0
                st.reward_sum = 0.0
                st.mean_reward = 0.0
                st.alpha_prior = 2.0
                st.beta_prior = 2.0
            stats_map[s.id] = st

        # Update Beta posteriors with bounded rewards
        for (strat_id, _gid, _epk), ep in episodes.items():
            st = stats_map.get(strat_id)
            if not st:
                continue
            reward = compute_reward(
                completed=ep["completed"],
                replayed=ep["replayed"],
                liked=ep["liked"],
                disliked=ep["disliked"],
                answer_engagement_ratio=min(1.0, ep["answers"] / 4.0),
                early_skipped=ep["early_skipped"],
            )
            st.exposures += 1
            st.observations += 1
            st.reward_sum += reward.raw_reward
            st.mean_reward = round(st.reward_sum / st.observations, 4)
            st.alpha_prior += reward.normalized_reward
            st.beta_prior += 1.0 - reward.normalized_reward
            st.last_updated_at = datetime.now(UTC)

        # Compute average generated quality per strategy for quality-floor guardrail
        quality_by_strat = dict(
            db.execute(
                select(Game.strategy_id, func.avg(Game.quality_score))
                .where(Game.strategy_id.is_not(None), Game.quality_score.is_not(None))
                .group_by(Game.strategy_id)
            ).all()
        )

        before_weights = {s.code: round(stats_map[s.id].selection_probability, 4) for s in strategies}
        arms = [
            BanditArm(
                strategy_id=s.id,
                code=s.code,
                current_weight=stats_map[s.id].selection_probability,
                alpha=stats_map[s.id].alpha_prior,
                beta=stats_map[s.id].beta_prior,
                observations=stats_map[s.id].observations,
                avg_quality_score=float(quality_by_strat[s.id]) if s.id in quality_by_strat else None,
                human_override_weight=s.human_override_weight,
            )
            for s in strategies
        ]

        alloc = compute_next_allocation(
            arms,
            min_exploration=settings.learning_min_exploration,
            min_evidence=settings.learning_min_evidence,
            max_shift_per_cycle=settings.learning_max_shift_per_cycle,
            quality_floor=settings.learning_quality_floor,
            seed=42 + cycle_number,
        )

        after_weights = {}
        for s in strategies:
            new_w = alloc.new_weights[s.id]
            stats_map[s.id].selection_probability = new_w
            # Only update the live global Strategy weights from real production cycles;
            # synthetic simulation cycles stay strictly isolated in strategy_statistics.
            if provenance == "real":
                s.previous_weight = s.current_weight
                s.current_weight = new_w
            if s.id in quality_by_strat:
                stats_map[s.id].avg_quality_score = round(float(quality_by_strat[s.id]), 1)
            after_weights[s.code] = new_w

        # Category gaining vs losing summary
        gaining = []
        losing = []
        for cat, sig in category_signals.items():
            if sig["completed"] > sig["skipped"]:
                gaining.append({"category": cat, "completed": sig["completed"], "skipped": sig["skipped"]})
            elif sig["skipped"] > sig["completed"]:
                losing.append({"category": cat, "completed": sig["completed"], "skipped": sig["skipped"]})

        cycle = LearningCycle(
            cycle_number=cycle_number,
            provenance=provenance,
            status="SUCCEEDED",
            algorithm="thompson_sampling",
            exploration_rate=settings.learning_min_exploration,
            events_processed=len(events),
            last_event_received_at=max_received,
            before_weights=before_weights,
            after_weights=after_weights,
            rationale=" | ".join(alloc.rationale),
            category_trends={"gaining": gaining, "losing": losing},
            guardrails_triggered=alloc.guardrails_triggered,
            completed_at=datetime.now(UTC),
        )
        db.add(cycle)
        db.flush()

        for s in strategies:
            st = stats_map[s.id]
            db.add(
                StrategySnapshot(
                    learning_cycle_id=cycle.id,
                    strategy_id=s.id,
                    provenance=provenance,
                    previous_weight=before_weights[s.code],
                    new_weight=after_weights[s.code],
                    mean_reward=st.mean_reward,
                    posterior_mean=alloc.posterior_means[s.id],
                    observations=st.observations,
                    reason=next((r for r in alloc.rationale if r.startswith(s.code)), ""),
                )
            )
        db.add(
            AuditLog(
                actor_user_id=actor_user_id,
                action="learning.cycle_run",
                resource_type="learning_cycle",
                resource_id=cycle.id,
                details={"provenance": provenance, "events_processed": len(events)},
            )
        )
        db.commit()
        db.refresh(cycle)
        return cycle
    finally:
        _release_lock(db, owner)


def rollback_learning_cycle(
    db: Session, *, cycle_id: str | None = None, provenance: str = "synthetic", actor_user_id: str | None = None
) -> LearningCycle:
    if cycle_id:
        target = db.get(LearningCycle, cycle_id)
        if target and target.provenance != provenance:
            raise ConflictError(
                f"Cannot roll back a '{target.provenance}' cycle under provenance '{provenance}'."
            )
    else:
        target = db.scalar(
            select(LearningCycle)
            .where(LearningCycle.provenance == provenance, LearningCycle.status == "SUCCEEDED")
            .order_by(LearningCycle.cycle_number.desc())
            .limit(1)
        )
    if not target:
        raise NotFoundError("LearningCycle", cycle_id or "latest")

    latest_cycle_num = int(
        db.scalar(
            select(func.max(LearningCycle.cycle_number)).where(
                LearningCycle.provenance == provenance
            )
        )
        or target.cycle_number
    )
    strategies = db.scalars(select(Strategy)).all()
    restored = {}
    for s in strategies:
        if s.code not in (target.before_weights or {}):
            continue
        new_w = float(target.before_weights[s.code])
        st = db.scalar(
            select(StrategyStatistic).where(
                StrategyStatistic.strategy_id == s.id,
                StrategyStatistic.provenance == provenance,
            )
        )
        if st:
            st.selection_probability = new_w
            st.last_updated_at = datetime.now(UTC)
        # Critical isolation fix: synthetic rollbacks must NEVER mutate real global Strategy weights.
        if provenance == "real":
            s.previous_weight = s.current_weight
            s.current_weight = new_w
        restored[s.code] = new_w

    rollback_record = LearningCycle(
        cycle_number=latest_cycle_num + 1,
        provenance=provenance,
        status="SUCCEEDED",
        algorithm="rollback",
        exploration_rate=target.exploration_rate,
        events_processed=0,
        last_event_received_at=target.last_event_received_at,
        before_weights=target.after_weights,
        after_weights=restored,
        rationale=f"Rolled back {provenance} allocation to pre-cycle #{target.cycle_number} weights.",
        guardrails_triggered=["HUMAN_ROLLBACK"],
        rolled_back_from_id=target.id,
        completed_at=datetime.now(UTC),
    )
    db.add(rollback_record)
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action="learning.rollback",
            resource_type="learning_cycle",
            resource_id=target.id,
            details={"restored_weights": restored},
        )
    )
    db.commit()
    db.refresh(rollback_record)
    return rollback_record


def list_strategies_with_stats(db: Session, *, provenance: str = "synthetic") -> list[dict]:
    strategies = ensure_default_strategies(db)
    stats_rows = db.scalars(
        select(StrategyStatistic).where(StrategyStatistic.provenance == provenance)
    ).all()
    st_map = {st.strategy_id: st for st in stats_rows}
    latest_cycle = db.scalar(
        select(LearningCycle)
        .where(LearningCycle.provenance == provenance, LearningCycle.status == "SUCCEEDED")
        .order_by(LearningCycle.cycle_number.desc())
        .limit(1)
    )
    out = []
    for s in strategies:
        st = st_map.get(s.id)
        curr_w = st.selection_probability if st else s.current_weight
        prev_w = (
            float(latest_cycle.before_weights.get(s.code, curr_w))
            if (latest_cycle and latest_cycle.before_weights)
            else s.previous_weight
        )
        out.append(
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "description": s.description,
                "prompt_version": s.prompt_version,
                "game_type": s.game_type,
                "difficulty": s.difficulty,
                "target_question_count": s.target_question_count,
                "topic_selection_mode": s.topic_selection_mode,
                "constraints": s.constraints or {},
                "current_weight": round(curr_w, 4),
                "previous_weight": round(prev_w, 4),
                "is_active": s.is_active,
                "human_override_weight": s.human_override_weight,
                "version": s.version,
                "stats": {
                    "provenance": provenance,
                    "exposures": st.exposures if st else 0,
                    "observations": st.observations if st else 0,
                    "mean_reward": st.mean_reward if st else 0.0,
                    "posterior_mean": round(st.alpha_prior / (st.alpha_prior + st.beta_prior), 4) if st else 0.5,
                    "alpha": round(st.alpha_prior, 2) if st else 2.0,
                    "beta": round(st.beta_prior, 2) if st else 2.0,
                    "selection_probability": round(st.selection_probability, 4) if st else s.current_weight,
                    "avg_quality_score": st.avg_quality_score if st else None,
                    "last_updated_at": st.last_updated_at.isoformat() if st else None,
                },
            }
        )
    return out
