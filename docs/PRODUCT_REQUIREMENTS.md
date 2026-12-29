# DubLoop — Product Requirements Document

## Problem Statement
Conventional short-form feeds optimize passive watch time. DubLoop is an independent prototype exploring an **active, closed-loop interactive content engine**: discovering emerging topics, grounding facts in cited evidence, generating structured playable games, gating publication via multi-stage evaluation, measuring player behavior, and improving generation strategy allocation using feedback.

## Core Product Principle — The Five Inspectable Questions
Every generated game answers five questions inside DubLoop Studio:
1. **Why was this game generated?** (Trend topic, score, strategy, concept)
2. **Is its content accurate?** (Cited evidence & per-claim verdict: `supported`, `contradicted`, `insufficient_evidence`, `not_applicable`)
3. **Is it genuinely playable?** (Deterministic game-type invariants)
4. **How did players respond?** (Real vs synthetic engagement metrics with explicit denominators)
5. **What should the system do differently next time?** (Next-cycle reward signal & strategy rationale)

## Two Distinct Experiences
- **DubLoop Play** (consumer, mobile-first): Landing, Feed (`/play`), Active Gameplay (`/play/[gameId]`), Discover (`/discover`), Leaderboard (`/leaderboard`), Profile (`/profile`), Auth (`/auth/*`).
- **DubLoop Studio** (operator, RBAC-protected): Overview, Trend Intelligence, Content Generator, Content Library, AI Evaluations, Experiments, Player Analytics, Learning Engine, System Health.

## Non-Goals & Integrity Constraints
- Zero execution of AI-generated JavaScript or HTML.
- Zero fabricated search volumes, live LLM costs, user counts, or benchmark wins.
- Synthetic simulation events are strictly isolated under `provenance='synthetic'`.
