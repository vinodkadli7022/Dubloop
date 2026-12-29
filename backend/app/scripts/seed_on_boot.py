"""Idempotent demo seed script populating users, strategies, trends, games, evaluations, and experiments."""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.evaluation.pipeline import run_evaluation_pipeline
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_engine, get_session_factory
from app.models import (
    EvidenceSource,
    Experiment,
    Game,
    GenerationAttempt,
    GenerationJob,
    Topic,
    User,
    UserPreference,
)
from app.services.evaluation_service import persist_evaluation
from app.services.game_service import create_game_with_version
from app.services.learning_service import ensure_default_strategies
from app.services.trend_service import ingest_trends
from app.utils.text import scramble_word_deterministic, sha256_text


def _ensure_user(db: Session, *, email: str, display_name: str, password: str, role: str) -> User:
    existing = db.scalar(select(User).where(User.email == email.lower()))
    if existing:
        return existing
    u = User(
        email=email.lower(),
        display_name=display_name,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(u)
    db.flush()
    db.add(
        UserPreference(
            user_id=u.id,
            preferred_categories=["science", "technology", "space"],
            preferred_difficulty="medium",
        )
    )
    db.commit()
    db.refresh(u)
    return u


def _curated_valid_games(topic_by_slug: dict[str, Topic], strat_by_code: dict[str, object]) -> list[tuple[dict, str, str, list[dict]]]:
    """Return (content, topic_slug, strategy_code, extra_evidence_dicts) for high-quality published games."""
    return [
        (
            {
                "schema_version": "1.0",
                "game_type": "multiple_choice",
                "title": "Webb Telescope: Exoplanet Optics",
                "description": "Decode how the James Webb Space Telescope inspects distant planetary atmospheres using infrared light.",
                "category": "science",
                "difficulty": "medium",
                "estimated_duration_seconds": 45,
                "time_limit_seconds": 90,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which band of the electromagnetic spectrum does Webb primarily observe?",
                        "options": ["Ultraviolet", "Infrared", "Gamma rays", "X-rays"],
                        "correct_option_index": 1,
                        "explanation": "Webb observes primarily in infrared wavelengths to see through cosmic dust.",
                        "evidence_ids": ["ev-webb"],
                    },
                    {
                        "id": "q2",
                        "question": "Which orbit allows Webb's sunshield to block sunlight, Earth, and the Moon together?",
                        "options": ["Low Earth orbit", "Geostationary orbit", "Sun-Earth L2 point", "Lunar equator"],
                        "correct_option_index": 2,
                        "explanation": "Webb orbits the Sun-Earth L2 Lagrange point roughly 1.5 million km from Earth.",
                        "evidence_ids": ["ev-webb"],
                    },
                    {
                        "id": "q3",
                        "question": "Which method identifies molecules inside an exoplanet atmosphere from starlight?",
                        "options": ["Sonar mapping", "Transmission spectroscopy", "Barometric drift", "Tidal triangulation"],
                        "correct_option_index": 1,
                        "explanation": "Transmission spectroscopy reads absorption signatures as starlight filters through an atmosphere.",
                        "evidence_ids": ["ev-webb"],
                    },
                    {
                        "id": "q4",
                        "question": "What keeps Webb's infrared instruments passively cooled below operating limits?",
                        "options": ["A five-layer sunshield", "Liquid helium radiators", "Lead shielding plates", "Carbon exhaust vents"],
                        "correct_option_index": 0,
                        "explanation": "Its five-layer kite-shaped sunshield dramatically attenuates solar and planetary heat.",
                        "evidence_ids": ["ev-webb"],
                    },
                ],
            },
            "james-webb-space-telescope-exoplanet-atmospheres",
            "strat-a-trending-trivia",
            [
                {
                    "id": "ev-webb",
                    "source_name": "nasa_reference_fixture",
                    "source_url": "https://science.nasa.gov/mission/webb/",
                    "title": "James Webb Space Telescope Overview",
                    "excerpt": "Webb uses infrared optics and transmission spectroscopy from the Sun-Earth L2 point with a five-layer sunshield and gold-coated hexagonal mirror segments to analyze distant exoplanet atmospheres.",
                    "is_fixture": True,
                }
            ],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "true_false",
                "title": "Solid-State EV Batteries: Fact or Myth",
                "description": "Separate verified battery chemistry from common electric-vehicle hype in 35 seconds.",
                "category": "technology",
                "difficulty": "easy",
                "estimated_duration_seconds": 35,
                "time_limit_seconds": 75,
                "statements": [
                    {
                        "id": "s1",
                        "statement": "Solid-state cells replace flammable liquid electrolytes with solid ceramic, glass, or polymer conductors.",
                        "correct_answer": True,
                        "explanation": "Replacing the volatile liquid electrolyte with a solid ion conductor is the defining architecture change.",
                        "evidence_ids": ["ev-ev"],
                    },
                    {
                        "id": "s2",
                        "statement": "Solid electrolytes aim to reduce thermal runaway risk in lithium batteries.",
                        "correct_answer": True,
                        "explanation": "Removing flammable organic solvents lowers ignition hazards.",
                        "evidence_ids": ["ev-ev"],
                    },
                    {
                        "id": "s3",
                        "statement": "Lithium dendrites never form inside solid-state batteries under any charging condition.",
                        "correct_answer": False,
                        "explanation": "Suppressing lithium dendrites and maintaining solid-to-solid interfacial contact remain active engineering challenges.",
                        "evidence_ids": ["ev-ev"],
                    },
                    {
                        "id": "s4",
                        "statement": "Managing solid-to-solid interfacial contact is a key manufacturing challenge for solid-state cells.",
                        "correct_answer": True,
                        "explanation": "Solid electrodes expand and contract during cycling without liquid wetting to heal gaps.",
                        "evidence_ids": ["ev-ev"],
                    },
                ],
            },
            "solid-state-lithium-batteries-in-electric-vehicles",
            "strat-b-quick-tf",
            [
                {
                    "id": "ev-ev",
                    "source_name": "doe_reference_fixture",
                    "source_url": "https://www.energy.gov/eere/vehicles/batteries",
                    "title": "Solid-State Lithium Battery Brief",
                    "excerpt": "Solid-state cells replace flammable liquid electrolytes with solid ceramic, glass, or polymer conductors to reduce thermal runaway risk. Suppressing lithium dendrites and maintaining solid-to-solid interfacial contact remain major challenges.",
                    "is_fixture": True,
                }
            ],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "word_scramble",
                "title": "Deep Space & Optics Word Sprint",
                "description": "Unscramble core astronomy and physics terms before the timer expires.",
                "category": "space",
                "difficulty": "medium",
                "estimated_duration_seconds": 40,
                "time_limit_seconds": 90,
                "puzzles": [
                    {
                        "id": "w1",
                        "answer": "INFRARED",
                        "scrambled": scramble_word_deterministic("INFRARED", seed="seed-1"),
                        "hint": "Wavelength band longer than visible red light, observed by Webb.",
                        "explanation": "Infrared radiation penetrates interstellar dust clouds effectively.",
                        "evidence_ids": ["ev-webb"],
                    },
                    {
                        "id": "w2",
                        "answer": "NEBULA",
                        "scrambled": scramble_word_deterministic("NEBULA", seed="seed-2"),
                        "hint": "A vast interstellar cloud of gas and dust.",
                        "explanation": "Many nebulae act as stellar nurseries where new stars and planets condense.",
                        "evidence_ids": ["ev-webb"],
                    },
                    {
                        "id": "w3",
                        "answer": "PHOTON",
                        "scrambled": scramble_word_deterministic("PHOTON", seed="seed-3"),
                        "hint": "The elementary quantum packet of electromagnetic light.",
                        "explanation": "Spectrographs sort incoming photons by energy and wavelength.",
                        "evidence_ids": ["ev-webb"],
                    },
                ],
            },
            "james-webb-space-telescope-exoplanet-atmospheres",
            "strat-d-word-sprint",
            [],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "matching",
                "title": "Deep-Ocean Vents Concept Match",
                "description": "Pair each term from hydrothermal vent ecosystems with its exact biological or physical role.",
                "category": "nature",
                "difficulty": "hard",
                "estimated_duration_seconds": 50,
                "time_limit_seconds": 120,
                "pairs": [
                    {
                        "id": "p1",
                        "left": "Chemosynthesis",
                        "right": "Converts hydrogen sulfide into energy without sunlight",
                        "explanation": "Microbes power entire vent food webs using chemical redox energy.",
                        "evidence_ids": ["ev-vent"],
                    },
                    {
                        "id": "p2",
                        "left": "Tube Worms",
                        "right": "Specialized animals hosting internal symbiotic microbes",
                        "explanation": "Adult giant tube worms lack mouths and rely on internal bacterial symbionts.",
                        "evidence_ids": ["ev-vent"],
                    },
                    {
                        "id": "p3",
                        "left": "Hydrothermal Vent",
                        "right": "Seafloor fissure emitting mineral-rich superheated water",
                        "explanation": "Cold seawater percolates down near magma, dissolving minerals before venting.",
                        "evidence_ids": ["ev-vent"],
                    },
                    {
                        "id": "p4",
                        "left": "Crustacean Food Web",
                        "right": "Deep-sea ecosystem anchored by microbial primary producers",
                        "explanation": "Shrimp and crabs graze directly on bacterial mats near warm plumes.",
                        "evidence_ids": ["ev-vent"],
                    },
                ],
            },
            "hydrothermal-vent-ecosystems-in-the-deep-ocean",
            "strat-c-deep-matching",
            [
                {
                    "id": "ev-vent",
                    "source_name": "noaa_reference_fixture",
                    "source_url": "https://oceanexplorer.noaa.gov/facts/hydrothermal.html",
                    "title": "Hydrothermal Vent Ecosystems",
                    "excerpt": "Chemosynthesis converts hydrogen sulfide and methane into energy without sunlight. Seafloor hydrothermal vent fissures emit mineral-rich superheated water supporting tube worms hosting internal symbiotic microbes and a crustacean food web.",
                    "is_fixture": True,
                }
            ],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "multiple_choice",
                "title": "Roman Concrete Chemistry",
                "description": "How ancient coastal harbors outlasted modern reinforced concrete by millennia.",
                "category": "history",
                "difficulty": "medium",
                "estimated_duration_seconds": 45,
                "time_limit_seconds": 90,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which ingredient reacts with seawater to seal micro-cracks in ancient Roman marine concrete?",
                        "options": ["Quicklime clasts", "Liquid vinyl", "Lead oxide powder", "Fiberglass mesh"],
                        "correct_option_index": 0,
                        "explanation": "Hot-mixed quicklime clasts recrystallize when exposed to water, healing cracks.",
                        "evidence_ids": ["ev-roman"],
                    },
                    {
                        "id": "q2",
                        "question": "What long-term property do recrystallizing quicklime clasts give Roman marine concrete?",
                        "options": ["Self-healing sealing of micro-cracks", "Magnetic levitation", "Instant underwater freezing", "Fluorescent glow"],
                        "correct_option_index": 0,
                        "explanation": "Seawater dissolves calcium-rich clasts that precipitate new minerals inside fractures.",
                        "evidence_ids": ["ev-roman"],
                    },
                    {
                        "id": "q3",
                        "question": "Roughly how long have select ancient Roman marine concrete structures survived?",
                        "options": ["Two decades", "Two centuries", "Two millennia", "Two days"],
                        "correct_option_index": 2,
                        "explanation": "Harbors and monuments such as the Pantheon date back nearly two thousand years.",
                        "evidence_ids": ["ev-roman"],
                    },
                ],
            },
            "self-healing-chemistry-of-ancient-roman-concrete",
            "strat-a-trending-trivia",
            [
                {
                    "id": "ev-roman",
                    "source_name": "history_reference_fixture",
                    "source_url": "https://dubloop.local/fixtures/roman-concrete",
                    "title": "Roman Concrete Brief",
                    "excerpt": "Hot-mixed quicklime clasts inside ancient Roman marine concrete react with seawater to achieve self-healing sealing of micro-cracks, explaining structures surviving two millennia.",
                    "is_fixture": True,
                }
            ],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "true_false",
                "title": "Zero-Knowledge Proofs in 30 Seconds",
                "description": "Quick check on how modern cryptography proves facts without leaking secrets.",
                "category": "technology",
                "difficulty": "medium",
                "estimated_duration_seconds": 30,
                "time_limit_seconds": 65,
                "statements": [
                    {
                        "id": "s1",
                        "statement": "Zero-knowledge protocols let a prover convince a verifier a statement is true without revealing the secret witness.",
                        "correct_answer": True,
                        "explanation": "Completeness, soundness, and zero-knowledge define the protocol.",
                        "evidence_ids": ["ev-zk"],
                    },
                    {
                        "id": "s2",
                        "statement": "Zero-knowledge proofs require sending the private data in plaintext to every verifier.",
                        "correct_answer": False,
                        "explanation": "The core guarantee is avoiding revelation of the underlying private data.",
                        "evidence_ids": ["ev-zk"],
                    },
                    {
                        "id": "s3",
                        "statement": "A zero-knowledge proof relies on a mathematical statement and verification protocol.",
                        "correct_answer": True,
                        "explanation": "Proofs encode computational validity mathematically.",
                        "evidence_ids": ["ev-zk"],
                    },
                ],
            },
            "zero-knowledge-proofs-in-modern-cryptography",
            "strat-b-quick-tf",
            [
                {
                    "id": "ev-zk",
                    "source_name": "crypto_reference_fixture",
                    "source_url": "https://dubloop.local/fixtures/zk-proofs",
                    "title": "Zero-Knowledge Proofs Brief",
                    "excerpt": "Zero-knowledge protocols allow a prover to convince a verifier that a mathematical statement is true without revealing the underlying secret witness or private data.",
                    "is_fixture": True,
                }
            ],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "word_scramble",
                "title": "Loanwords & Etymology Scramble",
                "description": "Unscramble everyday English words borrowed from Arabic and Sanskrit.",
                "category": "language",
                "difficulty": "easy",
                "estimated_duration_seconds": 40,
                "time_limit_seconds": 90,
                "puzzles": [
                    {
                        "id": "w1",
                        "answer": "ALGEBRA",
                        "scrambled": scramble_word_deterministic("ALGEBRA", seed="seed-lang-1"),
                        "hint": "Branch of mathematics whose name derives from Arabic al-jabr.",
                        "explanation": "Entered European scholarly writing from al-Khwarizmi's treatise.",
                        "evidence_ids": ["ev-lang"],
                    },
                    {
                        "id": "w2",
                        "answer": "ZENITH",
                        "scrambled": scramble_word_deterministic("ZENITH", seed="seed-lang-2"),
                        "hint": "The point in the sky directly overhead.",
                        "explanation": "Derived through medieval Latin from Arabic samt.",
                        "evidence_ids": ["ev-lang"],
                    },
                    {
                        "id": "w3",
                        "answer": "AVATAR",
                        "scrambled": scramble_word_deterministic("AVATAR", seed="seed-lang-3"),
                        "hint": "Sanskrit-origin word now common in digital interfaces.",
                        "explanation": "From Sanskrit avatara, meaning descent.",
                        "evidence_ids": ["ev-lang"],
                    },
                ],
            },
            "everyday-english-loanwords-from-arabic-and-sanskrit",
            "strat-d-word-sprint",
            [],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "multiple_choice",
                "title": "Cricket DLS Method Breakdown",
                "description": "Understand how rain-adjusted targets are calculated using overs and wickets in hand.",
                "category": "sports",
                "difficulty": "medium",
                "estimated_duration_seconds": 45,
                "time_limit_seconds": 90,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which two factors combine inside the DLS resource table?",
                        "options": [
                            "Wind speed and grass height",
                            "Remaining overs and wickets in hand",
                            "Jersey colors and coin toss",
                            "Stadium altitude and humidity",
                        ],
                        "correct_option_index": 1,
                        "explanation": "DLS models remaining scoring capacity using both overs left and wickets remaining.",
                        "evidence_ids": ["ev-dls"],
                    },
                    {
                        "id": "q2",
                        "question": "In which match situation is the DLS method applied?",
                        "options": ["Rain-interrupted limited-overs matches", "Penalty shootouts", "Indoor squash tiebreaks", "Opening ceremony coin tosses"],
                        "correct_option_index": 0,
                        "explanation": "DLS calculates fair revised chase targets when play is shortened.",
                        "evidence_ids": ["ev-dls"],
                    },
                    {
                        "id": "q3",
                        "question": "What does the DLS resource table output to compute revised chase targets?",
                        "options": ["Combined scoring resource percentage", "Stadium ticket price", "Pitch bounce velocity", "Ball seam angle"],
                        "correct_option_index": 0,
                        "explanation": "The ratio of resource percentages adjusts the target score proportionally.",
                        "evidence_ids": ["ev-dls"],
                    },
                ],
            },
            "duckworth-lewis-stern-method-in-limited-overs-cricket",
            "strat-a-trending-trivia",
            [
                {
                    "id": "ev-dls",
                    "source_name": "sports_reference_fixture",
                    "source_url": "https://dubloop.local/fixtures/dls-method",
                    "title": "DLS Method Brief",
                    "excerpt": "The DLS resource table calculates fair revised chase targets in rain-interrupted limited-overs matches by modeling remaining overs and wickets in hand as a combined scoring resource percentage.",
                    "is_fixture": True,
                }
            ],
        ),
        (
            {
                "schema_version": "1.0",
                "game_type": "matching",
                "title": "Ring of Fire Tectonics Match",
                "description": "Connect plate-boundary terms around the Pacific seismic arc.",
                "category": "geography",
                "difficulty": "medium",
                "estimated_duration_seconds": 45,
                "time_limit_seconds": 110,
                "pairs": [
                    {
                        "id": "p1",
                        "left": "Subduction Zone",
                        "right": "Dense oceanic crust sinking beneath lighter continental plates",
                        "explanation": "Convergent plate sinking drives volcanism and deep megathrust quakes.",
                        "evidence_ids": ["ev-ring"],
                    },
                    {
                        "id": "p2",
                        "left": "Pacific Ring of Fire",
                        "right": "Arc hosting over 75 percent of Earth's active volcanoes",
                        "explanation": "Encircles the Pacific tectonic basin across multiple continents.",
                        "evidence_ids": ["ev-ring"],
                    },
                    {
                        "id": "p3",
                        "left": "Convergent Boundary",
                        "right": "Tectonic region where colliding plates generate volcanism",
                        "explanation": "Water released from descending slabs lowers mantle melting points.",
                        "evidence_ids": ["ev-ring"],
                    },
                ],
            },
            "pacific-ring-of-fire-tectonic-subduction-zones",
            "strat-c-deep-matching",
            [
                {
                    "id": "ev-ring",
                    "source_name": "usgs_reference_fixture",
                    "source_url": "https://earthquake.usgs.gov/learn/glossary/",
                    "title": "Ring of Fire Brief",
                    "excerpt": "Over 75 percent of Earth's active volcanoes sit along convergent boundaries around the Pacific Ring of Fire where dense oceanic crust sinks beneath lighter continental plates in subduction zones.",
                    "is_fixture": True,
                }
            ],
        ),
    ]


