"""Evidence retrieval with strict SSRF protection and offline curated fallback."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.core.exceptions import ExternalFetchError, UnsafeURLError
from app.core.logging import get_logger
from app.utils.ssrf import safe_http_get
from app.utils.text import sha256_text, strip_html

logger = get_logger(__name__)


async def fetch_url_evidence(url: str, *, source_name: str = "external_url") -> dict[str, Any]:
    """Fetch a public URL safely and return an evidence dictionary. Treats output as untrusted data."""
    settings = get_settings()
    final_url, content_type, body = await safe_http_get(
        url,
        timeout_seconds=settings.http_fetch_timeout_seconds,
        max_bytes=settings.max_evidence_bytes,
    )
    text = strip_html(body)[: settings.max_evidence_chars]
    title = url.split("/")[-1] or source_name
    return {
        "source_name": source_name,
        "source_url": final_url,
        "title": title[:200],
        "excerpt": text,
        "content_hash": sha256_text(text),
        "is_fixture": False,
        "source_metadata": {"content_type": content_type, "byte_limit": settings.max_evidence_bytes},
    }


async def retrieve_evidence_for_topic(
    topic_title: str,
    topic_summary: str,
    *,
    category: str = "general",
    source_urls: list[str] | None = None,
    existing_evidence: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Combine verified URL fetches (if permitted) with existing stored evidence excerpts."""
    collected: list[dict[str, Any]] = list(existing_evidence or [])
    settings = get_settings()

    for url in source_urls or []:
        try:
            item = await fetch_url_evidence(url, source_name="operator_supplied_url")
            if item["excerpt"]:
                collected.append(item)
        except (UnsafeURLError, ExternalFetchError) as exc:
            logger.warning(
                "evidence_fetch_failed",
                extra={"structured": {"url": url, "error": str(exc)}},
            )
            if isinstance(exc, UnsafeURLError):
                raise

    # Provide a clean, clearly labeled topic-brief excerpt when offline mode has no external URLs.
    if not collected and settings.enable_live_trend_sources:
        try:
            wiki_slug = topic_title.strip().replace(" ", "_")
            wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{wiki_slug}"
            import httpx

            async with httpx.AsyncClient(timeout=httpx.Timeout(8.0)) as client:
                resp = await client.get(
                    wiki_url,
                    headers={"User-Agent": f"DubLoopBot/{settings.app_version}"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    extract = str(data.get("extract") or "").strip()
                    if extract:
                        collected.append(
                            {
                                "source_name": "wikimedia_summary",
                                "source_url": str(
                                    (data.get("content_urls") or {}).get("desktop", {}).get("page")
                                    or wiki_url
                                ),
                                "title": str(data.get("title") or topic_title),
                                "excerpt": extract[: settings.max_evidence_chars],
                                "content_hash": sha256_text(extract),
                                "is_fixture": False,
                                "source_metadata": {"api": "wikipedia_rest_v1"},
                            }
                        )
        except Exception as exc:
            logger.info("wiki_evidence_lookup_skipped", extra={"structured": {"error": str(exc)}})

    if not collected:
        excerpt = (
            f"{topic_title}. {topic_summary}".strip()
            or f"Curated reference brief for {topic_title} in category {category}."
        )
        collected.append(
            {
                "source_name": "topic_brief_fixture",
                "source_url": "https://dubloop.local/fixtures/topic-brief",
                "title": f"{topic_title} (Offline Brief)",
                "excerpt": excerpt,
                "content_hash": sha256_text(excerpt),
                "is_fixture": True,
                "source_metadata": {"note": "Offline curated brief; no live external fetch performed."},
            }
        )

    return collected
