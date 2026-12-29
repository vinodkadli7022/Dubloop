"""Normalized external trend record contract and provider interface."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class NormalizedTrendItem:
    external_id: str
    title: str
    description: str
    source: str
    source_url: str | None
    observed_at: datetime
    category: str = "general"
    language: str = "en"
    source_metrics: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    is_fixture: bool = False
