"""Stage 1: Strict schema and structural integrity validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pydantic import TypeAdapter
from pydantic import ValidationError as PydanticValidationError

from app.schemas.games import GameContent

_GAME_ADAPTER: TypeAdapter[Any] = TypeAdapter(GameContent)


@dataclass
class CheckResult:
    check_type: str
    passed: bool
    is_hard_gate: bool
    score: float | None
    verdict: str
    explanation: str
    details: dict[str, Any] = field(default_factory=dict)


def validate_schema(content: dict[str, Any], *, known_evidence_ids: set[str] | None = None) -> CheckResult:
    if not isinstance(content, dict) or not content:
        return CheckResult(
            check_type="schema",
            passed=False,
            is_hard_gate=True,
            score=0.0,
            verdict="fail",
            explanation="Game payload is empty or not a JSON object.",
            details={"errors": ["Expected non-empty JSON object."]},
        )

    errors: list[str] = []
    try:
        validated = _GAME_ADAPTER.validate_python(content)
    except PydanticValidationError as exc:
        for err in exc.errors():
            loc = ".".join(str(x) for x in err["loc"])
            errors.append(f"{loc}: {err['msg']}")
        return CheckResult(
            check_type="schema",
            passed=False,
            is_hard_gate=True,
            score=0.0,
            verdict="fail",
            explanation=f"Schema validation failed with {len(errors)} error(s).",
            details={"errors": errors[:15]},
        )

    # Check unique item IDs and evidence reference validity when evidence set is supplied.
    gtype = validated.game_type
    items = (
        validated.questions
        if gtype == "multiple_choice"
        else validated.statements
        if gtype == "true_false"
        else validated.puzzles
        if gtype == "word_scramble"
        else validated.pairs
    )
    seen_ids: set[str] = set()
    invalid_refs: list[str] = []
    for item in items:
        if item.id in seen_ids:
            errors.append(f"Duplicate item id '{item.id}'.")
        seen_ids.add(item.id)
        if known_evidence_ids:
            for ref in item.evidence_ids:
                if ref not in known_evidence_ids and ref != "evidence-none":
                    invalid_refs.append(f"{item.id}:{ref}")

    if invalid_refs:
        errors.append(f"Unknown evidence reference(s): {', '.join(invalid_refs[:6])}")

    if errors:
        return CheckResult(
            check_type="schema",
            passed=False,
            is_hard_gate=True,
            score=35.0,
            verdict="fail",
            explanation="; ".join(errors[:5]),
            details={"errors": errors, "game_type": gtype, "item_count": len(items)},
        )

    return CheckResult(
        check_type="schema",
        passed=True,
        is_hard_gate=True,
        score=100.0,
        verdict="pass",
        explanation=f"Validated schema v{validated.schema_version} for '{gtype}' with {len(items)} item(s).",
        details={"game_type": gtype, "item_count": len(items), "schema_version": validated.schema_version},
    )
