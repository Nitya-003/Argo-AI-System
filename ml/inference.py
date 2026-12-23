"""High-level inference service wrapper for FastAPI dependency injection."""

from datetime import datetime
from functools import lru_cache
import math
from typing import Any, Dict, List

from ml.prediction import ARGOModelPredictor


class MLInferenceService:
    """Provides cached model metadata, CTD predictions, and anomaly detection."""

    def __init__(self, predictor: ARGOModelPredictor) -> None:
        self.predictor = predictor

    def get_model_info(self) -> Dict[str, Any]:
        """Return model metadata, evaluation metrics, and documented limitations."""
        return {
            "metadata": self.predictor.metadata,
            "metrics": self.predictor.metrics,
        }

    def predict_profile(
        self,
        latitude: float,
        longitude: float,
        pressures: List[float],
        observed_at: datetime | None = None,
    ) -> Dict[str, Any]:
        """Run deterministic CTD prediction across one or more pressure levels."""
        predictions = self.predictor.predict_ctd_profile(
            latitude=latitude,
            longitude=longitude,
            pressures=pressures,
            observed_at=observed_at,
        )
        return {
            "latitude": latitude,
            "longitude": longitude,
            "observed_at": (observed_at or datetime.utcnow()).isoformat(),
            "model_version": self.predictor.metadata.get("model_version", "1.0.0"),
            "predictions": predictions,
        }

    def detect_anomaly(
        self,
        latitude: float,
        longitude: float,
        pressure: float,
        temperature: float,
        salinity: float,
        observed_at: datetime | None = None,
    ) -> Dict[str, Any]:
        """Run IsolationForest + CTD residual anomaly check on an observation."""
        result = self.predictor.score_anomaly(
            latitude=latitude,
            longitude=longitude,
            pressure=pressure,
            temperature=temperature,
            salinity=salinity,
            observed_at=observed_at,
        )
        result["model_version"] = self.predictor.metadata.get("model_version", "1.0.0")
        return result

    def analyze_observations(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Score real persisted database observations using trained CTD & anomaly models."""
        model_version = self.predictor.metadata.get("model_version", "1.0.0")
        if not records:
            return {
                "model_version": model_version,
                "summary": {
                    "total_evaluated": 0,
                    "anomaly_count": 0,
                    "anomaly_rate": None,
                    "temperature_rmse": None,
                    "temperature_mae": None,
                    "salinity_rmse": None,
                    "salinity_mae": None,
                    "mean_anomaly_score": None,
                },
                "depth_zones": [],
                "observations": [],
            }

        scored: List[Dict[str, Any]] = []
        zone_buckets: Dict[str, List[Dict[str, Any]]] = {
            "Surface (0-100 dbar)": [],
            "Thermocline (100-500 dbar)": [],
            "Deep (500+ dbar)": [],
        }

        for rec in records:
            res = self.predictor.score_anomaly(
                latitude=float(rec["latitude"]),
                longitude=float(rec["longitude"]),
                pressure=float(rec["pressure"]),
                temperature=float(rec["temperature"]),
                salinity=float(rec["salinity"]),
                observed_at=rec.get("measured_at"),
            )
            point = {
                "profile_id": int(rec["profile_id"]),
                "platform_number": str(rec["platform_number"]),
                "ocean": str(rec["ocean"]),
                "cycle_number": int(rec["cycle_number"]),
                "latitude": round(float(rec["latitude"]), 4),
                "longitude": round(float(rec["longitude"]), 4),
                "pressure": round(float(rec["pressure"]), 2),
                "observed_temperature": round(float(rec["temperature"]), 3),
                "predicted_temperature": res["expected_temperature"],
                "delta_temperature": res["delta_temperature"],
                "observed_salinity": round(float(rec["salinity"]), 3),
                "predicted_salinity": res["expected_salinity"],
                "delta_salinity": res["delta_salinity"],
                "anomaly_score": res["anomaly_score"],
                "is_anomaly": res["is_anomaly"],
                "measured_at": (
                    rec["measured_at"].isoformat()
                    if isinstance(rec.get("measured_at"), datetime)
                    else str(rec.get("measured_at") or "")
                ),
            }
            scored.append(point)
            p_val = point["pressure"]
            if p_val <= 100.0:
                zone_buckets["Surface (0-100 dbar)"].append(point)
            elif p_val <= 500.0:
                zone_buckets["Thermocline (100-500 dbar)"].append(point)
            else:
                zone_buckets["Deep (500+ dbar)"].append(point)

        n = len(scored)
        temp_sq_err = sum(pt["delta_temperature"] ** 2 for pt in scored)
        temp_abs_err = sum(abs(pt["delta_temperature"]) for pt in scored)
        sal_sq_err = sum(pt["delta_salinity"] ** 2 for pt in scored)
        sal_abs_err = sum(abs(pt["delta_salinity"]) for pt in scored)
        anomaly_count = sum(1 for pt in scored if pt["is_anomaly"])
        mean_score = sum(pt["anomaly_score"] for pt in scored) / n

        depth_zones = []
        for zone_name, items in zone_buckets.items():
            if not items:
                continue
            z_count = len(items)
            depth_zones.append(
                {
                    "zone": zone_name,
                    "sample_count": z_count,
                    "mean_observed_temperature": round(sum(i["observed_temperature"] for i in items) / z_count, 3),
                    "mean_predicted_temperature": round(sum(i["predicted_temperature"] for i in items) / z_count, 3),
                    "mean_observed_salinity": round(sum(i["observed_salinity"] for i in items) / z_count, 3),
                    "mean_predicted_salinity": round(sum(i["predicted_salinity"] for i in items) / z_count, 3),
                    "anomaly_count": sum(1 for i in items if i["is_anomaly"]),
                }
            )

        scored.sort(key=lambda item: (item["pressure"], item["platform_number"]))
        return {
            "model_version": model_version,
            "summary": {
                "total_evaluated": n,
                "anomaly_count": anomaly_count,
                "anomaly_rate": round(anomaly_count / n, 4),
                "temperature_rmse": round(math.sqrt(temp_sq_err / n), 4),
                "temperature_mae": round(temp_abs_err / n, 4),
                "salinity_rmse": round(math.sqrt(sal_sq_err / n), 4),
                "salinity_mae": round(sal_abs_err / n, 4),
                "mean_anomaly_score": round(mean_score, 4),
            },
            "depth_zones": depth_zones,
            "observations": scored,
        }


@lru_cache
def get_ml_inference_service() -> MLInferenceService:
    """Return singleton MLInferenceService loaded from persisted artifacts."""
    predictor = ARGOModelPredictor()
    return MLInferenceService(predictor=predictor)
