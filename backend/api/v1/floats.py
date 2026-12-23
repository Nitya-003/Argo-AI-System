"""REST endpoints for ARGO floats, proximity search, and float trajectories."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Path, Query, status

from backend.api.deps import get_float_service
from backend.auth.dependencies import get_current_active_user, require_role
from backend.models.user import User
from backend.schemas.float import (
    ARGOFloatCreate,
    ARGOFloatRead,
    ARGOFloatUpdate,
    FloatListResponse,
    ProximitySearchResponse,
)
from backend.schemas.profile import TrajectoryCreate, TrajectoryRead
from backend.services.float_service import FloatService

router = APIRouter(prefix="/floats", tags=["ARGO Floats"])

PLATFORM_PATH_PATTERN = r"^[A-Za-z0-9_-]{3,20}$"


@router.get("", response_model=FloatListResponse, summary="List ARGO floats")
def list_floats(
    ocean: Optional[str] = Query(default=None, max_length=50, description="Filter by ocean basin"),
    float_status: Optional[str] = Query(default=None, alias="status", max_length=32, description="Filter by float status"),
    institution: Optional[str] = Query(default=None, max_length=100, description="Filter by institution"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> FloatListResponse:
    """Retrieve paginated ARGO floats with optional basin/status/institution filters."""
    return service.list_floats(
        ocean=ocean,
        status=float_status,
        institution=institution,
        limit=limit,
        offset=offset,
    )


@router.get("/nearby", response_model=ProximitySearchResponse, summary="Find nearby ARGO floats")
def find_nearby_floats(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    radius_km: float = Query(default=500.0, gt=0.0, le=20000.0),
    drift_speed_knots: float = Query(default=0.5, gt=0.0, le=20.0),
    limit: int = Query(default=20, ge=1, le=100),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> ProximitySearchResponse:
    """Compute geodesic Haversine distances and drift ETAs for persisted floats."""
    return service.find_nearby_floats(
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
        drift_speed_knots=drift_speed_knots,
        limit=limit,
    )


@router.get("/{platform_number}", response_model=ARGOFloatRead, summary="Get ARGO float by platform number")
def get_float(
    platform_number: str = Path(..., min_length=3, max_length=20, pattern=PLATFORM_PATH_PATTERN),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> ARGOFloatRead:
    """Fetch metadata for a single ARGO float."""
    return service.get_float(platform_number)


@router.post(
    "",
    response_model=ARGOFloatRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register an ARGO float",
)
def create_float(
    payload: ARGOFloatCreate,
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> ARGOFloatRead:
    """Register a new ARGO float record in the database."""
    return service.create_float(payload)


@router.patch("/{platform_number}", response_model=ARGOFloatRead, summary="Update an ARGO float")
def update_float(
    payload: ARGOFloatUpdate,
    platform_number: str = Path(..., min_length=3, max_length=20, pattern=PLATFORM_PATH_PATTERN),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> ARGOFloatRead:
    """Partially update an existing ARGO float."""
    return service.update_float(platform_number, payload)


@router.delete(
    "/{platform_number}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an ARGO float (analyst or admin)",
)
def delete_float(
    platform_number: str = Path(..., min_length=3, max_length=20, pattern=PLATFORM_PATH_PATTERN),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(require_role("analyst", "admin")),
) -> None:
    """Delete an ARGO float and its associated profiles and trajectories."""
    service.delete_float(platform_number)


@router.get(
    "/{platform_number}/trajectories",
    response_model=List[TrajectoryRead],
    summary="List float trajectories",
)
def list_trajectories(
    platform_number: str = Path(..., min_length=3, max_length=20, pattern=PLATFORM_PATH_PATTERN),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> List[TrajectoryRead]:
    """Return chronological geospatial track points for an ARGO float."""
    return service.list_trajectories(platform_number)


@router.post(
    "/{platform_number}/trajectories",
    response_model=TrajectoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add float trajectory point",
)
def add_trajectory(
    payload: TrajectoryCreate,
    platform_number: str = Path(..., min_length=3, max_length=20, pattern=PLATFORM_PATH_PATTERN),
    service: FloatService = Depends(get_float_service),
    _user: User = Depends(get_current_active_user),
) -> TrajectoryRead:
    """Record a new trajectory point for an existing ARGO float."""
    return service.add_trajectory(platform_number, payload)
