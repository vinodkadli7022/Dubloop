"""Stage 4: Heuristic difficulty assessment (clearly labeled heuristic until calibrated by play data)."""

from __future__ import annotations

from typing import Any

from app.ai.evaluation.schema_validator import CheckResult
from app.utils.text import jaccard_similarity, tokenize

_TARGET_BANDS = {
    "easy": (0.0, 0.42),
    "medium": (0.28, 0.72),
    "hard": (0.52, 1.0),
}


def evaluate_difficulty(content: dict[str, Any]) -> CheckResult:
    gtype = content.get("game_type")
    target = str(content.get("difficulty", "medium")).lower()

    texts: list[str] = []
    distractor_sims: list[float] = []
    if gtype == "multiple_choice":
        for q in content.get("questions", []):
            texts.append(q.get("question", ""))
            opts = q.get("options", [])
            idx = q.get("correct_option_index", 0)
            if 0 <= idx < len(opts):
                ans_toks = set(tokenize(str(opts[idx])))
                for j, o in enumerate(opts):
                    if j != idx:
                        distractor_sims.append(jaccard_similarity(ans_toks, set(tokenize(str(o)))))
    elif gtype == "true_false":
        texts = [s.get("statement", "") for s in content.get("statements", [])]
    elif gtype == "word_scramble":
        texts = [p.get("answer", "") for p in content.get("puzzles", [])]
    elif gtype == "matching":
        texts = [f"{p.get('left', '')} {p.get('right', '')}" for p in content.get("pairs", [])]

    all_tokens = tokenize(" ".join(texts))
    avg_word_len = (sum(len(t) for t in all_tokens) / len(all_tokens)) if all_tokens else 4.0
    lexical_score = min(1.0, max(0.0, (avg_word_len - 3.5) / 5.5))
    long_word_ratio = (sum(1 for t in all_tokens if len(t) >= 8) / len(all_tokens)) if all_tokens else 0.0
    distractor_score = sum(distractor_sims) / len(distractor_sims) if distractor_sims else 0.25

    duration = float(content.get("estimated_duration_seconds", 45))
    duration_score = min(1.0, max(0.0, (duration - 20.0) / 100.0))

    raw_complexity = round(
        0.40 * lexical_score + 0.25 * long_word_ratio + 0.20 * distractor_score + 0.15 * duration_score,
        3,
    )
    estimated_label = "easy" if raw_complexity < 0.35 else "medium" if raw_complexity < 0.62 else "hard"

    low, high = _TARGET_BANDS.get(target, (0.28, 0.72))
    if low <= raw_complexity <= high:
        alignment_score = 95.0
        verdict = "pass"
        msg = f"Heuristic complexity ({raw_complexity:.2f}, ~{estimated_label}) aligns with target '{target}'."
    else:
        distance = min(abs(raw_complexity - low), abs(raw_complexity - high))
        alignment_score = max(55.0, round(92.0 - distance * 90.0, 1))
        verdict = "warn"
        msg = f"Heuristic complexity ({raw_complexity:.2f}, ~{estimated_label}) drifts slightly from target '{target}'."

    return CheckResult(
        check_type="difficulty",
        passed=True,
        is_hard_gate=False,
        score=alignment_score,
        verdict=verdict,
        explanation=f"{msg} (Note: heuristic until calibrated against real player accuracy.)",
        details={
            "target_difficulty": target,
            "estimated_difficulty": estimated_label,
            "complexity_index": raw_complexity,
            "avg_word_length": round(avg_word_len, 2),
            "long_word_ratio": round(long_word_ratio, 3),
            "distractor_similarity": round(distractor_score, 3),
            "is_heuristic": True,
        },
    )
