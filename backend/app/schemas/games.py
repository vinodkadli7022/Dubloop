"""Discriminated union game schemas and answer-safe public projections."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import DifficultyType


class MultipleChoiceQuestion(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=8, max_length=400)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_option_index: int = Field(ge=0, le=3)
    explanation: str = Field(default="", max_length=600)
    evidence_ids: list[str] = Field(default_factory=list)


class MultipleChoiceGameContent(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    game_type: Literal["multiple_choice"] = "multiple_choice"
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(default="", max_length=400)
    category: str = Field(min_length=2, max_length=48)
    difficulty: DifficultyType = "medium"
    estimated_duration_seconds: int = Field(default=45, ge=15, le=300)
    time_limit_seconds: int = Field(default=90, ge=20, le=600)
    questions: list[MultipleChoiceQuestion] = Field(min_length=3, max_length=5)


class TrueFalseStatement(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    statement: str = Field(min_length=8, max_length=360)
    correct_answer: bool
    explanation: str = Field(default="", max_length=600)
    evidence_ids: list[str] = Field(default_factory=list)


class TrueFalseGameContent(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    game_type: Literal["true_false"] = "true_false"
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(default="", max_length=400)
    category: str = Field(min_length=2, max_length=48)
    difficulty: DifficultyType = "easy"
    estimated_duration_seconds: int = Field(default=30, ge=15, le=240)
    time_limit_seconds: int = Field(default=60, ge=15, le=480)
    statements: list[TrueFalseStatement] = Field(min_length=3, max_length=6)


class WordScrambleItem(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    answer: str = Field(min_length=3, max_length=24)
    scrambled: str = Field(min_length=3, max_length=32)
    hint: str = Field(min_length=4, max_length=240)
    explanation: str = Field(default="", max_length=500)
    evidence_ids: list[str] = Field(default_factory=list)


class WordScrambleGameContent(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    game_type: Literal["word_scramble"] = "word_scramble"
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(default="", max_length=400)
    category: str = Field(min_length=2, max_length=48)
    difficulty: DifficultyType = "medium"
    estimated_duration_seconds: int = Field(default=45, ge=15, le=300)
    time_limit_seconds: int = Field(default=120, ge=20, le=600)
    puzzles: list[WordScrambleItem] = Field(min_length=2, max_length=5)


class MatchingPair(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    left: str = Field(min_length=1, max_length=120)
    right: str = Field(min_length=1, max_length=160)
    explanation: str = Field(default="", max_length=400)
    evidence_ids: list[str] = Field(default_factory=list)


class MatchingGameContent(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    game_type: Literal["matching"] = "matching"
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(default="", max_length=400)
    category: str = Field(min_length=2, max_length=48)
    difficulty: DifficultyType = "medium"
    estimated_duration_seconds: int = Field(default=50, ge=15, le=300)
    time_limit_seconds: int = Field(default=120, ge=20, le=600)
    pairs: list[MatchingPair] = Field(min_length=3, max_length=6)


GameContent = Annotated[
    MultipleChoiceGameContent
    | TrueFalseGameContent
    | WordScrambleGameContent
    | MatchingGameContent,
    Field(discriminator="game_type"),
]


class GameConcept(BaseModel):
    topic: str
    title: str
    game_type: Literal["multiple_choice", "true_false", "word_scramble", "matching"]
    category: str
    audience: str = "curious general players"
    difficulty: DifficultyType = "medium"
    estimated_duration_seconds: int = 45
    objective: str
    required_evidence_ids: list[str] = Field(default_factory=list)


def strip_answers_for_player(content: dict, *, seed_str: str = "") -> dict:
    """Return a player-safe copy of game content with all answers/explanations removed."""
    import random

    gtype = content.get("game_type")
    base = {
        "schema_version": content.get("schema_version", "1.0"),
        "game_type": gtype,
        "title": content.get("title", ""),
        "description": content.get("description", ""),
        "category": content.get("category", "general"),
        "difficulty": content.get("difficulty", "medium"),
        "estimated_duration_seconds": content.get("estimated_duration_seconds", 45),
        "time_limit_seconds": content.get("time_limit_seconds", 90),
    }
    if gtype == "multiple_choice":
        base["questions"] = [
            {
                "id": q["id"],
                "question": q["question"],
                "options": list(q["options"]),
            }
            for q in content.get("questions", [])
        ]
    elif gtype == "true_false":
        base["statements"] = [
            {
                "id": s["id"],
                "statement": s["statement"],
            }
            for s in content.get("statements", [])
        ]
    elif gtype == "word_scramble":
        base["puzzles"] = [
            {
                "id": p["id"],
                "scrambled": p["scrambled"],
                "hint": p["hint"],
                "letter_count": len("".join(ch for ch in p["answer"] if ch.isalnum())),
            }
            for p in content.get("puzzles", [])
        ]
    elif gtype == "matching":
        pairs = content.get("pairs", [])
        rng = random.Random(seed_str or content.get("title", "dubloop"))
        lefts = [{"id": p["id"], "text": p["left"]} for p in pairs]
        rights = [{"right_id": p["id"], "text": p["right"]} for p in pairs]
        rng.shuffle(rights)
        # Map right labels to deterministic opaque tokens so ids don't leak matches
        for idx, r in enumerate(rights):
            r["token"] = f"r-{idx}"
        # Wait: player submits {left_id, right_text} so server validates strictly without leaking id mapping!
        base["left_items"] = lefts
        base["right_items"] = [{"token": r["token"], "text": r["text"]} for r in rights]
        base["total_pairs"] = len(pairs)
    return base


class GameCardDTO(BaseModel):
    id: str
    slug: str
    title: str
    description: str
    game_type: str
    category: str
    difficulty: str
    estimated_duration_seconds: int
    status: str
    quality_score: float | None = None
    is_fixture: bool = False
    provider: str = "fixture"
    model_id: str | None = None
    version_id: str | None = None
    version_number: int | None = None
    published_at: datetime | None = None
    created_at: datetime
    is_bookmarked: bool = False
    plays_count: int = 0
    completion_rate: float = 0.0
    impression_id: str | None = None
    recommendation_score: float | None = None
    recommendation_reasons: list[str] = Field(default_factory=list)
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    topic_title: str | None = None


class GameDetailDTO(GameCardDTO):
    generation_reason: str = ""
    content: dict  # answer-stripped for players, full for operator preview endpoint
    evidence_summary: list[dict] = Field(default_factory=list)


class StartSessionRequest(BaseModel):
    impression_id: str | None = None
    is_replay: bool = False


class StartSessionResponse(BaseModel):
    session_id: str
    game_id: str
    game_version_id: str
    total_questions: int
    content: dict
    started_at: datetime


class SubmitAnswerRequest(BaseModel):
    item_id: str = Field(min_length=1, max_length=64)
    answer: int | bool | str | dict = Field(...)

    @model_validator(mode="after")
    def validate_non_empty(self):
        if isinstance(self.answer, str) and not self.answer.strip():
            raise ValueError("Answer must not be empty")
        return self


class SubmitAnswerResponse(BaseModel):
    item_id: str
    is_correct: bool
    correct_answer: int | bool | str | dict
    explanation: str
    current_score: int
    answered_count: int
    total_questions: int


class CompleteSessionRequest(BaseModel):
    duration_ms: int | None = Field(default=None, ge=0, le=3_600_000)


class CompleteSessionResponse(BaseModel):
    session_id: str
    status: str
    score: int
    total_questions: int
    accuracy_pct: float
    duration_ms: int
    review_items: list[dict]
    completed_at: datetime
