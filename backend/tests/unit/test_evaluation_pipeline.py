"""Unit tests for evaluation checks, quality scoring, and hard publication gates."""

from __future__ import annotations

from app.ai.evaluation.pipeline import run_evaluation_pipeline
from app.ai.evaluation.playability import evaluate_playability
from app.ai.evaluation.safety import evaluate_safety
from app.utils.text import scramble_word_deterministic


def _sample_ev():
    return [
        {
            "id": "e1",
            "title": "Webb Brief",
            "excerpt": "The James Webb Space Telescope observes primarily in infrared wavelengths from the Sun-Earth L2 point, launched in 2021.",
        }
    ]


def _valid_mc():
    return {
        "schema_version": "1.0",
        "game_type": "multiple_choice",
        "title": "Webb Space Optics Quiz",
        "description": "Quick grounded challenge covering Webb infrared optics.",
        "category": "science",
        "difficulty": "medium",
        "estimated_duration_seconds": 45,
        "time_limit_seconds": 90,
        "questions": [
            {
                "id": "q1",
                "question": "Which spectrum does Webb observe?",
                "options": ["Ultraviolet", "Infrared", "Gamma", "Radio"],
                "correct_option_index": 1,
                "explanation": "Webb observes infrared light.",
                "evidence_ids": ["e1"],
            },
            {
                "id": "q2",
                "question": "Where is Webb stationed?",
                "options": ["Sun-Earth L2 point", "Low Earth orbit", "Venus", "Mars"],
                "correct_option_index": 0,
                "explanation": "It orbits Sun-Earth L2.",
                "evidence_ids": ["e1"],
            },
            {
                "id": "q3",
                "question": "In what year was Webb launched?",
                "options": ["2010", "2015", "2021", "2024"],
                "correct_option_index": 2,
                "explanation": "Webb launched in 2021.",
                "evidence_ids": ["e1"],
            },
        ],
    }


def test_valid_game_passes_all_gates():
    out = run_evaluation_pipeline(_valid_mc(), evidence_sources=_sample_ev(), topic_title="James Webb Space Telescope")
    assert out.quality.hard_gates_passed is True
    assert out.quality.decision == "PUBLISHED"
    assert out.checks["factuality"].verdict == "supported"
    assert out.quality.quality_score >= 85.0


def test_contradicted_fact_blocks_publication_even_with_good_structure():
    game = _valid_mc()
    game["questions"][2]["correct_option_index"] = 0  # Claims 2010 instead of 2021
    out = run_evaluation_pipeline(game, evidence_sources=_sample_ev())
    assert out.quality.hard_gates_passed is False
    assert out.checks["factuality"].verdict == "contradicted"
    assert out.quality.decision == "REJECTED"


def test_insufficient_evidence_never_treated_as_supported():
    game = _valid_mc()
    for q in game["questions"]:
        q["evidence_ids"] = []
    out = run_evaluation_pipeline(game, evidence_sources=[])
    assert out.checks["factuality"].verdict == "insufficient_evidence"
    assert out.quality.decision != "PUBLISHED"


def test_duplicate_options_caught_by_playability():
    game = _valid_mc()
    game["questions"][0]["options"][3] = "infrared"
    chk = evaluate_playability(game)
    assert chk.passed is False
    assert any("duplicate" in i.lower() for i in chk.details["issues"])


def test_word_scramble_non_factual_renormalizes_weights():
    scr = scramble_word_deterministic("ORBITAL", seed="t1")
    assert scr != "ORBITAL"
    game = {
        "schema_version": "1.0",
        "game_type": "word_scramble",
        "title": "Orbital Mechanics Scramble",
        "description": "Unscramble core space flight terminology.",
        "category": "space",
        "difficulty": "medium",
        "estimated_duration_seconds": 40,
        "time_limit_seconds": 90,
        "puzzles": [
            {"id": "w1", "answer": "ORBITAL", "scrambled": scr, "hint": "Relating to a curved path around a planet.", "explanation": "Spaceflight term.", "evidence_ids": []},
            {"id": "w2", "answer": "APOGEE", "scrambled": scramble_word_deterministic("APOGEE", seed="t2"), "hint": "Farthest point from Earth in orbit.", "explanation": "Opposite of perigee.", "evidence_ids": []},
        ],
    }
    out = run_evaluation_pipeline(game)
    assert out.checks["factuality"].verdict == "not_applicable"
    assert "factuality" not in out.quality.applied_weights
    assert abs(sum(out.quality.applied_weights.values()) - 1.0) < 0.01
    assert out.quality.decision == "PUBLISHED"


def test_impossible_scramble_blocked():
    game = {
        "schema_version": "1.0",
        "game_type": "word_scramble",
        "title": "Bad Scramble",
        "description": "Mismatched letters.",
        "category": "logic",
        "difficulty": "easy",
        "estimated_duration_seconds": 30,
        "time_limit_seconds": 60,
        "puzzles": [
            {"id": "w1", "answer": "PLANET", "scrambled": "XXXXXX", "hint": "Body orbiting a star.", "explanation": "Broken.", "evidence_ids": []},
            {"id": "w2", "answer": "STAR", "scrambled": "RATS", "hint": "Luminous plasma sphere.", "explanation": "Valid.", "evidence_ids": []},
        ],
    }
    out = run_evaluation_pipeline(game)
    assert out.checks["playability"].passed is False
    assert out.quality.decision != "PUBLISHED"


def test_safety_blocks_pii_and_xss():
    game = _valid_mc()
    game["description"] = "Email secret@example.com <script>alert(1)</script>"
    chk = evaluate_safety(game)
    assert chk.passed is False
    assert any("pii_detected:email" in f for f in chk.details["flags"])
    assert any("injection_or_xss" in f for f in chk.details["flags"])
