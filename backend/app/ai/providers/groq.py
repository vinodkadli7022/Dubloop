"""Groq OpenAI-compatible provider with JSON mode, bounded retries, backoff, and rate-limit handling."""

from __future__ import annotations

import asyncio
import json
import random
import time
from typing import Any

import httpx

from app.ai.providers.base import GenerationResult
from app.core.exceptions import ExternalFetchError
from app.core.logging import get_logger
from app.core.metrics import metrics

logger = get_logger(__name__)

# Reference rates (USD per 1M tokens) sourced from public Groq pricing index (non-cached).
# Cross-check against https://console.groq.com/settings/billing for exact invoice totals.
_ESTIMATED_RATES_PER_1M: dict[str, tuple[float, float]] = {
    "openai/gpt-oss-120b": (0.33, 0.71),
    "openai/gpt-oss-20b": (0.10, 0.50),
}

_RETRYABLE_STATUS_CODES = frozenset({408, 429, 500, 502, 503, 504})


def estimate_groq_cost(
    model_id: str, input_tokens: int | None, output_tokens: int | None
) -> float | None:
    rates = _ESTIMATED_RATES_PER_1M.get(model_id)
    if rates is None or input_tokens is None or output_tokens is None:
        return None
    in_rate, out_rate = rates
    return round((input_tokens * in_rate + output_tokens * out_rate) / 1_000_000.0, 6)


def _compute_backoff_seconds(attempt: int, retry_after_header: str | None) -> float:
    if retry_after_header:
        try:
            val = float(retry_after_header)
            if 0 < val <= 30:
                return val
        except ValueError:
            pass
    base = min(12.0, 0.8 * (2**attempt))
    return base + random.uniform(0.0, 0.4)


class GroqProvider:
    """Live Groq Chat Completions JSON provider. Never falls back silently to fixture output."""

    name = "groq"
    is_fixture = False

    def __init__(
        self,
        api_key: str,
        model_id: str = "openai/gpt-oss-120b",
        *,
        max_retries: int = 3,
        temperature: float = 0.3,
    ) -> None:
        if not api_key:
            raise ValueError("GROQ_API_KEY is required to initialize GroqProvider.")
        self._api_key = api_key
        self.model_id = model_id
        self.max_retries = max(0, min(max_retries, 4))
        self.temperature = temperature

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
            "temperature": self.temperature,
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
        last_exc: Exception | None = None
        retries_used = 0
        body: dict[str, Any] = {}

        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout_seconds)) as client:
            for attempt in range(self.max_retries + 1):
                try:
                    resp = await client.post(
                        url,
                        json=payload,
                        headers={
                            "Authorization": f"Bearer {self._api_key}",
                            "Content-Type": "application/json",
                        },
                    )
                    if resp.status_code in _RETRYABLE_STATUS_CODES and attempt < self.max_retries:
                        retries_used += 1
                        wait = _compute_backoff_seconds(attempt, resp.headers.get("retry-after"))
                        logger.warning(
                            "groq_retryable_status",
                            extra={
                                "structured": {
                                    "status": resp.status_code,
                                    "attempt": attempt + 1,
                                    "sleep_s": round(wait, 2),
                                    "model": self.model_id,
                                }
                            },
                        )
                        await asyncio.sleep(wait)
                        continue
                    resp.raise_for_status()
                    body = resp.json()
                    break
                except httpx.HTTPStatusError as exc:
                    last_exc = exc
                    duration_ms = int((time.perf_counter() - started) * 1000)
                    metrics.record_llm(self.name, f"http_{exc.response.status_code}", duration_ms)
                    # Never leak authorization header or body secrets in error messages
                    raise ExternalFetchError(
                        f"Groq API HTTP {exc.response.status_code} ({self.model_id})",
                        retryable=exc.response.status_code in _RETRYABLE_STATUS_CODES,
                    ) from exc
                except httpx.HTTPError as exc:
                    last_exc = exc
                    if attempt < self.max_retries:
                        retries_used += 1
                        wait = _compute_backoff_seconds(attempt, None)
                        logger.warning(
                            "groq_network_retry",
                            extra={"structured": {"attempt": attempt + 1, "sleep_s": round(wait, 2)}},
                        )
                        await asyncio.sleep(wait)
                        continue
                    duration_ms = int((time.perf_counter() - started) * 1000)
                    metrics.record_llm(self.name, "network_error", duration_ms)
                    raise ExternalFetchError(
                        f"Groq network error ({type(exc).__name__})", retryable=True
                    ) from exc
            else:
                duration_ms = int((time.perf_counter() - started) * 1000)
                metrics.record_llm(self.name, "retries_exhausted", duration_ms)
                raise ExternalFetchError(
                    f"Groq API exhausted {self.max_retries} retries ({type(last_exc).__name__})",
                    retryable=True,
                )

        duration_ms = int((time.perf_counter() - started) * 1000)
        choices = body.get("choices") or []
        raw_text = (choices[0].get("message") or {}).get("content", "") if choices else ""
        usage = body.get("usage") or {}
        in_tok = usage.get("prompt_tokens")
        out_tok = usage.get("completion_tokens")
        est_cost = estimate_groq_cost(self.model_id, in_tok, out_tok)

        try:
            parsed = json.loads(raw_text)
            if not isinstance(parsed, dict):
                raise json.JSONDecodeError("Expected JSON object at root", raw_text, 0)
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
                estimated_cost_usd=est_cost,
                retry_count=retries_used,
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
            estimated_cost_usd=est_cost,
            retry_count=retries_used,
            metadata={"cost_basis": "reference_index_usd_per_1m_in_0.33_out_0.71" if est_cost is not None else "unavailable"},
        )
