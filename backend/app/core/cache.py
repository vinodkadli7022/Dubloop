"""Redis cache-aside helper with transparent degraded bypass when Redis is unavailable."""

from __future__ import annotations

import json
import threading
import time
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_redis_client: Any = None
_redis_init_attempted = False
_redis_lock = threading.Lock()
_mem_cache: dict[str, tuple[float, str]] = {}
_mem_lock = threading.Lock()


def get_redis_client() -> Any | None:
    """Return a connected Redis client, or None if Redis is unreachable."""
    global _redis_client, _redis_init_attempted
    if _redis_init_attempted:
        return _redis_client
    with _redis_lock:
        if _redis_init_attempted:
            return _redis_client
        _redis_init_attempted = True
        settings = get_settings()
        try:
            import redis

            client = redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            client.ping()
            _redis_client = client
            logger.info("Redis connected", extra={"structured": {"component": "redis"}})
        except Exception as exc:
            logger.warning(
                "Redis unavailable; running with degraded in-memory fallback",
                extra={"structured": {"component": "redis", "error": str(exc)}},
            )
            _redis_client = None
    return _redis_client


def reset_redis_client() -> None:
    global _redis_client, _redis_init_attempted
    with _redis_lock:
        _redis_client = None
        _redis_init_attempted = False


def redis_status() -> dict[str, Any]:
    client = get_redis_client()
    if client is None:
        return {"status": "degraded", "backend": "in-memory-fallback", "connected": False}
    try:
        client.ping()
        return {"status": "ok", "backend": "redis", "connected": True}
    except Exception as exc:
        return {
            "status": "degraded",
            "backend": "in-memory-fallback",
            "connected": False,
            "error": str(exc),
        }


def cache_get(key: str) -> Any | None:
    client = get_redis_client()
    if client is not None:
        try:
            raw = client.get(f"dubloop:{key}")
            return json.loads(raw) if raw is not None else None
        except Exception:
            pass
    with _mem_lock:
        entry = _mem_cache.get(key)
        if entry is None:
            return None
        expires_at, raw = entry
        if time.monotonic() > expires_at:
            _mem_cache.pop(key, None)
            return None
        return json.loads(raw)


def cache_set(key: str, value: Any, ttl_seconds: int = 45) -> None:
    serialized = json.dumps(value, default=str)
    client = get_redis_client()
    if client is not None:
        try:
            client.setex(f"dubloop:{key}", ttl_seconds, serialized)
            return
        except Exception:
            pass
    with _mem_lock:
        if len(_mem_cache) > 512:
            # Simple eviction to keep in-memory fallback bounded.
            now = time.monotonic()
            expired = [k for k, (exp, _) in _mem_cache.items() if now > exp]
            for k in expired:
                _mem_cache.pop(k, None)
        _mem_cache[key] = (time.monotonic() + ttl_seconds, serialized)


def cache_delete_prefix(prefix: str) -> None:
    client = get_redis_client()
    if client is not None:
        try:
            pattern = f"dubloop:{prefix}*"
            keys = list(client.scan_iter(match=pattern, count=200))
            if keys:
                client.delete(*keys)
        except Exception:
            pass
    with _mem_lock:
        for key in [k for k in _mem_cache if k.startswith(prefix)]:
            _mem_cache.pop(key, None)
