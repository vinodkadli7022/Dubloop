"""Authentication and user profile schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=2, max_length=60)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserPreferenceDTO(BaseModel):
    preferred_categories: list[str] = Field(default_factory=list, max_length=12)
    preferred_difficulty: Literal["easy", "medium", "hard", "mixed"] = "mixed"
    preferred_game_types: list[str] = Field(default_factory=list, max_length=4)
    sound_enabled: bool = True
    reduced_motion: bool = False


class UserDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    display_name: str
    role: str
    is_active: bool
    created_at: datetime
    preferences: UserPreferenceDTO | None = None


class AuthResponse(BaseModel):
    user: UserDTO
    access_token: str
    csrf_token: str
    token_type: str = "bearer"
    expires_at: datetime


class GuestSessionRequest(BaseModel):
    preferred_categories: list[str] = Field(default_factory=list, max_length=12)


class GuestSessionResponse(BaseModel):
    guest_session_id: str
    session_token: str
    preferred_categories: list[str]


class UserHistoryItem(BaseModel):
    session_id: str
    game_id: str
    game_title: str
    game_type: str
    category: str
    difficulty: str
    score: int
    total_questions: int
    status: str
    duration_ms: int | None
    started_at: datetime
    completed_at: datetime | None


class AchievementDTO(BaseModel):
    code: str
    title: str
    description: str
    earned: bool
    progress: str


class UserProfileSummary(BaseModel):
    user: UserDTO | None = None
    is_guest: bool = False
    games_played: int
    games_completed: int
    average_score_pct: float
    preferred_categories: list[str]
    bookmarked_game_ids: list[str]
    recent_history: list[UserHistoryItem]
    achievements: list[AchievementDTO]
