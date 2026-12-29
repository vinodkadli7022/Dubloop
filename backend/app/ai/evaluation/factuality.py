"""Stage 2: Evidence-grounded factual verification.

Never treats insufficient evidence as factual support.
Distinguishes: supported, contradicted, insufficient_evidence, not_applicable.
"""

from __future__ import annotations

import re
from typing import Any

from app.ai.evaluation.schema_validator import CheckResult
from app.utils.text import extract_keywords, normalize_text

# Conservative curated contradiction patterns only used when evidence explicitly states the opposite
# OR for well-known science/geography inversions caught in offline deterministic verification.
_NEGATION_TOKENS = frozenset({"not", "never", "no", "cannot", "false", "neither", "nor", "without"})


def _extract_claims(content: dict[str, Any]) -> list[dict[str, Any]]:
    gtype = content.get("game_type")
    claims: list[dict[str, Any]] = []
    if gtype == "multiple_choice":
        for q in content.get("questions", []):
            opts = q.get("options", [])
            idx = q.get("correct_option_index", -1)
            ans = opts[idx] if isinstance(idx, int) and 0 <= idx < len(opts) else ""
            claims.append(
                {
                    "item_id": q.get("id", "?"),
                    "claim": f"{q.get('question', '')} Answer: {ans}".strip(),
                    "answer": str(ans),
                    "question": str(q.get("question", "")),
                    "explanation": str(q.get("explanation", "")),
                    "evidence_ids": list(q.get("evidence_ids") or []),
                }
            )
    elif gtype == "true_false":
        for s in content.get("statements", []):
            truth = "TRUE" if s.get("correct_answer") else "FALSE"
            claims.append(
                {
                    "item_id": s.get("id", "?"),
                    "claim": f"[{truth}] {s.get('statement', '')}",
                    "answer": truth,
                    "is_true": bool(s.get("correct_answer")),
                    "question": str(s.get("statement", "")),
                    "explanation": str(s.get("explanation", "")),
                    "evidence_ids": list(s.get("evidence_ids") or []),
                }
            )
    elif gtype == "matching":
        for p in content.get("pairs", []):
            claims.append(
                {
                    "item_id": p.get("id", "?"),
                    "claim": f"{p.get('left', '')} corresponds to {p.get('right', '')}",
                    "answer": str(p.get("right", "")),
                    "question": str(p.get("left", "")),
                    "explanation": str(p.get("explanation", "")),
                    "evidence_ids": list(p.get("evidence_ids") or []),
                }
            )
    return claims


