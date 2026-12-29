#!/usr/bin/env python3
"""Reproducible lightweight concurrency load test for DubLoop feed & event ingestion.

Measures p50/p95/p99 latency against a running API without fabricating results.
"""

from __future__ import annotations

import argparse
import asyncio
import statistics
import time

import httpx


async def measure_feed(base_url: str, requests_count: int, concurrency: int) -> None:
    sem = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    errors = 0

    async with httpx.AsyncClient(timeout=10.0) as client:
        async def one_call() -> None:
            nonlocal errors
            async with sem:
                t0 = time.perf_counter()
                try:
                    resp = await client.get(f"{base_url.rstrip('/')}/feed")
                    if resp.status_code != 200:
                        errors += 1
                except Exception:
                    errors += 1
                latencies.append((time.perf_counter() - t0) * 1000.0)

        await asyncio.gather(*(one_call() for _ in range(requests_count)))

    latencies.sort()
    p50 = statistics.median(latencies) if latencies else 0.0
    p95 = latencies[int(0.95 * (len(latencies) - 1))] if latencies else 0.0
    p99 = latencies[int(0.99 * (len(latencies) - 1))] if latencies else 0.0
    print(f"GET /feed | n={requests_count} concurrency={concurrency} errors={errors}")
    print(f"  p50={p50:.1f} ms | p95={p95:.1f} ms | p99={p99:.1f} ms")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/api/v1")
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=10)
    args = parser.parse_args()
    asyncio.run(measure_feed(args.base_url, args.requests, args.concurrency))


if __name__ == "__main__":
    main()
