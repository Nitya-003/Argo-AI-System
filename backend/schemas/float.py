"""Pydantic schemas for ARGO float resources and proximity searches."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


FloatStatus = Literal["Active", "Inactive", "Maintenance", "Retired"]


class ARGOFloatBase(BaseModel):
    """Shared ARGO float fields with oceanographic coordinate validation."""

    platform_number: str = Field(..., min_length=3, max_length=20, pattern=r"^[A-Za-z0-9_-]+$")
    wmo_platform_type: Optional[str] = Field(default=None, max_length=50)
    data_center: Optional[str] = Field(default=None, max_length=100)
    pi_name: Optional[str] = Field(default=None, max_length=200)
    institution: Optional[str] = Field(default=None, max_length=200)
    profiler_type: Optional[str] = Field(default=None, max_length=50)
    ocean: str = Field(default="Indian Ocean", min_length=2, max_length=50)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    juld: Optional[datetime] = None
    juld_qc: Optional[str] = Field(default=None, max_length=10)
    position_qc: Optional[str] = Field(default=None, max_length=10)
    positioning_system: Optional[str] = Field(default=None, max_length=50)
    file_name: Optional[str] = Field(default=None, max_length=255)
    status: FloatStatus = Field(default="Active")
    additional_metadata: Optional[Dict[str, Any]] = None


class ARGOFloatCreate(ARGOFloatBase):
    """Create a new ARGO float record."""


class ARGOFloatUpdate(BaseModel):
    """Partial update payload for an ARGO float."""

    wmo_platform_type: Optional[str] = Field(default=None, max_length=50)
    data_center: Optional[str] = Field(default=None, max_length=100)
    pi_name: Optional[str] = Field(default=None, max_length=200)
    institution: Optional[str] = Field(default=None, max_length=200)
    ocean: Optional[str] = Field(default=None, min_length=2, max_length=50)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    juld: Optional[datetime] = None
    status: Optional[FloatStatus] = None
    additional_metadata: Optional[Dict[str, Any]] = None


class ARGOFloatRead(ARGOFloatBase):
    """Serialized ARGO float record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class FloatListResponse(BaseModel):
    """Paginated float collection response."""

    total: int
    limit: int
    offset: int
    items: List[ARGOFloatRead]


class ProximityFloatRead(BaseModel):
    """Float with computed geodesic distance and drift ETA."""

    platform_number: str
    ocean: str
    institution: Optional[str] = None
    latitude: float
    longitude: float
    distance_km: float
    estimated_eta_hours: float
    status: str


class ProximitySearchResponse(BaseModel):
    """Proximity query result payload."""

    target_latitude: float
    target_longitude: float
    radius_km: float
    count: int
    floats: List[ProximityFloatRead]
