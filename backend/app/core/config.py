"""Application settings loaded from environment variables with production safety validators."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_SECRET_MARKERS = ("dev-only", "replace-with", "change-in-production", "insecure")


def normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL connection URLs to SQLAlchemy's psycopg v3 dialect."""
    value = url.strip()
    lower = value.lower()
    for prefix in ("postgres://", "postgresql://", "postgresql+psycopg2://"):
        if lower.startswith(prefix):
            return "postgresql+psycopg://" + value[len(prefix) :]
    return value


class Settings(BaseSettings):
    """Typed environment configuration for API, workers, and CLI scripts."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "DubLoop"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Persistence & coordination
    database_url: str = (
        "postgresql+psycopg://dubloop:dubloop_dev_password@localhost:5432/dubloop"
    )
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    task_execution_mode: Literal["celery", "local", "sync"] = "local"
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Security
    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-change-in-production-min-32-chars",
        min_length=16,
    )
    csrf_secret_key: str = Field(
        default="dev-only-csrf-secret-change-in-production-min-32-chars",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    max_request_body_bytes: int = 2 * 1024 * 1024  # 2 MiB
    rate_limit_default_per_minute: int = 120
    rate_limit_events_per_minute: int = 240
    rate_limit_auth_per_minute: int = 20
    rate_limit_generation_per_minute: int = 15

    # LLM Providers
    llm_provider: Literal["auto", "fixture", "gemini", "groq"] = "auto"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    llm_timeout_seconds: int = 45
    llm_max_retries: int = 3
    daily_generation_budget: int = 200
    per_job_max_tokens: int = 16000

    # Trends & Evidence
    enable_live_trend_sources: bool = False
    trend_ingestion_interval_minutes: int = 30
    http_fetch_timeout_seconds: int = 12
    max_evidence_bytes: int = 524288  # 512 KiB
    max_evidence_chars: int = 6000
    allow_private_fetch_in_tests: bool = False

    # Evaluation & Publication Gates (initial engineering assumptions)
    quality_publish_threshold: float = 85.0
    quality_review_threshold: float = 70.0
    duplicate_similarity_threshold: float = 0.82
    enable_sentence_transformers: bool = False
    evaluation_rule_version: str = "eval-rules-v1.0"

    # Learning Engine Guardrails
    learning_min_exploration: float = 0.10
    learning_min_evidence: int = 5
    learning_max_shift_per_cycle: float = 0.15
    learning_quality_floor: float = 75.0
    learning_interval_minutes: int = 60

    # Caching
    feed_cache_ttl_seconds: int = 45
    analytics_cache_ttl_seconds: int = 30

    # Seeding defaults (production requires explicit secret env vars; never uses hardcoded passwords)
    seed_operator_email: str = "operator@dubloop.dev"
    seed_operator_password: str = ""
    seed_player_email: str = "player@dubloop.dev"
    seed_player_password: str = ""

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_db_url(cls, v: object) -> object:
        if isinstance(v, str):
            return normalize_database_url(v)
        return v

    @field_validator("cors_origins")
    @classmethod
    def strip_origins(cls, v: str) -> str:
        return v.strip()

    @model_validator(mode="after")
    def validate_production_constraints(self) -> Settings:
        if self.environment == "production":
            for label, secret in (
                ("JWT_SECRET_KEY", self.jwt_secret_key),
                ("CSRF_SECRET_KEY", self.csrf_secret_key),
            ):
                if len(secret) < 32 or any(m in secret.lower() for m in _INSECURE_SECRET_MARKERS):
                    raise ValueError(
                        f"{label} must be at least 32 random characters and not a dev placeholder in production."
                    )
            if self.jwt_secret_key == self.csrf_secret_key:
                raise ValueError("JWT_SECRET_KEY and CSRF_SECRET_KEY must be distinct in production.")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production.")
            if self.allow_private_fetch_in_tests:
                raise ValueError("ALLOW_PRIVATE_FETCH_IN_TESTS must be false in production.")
            if self.debug:
                raise ValueError("DEBUG must be false in production.")
        if self.llm_provider == "groq" and not self.groq_api_key:
            raise ValueError(
                "LLM_PROVIDER=groq requires GROQ_API_KEY; refusing to silently fall back to fixture mode."
            )
        if self.llm_provider == "gemini" and not self.gemini_api_key:
            raise ValueError(
                "LLM_PROVIDER=gemini requires GEMINI_API_KEY; refusing to silently fall back to fixture mode."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_llm_provider(self) -> Literal["gemini", "groq", "fixture"]:
        if self.llm_provider == "gemini":
            return "gemini"
        if self.llm_provider == "groq":
            return "groq"
        if self.llm_provider == "fixture":
            return "fixture"
        # "auto" selects configured live key; otherwise explicitly labeled offline fixture mode.
        if self.groq_api_key:
            return "groq"
        if self.gemini_api_key:
            return "gemini"
        return "fixture"

    @property
    def is_demo_mode(self) -> bool:
        return self.resolved_llm_provider == "fixture"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