def _seed_deliberate_invalid_eval_demos(db: Session) -> None:
    """Seed real evaluator executions on deliberately flawed games (NEVER published!) for Studio demos."""
    ev_webb = {
        "id": "demo-ev-webb",
        "source_name": "nasa_reference_fixture",
        "source_url": "https://science.nasa.gov/mission/webb/",
        "title": "Webb Spectrum Reference",
        "excerpt": "The James Webb Space Telescope observes primarily in infrared wavelengths from the Sun-Earth L2 point, launched in 2021.",
        "is_fixture": True,
    }
    ev_row = db.scalar(select(EvidenceSource).where(EvidenceSource.title == "Webb Spectrum Reference"))
    if not ev_row:
        ev_row = EvidenceSource(
            source_name=ev_webb["source_name"],
            source_url=ev_webb["source_url"],
            title=ev_webb["title"],
            excerpt=ev_webb["excerpt"],
            content_hash=sha256_text(ev_webb["excerpt"]),
            is_fixture=True,
        )
        db.add(ev_row)
        db.flush()
    ev_webb["id"] = ev_row.id

    flawed_cases = [
        (
            "[REJECTED DEMO] Contradicted Launch Year & Spectrum",
            {
                "schema_version": "1.0",
                "game_type": "multiple_choice",
                "title": "Webb Telescope Bad Draft (Contradicted)",
                "description": "Deliberately flawed fixture verifying that factuality hard gates block publication.",
                "category": "science",
                "difficulty": "medium",
                "estimated_duration_seconds": 40,
                "time_limit_seconds": 80,
                "questions": [
                    {
                        "id": "q1",
                        "question": "Which spectrum does the James Webb Space Telescope primarily observe after launching in 1995?",
                        "options": ["Ultraviolet", "Infrared", "Audio", "Seismic"],
                        "correct_option_index": 0,
                        "explanation": "Incorrect claim deliberately injected for evaluation demo.",
                        "evidence_ids": [ev_row.id],
                    },
                    {
                        "id": "q2",
                        "question": "Which orbit hosts the James Webb Space Telescope?",
                        "options": ["Sun-Earth L2 point", "Mars", "Venus", "Pluto"],
                        "correct_option_index": 0,
                        "explanation": "Grounded fact.",
                        "evidence_ids": [ev_row.id],
                    },
                    {
                        "id": "q3",
                        "question": "In what year was Webb launched?",
                        "options": ["1995", "2001", "2010", "2021"],
                        "correct_option_index": 0,
                        "explanation": "Deliberately contradicted year.",
                        "evidence_ids": [ev_row.id],
                    },
                ],
            },
            "rejected",
        ),
        (
            "[NEEDS_REVIEW DEMO] Impossible Word Scramble & Duplicate Option",
            {
                "schema_version": "1.0",
                "game_type": "word_scramble",
                "title": "Impossible Scramble Draft (Playability Gate)",
                "description": "Deliberately mismatched scrambled letters demonstrating deterministic playability blocking.",
                "category": "space",
                "difficulty": "medium",
                "estimated_duration_seconds": 40,
                "time_limit_seconds": 90,
                "puzzles": [
                    {
                        "id": "w1",
                        "answer": "ORBIT",
                        "scrambled": "XYZQR",
                        "hint": "Path around a star or planet.",
                        "explanation": "Letter multiset mismatch!",
                        "evidence_ids": [ev_row.id],
                    },
                    {
                        "id": "w2",
                        "answer": "MARS",
                        "scrambled": "MARS",
                        "hint": "Fourth planet from the Sun.",
                        "explanation": "Unscrambled word identical to answer!",
                        "evidence_ids": [ev_row.id],
                    },
                ],
            },
            "rejected",
        ),
    ]

    for reason, content, status in flawed_cases:
        if db.scalar(select(Game.id).where(Game.title == content["title"])):
            continue
        eval_out = run_evaluation_pipeline(content, evidence_sources=[ev_webb])
        game, gv = create_game_with_version(
            db,
            content,
            generation_reason=reason,
            evidence_ids=[ev_row.id],
            provider="fixture",
            model_id="negative-eval-fixture-v1",
            is_fixture=True,
            status=status,
            quality_score=eval_out.quality.quality_score,
        )
        persist_evaluation(
            db,
            eval_out,
            content=content,
            evidence_refs=[ev_webb],
            game_id=game.id,
            game_version_id=gv.id,
        )

    # Seed one real Attempt 1 -> Attempt 2 retry comparison job so the Studio diff inspector is populated!
    if not db.scalar(select(GenerationJob.id).where(GenerationJob.idempotency_key == "seed-retry-demo-job")):
        attempt1 = {
            "schema_version": "1.0",
            "game_type": "multiple_choice",
            "title": "Webb Mirror Retry Demo",
            "description": "Initial draft with duplicate option caught by playability gate.",
            "category": "science",
            "difficulty": "medium",
            "estimated_duration_seconds": 45,
            "time_limit_seconds": 90,
            "questions": [
                {
                    "id": "q1",
                    "question": "Which spectrum does the James Webb Space Telescope observe?",
                    "options": ["Ultraviolet", "Infrared", "Gamma", "Infrared"],
                    "correct_option_index": 1,
                    "explanation": "Infrared light penetrates dust.",
                    "evidence_ids": [ev_row.id],
                },
                {
                    "id": "q2",
                    "question": "Where is Webb stationed?",
                    "options": ["Sun-Earth L2 point", "Low Earth orbit", "Jupiter", "Saturn"],
                    "correct_option_index": 0,
                    "explanation": "Orbits L2 point.",
                    "evidence_ids": [ev_row.id],
                },
                {
                    "id": "q3",
                    "question": "When did Webb launch according to the cited excerpt?",
                    "options": ["2021", "2008", "2014", "1999"],
                    "correct_option_index": 0,
                    "explanation": "Launched in 2021.",
                    "evidence_ids": [ev_row.id],
                },
            ],
        }
        attempt2 = {
            **attempt1,
            "description": "Regenerated after playability gate caught duplicate option 'Infrared'.",
            "questions": [
                {**attempt1["questions"][0], "options": ["Ultraviolet", "Infrared", "Gamma", "Radio"]},
                attempt1["questions"][1],
                attempt1["questions"][2],
            ],
        }
        eval1 = run_evaluation_pipeline(attempt1, evidence_sources=[ev_webb], topic_title="James Webb Space Telescope")
        eval2 = run_evaluation_pipeline(attempt2, evidence_sources=[ev_webb], topic_title="James Webb Space Telescope")
        job = GenerationJob(
            idempotency_key="seed-retry-demo-job",
            status="SUCCEEDED",
            stage="Completed",
            provider="fixture",
            model_id="deterministic-fixture-v1",
            is_fixture=True,
            attempt_count=2,
            max_attempts=2,
            duration_ms=48,
            final_decision=eval2.quality.decision,
            timeline=[
                {"stage": "Queued", "status": "completed", "timestamp": datetime.now(UTC).isoformat(), "note": "Seeded retry showcase"},
                {"stage": "Validating schema", "status": "completed", "timestamp": datetime.now(UTC).isoformat(), "note": "Attempt 1 passed schema"},
                {"stage": "Evaluating quality", "status": "retrying", "timestamp": datetime.now(UTC).isoformat(), "note": "Attempt 1 blocked: duplicate option 'Infrared'"},
                {"stage": "Evaluating quality", "status": "completed", "timestamp": datetime.now(UTC).isoformat(), "note": f"Attempt 2 score {eval2.quality.quality_score}/100"},
                {"stage": "Completed", "status": "completed", "timestamp": datetime.now(UTC).isoformat(), "note": "Pipeline completed"},
            ],
            params={"topic_title": "James Webb Mirror", "game_type": "multiple_choice", "simulate_retry_demo": True},
            completed_at=datetime.now(UTC),
        )
        db.add(job)
        db.flush()
        db.add(GenerationAttempt(job_id=job.id, attempt_number=1, stage="generation", provider="fixture", model_id="deterministic-fixture-v1", prompt_version="game-grounded-v1.1", is_fixture=True, duration_ms=22, raw_output=attempt1))
        db.add(GenerationAttempt(job_id=job.id, attempt_number=2, stage="repair", provider="fixture", model_id="deterministic-fixture-v1", prompt_version="game-grounded-v1.1", is_fixture=True, duration_ms=26, raw_output=attempt2, feedback_applied=eval1.quality.reasons))
        persist_evaluation(db, eval1, content=attempt1, evidence_refs=[ev_webb], generation_job_id=job.id, attempt_number=1)
        persist_evaluation(db, eval2, content=attempt2, evidence_refs=[ev_webb], generation_job_id=job.id, attempt_number=2)


