"""Shared response schemas."""

from typing import Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """API health/readiness response."""

    status: str
    service: str
    version: str
    database: str


class MessageResponse(BaseModel):
    """Generic confirmation response."""

    message: str
    detail: Optional[str] = None