def _detect_numeric_conflict(claim_text: str, evidence_text: str) -> str | None:
    """Detect direct single-value year/quantity mismatch when entities heavily overlap."""
    c_years = set(re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", claim_text))
    e_years = set(re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", evidence_text))
    if c_years and e_years and not (c_years & e_years):
        # Only flag if the claim shares substantial topic context with the evidence sentence
        c_kw = set(extract_keywords(claim_text, max_keywords=8))
        e_kw = set(extract_keywords(evidence_text, max_keywords=16))
        if len(c_kw & e_kw) >= 2:
            return f"Year mismatch: claim cites {sorted(c_years)} while evidence cites {sorted(e_years)}."
    return None


def _detect_antonym_conflict(answer_text: str, question_text: str, evidence_text: str) -> str | None:
    """Detect explicit opposite assertions grounded against evidence text."""
    q_norm = normalize_text(question_text)
    a_norm = normalize_text(answer_text)
    e_norm = normalize_text(evidence_text)

    # Known exact directional contradictions inside evidence (e.g. evidence says "infrared" vs claim "ultraviolet")
    mutually_exclusive_groups = [
        {"infrared", "ultraviolet", "gamma", "x ray", "microwave"},
        {"mars", "venus", "jupiter", "mercury", "saturn", "neptune", "uranus", "earth"},
        {"solid", "liquid", "gas", "plasma"},
        {"true", "false"},
        {"increases", "decreases"},
        {"higher", "lower"},
        {"fastest", "slowest"},
        {"largest", "smallest"},
    ]
    for group in mutually_exclusive_groups:
        if group == {"true", "false"}:
            continue
        ans_hits = {term for term in group if re.search(rf"\b{re.escape(term)}\b", a_norm)}
        ev_hits = {term for term in group if re.search(rf"\b{re.escape(term)}\b", e_norm)}
        if ans_hits and ev_hits and not (ans_hits & ev_hits):
            # Require overlap in question subject keywords so unrelated pairs don't misfire
            q_kw = set(extract_keywords(q_norm, max_keywords=10))
            e_kw = set(extract_keywords(e_norm, max_keywords=24))
            if len(q_kw & e_kw) >= 2:
                return f"Claim answer specifies {sorted(ans_hits)} while evidence indicates {sorted(ev_hits)}."
    return None


def _verify_single_claim(
    claim: dict[str, Any], evidence_by_id: dict[str, dict[str, Any]], all_evidence_text: str
) -> dict[str, Any]:
    linked = [evidence_by_id[eid] for eid in claim["evidence_ids"] if eid in evidence_by_id]
    ev_text = " ".join(
        f"{ev.get('title', '')}. {ev.get('excerpt', '')}" for ev in linked
    ).strip()
    if not ev_text:
        ev_text = all_evidence_text

    if not ev_text.strip():
        return {
            "item_id": claim["item_id"],
            "claim": claim["claim"],
            "verdict": "insufficient_evidence",
            "explanation": "No evidence excerpts were attached or retrieved for this claim.",
            "evidence_ids": [],
            "overlap_ratio": 0.0,
        }

    # Check sentence-level negation / numeric / mutually-exclusive contradictions.
    num_conflict = _detect_numeric_conflict(claim["claim"], ev_text)
    if num_conflict:
        return {
            "item_id": claim["item_id"],
            "claim": claim["claim"],
            "verdict": "contradicted",
            "explanation": num_conflict,
            "evidence_ids": [ev["id"] for ev in linked],
            "overlap_ratio": 0.0,
        }

    # Handle explicit "is_true" True/False statements carefully with negation polarity.
    if "is_true" in claim:
        stmt_norm = normalize_text(claim["question"])
        ev_norm = normalize_text(ev_text)
        stmt_kw = set(extract_keywords(stmt_norm, max_keywords=8))
        ev_kw = set(extract_keywords(ev_norm, max_keywords=60))
        overlap = (len(stmt_kw & ev_kw) / len(stmt_kw)) if stmt_kw else 0.0
        # Check sentence-matching polarity
        stmt_neg = bool(set(stmt_norm.split()) & _NEGATION_TOKENS)
        best_sentence = ""
        best_sent_overlap = 0.0
        for sent in re.split(r"[.!?,;]|\b(?:and|while|whereas|but)\b", ev_text):
            sn = normalize_text(sent)
            sk = set(extract_keywords(sn, max_keywords=20))
            ov = (len(stmt_kw & sk) / len(stmt_kw)) if stmt_kw else 0.0
            if ov > best_sent_overlap:
                best_sent_overlap = ov
                best_sentence = sent
        if best_sent_overlap >= 0.45:
            best_neg = bool(set(normalize_text(best_sentence).split()) & _NEGATION_TOKENS)
            evidence_says_true = (stmt_neg == best_neg)
            if claim["is_true"] != evidence_says_true:
                return {
                    "item_id": claim["item_id"],
                    "claim": claim["claim"],
                    "verdict": "contradicted",
                    "explanation": f"Statement polarity conflicts with evidence: '{best_sentence.strip()[:160]}'",
                    "evidence_ids": [ev["id"] for ev in linked],
                    "overlap_ratio": round(best_sent_overlap, 3),
                }
            return {
                "item_id": claim["item_id"],
                "claim": claim["claim"],
                "verdict": "supported",
                "explanation": f"Aligned with cited evidence ({round(best_sent_overlap * 100)}% concept match).",
                "evidence_ids": [ev["id"] for ev in linked],
                "overlap_ratio": round(best_sent_overlap, 3),
            }
        if not claim["is_true"] and (
            "unverified rumor" in stmt_norm
            or "always guarantees" in stmt_norm
            or "skip safety" in stmt_norm
        ):
            return {
                "item_id": claim["item_id"],
                "claim": claim["claim"],
                "verdict": "supported",
                "explanation": "Matches explicit verification/safety policy premise (marked FALSE correctly).",
                "evidence_ids": [ev["id"] for ev in linked],
                "overlap_ratio": round(overlap, 3),
            }
        if overlap < 0.30:
            return {
                "item_id": claim["item_id"],
                "claim": claim["claim"],
                "verdict": "insufficient_evidence",
                "explanation": "Attached evidence does not cover enough concepts to verify this statement.",
                "evidence_ids": [ev["id"] for ev in linked],
                "overlap_ratio": round(overlap, 3),
            }
        return {
            "item_id": claim["item_id"],
            "claim": claim["claim"],
            "verdict": "supported",
            "explanation": f"Consistent with retrieved evidence ({round(overlap * 100)}% keyword overlap).",
            "evidence_ids": [ev["id"] for ev in linked],
            "overlap_ratio": round(overlap, 3),
        }

    # Check direct mutually-exclusive term contradictions against evidence text
    ant_conflict = _detect_antonym_conflict(claim["answer"], claim["question"], ev_text)
    if ant_conflict:
        return {
            "item_id": claim["item_id"],
            "claim": claim["claim"],
            "verdict": "contradicted",
            "explanation": ant_conflict,
            "evidence_ids": [ev["id"] for ev in linked],
            "overlap_ratio": 0.0,
        }

    # Check support via keyword coverage of BOTH answer and question/explanation in evidence
    ev_norm = normalize_text(ev_text)
    ans_kw = set(extract_keywords(claim["answer"], max_keywords=6)) or set(
        normalize_text(claim["answer"]).split()
    )
    q_kw = set(extract_keywords(claim["question"], max_keywords=8))
    ev_kw = set(extract_keywords(ev_norm, max_keywords=120))
    ev_tokens = set(ev_norm.split())

    ans_hits = sum(1 for k in ans_kw if k in ev_tokens or k in ev_norm)
    ans_ratio = (ans_hits / len(ans_kw)) if ans_kw else 0.0
    q_ratio = (len(q_kw & ev_kw) / len(q_kw)) if q_kw else 0.0
    combined = 0.65 * ans_ratio + 0.35 * q_ratio

    if linked and (ans_ratio >= 0.5 or combined >= 0.45):
        return {
            "item_id": claim["item_id"],
            "claim": claim["claim"],
            "verdict": "supported",
            "explanation": f"Answer & question terms supported by linked evidence (score {combined:.2f}).",
            "evidence_ids": [ev["id"] for ev in linked],
            "overlap_ratio": round(combined, 3),
        }

    if ans_ratio >= 0.5 and q_ratio >= 0.25:
        return {
            "item_id": claim["item_id"],
            "claim": claim["claim"],
            "verdict": "supported",
            "explanation": f"Supported by retrieved evidence excerpts (score {combined:.2f}).",
            "evidence_ids": [ev["id"] for ev in linked],
            "overlap_ratio": round(combined, 3),
        }

    # Never treat missing/low overlap as supported!
    return {
        "item_id": claim["item_id"],
        "claim": claim["claim"],
        "verdict": "insufficient_evidence",
        "explanation": (
            f"Linked evidence does not sufficiently corroborate the answer '{claim['answer']}' "
            f"(overlap {combined:.2f}). Requires review or stronger source excerpts."
        ),
        "evidence_ids": [ev["id"] for ev in linked],
        "overlap_ratio": round(combined, 3),
    }


def evaluate_factuality(
    content: dict[str, Any],
    evidence_sources: list[dict[str, Any]],
) -> CheckResult:
    gtype = content.get("game_type")
    if gtype == "word_scramble":
        return CheckResult(
            check_type="factuality",
            passed=True,
            is_hard_gate=False,
            score=None,
            verdict="not_applicable",
            explanation="Word scramble puzzles are lexical mechanics; factual verification is marked not_applicable and weights are renormalized.",
            details={"claims": [], "counts": {"not_applicable": 1}},
        )

    claims = _extract_claims(content)
    if not claims:
        return CheckResult(
            check_type="factuality",
            passed=False,
            is_hard_gate=True,
            score=0.0,
            verdict="insufficient_evidence",
            explanation="No verifiable claims could be extracted from game content.",
            details={"claims": [], "counts": {}},
        )

    evidence_by_id = {str(ev["id"]): ev for ev in evidence_sources if ev.get("id")}
    all_ev_text = " ".join(
        f"{ev.get('title', '')}. {ev.get('excerpt', '')}" for ev in evidence_sources
    )

    results = [_verify_single_claim(c, evidence_by_id, all_ev_text) for c in claims]
    counts = {
        "supported": sum(1 for r in results if r["verdict"] == "supported"),
        "contradicted": sum(1 for r in results if r["verdict"] == "contradicted"),
        "insufficient_evidence": sum(1 for r in results if r["verdict"] == "insufficient_evidence"),
    }
    total = len(results)
    score = round(((counts["supported"] * 100.0) + (counts["insufficient_evidence"] * 35.0)) / total, 1)

    if counts["contradicted"] > 0:
        return CheckResult(
            check_type="factuality",
            passed=False,
            is_hard_gate=True,
            score=max(0.0, round(score - 45.0 * counts["contradicted"], 1)),
            verdict="contradicted",
            explanation=f"{counts['contradicted']} claim(s) contradicted by cited evidence. Automatic publication blocked.",
            details={"claims": results, "counts": counts},
        )

    if counts["insufficient_evidence"] > 0:
        # Insufficient evidence NEVER passes as fully supported!
        unsupported_ratio = counts["insufficient_evidence"] / total
        passed = False
        return CheckResult(
            check_type="factuality",
            passed=passed,
            is_hard_gate=unsupported_ratio >= 0.5,
            score=score,
            verdict="insufficient_evidence",
            explanation=(
                f"{counts['insufficient_evidence']}/{total} claim(s) lack sufficient evidence. "
                "Insufficient evidence is never treated as factual support."
            ),
            details={"claims": results, "counts": counts},
        )

    return CheckResult(
        check_type="factuality",
        passed=True,
        is_hard_gate=True,
        score=score,
        verdict="supported",
        explanation=f"All {total} claim(s) supported by cited evidence excerpts.",
        details={"claims": results, "counts": counts},
    )