def _seed_experiments(db: Session) -> None:
    if db.scalar(select(Experiment.id).limit(1)):
        return
    db.add(
        Experiment(
            name="Prompt Grounding: Baseline vs Evidence-Grounded v1.1",
            hypothesis="Adding retrieved evidence excerpts, strict JSON invariants, and controlled playability retry reduces factual and structural failures.",
            experiment_type="offline",
            status="completed",
            primary_metric="publication_acceptance_rate",
            secondary_metrics=["valid_schema_rate", "factual_error_rate", "playability_pass_rate"],
            guardrail_metrics=["avg_latency_ms"],
            control_config={"prompt_version": "game-baseline-v1.0", "evidence_retrieval": False},
            treatment_config={"prompt_version": "game-grounded-v1.1", "evidence_retrieval": True, "max_attempts": 2},
            min_sample_size=8,
            provenance="synthetic",
            results={"note": "Run `python scripts/run_evaluation.py` to regenerate reproducible offline benchmark metrics in evaluation/reports/."},
        )
    )
    db.add(
        Experiment(
            name="Feed Intro Framing: Quick Facts vs Challenge Title",
            hypothesis="Shorter action-oriented titles increase game start rate on mobile feed cards without increasing early abandonment.",
            experiment_type="online",
            status="running",
            primary_metric="completion_rate",
            secondary_metrics=["start_rate", "skip_rate"],
            guardrail_metrics=["safety_pass_rate", "factuality_pass_rate"],
            control_config={"title_style": "descriptive"},
            treatment_config={"title_style": "challenge_hook"},
            traffic_split=0.5,
            min_sample_size=30,
            provenance="real",
            started_at=datetime.now(UTC),
        )
    )
    db.commit()


