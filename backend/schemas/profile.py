"""Pydantic schemas for ARGO profiles, BGC analytics, and trajectories."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ARGOProfileCreate(BaseModel):
    """Create a depth-level ARGO measurement record."""

    platform_number: str = Field(..., min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")
    cycle_number: int = Field(..., ge=0, le=100000)
    direction: Optional[str] = Field(default="A", max_length=10)
    level: int = Field(default=0, ge=0, le=10000)
    pressure: Optional[float] = Field(default=None, ge=0.0, le=12000.0)
    pressure_qc: Optional[str] = Field(default="1", max_length=10)
    temperature: Optional[float] = Field(default=None, ge=-5.0, le=45.0)
    temperature_qc: Optional[str] = Field(default="1", max_length=10)
    salinity: Optional[float] = Field(default=None, ge=0.0, le=50.0)
    salinity_qc: Optional[str] = Field(default="1", max_length=10)
    doxy: Optional[float] = Field(default=None, ge=0.0, le=1000.0)
    chla: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    bbp700: Optional[float] = Field(default=None, ge=0.0)
    nitrate: Optional[float] = Field(default=None, ge=0.0, le=200.0)
    ph_in_situ_total: Optional[float] = Field(default=None, ge=5.0, le=10.0)
    measured_at: Optional[datetime] = None
    additional_data: Optional[Dict[str, Any]] = None

    @field_validator("direction")
    @classmethod
    def _validate_direction(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return "A"
        cleaned = value.strip().upper()
        if cleaned not in {"A", "D"}:
            raise ValueError("direction must be 'A' (ascending) or 'D' (descending)")
        return cleaned


class ARGOProfileRead(ARGOProfileCreate):
    """Serialized ARGO profile measurement."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    measured_at: datetime
    created_at: datetime


class ProfileListResponse(BaseModel):
    """Paginated profile collection response."""

    total: int
    limit: int
    offset: int
    items: List[ARGOProfileRead]


class ParameterSummary(BaseModel):
    """Descriptive statistics for a single ocean parameter."""

    count: int
    mean: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    std: Optional[float] = None


class ProfileStatsRead(BaseModel):
    """Aggregated statistics across queried ARGO profiles."""

    total_profiles: int
    unique_platforms: int
    temperature: ParameterSummary
    salinity: ParameterSummary
    pressure: ParameterSummary
    doxy: ParameterSummary
    chla: ParameterSummary


class BGCComparisonResponse(BaseModel):
    """Multi-platform BGC comparison summary and correlation matrix."""

    platforms: List[str]
    parameters: List[str]
    total_samples: int
    summary_by_parameter: Dict[str, ParameterSummary]
    correlations: Dict[str, Dict[str, Optional[float]]]


class TrajectoryCreate(BaseModel):
    """Create a float trajectory coordinate record."""

    platform_number: str = Field(..., min_length=3, max_length=20)
    cycle_number: int = Field(..., ge=0)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    juld: datetime
    position_qc: Optional[str] = Field(default="1", max_length=10)
    trajectory_data: Optional[Dict[str, Any]] = None


class TrajectoryRead(TrajectoryCreate):
    """Serialized float trajectory point."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
