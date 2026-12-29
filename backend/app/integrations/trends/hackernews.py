"""Public Hacker News API trend connector (Firebase public read-only API)."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx

from app.core.logging import get_logger
from app.integrations.trends.base import NormalizedTrendItem

logger = get_logger(__name__)


async def fetch_hackernews_top(*, limit: int = 12, timeout_seconds: float = 8.0) -> list[NormalizedTrendItem]:
    items: list[NormalizedTrendItem] = []
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
            resp = await client.get("https://hacker-news.firebaseio.com/v0/topstories.json")
            resp.raise_for_status()
            ids = (resp.json() or [])[:limit]
            for story_id in ids:
                sresp = await client.get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json")
                if sresp.status_code != 200:
                    continue
                data = sresp.json() or {}
                title = str(data.get("title") or "").strip()
                if not title:
                    continue
                ts = data.get("time")
                obs_at = datetime.fromtimestamp(ts, tz=UTC) if isinstance(ts, (int, float)) else datetime.now(UTC)
                items.append(
                    NormalizedTrendItem(
                        external_id=str(story_id),
                        title=title[:240],
                        description=f"Public Hacker News discussion ({data.get('score', 0)} points, {data.get('descendants', 0)} comments).",
                        source="hacker_news",
                        source_url=data.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
                        observed_at=obs_at,
                        category="technology",
                        source_metrics={
                            "hn_score": data.get("score"),
                            "comment_count": data.get("descendants"),
                        },
                        metadata={"hn_id": story_id},
                        is_fixture=False,
                    )
                )
    except Exception as exc:
        logger.warning("hn_fetch_failed", extra={"structured": {"error": str(exc)}})
    return items
