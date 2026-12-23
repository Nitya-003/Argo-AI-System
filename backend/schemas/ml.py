"""Pydantic schemas for ARGO ML model inference and metadata endpoints."""

from datetime import datetime
import math
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class CTDPredictRequest(BaseModel):
    """Request payload for subsurface CTD temperature & salinity prediction."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    pressures: List[float] = Field(..., min_length=1, max_length=200)
    observed_at: Optional[datetime] = None

    @field_validator("pressures")
    @classmethod
    def _validate_pressures(cls, values: List[float]) -> List[float]:
        for val in values:
            if not math.isfinite(val) or val < 0.0 or val > 2500.0:
                raise ValueError("Each pressure must be a finite value between 0 and 2500 dbar")
        return values


class CTDPredictionPoint(BaseModel):
    """Predicted temperature and salinity at a single pressure level."""

    pressure: float
    predicted_temperature: float
    predicted_salinity: float


class CTDPredictResponse(BaseModel):
    """Subsurface CTD profile prediction payload."""

    latitude: float
    longitude: float
    observed_at: str
    model_version: str
    predictions: List[CTDPredictionPoint]


class AnomalyDetectRequest(BaseModel):
    """Observed CTD measurement to evaluate for statistical/physical anomalies."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    pressure: float = Field(..., ge=0.0, le=2500.0)
    temperature: float = Field(..., ge=-5.0, le=45.0)
    salinity: float = Field(..., ge=0.0, le=50.0)
    observed_at: Optional[datetime] = None


class AnomalyDetectResponse(BaseModel):
    """Anomaly detection result with physical deviations against expected CTD state."""

    is_anomaly: bool
    anomaly_score: float
    expected_temperature: float
    expected_salinity: float
    delta_temperature: float
    delta_salinity: float
    model_version: str


class ModelInfoResponse(BaseModel):
    """Model card metadata, training metrics, and documented limitations."""

    metadata: Dict[str, Any]
    metrics: Dict[str, Any]


class ProfileMLAnalysisPoint(BaseModel):
    """Single persisted SQLite CTD observation paired with live ML predictions."""

    profile_id: int
    platform_number: str
    ocean: str
    cycle_number: int
    latitude: float
    longitude: float
    pressure: float
    observed_temperature: float
    predicted_temperature: float
    delta_temperature: float
    observed_salinity: float
    predicted_salinity: float
    delta_salinity: float
    anomaly_score: float
    is_anomaly: bool
    measured_at: str


class LiveEvaluationSummary(BaseModel):
    """Aggregate AI accuracy and anomaly statistics computed on persisted DB profiles."""

    total_evaluated: int
    anomaly_count: int
    anomaly_rate: Optional[float] = None
    temperature_rmse: Optional[float] = None
    temperature_mae: Optional[float] = None
    salinity_rmse: Optional[float] = None
    salinity_mae: Optional[float] = None
    mean_anomaly_score: Optional[float] = None


class DepthZoneLiveComparison(BaseModel):
    """Mean observed vs predicted CTD comparison grouped by pressure depth zone."""

    zone: str
    sample_count: int
    mean_observed_temperature: float
    mean_predicted_temperature: float
    mean_observed_salinity: float
    mean_predicted_salinity: float
    anomaly_count: int


class DashboardAIAnalysisResponse(BaseModel):
    """Live SQLite observations evaluated by the trained ML pipeline."""

    model_version: str
    platform_filter: Optional[str] = None
    ocean_filter: Optional[str] = None
    available_platforms: List[str]
    summary: LiveEvaluationSummary
    depth_zones: List[DepthZoneLiveComparison]
    observations: List[ProfileMLAnalysisPoint]
