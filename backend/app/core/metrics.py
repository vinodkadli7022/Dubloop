"""Lightweight thread-safe in-process metrics registry with Prometheus text export."""

from __future__ import annotations

import threading
from collections import defaultdict


class MetricsRegistry:
    """Stores request counters, error counters, latency histograms, and job metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.http_requests: dict[tuple[str, str, int], int] = defaultdict(int)
        self.http_duration_sum_ms: dict[tuple[str, str], float] = defaultdict(float)
        self.http_duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self.events_ingested: dict[str, int] = defaultdict(int)
        self.llm_calls: dict[tuple[str, str], int] = defaultdict(int)
        self.llm_latency_ms_sum: float = 0.0
        self.llm_latency_count: int = 0
        self.evaluations: dict[str, int] = defaultdict(int)

    def record_http(self, method: str, route: str, status_code: int, duration_ms: float) -> None:
        with self._lock:
            self.http_requests[(method, route, status_code)] += 1
            self.http_duration_sum_ms[(method, route)] += duration_ms
            self.http_duration_count[(method, route)] += 1

    def record_llm(self, provider: str, status: str, latency_ms: float) -> None:
        with self._lock:
            self.llm_calls[(provider, status)] += 1
            self.llm_latency_ms_sum += latency_ms
            self.llm_latency_count += 1

    def record_evaluation(self, decision: str) -> None:
        with self._lock:
            self.evaluations[decision] += 1

    def record_events(self, provenance: str, count: int) -> None:
        with self._lock:
            self.events_ingested[provenance] += count

    def snapshot(self) -> dict:
        with self._lock:
            total_reqs = sum(self.http_requests.values())
            error_reqs = sum(
                c for (_, _, status), c in self.http_requests.items() if status >= 500
            )
            total_dur = sum(self.http_duration_sum_ms.values())
            total_cnt = sum(self.http_duration_count.values())
            avg_ms = (total_dur / total_cnt) if total_cnt else 0.0
            avg_llm = (
                self.llm_latency_ms_sum / self.llm_latency_count
                if self.llm_latency_count
                else 0.0
            )
            return {
                "total_http_requests": total_reqs,
                "server_error_count": error_reqs,
                "error_rate": round(error_reqs / total_reqs, 4) if total_reqs else 0.0,
                "avg_request_latency_ms": round(avg_ms, 2),
                "events_ingested": dict(self.events_ingested),
                "llm_calls": {f"{p}:{s}": c for (p, s), c in self.llm_calls.items()},
                "avg_llm_latency_ms": round(avg_llm, 2),
                "evaluations": dict(self.evaluations),
            }

    def render_prometheus(self) -> str:
        lines = [
            "# HELP dubloop_http_requests_total Total HTTP requests handled.",
            "# TYPE dubloop_http_requests_total counter",
        ]
        with self._lock:
            for (method, route, status), count in sorted(self.http_requests.items()):
                lines.append(
                    f'dubloop_http_requests_total{{method="{method}",route="{route}",status="{status}"}} {count}'
                )
            lines.append("# HELP dubloop_evaluations_total Evaluation decisions issued.")
            lines.append("# TYPE dubloop_evaluations_total counter")
            for decision, count in sorted(self.evaluations.items()):
                lines.append(f'dubloop_evaluations_total{{decision="{decision}"}} {count}')
        return "\n".join(lines) + "\n"


metrics = MetricsRegistry()
