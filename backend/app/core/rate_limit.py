"""Sliding-window rate limiter backed by Redis with bounded in-memory fallback."""

from __future__ import annotations

import threading
import time
from collections import deque

from app.core.cache import get_redis_client
from app.core.exceptions import RateLimitError

_buckets: dict[str, deque[float]] = {}
_lock = threading.Lock()


def check_rate_limit(key: str, *, limit: int, window_seconds: int = 60) -> None:
    """Raise RateLimitError if `key` exceeds `limit` hits inside `window_seconds`."""
    client = get_redis_client()
    now = time.time()
    if client is not None:
        try:
            rkey = f"dubloop:rl:{key}"
            pipe = client.pipeline()
            pipe.zremrangebyscore(rkey, 0, now - window_seconds)
            pipe.zadd(rkey, {f"{now}:{time.monotonic_ns()}": now})
            pipe.zcard(rkey)
            pipe.expire(rkey, window_seconds + 5)
            _, _, count, _ = pipe.execute()
            if int(count) > limit:
                raise RateLimitError(retry_after_seconds=window_seconds)
            return
        except RateLimitError:
            raise
        except Exception:
            pass

    cutoff = now - window_seconds
    with _lock:
        q = _buckets.get(key)
        if q is None:
            q = deque()
            _buckets[key] = q
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= limit:
            raise RateLimitError(retry_after_seconds=window_seconds)
        q.append(now)
        if len(_buckets) > 4096:
            stale = [k for k, dq in _buckets.items() if not dq or dq[-1] < cutoff]
            for k in stale:
                _buckets.pop(k, None)
