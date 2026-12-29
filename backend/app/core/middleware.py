"""HTTP middleware for request IDs, security headers, body limits, and request metrics."""

from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.core.logging import correlation_id_var, get_logger, request_id_var
from app.core.metrics import metrics

logger = get_logger(__name__)


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        corr_id = request.headers.get("X-Correlation-ID") or req_id

        req_token = request_id_var.set(req_id)
        corr_token = correlation_id_var.set(corr_id)
        started = time.perf_counter()

        try:
            content_length = request.headers.get("content-length")
            if content_length and int(content_length) > settings.max_request_body_bytes:
                return JSONResponse(
                    status_code=413,
                    content={
                        "error": {
                            "code": "payload_too_large",
                            "message": "Request body exceeds maximum allowed size.",
                            "request_id": req_id,
                        }
                    },
                )

            response = await call_next(request)
            duration_ms = (time.perf_counter() - started) * 1000.0

            response.headers["X-Request-ID"] = req_id
            response.headers["X-Correlation-ID"] = corr_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

            route_obj = request.scope.get("route")
            route_path = getattr(route_obj, "path", request.url.path)
            metrics.record_http(request.method, route_path, response.status_code, duration_ms)

            logger.info(
                "http_request",
                extra={
                    "structured": {
                        "method": request.method,
                        "route": route_path,
                        "status_code": response.status_code,
                        "duration_ms": round(duration_ms, 2),
                    }
                },
            )
            return response
        finally:
            request_id_var.reset(req_token)
            correlation_id_var.reset(corr_token)
