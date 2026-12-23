"""Pydantic schemas for authentication, sessions, and RBAC management."""

from datetime import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    """User registration request payload."""

    email: EmailStr
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(..., min_length=8, max_length=128)
    full_name: Optional[str] = Field(default=None, max_length=150)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("username")
    @classmethod
    def _strip_username(cls, value: str) -> str:
        return value.strip()

    @field_validator("full_name")
    @classmethod
    def _strip_full_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("password")
    @classmethod
    def _enforce_password_strength(cls, value: str) -> str:
        checks = (
            (r"[A-Z]", "one uppercase letter"),
            (r"[a-z]", "one lowercase letter"),
            (r"\d", "one digit"),
            (r"[^A-Za-z0-9]", "one special character"),
        )
        missing = [label for pattern, label in checks if not re.search(pattern, value)]
        if missing:
            raise ValueError(f"Password must contain at least {', '.join(missing)}")
        return value


class UserLogin(BaseModel):
    """JSON login request payload."""

    username_or_email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    """Optional JSON body for refreshing an access token."""

    refresh_token: Optional[str] = Field(default=None, min_length=16, max_length=256)


class UserRead(BaseModel):
    """Public user representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    username: str
    full_name: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access & refresh token payload bound to a persisted user session."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    session_id: int
    user: UserRead


class UserSessionRead(BaseModel):
    """Active server-side user session summary."""

    id: int
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime
    last_seen_at: datetime
    expires_at: datetime
    is_current: bool = False


class UserRoleUpdate(BaseModel):
    """Admin RBAC role assignment payload."""

    role: Literal["researcher", "analyst", "admin"]
