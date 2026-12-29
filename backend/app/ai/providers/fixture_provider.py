"""Deterministic offline fixture provider (explicitly marked is_fixture=True).

Never presented as live LLM output. Used in demo mode, CI, and reproducible benchmarks.
"""

from __future__ import annotations

import json
import time
from typing import Any

from app.ai.providers.base import GenerationResult
from app.core.metrics import metrics
from app.utils.text import extract_keywords, scramble_word_deterministic


def _build_evidence_based_mc(
    topic_title: str,
    category: str,
    difficulty: str,
    question_count: int,
    evidence: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    count = max(3, min(question_count, 5))
    ev_id = evidence[0]["id"] if evidence else "evidence-none"
    ev_text = (evidence[0].get("excerpt") or "") if evidence else ""

    lower_topic = topic_title.lower()
    if "webb" in lower_topic or "telescope" in lower_topic or "exoplanet" in lower_topic:
        pool = [
            {
                "id": "q1",
                "question": "Which primary region of the electromagnetic spectrum does the James Webb Space Telescope observe?",
                "options": ["Ultraviolet", "Infrared", "Gamma rays", "Visible only"],
                "correct_option_index": 1,
                "explanation": "Webb observes primarily in infrared wavelengths to peer through cosmic dust and detect redshifted light.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q2",
                "question": "Where is the James Webb Space Telescope stationed relative to Earth and the Sun?",
                "options": ["Low Earth orbit", "Lunar polar orbit", "Sun-Earth L2 point", "Mars transfer orbit"],
                "correct_option_index": 2,
                "explanation": "Webb orbits the Sun-Earth second Lagrange point (L2), about 1.5 million km from Earth.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q3",
                "question": "What protects Webb's mirrors and instruments from heat radiated by the Sun, Earth, and Moon?",
                "options": ["A five-layer sunshield", "A titanium dome", "Liquid nitrogen tanks", "A magnetic deflector"],
                "correct_option_index": 0,
                "explanation": "Webb deploys a five-layer kite-shaped sunshield to keep its instruments passively cooled.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q4",
                "question": "Why are Webb's 18 hexagonal mirror segments coated with a thin layer of gold?",
                "options": ["To resist micrometeorites", "To maximize infrared reflectivity", "To reduce launch weight", "To absorb ultraviolet rays"],
                "correct_option_index": 1,
                "explanation": "Gold reflects infrared light far more efficiently than bare beryllium or aluminum.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q5",
                "question": "Which method lets Webb identify molecules inside an exoplanet's atmosphere?",
                "options": ["Sonar mapping", "Transmission spectroscopy", "Seismic telemetry", "Radio triangulation"],
                "correct_option_index": 1,
                "explanation": "Transmission spectroscopy measures how starlight is absorbed at specific wavelengths as it passes through a planet's atmosphere.",
                "evidence_ids": [ev_id],
            },
        ]
        return pool[:count]

    if "solid-state" in lower_topic or "battery" in lower_topic or "ev" in lower_topic:
        pool = [
            {
                "id": "q1",
                "question": "What replaces the liquid electrolyte inside a solid-state lithium battery?",
                "options": ["Pressurized steam", "A solid conductive material", "Liquid mercury", "Carbon fiber mesh"],
                "correct_option_index": 1,
                "explanation": "Solid-state cells substitute flammable liquid electrolytes with ceramic, glass, or solid polymer conductors.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q2",
                "question": "Which safety risk do solid electrolytes aim to reduce compared with conventional lithium-ion cells?",
                "options": ["Thermal runaway fires", "GPS signal interference", "Acoustic resonance", "Static discharge on tires"],
                "correct_option_index": 0,
                "explanation": "Removing volatile organic liquid solvents lowers flammability and thermal runaway risk.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q3",
                "question": "Which needle-like metallic growth can short-circuit lithium-metal anodes if not suppressed?",
                "options": ["Stalagmites", "Dendrites", "Isotopes", "Polymers"],
                "correct_option_index": 1,
                "explanation": "Lithium dendrites can grow across the separator and bridge anode and cathode, causing internal shorts.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "q4",
                "question": "What key engineering trade-off still challenges mass production of sulfide solid-state cells?",
                "options": ["Maintaining solid-to-solid interfacial contact", "Preventing evaporation in vacuum", "Finding enough atmospheric nitrogen", "Excess solar panel glare"],
                "correct_option_index": 0,
                "explanation": "Unlike liquids, solid materials do not flow naturally to maintain contact as electrodes expand and contract during cycling.",
                "evidence_ids": [ev_id],
            },
        ]
        return pool[:count]

    # Dynamic evidence-anchored fallback for arbitrary user/trend topics.
    keywords = extract_keywords(f"{topic_title} {ev_text}", max_keywords=8)
    while len(keywords) < 4:
        keywords.append(["system", "research", "design", "evidence"][len(keywords)])

    snippets = [s.strip() for s in ev_text.replace("!", ".").split(".") if len(s.strip()) > 25]
    primary_fact = snippets[0] if snippets else f"{topic_title} is an active topic in {category}."
    secondary_fact = snippets[1] if len(snippets) > 1 else f"Recent notes highlight {keywords[0]} and {keywords[1]}."

    pool = [
        {
            "id": "q1",
            "question": f"Which key focus term is highlighted in the cited brief on this {category} topic?",
            "options": [
                keywords[0].title(),
                "Deep-sea volcanic mining",
                "18th-century maritime flags",
                "Medieval masonry joints",
            ],
            "correct_option_index": 0,
            "explanation": f"Grounded excerpt: {primary_fact[:220]}",
            "evidence_ids": [ev_id],
        },
        {
            "id": "q2",
            "question": f"Which domain category best matches {topic_title}?",
            "options": [
                category.title(),
                "Underwater horticulture" if category != "nature" else "Orbital finance",
                "Renaissance fresco restoration" if category != "culture" else "Cryogenic welding",
                "Ancient cartography" if category != "geography" else "Acoustic levitation",
            ],
            "correct_option_index": 0,
            "explanation": f"This topic is classified under {category.title()} from observed metadata.",
            "evidence_ids": [ev_id],
        },
        {
            "id": "q3",
            "question": "Which supporting concept appears alongside the main theme in the source excerpt?",
            "options": [
                "Steam locomotive valves",
                keywords[1].title(),
                "Lunar soil concrete",
                "Baroque harpsichord tuning",
            ],
            "correct_option_index": 1,
            "explanation": f"Supporting excerpt: {secondary_fact[:220]}",
            "evidence_ids": [ev_id],
        },
        {
            "id": "q4",
            "question": "What should a reader verify before treating new claims on this topic as established fact?",
            "options": [
                "Only headline punctuation",
                "Whether the title rhymes",
                "Primary cited evidence and source date",
                "Background page color",
            ],
            "correct_option_index": 2,
            "explanation": "Checking primary evidence and observation timestamps helps distinguish verified facts from speculation.",
            "evidence_ids": [ev_id],
        },
    ]
    return pool[:count]


def _build_fixture_game(context: dict[str, Any]) -> dict[str, Any]:
    topic_title = context.get("topic_title", "Space Science")
    category = context.get("category", "science")
    game_type = context.get("game_type", "multiple_choice")
    difficulty = context.get("difficulty", "medium")
    question_count = int(context.get("question_count", 4))
    evidence = context.get("evidence", [])
    ev_id = evidence[0]["id"] if evidence else "evidence-none"
    simulate_retry_demo = bool(context.get("simulate_retry_demo", False))
    attempt_number = int(context.get("attempt_number", 1))

    # When demoing the retry loop explicitly, attempt 1 intentionally outputs a duplicate option
    # so the REAL deterministic playability validator rejects attempt 1 and triggers attempt 2!
    if simulate_retry_demo and attempt_number == 1 and game_type == "multiple_choice":
        qs = _build_evidence_based_mc(topic_title, category, difficulty, question_count, evidence)
        if qs:
            qs[0]["options"][3] = qs[0]["options"][1]
        return {
            "schema_version": "1.0",
            "game_type": "multiple_choice",
            "title": f"{topic_title[:60]} Quick Check",
            "description": f"Draft attempt for {topic_title} (contains duplicate option to demonstrate validation gate retry).",
            "category": category,
            "difficulty": difficulty,
            "estimated_duration_seconds": 45,
            "time_limit_seconds": 90,
            "questions": qs,
        }

    if game_type == "true_false":
        return {
            "schema_version": "1.0",
            "game_type": "true_false",
            "title": f"{topic_title[:56]}: Fact or Myth",
            "description": f"Rapid true-or-false verification round grounded in {topic_title}.",
            "category": category,
            "difficulty": difficulty,
            "estimated_duration_seconds": 35,
            "time_limit_seconds": 75,
            "statements": [
                {
                    "id": "s1",
                    "statement": "The James Webb Space Telescope operates primarily in the infrared spectrum." if "webb" in topic_title.lower() else f"Claims about {topic_title} require source-linked evidence before automatic publication.",
                    "correct_answer": True,
                    "explanation": "Evidence-grounded verification checks primary sources rather than relying on plausible phrasing.",
                    "evidence_ids": [ev_id],
                },
                {
                    "id": "s2",
                    "statement": "A single unverified rumor is sufficient to prove a scientific breakthrough." if "webb" in topic_title.lower() else f"Topic metadata from {category.title()} always guarantees factual accuracy without checks.",
                    "correct_answer": False,
                    "explanation": "Independent, credible evidence is required; insufficient evidence is never treated as proof.",
                    "evidence_ids": [ev_id],
                },
                {
                    "id": "s3",
                    "statement": f"Checking observation timestamps helps assess whether news about {topic_title} is current.",
                    "correct_answer": True,
                    "explanation": "Recency signals rely on verified observation dates rather than fabricated popularity.",
                    "evidence_ids": [ev_id],
                },
                {
                    "id": "s4",
                    "statement": "Every trend item should skip safety screening if it has a high engagement score.",
                    "correct_answer": False,
                    "explanation": "Mandatory safety and accuracy gates always override numerical quality or engagement scores.",
                    "evidence_ids": [ev_id],
                },
            ][: max(3, min(question_count, 5))],
        }

    if game_type == "word_scramble":
        keywords = extract_keywords(
            f"{topic_title} {(evidence[0].get('excerpt') if evidence else '')}", max_keywords=8
        )
        words = [w.upper() for w in keywords if 5 <= len(w) <= 11][:4]
        defaults = [
            ("ORBIT", "A curved gravitational path around a celestial body."),
            ("PRISM", "An optical element that disperses light into its spectrum."),
            ("CIPHER", "A systematic method for encoding messages."),
            ("VECTOR", "A mathematical quantity with magnitude and direction."),
        ]
        puzzles = []
        for idx in range(max(3, min(question_count, 4))):
            if idx < len(words):
                ans = words[idx]
                hint = f"Key {category} term from this topic brief ({len(ans)} letters)."
            else:
                ans, hint = defaults[idx % len(defaults)]
            puzzles.append(
                {
                    "id": f"w{idx + 1}",
                    "answer": ans,
                    "scrambled": scramble_word_deterministic(ans, seed=f"{topic_title}:{idx}"),
                    "hint": hint,
                    "explanation": f"'{ans}' appears in the context of {topic_title}.",
                    "evidence_ids": [ev_id],
                }
            )
        return {
            "schema_version": "1.0",
            "game_type": "word_scramble",
            "title": f"{topic_title[:56]} Word Sprint",
            "description": f"Unscramble key vocabulary drawn from {topic_title}.",
            "category": category,
            "difficulty": difficulty,
            "estimated_duration_seconds": 45,
            "time_limit_seconds": 120,
            "puzzles": puzzles,
        }

    if game_type == "matching":
        pairs = [
            {
                "id": "p1",
                "left": "Evidence Grounding",
                "right": "Linking each claim to a retrieved source",
                "explanation": "Claims must trace back to stored evidence excerpts.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "p2",
                "left": "Hard Gate",
                "right": "Mandatory rule that blocks publication on failure",
                "explanation": "Critical safety or factuality failures override aggregate scores.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "p3",
                "left": "Thompson Sampling",
                "right": "Balances exploration and exploitation via posteriors",
                "explanation": "Updates strategy allocation incrementally from bounded rewards.",
                "evidence_ids": [ev_id],
            },
            {
                "id": "p4",
                "left": "Idempotency Key",
                "right": "Prevents duplicate writes on retried requests",
                "explanation": "Essential for at-least-once background delivery and event logs.",
                "evidence_ids": [ev_id],
            },
        ]
        if "space" in category or "webb" in topic_title.lower():
            pairs = [
                {"id": "p1", "left": "Infrared Optics", "right": "Sees through cosmic dust clouds", "explanation": "Longer wavelengths penetrate dust better than visible light.", "evidence_ids": [ev_id]},
                {"id": "p2", "left": "Lagrange Point L2", "right": "Stable orbit 1.5M km from Earth", "explanation": "Allows the sunshield to block Sun, Earth, and Moon together.", "evidence_ids": [ev_id]},
                {"id": "p3", "left": "Spectroscopy", "right": "Reads atmospheric chemical fingerprints", "explanation": "Measures wavelength-specific absorption lines.", "evidence_ids": [ev_id]},
                {"id": "p4", "left": "Gold Coating", "right": "Maximizes infrared mirror reflectivity", "explanation": "A microscopic gold layer improves IR efficiency.", "evidence_ids": [ev_id]},
            ]
        return {
            "schema_version": "1.0",
            "game_type": "matching",
            "title": f"{topic_title[:56]} Concept Match",
            "description": f"Pair each core idea from {topic_title} with its exact role.",
            "category": category,
            "difficulty": difficulty,
            "estimated_duration_seconds": 50,
            "time_limit_seconds": 120,
            "pairs": pairs[: max(3, min(question_count, 5))],
        }

    qs = _build_evidence_based_mc(topic_title, category, difficulty, question_count, evidence)
    return {
        "schema_version": "1.0",
        "game_type": "multiple_choice",
        "title": f"{topic_title[:58]} Challenge",
        "description": f"Evidence-grounded {difficulty} trivia exploring {topic_title}.",
        "category": category,
        "difficulty": difficulty,
        "estimated_duration_seconds": 45,
        "time_limit_seconds": 90,
        "questions": qs,
    }


class FixtureProvider:
    """Offline deterministic generator clearly marked as fixture mode."""

    name = "fixture"
    model_id = "deterministic-fixture-v1"
    is_fixture = True

    async def generate_structured(
        self,
        prompt: str,
        *,
        response_schema: dict[str, Any],
        prompt_version: str,
        timeout_seconds: int = 45,
        context: dict[str, Any] | None = None,
    ) -> GenerationResult:
        started = time.perf_counter()
        ctx = context or {}
        stage = ctx.get("stage", "generation")

        if stage == "concept":
            topic_title = ctx.get("topic_title", "Space Science")
            category = ctx.get("category", "science")
            game_type = ctx.get("game_type", "multiple_choice")
            difficulty = ctx.get("difficulty", "medium")
            evidence = ctx.get("evidence", [])
            parsed = {
                "topic": topic_title,
                "title": f"{topic_title[:58]} Challenge",
                "game_type": game_type,
                "category": category,
                "audience": ctx.get("target_audience", "curious general players"),
                "difficulty": difficulty,
                "estimated_duration_seconds": 45,
                "objective": f"Test core verified understanding of {topic_title} with clear explanations.",
                "required_evidence_ids": [e["id"] for e in evidence[:3]],
            }
        else:
            parsed = _build_fixture_game(ctx)

        raw = json.dumps(parsed)
        duration_ms = max(12, int((time.perf_counter() - started) * 1000))
        metrics.record_llm(self.name, "ok", duration_ms)
        # Token counts and cost are intentionally None for offline fixtures (never fabricated).
        return GenerationResult(
            parsed=parsed,
            raw_text=raw,
            provider=self.name,
            model_id=self.model_id,
            prompt_version=prompt_version,
            is_fixture=True,
            duration_ms=duration_ms,
            input_tokens=None,
            output_tokens=None,
            estimated_cost_usd=None,
            metadata={"note": "Deterministic offline fixture output — not a live LLM call."},
        )
