"""Trend ingestion, normalization, clustering, scoring, and manual topic entry."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.integrations.trends.base import NormalizedTrendItem
from app.integrations.trends.clustering import cluster_trend_items, infer_category
from app.integrations.trends.fixture_trends import fetch_fixture_trends
from app.integrations.trends.hackernews import fetch_hackernews_top
from app.integrations.trends.scoring import score_topic_cluster
from app.integrations.trends.wikimedia import fetch_wikimedia_trending
from app.models import EvidenceSource, Game, Topic, TrendObservation, TrendSnapshot, TrendSource
from app.utils.text import extract_keywords, sha256_text, slugify


async def ingest_trends(db: Session, *, include_live: bool | None = None) -> dict:
    """Idempotently ingest trend observations from enabled sources, cluster, and score topics."""
    settings = get_settings()
    use_live = settings.enable_live_trend_sources if include_live is None else include_live

    raw_items: list[NormalizedTrendItem] = fetch_fixture_trends()
    sources_used = ["dubloop_curated_fixture"]

    if use_live:
        hn_items = await fetch_hackernews_top(limit=10)
        wiki_items = await fetch_wikimedia_trending(limit=8)
        if hn_items:
            raw_items.extend(hn_items)
            sources_used.append("hacker_news")
        if wiki_items:
            raw_items.extend(wiki_items)
            sources_used.append("wikimedia")

    # Ensure trend_sources rows exist
    source_rows: dict[str, TrendSource] = {}
    for s_name in set(i.source for i in raw_items):
        existing_src = db.scalar(select(TrendSource).where(TrendSource.name == s_name))
        if not existing_src:
            existing_src = TrendSource(
                name=s_name,
                source_type="fixture" if "fixture" in s_name else s_name,
                quality_weight=0.80 if "fixture" in s_name else 0.78,
                is_enabled=True,
                is_fixture="fixture" in s_name,
            )
            db.add(existing_src)
            db.flush()
        existing_src.last_ingested_at = datetime.now(UTC)
        source_rows[s_name] = existing_src

    new_obs = 0
    skipped_obs = 0
    clusters = cluster_trend_items(raw_items)
    topics_updated = 0

    for cluster in clusters:
        slug = slugify(cluster.canonical_title, max_length=120)
        topic = db.scalar(select(Topic).where(Topic.slug == slug))
        is_new = topic is None
        prev_obs_count = topic.observation_count if topic else 0

        score_res = score_topic_cluster(
            cluster.items,
            previous_observation_count=prev_obs_count if not is_new else 0,
            is_new_topic=is_new,
        )
        all_fixture = all(i.is_fixture for i in cluster.items)
        first_obs = min(i.observed_at for i in cluster.items)
        last_obs = max(i.observed_at for i in cluster.items)

        if topic is None:
            topic = Topic(
                slug=slug,
                title=cluster.canonical_title,
                summary=cluster.summary,
                category=cluster.category,
                keywords=cluster.keywords,
                trend_score=score_res.score,
                score_components=score_res.components,
                confidence=score_res.confidence,
                independent_source_count=score_res.independent_source_count,
                observation_count=len(cluster.items),
                growth_indicator=score_res.growth_indicator,
                is_fixture=all_fixture,
                first_seen_at=first_obs,
                last_seen_at=last_obs,
            )
            db.add(topic)
            db.flush()
        else:
            topic.trend_score = score_res.score
            topic.score_components = score_res.components
            topic.confidence = score_res.confidence
            topic.independent_source_count = max(
                topic.independent_source_count, score_res.independent_source_count
            )
            topic.growth_indicator = score_res.growth_indicator
            topic.last_seen_at = max(topic.last_seen_at.replace(tzinfo=UTC) if topic.last_seen_at.tzinfo is None else topic.last_seen_at, last_obs)
            if not all_fixture:
                topic.is_fixture = False

        topics_updated += 1

        # Insert observations idempotently via (source, external_id)
        for item in cluster.items:
            exists = db.scalar(
                select(TrendObservation.id).where(
                    TrendObservation.source == item.source,
                    TrendObservation.external_id == item.external_id,
                )
            )
            if exists:
                skipped_obs += 1
                continue
            obs = TrendObservation(
                source_id=source_rows[item.source].id,
                topic_id=topic.id,
                source=item.source,
                external_id=item.external_id,
                title=item.title,
                description=item.description,
                source_url=item.source_url,
                category=cluster.category,
                language=item.language,
                source_metrics=item.source_metrics,
                extra_metadata=item.metadata,
                is_fixture=item.is_fixture,
                observed_at=item.observed_at,
            )
            db.add(obs)
            new_obs += 1

            # Seed an initial evidence excerpt tied directly to the observed item description
            if item.description:
                ev_hash = sha256_text(item.description)
                ev_exists = db.scalar(
                    select(EvidenceSource.id).where(
                        EvidenceSource.topic_id == topic.id,
                        EvidenceSource.content_hash == ev_hash,
                    )
                )
                if not ev_exists:
                    db.add(
                        EvidenceSource(
                            topic_id=topic.id,
                            source_name=item.source,
                            source_url=item.source_url or "https://dubloop.local/fixtures",
                            title=item.title,
                            excerpt=item.description,
                            content_hash=ev_hash,
                            is_fixture=item.is_fixture,
                            source_metadata=item.metadata,
                        )
                    )

        # Keep observation count honest and exact
        db.flush()
        actual_count = db.scalar(
            select(func.count(TrendObservation.id)).where(TrendObservation.topic_id == topic.id)
        ) or len(cluster.items)
        topic.observation_count = int(actual_count)

        db.add(
            TrendSnapshot(
                topic_id=topic.id,
                trend_score=topic.trend_score,
                score_components=topic.score_components,
                observation_count=topic.observation_count,
                independent_source_count=topic.independent_source_count,
            )
        )

    db.commit()
    return {
        "sources_queried": sources_used,
        "observations_inserted": new_obs,
        "observations_skipped_duplicate": skipped_obs,
        "topics_processed": topics_updated,
        "live_enabled": use_live,
    }


def create_manual_topic(
    db: Session,
    *,
    title: str,
    description: str,
    category: str,
    source_url: str | None = None,
    keywords: list[str] | None = None,
) -> Topic:
    now = datetime.now(UTC)
    slug = slugify(title, max_length=120)
    existing = db.scalar(select(Topic).where(Topic.slug == slug))
    if existing:
        return existing

    inferred_cat = infer_category(title, description, category)
    kw = keywords or extract_keywords(f"{title} {description}", max_keywords=8)
    item = NormalizedTrendItem(
        external_id=f"manual-{sha256_text(title)[:16]}",
        title=title,
        description=description,
        source="manual",
        source_url=source_url,
        observed_at=now,
        category=inferred_cat,
        is_fixture=False,
    )
    score_res = score_topic_cluster([item], is_new_topic=True, now=now)
    topic = Topic(
        slug=slug,
        title=title,
        summary=description,
        category=inferred_cat,
        keywords=kw,
        trend_score=score_res.score,
        score_components=score_res.components,
        confidence=score_res.confidence,
        independent_source_count=1,
        observation_count=1,
        growth_indicator=None,
        is_fixture=False,
        first_seen_at=now,
        last_seen_at=now,
    )
    db.add(topic)
    db.flush()

    db.add(
        TrendObservation(
            topic_id=topic.id,
            source="manual",
            external_id=item.external_id,
            title=title,
            description=description,
            source_url=source_url,
            category=inferred_cat,
            is_fixture=False,
            observed_at=now,
        )
    )
    if description:
        db.add(
            EvidenceSource(
                topic_id=topic.id,
                source_name="manual_operator_brief",
                source_url=source_url or "https://dubloop.local/manual",
                title=title,
                excerpt=description,
                content_hash=sha256_text(description),
                is_fixture=False,
            )
        )
    db.add(
        TrendSnapshot(
            topic_id=topic.id,
            trend_score=topic.trend_score,
            score_components=topic.score_components,
            observation_count=1,
            independent_source_count=1,
        )
    )
    db.commit()
    db.refresh(topic)
    return topic


def list_topics(db: Session, *, category: str | None = None, limit: int = 50) -> list[dict]:
    stmt = select(Topic).order_by(Topic.trend_score.desc(), Topic.last_seen_at.desc()).limit(limit)
    if category:
        stmt = stmt.where(Topic.category == category)
    topics = db.scalars(stmt).all()
    if not topics:
        return []
    counts = dict(
        db.execute(
            select(Game.topic_id, func.count(Game.id))
            .where(Game.topic_id.in_([t.id for t in topics]))
            .group_by(Game.topic_id)
        ).all()
    )
    return [
        {
            "id": t.id,
            "slug": t.slug,
            "title": t.title,
            "summary": t.summary,
            "category": t.category,
            "keywords": t.keywords or [],
            "trend_score": t.trend_score,
            "score_components": t.score_components or {},
            "confidence": t.confidence,
            "independent_source_count": t.independent_source_count,
            "observation_count": t.observation_count,
            "growth_indicator": t.growth_indicator,
            "is_fixture": t.is_fixture,
            "generated_games_count": int(counts.get(t.id, 0)),
            "first_seen_at": t.first_seen_at,
            "last_seen_at": t.last_seen_at,
        }
        for t in topics
    ]


def get_topic_detail(db: Session, topic_id: str) -> dict:
    topic = db.get(Topic, topic_id)
    if not topic:
        raise NotFoundError("Topic", topic_id)
    obs = db.scalars(
        select(TrendObservation)
        .where(TrendObservation.topic_id == topic_id)
        .order_by(TrendObservation.observed_at.desc())
    ).all()
    ev = db.scalars(
        select(EvidenceSource).where(EvidenceSource.topic_id == topic_id)
    ).all()
    games_count = db.scalar(select(func.count(Game.id)).where(Game.topic_id == topic_id)) or 0
    return {
        "id": topic.id,
        "slug": topic.slug,
        "title": topic.title,
        "summary": topic.summary,
        "category": topic.category,
        "keywords": topic.keywords or [],
        "trend_score": topic.trend_score,
        "score_components": topic.score_components or {},
        "confidence": topic.confidence,
        "independent_source_count": topic.independent_source_count,
        "observation_count": topic.observation_count,
        "growth_indicator": topic.growth_indicator,
        "is_fixture": topic.is_fixture,
        "generated_games_count": int(games_count),
        "first_seen_at": topic.first_seen_at,
        "last_seen_at": topic.last_seen_at,
        "observations": [
            {
                "id": o.id,
                "source": o.source,
                "external_id": o.external_id,
                "title": o.title,
                "description": o.description,
                "source_url": o.source_url,
                "observed_at": o.observed_at.isoformat(),
                "source_metrics": o.source_metrics,
                "is_fixture": o.is_fixture,
            }
            for o in obs
        ],
        "evidence_sources": [
            {
                "id": e.id,
                "source_name": e.source_name,
                "source_url": e.source_url,
                "title": e.title,
                "excerpt": e.excerpt,
                "content_hash": e.content_hash,
                "is_fixture": e.is_fixture,
                "retrieved_at": e.retrieved_at.isoformat(),
            }
            for e in ev
        ],
    }
