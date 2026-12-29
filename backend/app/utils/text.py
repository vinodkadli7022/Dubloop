"""Text normalization, hashing, keyword extraction, and deterministic word-scramble utilities."""

from __future__ import annotations

import hashlib
import random
import re
import unicodedata
from collections import Counter

_STOPWORDS = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "from", "into", "over", "under",
        "about", "after", "before", "between", "through", "during", "without", "within",
        "are", "was", "were", "have", "has", "had", "will", "would", "could", "should",
        "may", "might", "can", "not", "but", "what", "which", "who", "when", "where",
        "why", "how", "more", "most", "some", "such", "than", "then", "them", "they",
        "their", "there", "here", "also", "been", "being", "its", "his", "her", "our",
        "your", "you", "all", "any", "each", "new", "one", "two", "three", "using",
        "used", "use", "make", "made", "first", "next", "year", "years", "world",
    }
)


def normalize_text(text: str) -> str:
    """Lowercase, NFKC normalize, strip punctuation, and collapse whitespace."""
    normalized = unicodedata.normalize("NFKC", text or "").lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", normalized)
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_answer(text: str) -> str:
    """Normalize a word-scramble or short text answer for deterministic comparison."""
    normalized = unicodedata.normalize("NFKC", text or "").upper()
    return re.sub(r"[^A-Z0-9]", "", normalized)


def char_multiset(text: str) -> Counter[str]:
    return Counter(normalize_answer(text))


def scramble_word_deterministic(word: str, *, seed: str = "dubloop") -> str:
    """Deterministically scramble letters while guaranteeing output != original (if possible)."""
    clean = normalize_answer(word)
    if len(clean) <= 1 or len(set(clean)) == 1:
        return clean
    chars = list(clean)
    rng = random.Random(f"{seed}:{clean}")
    for _ in range(25):
        rng.shuffle(chars)
        candidate = "".join(chars)
        if candidate != clean:
            return candidate
    # Fallback guaranteed rotation when shuffle hits identity
    return clean[1:] + clean[0]


def tokenize(text: str) -> list[str]:
    return [tok for tok in normalize_text(text).split() if len(tok) >= 2]


def extract_keywords(text: str, *, max_keywords: int = 8) -> list[str]:
    tokens = [t for t in tokenize(text) if len(t) >= 3 and t not in _STOPWORDS and not t.isdigit()]
    counts = Counter(tokens)
    return [word for word, _ in counts.most_common(max_keywords)]


def slugify(text: str, *, max_length: int = 120) -> str:
    slug = normalize_text(text).replace(" ", "-")
    slug = re.sub(r"-+", "-", slug).strip("-")
    return (slug[:max_length] or "item").rstrip("-")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def jaccard_similarity(tokens_a: set[str], tokens_b: set[str]) -> float:
    if not tokens_a and not tokens_b:
        return 1.0
    if not tokens_a or not tokens_b:
        return 0.0
    inter = len(tokens_a & tokens_b)
    union = len(tokens_a | tokens_b)
    return inter / union if union else 0.0


def strip_html(raw: str) -> str:
    """Strip HTML tags and script/style blocks conservatively without executing markup."""
    without_scripts = re.sub(
        r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.IGNORECASE | re.DOTALL
    )
    without_tags = re.sub(r"<[^>]+>", " ", without_scripts)
    return re.sub(r"\s+", " ", without_tags).strip()
