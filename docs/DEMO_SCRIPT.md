# DubLoop — 60-Second Demo Walkthrough

> **Note:** In offline mode without `GEMINI_API_KEY` or `GROQ_API_KEY`, label generation outputs as deterministic `fixture` mode and simulated engagement as `synthetic`.

- **0–8s (Problem & Feed):** Open `/play`. Show bite-sized verified trivia, true/false, word sprint, and matching cards with recommendation reason codes and keyboard/button feed navigation.
- **8–18s (Trend Intelligence):** Sign in as Operator at `/auth/login`, open `/studio/trends`. Click a trend topic to inspect normalized score components (`recency`, `independent_sources`, `source_quality`, `novelty`) and note growth is `N/A` when unmeasured.
- **18–32s (Generate & Pipeline):** Click **Generate Game from Topic** → enable **Demonstrate retry gate** → **Launch Generation Job**. Watch the live timeline poll through retrieval, concept, validation, retry, quality scoring, and decision.
- **32–42s (Evaluation Gates & Rejection):** Open `/studio/evaluations`. Show a `REJECTED` contradicted/impossible-scramble fixture (confirming publication is blocked even via Studio Publish button → HTTP `409`), then inspect the **Initial vs Improved Regeneration Comparison** diff and all **5 Core Questions**.
- **42–52s (Play & Record Events):** Play a verified game at `/play/[gameId]`, complete it, show review explanations and `/studio/analytics` displaying provenance separation (`real` vs `synthetic`).
- **52–60s (Closed-Loop Learning):** Open `/studio/learning` (with `synthetic` simulation data populated via `scripts/simulate_players.py --players 100 --rounds 10 --seed 42`), inspect previous vs current Thompson Sampling weights, triggered guardrails, and cycle rationale explaining *why* allocations shifted.
