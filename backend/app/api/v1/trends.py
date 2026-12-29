"""Trend Intelligence API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_operator
from app.db.session import get_db
from app.models import User
from app.schemas.studio import ManualTrendRequest, TrendDetailDTO, TrendTopicDTO
from app.services.trend_service import (
    create_manual_topic,
    get_topic_detail,
    ingest_trends,
    list_topics,
)

router = APIRouter(tags=["trends"])


@router.get("/trends", response_model=list[TrendTopicDTO])
def read_trends(
    category: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[TrendTopicDTO]:
    return [TrendTopicDTO(**t) for t in list_topics(db, category=category, limit=limit)]


@router.get("/trends/{topic_id}", response_model=TrendDetailDTO)
def read_trend_detail(topic_id: str, db: Session = Depends(get_db)) -> TrendDetailDTO:
    return TrendDetailDTO(**get_topic_detail(db, topic_id))


@router.post("/studio/trends/ingest")
async def trigger_ingestion(
    include_live: bool = Query(default=False),
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> dict:
    return await ingest_trends(db, include_live=include_live)


@router.post("/studio/trends/manual", response_model=TrendDetailDTO, status_code=201)
def add_manual_trend(
    payload: ManualTrendRequest,
    _op: User = Depends(require_operator),
    db: Session = Depends(get_db),
) -> TrendDetailDTO:
    topic = create_manual_topic(
        db,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        source_url=str(payload.source_url) if payload.source_url else None,
        keywords=payload.keywords,
    )
    return TrendDetailDTO(**get_topic_detail(db, topic.id))
