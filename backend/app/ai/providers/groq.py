"""Groq OpenAI-compatible provider with JSON object mode."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from app.ai.providers.base import GenerationResult
from app.core.exceptions import ExternalFetchError
from app.core.metrics import metrics


class GroqProvider:
    name = "groq"
    is_fixture = False

    def __init__(self, api_key: str, model_id: str = "llama-3.3-70b-versatile") -> None:
        self._api_key = api_key
        self.model_id = model_id

    async def generate_structured(
        self,
        prompt: str,
        *,
        response_schema: dict[str, Any],
        prompt_version: str,
        timeout_seconds: int = 45,
        context: dict[str, Any] | None = None,
    ) -> GenerationResult:
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = {
            "model": self.model_id,
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": "Return ONLY a valid JSON object matching the requested schema.",
                },
                {"role": "user", "content": prompt},
            ],
        }
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
                resp = await client.post(
                    url,
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {self._api_key}",
                        "Content-Type": "application/json",
                    },
                )
                resp.raise_for_status()
                body = resp.json()
        except httpx.HTTPStatusError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            metrics.record_llm(self.name, "error", duration_ms)
            raise ExternalFetchError(
                f"Groq API HTTP {exc.response.status_code}",
                retryable=exc.response.status_code in {429, 500, 502, 503, 504},
            ) from exc
        except httpx.HTTPError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            metrics.record_llm(self.name, "network_error", duration_ms)
            raise ExternalFetchError(f"Groq network error: {exc}", retryable=True) from exc

        duration_ms = int((time.perf_counter() - started) * 1000)
        choices = body.get("choices") or []
        raw_text = (choices[0].get("message") or {}).get("content", "") if choices else ""
        usage = body.get("usage") or {}
        in_tok = usage.get("prompt_tokens")
        out_tok = usage.get("completion_tokens")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            metrics.record_llm(self.name, "malformed_json", duration_ms)
            return GenerationResult(
                parsed={},
                raw_text=raw_text,
                provider=self.name,
                model_id=self.model_id,
                prompt_version=prompt_version,
                is_fixture=False,
                duration_ms=duration_ms,
                input_tokens=in_tok,
                output_tokens=out_tok,
                estimated_cost_usd=None,  # Pricing intentionally marked unavailable rather than fabricated.
                error_category="malformed_json",
                metadata={"parse_error": str(exc)},
            )

        metrics.record_llm(self.name, "ok", duration_ms)
        return GenerationResult(
            parsed=parsed,
            raw_text=raw_text,
            provider=self.name,
            model_id=self.model_id,
            prompt_version=prompt_version,
            is_fixture=False,
            duration_ms=duration_ms,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=None,
        )
