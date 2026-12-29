"""Aggregated API v1 router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    auth,
    evaluations,
    events,
    experiments,
    games,
    generation,
    health,
    learning,
    public_engine,
    recommendations,
    trends,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(public_engine.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(games.router)
api_router.include_router(recommendations.router)
api_router.include_router(events.router)
api_router.include_router(trends.router)
api_router.include_router(generation.router)
api_router.include_router(evaluations.router)
api_router.include_router(analytics.router)
api_router.include_router(experiments.router)
api_router.include_router(learning.router)
