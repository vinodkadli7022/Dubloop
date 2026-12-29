"""Topic clustering, keyword extraction, category inference, and deduplication."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.integrations.trends.base import NormalizedTrendItem
from app.utils.text import extract_keywords, jaccard_similarity, normalize_text

_CATEGORY_KEYWORDS = {
    "space": {"space", "nasa", "webb", "mars", "moon", "planet", "exoplanet", "orbit", "telescope", "galaxy", "rocket", "satellite"},
    "science": {"quantum", "biology", "physics", "chemistry", "genome", "molecule", "climate", "fusion", "vaccine", "telescope"},
    "technology": {"ai", "software", "chip", "battery", "lithium", "crypto", "cryptography", "cloud", "linux", "browser", "robot", "ev"},
    "nature": {"ocean", "species", "coral", "forest", "wildlife", "hydrothermal", "volcano", "whale", "ecosystem"},
    "history": {"ancient", "roman", "archaeology", "century", "empire", "concrete", "medieval", "museum", "manuscript"},
    "sports": {"cricket", "football", "soccer", "olympic", "tennis", "nba", "fifa", "marathon", "dls"},
    "geography": {"volcano", "tectonic", "pacific", "river", "mountain", "earthquake", "island", "continent"},
    "language": {"word", "language", "etymology", "english", "alphabet", "translation", "loanword"},
    "culture": {"cinema", "film", "music", "novel", "book", "art", "design", "architecture"},
}


def infer_category(title: str, description: str, fallback: str = "general") -> str:
    tokens = set(normalize_text(f"{title} {description}").split())
    best_cat = fallback
    best_hits = 0
    for cat, kw_set in _CATEGORY_KEYWORDS.items():
        hits = len(tokens & kw_set)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


@dataclass
class TopicCluster:
    canonical_title: str
    summary: str
    category: str
    keywords: list[str]
    items: list[NormalizedTrendItem] = field(default_factory=list)


def cluster_trend_items(
    items: list[NormalizedTrendItem], *, similarity_threshold: float = 0.42
) -> list[TopicCluster]:
    """Group related normalized observations into topic clusters via keyword Jaccard overlap."""
    clusters: list[TopicCluster] = []
    for item in items:
        kw = extract_keywords(f"{item.title} {item.description}", max_keywords=10)
        kw_set = set(kw)
        item_cat = infer_category(item.title, item.description, item.category)

        best_idx = -1
        best_sim = 0.0
        for idx, cluster in enumerate(clusters):
            sim = jaccard_similarity(kw_set, set(cluster.keywords))
            if sim > best_sim:
                best_sim = sim
                best_idx = idx

        if best_idx >= 0 and best_sim >= similarity_threshold:
            target = clusters[best_idx]
            target.items.append(item)
            merged_kw = list(dict.fromkeys(target.keywords + kw))[:10]
            target.keywords = merged_kw
            if len(item.description) > len(target.summary):
                target.summary = item.description
        else:
            clusters.append(
                TopicCluster(
                    canonical_title=item.title,
                    summary=item.description,
                    category=item_cat,
                    keywords=kw,
                    items=[item],
                )
            )
    return clusters
