"""Google Gemini REST provider with structured JSON output."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx

from app.ai.providers.base import GenerationResult
from app.core.exceptions import ExternalFetchError
from app.core.metrics import metrics

# Published approximate Gemini 2.0 Flash pricing (USD per 1M tokens) as of reference date;
# returns None for unknown models so we never fabricate costs.
_ESTIMATED_RATES_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
}


def _estimate_cost(model_id: str, input_tokens: int | None, output_tokens: int | None) -> float | None:
    rates = _ESTIMATED_RATES_PER_1M.get(model_id)
    if rates is None or input_tokens is None or output_tokens is None:
        return None
    in_rate, out_rate = rates
    return round((input_tokens * in_rate + output_tokens * out_rate) / 1_000_000.0, 6)


class GeminiProvider:
    name = "gemini"
    is_fixture = False

    def __init__(self, api_key: str, model_id: str = "gemini-2.0-flash") -> None:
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
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_id}:generateContent"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.4,
                "responseMimeType": "application/json",
            },
        }
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
                resp = await client.post(
                    url,
                    params={"key": self._api_key},
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                resp.raise_for_status()
                body = resp.json()
        except httpx.HTTPStatusError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            metrics.record_llm(self.name, "error", duration_ms)
            raise ExternalFetchError(
                f"Gemini API HTTP {exc.response.status_code}",
                retryable=exc.response.status_code in {429, 500, 502, 503, 504},
            ) from exc
        except httpx.HTTPError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            metrics.record_llm(self.name, "network_error", duration_ms)
            raise ExternalFetchError(f"Gemini network error: {exc}", retryable=True) from exc

        duration_ms = int((time.perf_counter() - started) * 1000)
        candidates = body.get("candidates") or []
        raw_text = ""
        if candidates:
            parts = (candidates[0].get("content") or {}).get("parts") or []
            raw_text = "".join(p.get("text", "") for p in parts)

        usage = body.get("usageMetadata") or {}
        in_tok = usage.get("promptTokenCount")
        out_tok = usage.get("candidatesTokenCount")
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
                estimated_cost_usd=_estimate_cost(self.model_id, in_tok, out_tok),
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
            estimated_cost_usd=_estimate_cost(self.model_id, in_tok, out_tok),
        )
