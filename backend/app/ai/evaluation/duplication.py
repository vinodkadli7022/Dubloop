"""Stage 5: Exact hash, normalized fingerprint, and semantic similarity deduplication."""

from __future__ import annotations

import json
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai.evaluation.schema_validator import CheckResult
from app.core.config import get_settings
from app.utils.text import jaccard_similarity, normalize_text, sha256_text, tokenize


def game_to_fingerprint_text(content: dict[str, Any]) -> str:
    parts = [content.get("title", ""), content.get("description", "")]
    gtype = content.get("game_type")
    if gtype == "multiple_choice":
        for q in content.get("questions", []):
            parts.append(q.get("question", ""))
            parts.extend(str(o) for o in q.get("options", []))
    elif gtype == "true_false":
        parts.extend(s.get("statement", "") for s in content.get("statements", []))
    elif gtype == "word_scramble":
        parts.extend(f"{p.get('answer', '')} {p.get('hint', '')}" for p in content.get("puzzles", []))
    elif gtype == "matching":
        parts.extend(f"{p.get('left', '')} {p.get('right', '')}" for p in content.get("pairs", []))
    return normalize_text(" ".join(parts))


def compute_content_hash(content: dict[str, Any]) -> str:
    canonical = json.dumps(content, sort_keys=True, ensure_ascii=True)
    return sha256_text(canonical)


def evaluate_duplication(
    content: dict[str, Any],
    existing_corpus: list[dict[str, Any]],
    *,
    threshold: float | None = None,
) -> CheckResult:
    """Compare candidate game against existing games via exact hash, Jaccard, and TF-IDF cosine."""
    sim_threshold = threshold if threshold is not None else get_settings().duplicate_similarity_threshold
    cand_hash = compute_content_hash(content)
    cand_text = game_to_fingerprint_text(content)
    cand_tokens = set(tokenize(cand_text))

    if not existing_corpus:
        return CheckResult(
            check_type="duplication",
            passed=True,
            is_hard_gate=True,
            score=100.0,
            verdict="pass",
            explanation="No existing games in comparison corpus; candidate is unique.",
            details={"max_similarity": 0.0, "threshold": sim_threshold, "method": "tfidf+hash"},
        )

    corpus_texts: list[str] = []
    max_jaccard = 0.0
    most_similar_title = ""
    for existing in existing_corpus:
        ex_content = existing.get("content", existing)
        ex_hash = existing.get("content_hash") or compute_content_hash(ex_content)
        if ex_hash == cand_hash:
            return CheckResult(
                check_type="duplication",
                passed=False,
                is_hard_gate=True,
                score=0.0,
                verdict="fail",
                explanation=f"Exact duplicate of existing game '{ex_content.get('title', 'unknown')}'.",
                details={"max_similarity": 1.0, "matched_title": ex_content.get("title", ""), "method": "sha256"},
            )
        ex_text = game_to_fingerprint_text(ex_content)
        corpus_texts.append(ex_text)
        jac = jaccard_similarity(cand_tokens, set(tokenize(ex_text)))
        if jac > max_jaccard:
            max_jaccard = jac
            most_similar_title = str(ex_content.get("title", ""))

    # TF-IDF cosine similarity (fast, deterministic baseline semantic comparison)
    max_cosine = 0.0
    cosine_match = ""
    if cand_text.strip() and any(t.strip() for t in corpus_texts):
        try:
            vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
            matrix = vec.fit_transform([cand_text] + corpus_texts)
            sims = cosine_similarity(matrix[0:1], matrix[1:])[0]
            best_idx = int(sims.argmax())
            max_cosine = float(sims[best_idx])
            cosine_match = str(
                (existing_corpus[best_idx].get("content", existing_corpus[best_idx])).get("title", "")
            )
        except ValueError:
            max_cosine = 0.0

    best_sim = max(max_jaccard, max_cosine)
    matched = cosine_match if max_cosine >= max_jaccard else most_similar_title

    if best_sim >= sim_threshold:
        return CheckResult(
            check_type="duplication",
            passed=False,
            is_hard_gate=True,
            score=round(max(0.0, (1.0 - best_sim) * 100.0), 1),
            verdict="fail",
            explanation=f"Near-duplicate detected (similarity {best_sim:.2f} >= {sim_threshold:.2f}) against '{matched}'.",
            details={
                "max_similarity": round(best_sim, 3),
                "jaccard_similarity": round(max_jaccard, 3),
                "tfidf_cosine": round(max_cosine, 3),
                "threshold": sim_threshold,
                "matched_title": matched,
                "method": "sha256+jaccard+tfidf_cosine",
            },
        )

    originality_score = round(min(100.0, max(50.0, (1.0 - best_sim) * 100.0)), 1)
    return CheckResult(
        check_type="duplication",
        passed=True,
        is_hard_gate=True,
        score=originality_score,
        verdict="pass",
        explanation=f"Content is sufficiently original (max similarity {best_sim:.2f} < {sim_threshold:.2f}).",
        details={
            "max_similarity": round(best_sim, 3),
            "jaccard_similarity": round(max_jaccard, 3),
            "tfidf_cosine": round(max_cosine, 3),
            "threshold": sim_threshold,
            "closest_title": matched,
            "method": "sha256+jaccard+tfidf_cosine",
        },
    )
