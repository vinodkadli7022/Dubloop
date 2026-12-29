"""Provider factory resolving Gemini, Groq, or explicit fixture mode.

Never silently degrades a configured live provider to fixture output.
"""

from __future__ import annotations

from app.ai.providers.base import LLMProvider
from app.ai.providers.fixture_provider import FixtureProvider
from app.ai.providers.gemini import GeminiProvider
from app.ai.providers.groq import GroqProvider
from app.core.config import get_settings


def get_llm_provider(*, force_fixture: bool = False) -> LLMProvider:
    if force_fixture:
        return FixtureProvider()
    settings = get_settings()
    resolved = settings.resolved_llm_provider
    if resolved == "groq":
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is missing; refusing to silently switch to fixture mode.")
        return GroqProvider(
            settings.groq_api_key,
            settings.groq_model,
            max_retries=settings.llm_max_retries,
        )
    if resolved == "gemini":
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is missing; refusing to silently switch to fixture mode.")
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model)
    return FixtureProvider()