def seed_all() -> None:
    env = os.getenv("ENVIRONMENT", "development").lower()
    if env != "production":
        Base.metadata.create_all(bind=get_engine())
    db = get_session_factory()()
    try:
        op_email = os.getenv("SEED_OPERATOR_EMAIL", "operator@dubloop.dev")
        op_pw = os.getenv("SEED_OPERATOR_PASSWORD", "")
        pl_email = os.getenv("SEED_PLAYER_EMAIL", "player@dubloop.dev")
        pl_pw = os.getenv("SEED_PLAYER_PASSWORD", "")

        if env == "production":
            # Never initialize publicly known dev passwords in production!
            if op_pw:
                if len(op_pw) < 12:
                    raise RuntimeError("SEED_OPERATOR_PASSWORD must be at least 12 characters in production.")
                _ensure_user(db, email=op_email, display_name="DubLoop Operator", password=op_pw, role="operator")
            if pl_pw and len(pl_pw) >= 12:
                _ensure_user(db, email=pl_email, display_name="Demo Player", password=pl_pw, role="player")
        else:
            _ensure_user(
                db,
                email=op_email,
                display_name="DubLoop Operator",
                password=op_pw or "DubLoopOperator!2026",
                role="operator",
            )
            _ensure_user(
                db,
                email=pl_email,
                display_name="Demo Player",
                password=pl_pw or "DubLoopPlayer!2026",
                role="player",
            )

        strategies = ensure_default_strategies(db)
        strat_by_code = {s.code: s for s in strategies}

        asyncio.run(ingest_trends(db, include_live=False))
        topics = db.scalars(select(Topic)).all()
        topic_by_slug = {t.slug: t for t in topics}

        # Seed valid published games evaluated through the REAL 6-stage pipeline
        for content, t_slug, s_code, extra_evs in _curated_valid_games(topic_by_slug, strat_by_code):
            if db.scalar(select(Game.id).where(Game.title == content["title"])):
                continue
            topic = topic_by_slug.get(t_slug)
            strat = strat_by_code.get(s_code)

            ev_dicts = []
            if topic:
                for row in db.scalars(select(EvidenceSource).where(EvidenceSource.topic_id == topic.id)).all():
                    ev_dicts.append({"id": row.id, "title": row.title, "excerpt": row.excerpt, "source_url": row.source_url, "source_name": row.source_name, "is_fixture": row.is_fixture})

            id_remap: dict[str, str] = {}
            for ev in extra_evs:
                ev_hash = sha256_text(ev["excerpt"])
                row = db.scalar(select(EvidenceSource).where(EvidenceSource.content_hash == ev_hash))
                if not row:
                    row = EvidenceSource(
                        topic_id=topic.id if topic else None,
                        source_name=ev["source_name"],
                        source_url=ev["source_url"],
                        title=ev["title"],
                        excerpt=ev["excerpt"],
                        content_hash=ev_hash,
                        is_fixture=True,
                    )
                    db.add(row)
                    db.flush()
                id_remap[ev["id"]] = row.id
                ev_dicts.append({"id": row.id, "title": row.title, "excerpt": row.excerpt, "source_url": row.source_url, "source_name": row.source_name, "is_fixture": True})

            default_ev_id = ev_dicts[0]["id"] if ev_dicts else None
            for coll_key in ("questions", "statements", "puzzles", "pairs"):
                for item in content.get(coll_key, []):
                    refs = [id_remap.get(r, r) for r in item.get("evidence_ids", [])]
                    refs = [r for r in refs if any(d["id"] == r for d in ev_dicts)]
                    if not refs and default_ev_id:
                        refs = [default_ev_id]
                    item["evidence_ids"] = refs

            eval_out = run_evaluation_pipeline(
                content,
                evidence_sources=ev_dicts,
                topic_title=topic.title if topic else None,
            )
            status = "published" if eval_out.quality.hard_gates_passed else "needs_review"
            game, gv = create_game_with_version(
                db,
                content,
                topic_id=topic.id if topic else None,
                strategy_id=getattr(strat, "id", None),
                generation_reason=f"Seeded showcase game for '{topic.title if topic else content['category']}' using {s_code}.",
                evidence_ids=[d["id"] for d in ev_dicts],
                provider="fixture",
                model_id="curated-seed-v1",
                is_fixture=True,
                status=status,
                quality_score=eval_out.quality.quality_score,
            )
            persist_evaluation(
                db,
                eval_out,
                content=content,
                evidence_refs=ev_dicts,
                game_id=game.id,
                game_version_id=gv.id,
            )

        _seed_deliberate_invalid_eval_demos(db)
        _seed_experiments(db)
        db.commit()
        print("DubLoop seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
    sys.exit(0)
