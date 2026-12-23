"""REST endpoints for ARGO ML model inference, anomaly detection, and model card info."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.api.deps import get_inference_service
from backend.auth.dependencies import get_current_active_user
from backend.db.session import get_db
from backend.models.argo import ARGOCycle, ARGOFloat, ARGOProfile
from backend.models.user import User
from backend.schemas.ml import (
    AnomalyDetectRequest,
    AnomalyDetectResponse,
    CTDPredictRequest,
    CTDPredictResponse,
    DashboardAIAnalysisResponse,
    ModelInfoResponse,
)
from ml.inference import MLInferenceService

router = APIRouter(prefix="/ml", tags=["AI / ML Inference"])


@router.get("/model-info", response_model=ModelInfoResponse, summary="Get trained model metrics & limitations")
def get_model_info(
    service: MLInferenceService = Depends(get_inference_service),
) -> ModelInfoResponse:
    """Return model architecture metadata, evaluation metrics, and documented limitations."""
    return ModelInfoResponse(**service.get_model_info())


@router.get(
    "/dashboard-analysis",
    response_model=DashboardAIAnalysisResponse,
    summary="Evaluate persisted PostgreSQL profiles with live ML models",
)
def get_dashboard_ai_analysis(
    platform_number: Optional[str] = Query(default=None),
    ocean: Optional[str] = Query(default=None),
    limit: int = Query(default=80, ge=5, le=200),
    db: Session = Depends(get_db),
    service: MLInferenceService = Depends(get_inference_service),
    _user: User = Depends(get_current_active_user),
) -> DashboardAIAnalysisResponse:
    """Run live CTD prediction and anomaly screening on actual persisted ARGO observations."""
    available_platforms = list(
        db.scalars(select(ARGOFloat.platform_number).order_by(ARGOFloat.platform_number.asc())).all()
    )

    stmt = (
        select(ARGOProfile)
        .join(ARGOCycle, ARGOProfile.cycle_id == ARGOCycle.id)
        .join(ARGOFloat, ARGOCycle.float_id == ARGOFloat.id)
        .options(joinedload(ARGOProfile.cycle).joinedload(ARGOCycle.float))
        .where(
            ARGOProfile.pressure.is_not(None),
            ARGOProfile.temperature.is_not(None),
            ARGOProfile.salinity.is_not(None),
        )
    )
    if platform_number:
        stmt = stmt.where(ARGOFloat.platform_number == platform_number)
    if ocean:
        stmt = stmt.where(ARGOFloat.ocean.ilike(f"%{ocean}%"))

    rows = db.scalars(
        stmt.order_by(ARGOCycle.measured_at.desc(), ARGOProfile.pressure.asc()).limit(limit)
    ).all()

    records = []
    for row in rows:
        lat = row.cycle.latitude if row.cycle.latitude is not None else row.cycle.float.latitude
        lon = row.cycle.longitude if row.cycle.longitude is not None else row.cycle.float.longitude
        if lat is None or lon is None:
            continue
        records.append(
            {
                "profile_id": row.id,
                "platform_number": row.cycle.float.platform_number,
                "ocean": row.cycle.float.ocean,
                "cycle_number": row.cycle.cycle_number,
                "latitude": lat,
                "longitude": lon,
                "pressure": row.pressure,
                "temperature": row.temperature,
                "salinity": row.salinity,
                "measured_at": row.cycle.measured_at,
            }
        )

    analyzed = service.analyze_observations(records)
    return DashboardAIAnalysisResponse(
        model_version=analyzed["model_version"],
        platform_filter=platform_number,
        ocean_filter=ocean,
        available_platforms=available_platforms,
        summary=analyzed["summary"],
        depth_zones=analyzed["depth_zones"],
        observations=analyzed["observations"],
    )


@router.post("/predict", response_model=CTDPredictResponse, summary="Predict subsurface temperature & salinity")
def predict_ctd_profile(
    payload: CTDPredictRequest,
    service: MLInferenceService = Depends(get_inference_service),
    _user: User = Depends(get_current_active_user),
) -> CTDPredictResponse:
    """Run deterministic ML inference for temperature and salinity across requested depths."""
    result = service.predict_profile(
        latitude=payload.latitude,
        longitude=payload.longitude,
        pressures=payload.pressures,
        observed_at=payload.observed_at,
    )
    return CTDPredictResponse(**result)


@router.post("/detect-anomaly", response_model=AnomalyDetectResponse, summary="Detect CTD profile anomaly")
def detect_profile_anomaly(
    payload: AnomalyDetectRequest,
    service: MLInferenceService = Depends(get_inference_service),
    _user: User = Depends(get_current_active_user),
) -> AnomalyDetectResponse:
    """Score an observed CTD measurement using the trained IsolationForest and CTD residual model."""
    result = service.detect_anomaly(
        latitude=payload.latitude,
        longitude=payload.longitude,
        pressure=payload.pressure,
        temperature=payload.temperature,
        salinity=payload.salinity,
        observed_at=payload.observed_at,
    )
    return AnomalyDetectResponse(**result)
