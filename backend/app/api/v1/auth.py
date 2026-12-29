"""Authentication endpoints: register, login, refresh rotation, logout, me, guest session."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_user
from app.core.config import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.rate_limit import check_rate_limit
from app.core.security import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    create_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.session import get_db
from app.models import GuestSession, RefreshToken, User, UserPreference
from app.schemas.auth import (
    AuthResponse,
    GuestSessionRequest,
    GuestSessionResponse,
    LoginRequest,
    RegisterRequest,
    UserDTO,
    UserPreferenceDTO,
)
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/auth", tags=["auth"])


def _serialize_user(db: Session, user: User) -> UserDTO:
    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    return UserDTO(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        preferences=None
        if not pref
        else UserPreferenceDTO(
            preferred_categories=list(pref.preferred_categories or []),
            preferred_difficulty=pref.preferred_difficulty,  # type: ignore[arg-type]
            preferred_game_types=list(pref.preferred_game_types or []),
            sound_enabled=pref.sound_enabled,
            reduced_motion=pref.reduced_motion,
        ),
    )


def _issue_session_cookies(response: Response, access_token: str, refresh_raw: str, csrf_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_raw,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,  # readable by frontend to echo into X-CSRF-Token header
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    settings = get_settings()
    check_rate_limit(f"auth:reg:{payload.email.lower()}", limit=settings.rate_limit_auth_per_minute)
    email = payload.email.lower().strip()
    if db.scalar(select(User.id).where(User.email == email)):
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="player",  # Self-registration is strictly player role!
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id))

    access_token, expires_at = create_access_token(user.id, user.role, user.email)
    refresh_raw, refresh_hash, refresh_exp = generate_refresh_token()
    db.add(RefreshToken(user_id=user.id, token_hash=refresh_hash, expires_at=refresh_exp))
    db.commit()
    db.refresh(user)

    csrf_token = generate_csrf_token()
    _issue_session_cookies(response, access_token, refresh_raw, csrf_token)
    return AuthResponse(
        user=_serialize_user(db, user),
        access_token=access_token,
        csrf_token=csrf_token,
        expires_at=expires_at,
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    settings = get_settings()
    email = payload.email.lower().strip()
    check_rate_limit(f"auth:login:{email}", limit=settings.rate_limit_auth_per_minute)
    user = db.scalar(select(User).where(User.email == email))
    if not user or user.is_deleted or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")

    access_token, expires_at = create_access_token(user.id, user.role, user.email)
    refresh_raw, refresh_hash, refresh_exp = generate_refresh_token()
    db.add(RefreshToken(user_id=user.id, token_hash=refresh_hash, expires_at=refresh_exp))
    db.commit()

    csrf_token = generate_csrf_token()
    _issue_session_cookies(response, access_token, refresh_raw, csrf_token)
    return AuthResponse(
        user=_serialize_user(db, user),
        access_token=access_token,
        csrf_token=csrf_token,
        expires_at=expires_at,
    )


@router.post("/refresh", response_model=AuthResponse)
def refresh_tokens(request: Request, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    raw = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw:
        raise UnauthorizedError("Refresh token missing.")
    token_hash = hash_token(raw)
    existing = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    now = datetime.now(UTC)
    if not existing:
        raise UnauthorizedError("Refresh token is invalid.")
    if existing.revoked_at is not None:
        # Refresh-token reuse detection: revoke ALL remaining active tokens for this user.
        active_tokens = db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == existing.user_id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all()
        for t in active_tokens:
            t.revoked_at = now
        db.commit()
        raise UnauthorizedError("Refresh token reuse detected; all sessions revoked.")
    exp = existing.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=UTC)
    if exp < now:
        raise UnauthorizedError("Refresh token expired.")

    user = db.get(User, existing.user_id)
    if not user or not user.is_active or user.is_deleted:
        raise UnauthorizedError("User account unavailable.")

    # Rotate refresh token atomically
    new_raw, new_hash, new_exp = generate_refresh_token()
    replacement = RefreshToken(user_id=user.id, token_hash=new_hash, expires_at=new_exp)
    db.add(replacement)
    db.flush()
    existing.revoked_at = now
    existing.replaced_by_id = replacement.id

    access_token, expires_at = create_access_token(user.id, user.role, user.email)
    db.commit()

    csrf_token = generate_csrf_token()
    _issue_session_cookies(response, access_token, new_raw, csrf_token)
    return AuthResponse(
        user=_serialize_user(db, user),
        access_token=access_token,
        csrf_token=csrf_token,
        expires_at=expires_at,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> MessageResponse:
    raw = request.cookies.get(REFRESH_COOKIE_NAME)
    if raw:
        existing = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw)))
        if existing and existing.revoked_at is None:
            existing.revoked_at = datetime.now(UTC)
            db.commit()
    response.delete_cookie(ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(REFRESH_COOKIE_NAME, path="/api/v1/auth")
    response.delete_cookie(CSRF_COOKIE_NAME, path="/")
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserDTO)
def me(user: User = Depends(require_user), db: Session = Depends(get_db)) -> UserDTO:
    return _serialize_user(db, user)


@router.post("/guest", response_model=GuestSessionResponse, status_code=201)
def create_guest_session(
    payload: GuestSessionRequest, response: Response, db: Session = Depends(get_db)
) -> GuestSessionResponse:
    token = f"gs_{secrets.token_urlsafe(32)}"
    gs = GuestSession(session_token=token, preferred_categories=payload.preferred_categories)
    db.add(gs)
    db.commit()
    db.refresh(gs)
    response.set_cookie(
        key="dubloop_guest_token",
        value=token,
        httponly=False,
        samesite="lax",
        max_age=30 * 86400,
        path="/",
    )
    return GuestSessionResponse(
        guest_session_id=gs.id,
        session_token=token,
        preferred_categories=list(gs.preferred_categories or []),
    )
