# Learning Engine & Strategy Optimization

DubLoop improves **content selection and generation strategy allocation** (prompt versions, game types, difficulty, topic mode) using a closed feedback loop. It does **not** fine-tune or retrain underlying LLM weights.

## Bounded Reward Function

$$\text{Reward} = \operatorname{clip}\bigl(0.45 C + 0.20 R + 0.20 P + 0.15 A - 0.30 S,\; -0.30,\; 1.00\bigr)$$

- $C$: completion (`0` or `1`)
- $R$: replay after completion (`0` or `1`)
- $P$: explicit like without dislike (`0` or `1`)
- $A$: fraction of items answered (`0..1`)
- $S$: early skip before starting (`0` or `1`, mutually exclusive with completion/answers)

Rewards are normalized into `[0, 1]` to update conservative Beta posteriors (`alpha=2.0, beta=2.0` initially).

## Thompson Sampling & Guardrails

- **Minimum exploration floor (`0.10`):** Mixes posterior win probabilities with a uniform baseline.
- **Minimum evidence threshold (`5` observations):** Retains balanced allocation until enough observations accumulate.
- **Maximum shift per cycle (`±0.15`):** Prevents destabilizing weight swings from small or noisy batches.
- **Quality floor (`75.0/100`):** Down-weights strategies producing lower-quality content regardless of engagement.
- **Distributed mutex + incremental UTC checkpoints:** Prevents overlapping learning cycles and double-counted events.
- **Provenance isolation & rollback:** `real` and `synthetic` cycles maintain separate `strategy_statistics` rows and snapshot weights. Cross-provenance rollback raises HTTP `409`, and rolling back a `synthetic` cycle never mutates global `real` strategy weights.

## Recommendation Baseline

Feed ranking combines normalized signals (personal category preference, Bayesian/smoothed engagement, content quality, trend relevance, freshness) with cold-start diversity re-ranking and an exploration quota. Every feed item includes explainable reason codes (`CATEGORY_PREFERENCE`, `HIGH_QUALITY`, `TRENDING_TOPIC`, `FRESH_CONTENT`, `EXPLORATION`).

Impression-attributed `start_rate` divides only impression-linked starts by impressions (clamped at `100%`) so direct-URL plays do not skew feed conversion metrics.

## Deterministic Player Simulation

To verify closed-loop behavior without real user traffic, run:

```bash
python scripts/simulate_players.py --players 100 --rounds 10 --seed 42
```

All simulated events are tagged `provenance="synthetic"` and isolated in analytics and Studio Learning views.
