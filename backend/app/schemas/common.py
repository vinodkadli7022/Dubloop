"""Shared Pydantic schema primitives."""

from __future__ import annotations

from typing import Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")

ProvenanceType = Literal["real", "synthetic"]
DifficultyType = Literal["easy", "medium", "hard"]
GameTypeLiteral = Literal["multiple_choice", "true_false", "word_scramble", "matching"]
CategoryLiteral = Literal[
    "science",
    "technology",
    "space",
    "history",
    "geography",
    "nature",
    "sports",
    "culture",
    "logic",
    "language",
    "general",
]


class PageMeta(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedResponse[T](BaseModel):
    items: list[T]
    meta: PageMeta


class MessageResponse(BaseModel):
    message: str
    details: dict = Field(default_factory=dict)
