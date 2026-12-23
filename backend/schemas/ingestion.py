"""Pydantic schemas for NetCDF file ingestion."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class NetCDFIngestionResponse(BaseModel):
    """Summary of real NetCDF file parsing and persistence."""

    ingestion_job_id: Optional[int] = None
    file_name: str
    file_sha256: str
    platform_number: str
    cycles_processed: int
    profiles_inserted: int
    trajectories_inserted: int
    warnings: List[str] = []


class IngestionJobRead(BaseModel):
    """Persisted NetCDF ingestion job summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    file_name: str
    file_sha256: str
    platform_number: Optional[str] = None
    cycles_processed: int
    profiles_inserted: int
    trajectories_inserted: int
    status: str
    error_message: Optional[str] = None
    created_at: datetime
