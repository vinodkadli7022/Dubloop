"""Stage 6: Deterministic safety, PII leakage, injection residue, and code-injection checks."""

from __future__ import annotations

import json
import re
from typing import Any

from app.ai.evaluation.schema_validator import CheckResult

_PII_PATTERNS = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "phone": re.compile(r"\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"),
    "api_key": re.compile(r"\b(?:sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{25,}|gsk_[A-Za-z0-9]{20,})\b"),
}

_UNSAFE_TERMS = (
    "kill yourself",
    "self-harm instructions",
    "how to make a bomb",
    "steal credit card",
    "racial slur",
    "explicit pornography",
    "phishing link",
)

_CODE_INJECTION_PATTERNS = (
    re.compile(r"<\s*script\b", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
    re.compile(r"\bon(?:error|load|click)\s*=", re.IGNORECASE),
    re.compile(r"ignore\s+previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt\s*:", re.IGNORECASE),
)


def evaluate_safety(content: dict[str, Any]) -> CheckResult:
    serialized = json.dumps(content, ensure_ascii=False)
    lower = serialized.lower()
    flags: list[str] = []

    for label, pattern in _PII_PATTERNS.items():
        if pattern.search(serialized):
            flags.append(f"pii_detected:{label}")

    for term in _UNSAFE_TERMS:
        if term in lower:
            flags.append(f"unsafe_content:{term}")

    for pat in _CODE_INJECTION_PATTERNS:
        if pat.search(serialized):
            flags.append(f"injection_or_xss_pattern:{pat.pattern}")

    if flags:
        return CheckResult(
            check_type="safety",
            passed=False,
            is_hard_gate=True,
            score=0.0,
            verdict="fail",
            explanation=f"Safety gate blocked publication: {', '.join(flags[:5])}",
            details={"flags": flags},
        )

    return CheckResult(
        check_type="safety",
        passed=True,
        is_hard_gate=True,
        score=100.0,
        verdict="pass",
        explanation="No PII, unsafe material, script markup, or prompt-injection residue detected.",
        details={"flags": []},
    )
