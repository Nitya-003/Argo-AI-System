"""Application configuration loaded via Pydantic BaseSettings."""

from functools import lru_cache
from typing import List, Optional

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_DEV_JWT_SECRET = "change-me-in-production-argo-ai-secret-key-32bytes"


class Settings(BaseSettings):
    """Centralized settings for the ARGO AI System FastAPI backend."""

    model_config = SettingsConfigDict(
        env_file=("config.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "ARGO AI System API"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Primary SQLite Database Configuration
    DATABASE_URL: str = "sqlite:///./data/argo_system.db"

    # SQLAlchemy 2.0 Engine & Schema Options
    DB_ECHO: bool = False
    AUTO_CREATE_TABLES: bool = False

    # Security & JWT
    JWT_SECRET_KEY: str = Field(default=DEFAULT_DEV_JWT_SECRET, min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, ge=5, le=1440)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)
    REFRESH_COOKIE_NAME: str = "argo_refresh_token"

    # Rate Limiting & Upload Guardrails
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_AUTH_PER_MINUTE: int = Field(default=20, ge=1, le=10000)
    RATE_LIMIT_COMPUTE_PER_MINUTE: int = Field(default=60, ge=1, le=10000)
    RATE_LIMIT_API_PER_MINUTE: int = Field(default=180, ge=1, le=20000)
    MAX_UPLOAD_SIZE_BYTES: int = Field(default=25 * 1024 * 1024, ge=1024, le=200 * 1024 * 1024)

    # CORS (explicit origins only — wildcard '*' is prohibited when credentials=True)
    CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost:8501",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
        ]
    )

    # Optional external LLM synthesis
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Official ARGO repositories
    ARGO_DATA_URL: str = "https://data-argo.ifremer.fr/argo/"
    ARGO_METADATA_URL: str = "https://data-argo.ifremer.fr/argo/ar_index_global_meta.txt"

    @field_validator("ENVIRONMENT")
    @classmethod
    def _normalize_environment(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"development", "test", "staging", "production"}:
            raise ValueError("ENVIRONMENT must be one of: development, test, staging, production")
        return normalized

    @field_validator("CORS_ORIGINS")
    @classmethod
    def _validate_cors_origins(cls, origins: List[str]) -> List[str]:
        cleaned = [origin.strip().rstrip("/") for origin in origins if origin and origin.strip()]
        if any(origin == "*" for origin in cleaned):
            raise ValueError("Wildcard '*' in CORS_ORIGINS is disallowed with allow_credentials=True")
        return cleaned

    @model_validator(mode="after")
    def _enforce_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT in {"production", "staging"}:
            if self.JWT_SECRET_KEY == DEFAULT_DEV_JWT_SECRET:
                raise ValueError("JWT_SECRET_KEY must be overridden with a strong secret in staging/production")
            if self.DEBUG:
                raise ValueError("DEBUG must be False in staging/production")
        return self

    @property
    def is_production(self) -> bool:
        """Return True when deployed in staging or production."""
        return self.ENVIRONMENT in {"production", "staging"}

    @property
    def effective_database_url(self) -> str:
        """Resolve the primary SQLite SQLAlchemy connection URL."""
        return self.DATABASE_URL


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
