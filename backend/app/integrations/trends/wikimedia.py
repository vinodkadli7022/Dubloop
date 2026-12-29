"""Public Wikimedia REST API connector (featured / most-read articles)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx

from app.core.logging import get_logger
from app.integrations.trends.base import NormalizedTrendItem

logger = get_logger(__name__)


async def fetch_wikimedia_trending(*, limit: int = 10, timeout_seconds: float = 8.0) -> list[NormalizedTrendItem]:
    yesterday = datetime.now(UTC) - timedelta(days=1)
    url = f"https://en.wikipedia.org/api/rest_v1/feed/featured/{yesterday.strftime('%Y/%m/%d')}"
    items: list[NormalizedTrendItem] = []
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
            resp = await client.get(
                url,
                headers={"User-Agent": "DubLoopBot/0.1.0 (+https://github.com/dubloop/dubloop)"},
            )
            if resp.status_code != 200:
                return items
            data = resp.json() or {}
            mostread = (data.get("mostread") or {}).get("articles") or []
            for article in mostread[:limit]:
                title = str(article.get("normalizedtitle") or article.get("title") or "").strip()
                if not title or title.lower().startswith("main page"):
                    continue
                extract = str(article.get("extract") or "").strip()
                page_url = (
                    ((article.get("content_urls") or {}).get("desktop") or {}).get("page")
                    or f"https://en.wikipedia.org/wiki/{article.get('title', '').replace(' ', '_')}"
                )
                items.append(
                    NormalizedTrendItem(
                        external_id=f"wiki-{yesterday.strftime('%Y%m%d')}-{article.get('pageid', title[:32])}",
                        title=title[:240],
                        description=extract[:500],
                        source="wikimedia",
                        source_url=page_url,
                        observed_at=yesterday,
                        category="general",
                        source_metrics={"views_yesterday": article.get("views")},
                        metadata={"pageid": article.get("pageid")},
                        is_fixture=False,
                    )
                )
    except Exception as exc:
        logger.warning("wikimedia_fetch_failed", extra={"structured": {"error": str(exc)}})
    return items
