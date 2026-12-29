"""FastAPI dependencies for auth, CSRF protection, RBAC, rate limits, and guest sessions."""

from __future__ import annotations

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    CSRF_HEADER_NAME,
    decode_access_token,
    verify_csrf_token,
)
from app.db.session import get_db
from app.models import GuestSession, User


def _extract_bearer_or_cookie_token(request: Request) -> tuple[str | None, bool]:
    """Return (token, came_from_cookie)."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip(), False
    cookie_token = request.cookies.get(ACCESS_COOKIE_NAME)
    if cookie_token:
        return cookie_token, True
    return None, False


def _enforce_csrf_if_cookie(request: Request, from_cookie: bool) -> None:
    if from_cookie and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
        header_csrf = request.headers.get(CSRF_HEADER_NAME)
        if not verify_csrf_token(cookie_csrf, header_csrf):
            raise ForbiddenError("Invalid or missing CSRF token.")


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User | None:
    token, from_cookie = _extract_bearer_or_cookie_token(request)
    if not token:
        return None
    try:
        payload = decode_access_token(token)
    except Exception:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    user = db.get(User, user_id)
    if not user or not user.is_active or user.is_deleted:
        return None
    if from_cookie and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        cookie_csrf = request.cookies.get(CSRF_COOKIE_NAME)
        header_csrf = request.headers.get(CSRF_HEADER_NAME)
        if not verify_csrf_token(cookie_csrf, header_csrf):
            raise ForbiddenError("Invalid or missing CSRF token.")
    return user


def require_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    token, from_cookie = _extract_bearer_or_cookie_token(request)
    if not token:
        raise UnauthorizedError("Authentication required.")
    try:
        payload = decode_access_token(token)
    except Exception as exc:
        raise UnauthorizedError("Invalid or expired access token.") from exc
    _enforce_csrf_if_cookie(request, from_cookie)
    user = db.get(User, payload.get("sub"))
    if not user or not user.is_active or user.is_deleted:
        raise UnauthorizedError("User account is unavailable.")
    return user


def require_operator(user: User = Depends(require_user)) -> User:
    if user.role != "operator":
        raise ForbiddenError("Operator role required for DubLoop Studio actions.")
    return user


def get_optional_guest_session(
    request: Request,
    db: Session = Depends(get_db),
) -> GuestSession | None:
    token = request.headers.get("X-Guest-Token") or request.cookies.get("dubloop_guest_token")
    if not token:
        return None
    return db.scalar(select(GuestSession).where(GuestSession.session_token == token))
