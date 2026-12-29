"""Provider factory resolving Gemini, Groq, or explicit fixture fallback."""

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
    if resolved == "gemini" and settings.gemini_api_key:
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model)
    if resolved == "groq" and settings.groq_api_key:
        return GroqProvider(settings.groq_api_key, settings.groq_model)
    return FixtureProvider()
