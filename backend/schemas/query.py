"""Pydantic schemas for natural-language query execution and audit logs."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class NLQueryRequest(BaseModel):
    """Natural-language oceanographic query payload."""

    query: str = Field(..., min_length=3, max_length=1000)
    limit: int = Field(default=50, ge=1, le=500)


class NLQueryResponse(BaseModel):
    """Structured query response backed by real database execution."""

    query: str
    generated_sql: str
    filters_applied: Dict[str, Any]
    row_count: int
    execution_time_ms: float
    insights: str
    llm_provider: str
    records: List[Dict[str, Any]]


class QueryLogRead(BaseModel):
    """Serialized query history record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    user_query: str
    generated_sql: Optional[str] = None
    row_count: int
    execution_time_ms: float
    success: bool
    created_at: datetime
