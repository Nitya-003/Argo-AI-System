"""REST endpoints for NetCDF (.nc) data ingestion."""

from pathlib import Path
import re
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status

from backend.api.deps import get_ingestion_service
from backend.auth.dependencies import get_current_active_user
from backend.core.config import Settings, get_settings
from backend.core.exceptions import ValidationError
from backend.models.user import User
from backend.schemas.ingestion import IngestionJobRead, NetCDFIngestionResponse
from backend.services.ingestion_service import IngestionService

router = APIRouter(prefix="/ingestion", tags=["NetCDF Ingestion"])

NETCDF_MAGIC_SIGNATURES = (b"CDF\x01", b"CDF\x02", b"CDF\x05", b"\x89HDF\r\n\x1a\n")


def _sanitize_filename(raw_name: Optional[str]) -> str:
    base = Path(raw_name or "upload.nc").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:200] or "upload.nc"


@router.get("/jobs", response_model=List[IngestionJobRead], summary="List recent NetCDF ingestion jobs")
def list_ingestion_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    service: IngestionService = Depends(get_ingestion_service),
    _user: User = Depends(get_current_active_user),
) -> List[IngestionJobRead]:
    """List persisted NetCDF ingestion job records."""
    return service.list_jobs(limit=limit)


@router.post(
    "/netcdf",
    response_model=NetCDFIngestionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest an ARGO NetCDF (.nc) file",
)
async def ingest_netcdf(
    file: UploadFile = File(...),
    service: IngestionService = Depends(get_ingestion_service),
    current_user: User = Depends(get_current_active_user),
    settings: Settings = Depends(get_settings),
) -> NetCDFIngestionResponse:
    """Parse an uploaded NetCDF file and persist extracted floats, profiles, and trajectories."""
    filename = _sanitize_filename(file.filename)
    if not filename.lower().endswith(".nc"):
        raise ValidationError("Only NetCDF (.nc) files are accepted")

    max_bytes = settings.MAX_UPLOAD_SIZE_BYTES
    raw_bytes = await file.read(max_bytes + 1)
    if len(raw_bytes) > max_bytes:
        raise ValidationError(f"Uploaded file exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB")
    if not raw_bytes:
        raise ValidationError("Uploaded NetCDF file is empty")
    if not any(raw_bytes.startswith(sig) for sig in NETCDF_MAGIC_SIGNATURES):
        raise ValidationError("Invalid NetCDF file signature")

    return service.ingest_netcdf_bytes(file_name=filename, raw_bytes=raw_bytes, user_id=current_user.id)
