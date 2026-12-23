"""Health and readiness probe endpoints."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from backend.core.config import Settings, get_settings
from backend.db.session import check_db_connection, get_db
from backend.schemas.common import HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse, summary="Liveness check")
def liveness(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Report basic service liveness."""
    return HealthResponse(
        status="ok",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        database="unchecked",
    )


@router.get("/ready", response_model=HealthResponse, summary="Database readiness check")
def readiness(
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """Verify live database connectivity before accepting traffic."""
    try:
        check_db_connection(db)
        db_status = "connected"
        overall = "ready"
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        db_status = "unavailable"
        overall = "degraded"

    return HealthResponse(
        status=overall,
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        database=db_status,
    )
