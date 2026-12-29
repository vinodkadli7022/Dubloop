"""Typed application exceptions mapped consistently to HTTP responses."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base error with safe client-facing message, code, and HTTP status."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "application_error",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(AppError):
    def __init__(self, resource: str, identifier: str = "") -> None:
        msg = f"{resource} not found" if not identifier else f"{resource} '{identifier}' not found"
        super().__init__(msg, code="not_found", status_code=404)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message, code="unauthorized", status_code=401)


class ForbiddenError(AppError):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, code="forbidden", status_code=403)


class ConflictError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="conflict", status_code=409, details=details)


class ValidationError(AppError):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message, code="validation_error", status_code=422, details=details)


class GateRejectedError(AppError):
    """Raised when an action attempts to publish content that failed mandatory gates."""

    def __init__(self, message: str, *, reasons: list[str] | None = None) -> None:
        super().__init__(
            message,
            code="publication_gate_failed",
            status_code=409,
            details={"reasons": reasons or []},
        )


class RateLimitError(AppError):
    def __init__(self, retry_after_seconds: int = 60) -> None:
        super().__init__(
            "Rate limit exceeded. Please retry later.",
            code="rate_limit_exceeded",
            status_code=429,
            details={"retry_after_seconds": retry_after_seconds},
        )


class ExternalFetchError(AppError):
    def __init__(self, message: str, *, retryable: bool = True) -> None:
        super().__init__(
            message,
            code="external_fetch_error",
            status_code=502,
            details={"retryable": retryable},
        )


class UnsafeURLError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="unsafe_url", status_code=400)
