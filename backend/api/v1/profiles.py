"""REST endpoints for ARGO profiles, statistics, BGC comparisons, and data export."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status

from backend.api.deps import get_profile_service
from backend.auth.dependencies import get_current_active_user
from backend.models.user import User
from backend.schemas.profile import (
    ARGOProfileCreate,
    ARGOProfileRead,
    BGCComparisonResponse,
    ProfileListResponse,
    ProfileStatsRead,
)
from backend.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles", tags=["ARGO Profiles & Analytics"])


@router.get("", response_model=ProfileListResponse, summary="Query ARGO profile measurements")
def list_profiles(
    platform_number: Optional[str] = Query(default=None, max_length=20, pattern=r"^[A-Za-z0-9_-]+$"),
    ocean: Optional[str] = Query(default=None, max_length=50),
    cycle_number: Optional[int] = Query(default=None, ge=0),
    min_pressure: Optional[float] = Query(default=None, ge=0.0, le=12000.0),
    max_pressure: Optional[float] = Query(default=None, ge=0.0, le=12000.0),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: ProfileService = Depends(get_profile_service),
    _user: User = Depends(get_current_active_user),
) -> ProfileListResponse:
    """Query depth-level measurements with optional platform, basin, cycle, and pressure filters."""
    return service.list_profiles(
        platform_number=platform_number,
        ocean=ocean,
        cycle_number=cycle_number,
        min_pressure=min_pressure,
        max_pressure=max_pressure,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=ARGOProfileRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a profile measurement",
)
def create_profile(
    payload: ARGOProfileCreate,
    service: ProfileService = Depends(get_profile_service),
    _user: User = Depends(get_current_active_user),
) -> ARGOProfileRead:
    """Insert a depth-level measurement linked to a registered ARGO float."""
    return service.create_profile(payload)


@router.get("/stats", response_model=ProfileStatsRead, summary="Aggregate profile statistics")
def get_profile_stats(
    platform_number: Optional[str] = Query(default=None, max_length=20, pattern=r"^[A-Za-z0-9_-]+$"),
    ocean: Optional[str] = Query(default=None, max_length=50),
    service: ProfileService = Depends(get_profile_service),
    _user: User = Depends(get_current_active_user),
) -> ProfileStatsRead:
    """Compute descriptive statistics across persisted ARGO measurements."""
    return service.get_statistics(platform_number=platform_number, ocean=ocean)


@router.get("/bgc-comparison", response_model=BGCComparisonResponse, summary="Compare BGC parameters")
def compare_bgc_parameters(
    platforms: List[str] = Query(default=[], description="Platform numbers to compare"),
    parameters: List[str] = Query(
        default=["temperature", "salinity", "doxy", "chla"],
        description="Oceanographic/BGC parameters",
    ),
    service: ProfileService = Depends(get_profile_service),
    _user: User = Depends(get_current_active_user),
) -> BGCComparisonResponse:
    """Compare biogeochemical parameters and compute Pearson correlations across floats."""
    return service.compare_bgc(platforms=platforms, parameters=parameters)


@router.get("/export", summary="Export ARGO profiles as CSV")
def export_profiles_csv(
    platform_number: Optional[str] = Query(default=None, max_length=20, pattern=r"^[A-Za-z0-9_-]+$"),
    ocean: Optional[str] = Query(default=None, max_length=50),
    limit: int = Query(default=5000, ge=1, le=20000),
    service: ProfileService = Depends(get_profile_service),
    _user: User = Depends(get_current_active_user),
) -> Response:
    """Download persisted ARGO profile records as a CSV file."""
    csv_body = service.export_profiles_csv(
        platform_number=platform_number,
        ocean=ocean,
        limit=limit,
    )
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=argo_profiles.csv"},
    )
