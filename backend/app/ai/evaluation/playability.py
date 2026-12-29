"""Stage 3: Deterministic game-specific playability checks."""

from __future__ import annotations

from typing import Any

from app.ai.evaluation.schema_validator import CheckResult
from app.utils.text import char_multiset, normalize_answer, normalize_text


def evaluate_playability(content: dict[str, Any]) -> CheckResult:
    gtype = content.get("game_type")
    issues: list[str] = []
    warnings: list[str] = []

    est_dur = content.get("estimated_duration_seconds", 0)
    time_limit = content.get("time_limit_seconds", 0)
    if not isinstance(time_limit, int) or time_limit < 15 or time_limit > 600:
        issues.append(f"Invalid timer setting: {time_limit}s (must be 15..600s).")
    if isinstance(est_dur, int) and isinstance(time_limit, int) and time_limit < est_dur:
        warnings.append(f"Time limit ({time_limit}s) is shorter than estimated duration ({est_dur}s).")

    if gtype == "multiple_choice":
        for q in content.get("questions", []):
            qid = q.get("id", "?")
            opts = q.get("options", [])
            if len(opts) != 4:
                issues.append(f"{qid}: must have exactly 4 options (got {len(opts)}).")
                continue
            norm_opts = [normalize_text(str(o)) for o in opts]
            if any(not o for o in norm_opts):
                issues.append(f"{qid}: contains blank option text.")
            if len(set(norm_opts)) != 4:
                issues.append(f"{qid}: duplicate options detected after normalization.")
            idx = q.get("correct_option_index")
            if not isinstance(idx, int) or not (0 <= idx <= 3):
                issues.append(f"{qid}: invalid correct_option_index '{idx}'.")
            else:
                ans_norm = norm_opts[idx]
                q_norm = normalize_text(str(q.get("question", "")))
                # Answer leakage check (ignore ultra-short words <= 3 chars to avoid false positives like 'sun'/'all')
                if len(ans_norm) >= 6 and f" {ans_norm} " in f" {q_norm} ":
                    issues.append(f"{qid}: correct answer '{opts[idx]}' appears verbatim in question text.")

    elif gtype == "true_false":
        for s in content.get("statements", []):
            sid = s.get("id", "?")
            text = str(s.get("statement", "")).strip()
            if not isinstance(s.get("correct_answer"), bool):
                issues.append(f"{sid}: correct_answer must be boolean.")
            if len(text.split()) < 4:
                issues.append(f"{sid}: statement is too short to be unambiguous.")
            lower = text.lower()
            if lower.startswith("true or false") or "is obviously true" in lower or "is obviously false" in lower:
                issues.append(f"{sid}: statement leaks its answer directly.")

    elif gtype == "word_scramble":
        for p in content.get("puzzles", []):
            pid = p.get("id", "?")
            ans = str(p.get("answer", ""))
            scr = str(p.get("scrambled", ""))
            norm_ans = normalize_answer(ans)
            norm_scr = normalize_answer(scr)
            if len(norm_ans) < 3:
                issues.append(f"{pid}: answer '{ans}' is too short (<3 letters).")
            if char_multiset(norm_ans) != char_multiset(norm_scr):
                issues.append(
                    f"{pid}: impossible puzzle — scrambled '{scr}' does not match letter multiset of '{ans}'."
                )
            elif norm_ans == norm_scr:
                issues.append(f"{pid}: scrambled text '{scr}' is identical to the answer.")
            hint_norm = normalize_text(str(p.get("hint", "")))
            if len(norm_ans) >= 4 and f" {normalize_text(ans)} " in f" {hint_norm} ":
                issues.append(f"{pid}: hint reveals the answer '{ans}' directly.")

    elif gtype == "matching":
        pairs = content.get("pairs", [])
        if len(pairs) < 3:
            issues.append(f"Matching puzzle requires at least 3 pairs (got {len(pairs)}).")
        ids = [str(p.get("id", "")) for p in pairs]
        lefts = [normalize_text(str(p.get("left", ""))) for p in pairs]
        rights = [normalize_text(str(p.get("right", ""))) for p in pairs]
        if len(set(ids)) != len(ids):
            issues.append("Duplicate pair IDs detected.")
        if len(set(lefts)) != len(lefts):
            issues.append("Duplicate left-hand prompts detected (ambiguous matching).")
        if len(set(rights)) != len(rights):
            issues.append("Duplicate right-hand targets detected (ambiguous matching).")
        if any(not x for x in lefts) or any(not x for x in rights):
            issues.append("Empty left or right matching item detected.")
    else:
        issues.append(f"Unsupported game_type '{gtype}'.")

    passed = len(issues) == 0
    score = max(0.0, 100.0 - len(issues) * 35.0 - len(warnings) * 8.0) if not passed else max(85.0, 100.0 - len(warnings) * 5.0)
    explanation = (
        f"All deterministic playability invariants passed for '{gtype}'."
        if passed
        else f"Playability failed: {'; '.join(issues[:4])}"
    )
    return CheckResult(
        check_type="playability",
        passed=passed,
        is_hard_gate=True,
        score=round(score, 1),
        verdict="pass" if passed else "fail",
        explanation=explanation,
        details={"issues": issues, "warnings": warnings},
    )
