"""LLM provider abstraction protocol and typed generation result envelope."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class GenerationResult:
    """Metadata-rich structured generation response. Unknown usage stays None."""

    parsed: dict[str, Any]
    provider: str
    model_id: str
    prompt_version: str
    is_fixture: bool
    duration_ms: int
    raw_text: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost_usd: float | None = None
    retry_count: int = 0
    error_category: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    """Protocol implemented by Gemini, Groq, and deterministic fixture providers."""

    name: str
    model_id: str
    is_fixture: bool

    async def generate_structured(
        self,
        prompt: str,
        *,
        response_schema: dict[str, Any],
        prompt_version: str,
        timeout_seconds: int = 45,
        context: dict[str, Any] | None = None,
    ) -> GenerationResult: ...
