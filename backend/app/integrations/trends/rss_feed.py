"""Permitted RSS/Atom feed connector using defusedxml and SSRF-safe HTTP fetching."""

from __future__ import annotations

import contextlib
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import defusedxml.ElementTree as ET

from app.core.logging import get_logger
from app.integrations.trends.base import NormalizedTrendItem
from app.utils.ssrf import safe_http_get
from app.utils.text import sha256_text, strip_html

logger = get_logger(__name__)


def parse_rss_xml(xml_text: str, *, source_name: str, category: str = "general", limit: int = 15) -> list[NormalizedTrendItem]:
    items: list[NormalizedTrendItem] = []
    root = ET.fromstring(xml_text)

    # RSS 2.0 <item> entries
    for entry in root.findall(".//item")[:limit]:
        title = (entry.findtext("title") or "").strip()
        if not title:
            continue
        link = (entry.findtext("link") or "").strip() or None
        desc = strip_html(entry.findtext("description") or "")[:500]
        guid = (entry.findtext("guid") or link or sha256_text(title)[:20]).strip()
        pub_raw = entry.findtext("pubDate")
        obs_at = datetime.now(UTC)
        if pub_raw:
            with contextlib.suppress(Exception):
                obs_at = parsedate_to_datetime(pub_raw).astimezone(UTC)
        items.append(
            NormalizedTrendItem(
                external_id=guid[:240],
                title=title[:240],
                description=desc,
                source=source_name,
                source_url=link,
                observed_at=obs_at,
                category=category,
                is_fixture=False,
            )
        )
    return items


async def fetch_rss_feed(url: str, *, source_name: str, category: str = "general", limit: int = 15) -> list[NormalizedTrendItem]:
    try:
        _, _, xml_text = await safe_http_get(url, max_bytes=512 * 1024)
        return parse_rss_xml(xml_text, source_name=source_name, category=category, limit=limit)
    except Exception as exc:
        logger.warning("rss_fetch_failed", extra={"structured": {"url": url, "error": str(exc)}})
        return []
