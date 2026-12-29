# DubLoop — Learning Engine & Strategy Optimizer

DubLoop improves **content selection and generation strategy allocation** (prompt versions, game types, difficulty, topic mode) using a closed feedback loop — it does **not** retrain underlying LLM weights.

## Bounded Reward Function
$$\text{Reward} = \operatorname{clip}\bigl(0.45 C + 0.20 R + 0.20 P + 0.15 A - 0.30 S,\; -0.30,\; 1.00\bigr)$$
- $C$: completion (`0` or `1`)
- $R$: replay after completion (`0` or `1`)
- $P$: explicit like without dislike (`0` or `1`)
- $A$: fraction of items answered (`0..1`)
- $S$: early skip before starting (`0` or `1`, mutually exclusive with completion/answers)

Normalized into `[0, 1]` to update conservative Beta posteriors (`alpha=2.0, beta=2.0` initially).

## Thompson Sampling & Guardrails
- **Minimum exploration floor** (`0.10`): mixes target win probabilities with a uniform exploration baseline.
- **Minimum evidence threshold** (`5` observations): holds balanced weights until enough observations arrive.
- **Maximum shift per cycle** (`±0.15`): prevents destabilizing swings from noisy batches.
- **Quality floor** (`75.0/100`): down-weights strategies generating low-quality content regardless of clicks.
- **Distributed mutex + incremental checkpoints**: prevents overlapping jobs and double-counted events.
- **Human override & rollback**: operators can revert to prior snapshots at any time.
- **Strict provenance separation**: `real` and `synthetic` cycles maintain separate `strategy_statistics` rows.
