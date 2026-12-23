"""Deterministic prediction component loading persisted joblib artifacts."""

from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List

import joblib

from ml.preprocessing import build_anomaly_feature_frame, build_ctd_feature_frame
from ml.training import (
    ANOMALY_MODEL_PATH,
    CTD_MODEL_PATH,
    METADATA_PATH,
    METRICS_REPORT_PATH,
)


class ModelArtifactsMissingError(RuntimeError):
    """Raised when trained ML artifacts have not been built or cannot be found."""


class ARGOModelPredictor:
    """Loads saved scikit-learn pipelines and runs deterministic ocean inference."""

    def __init__(
        self,
        ctd_model_path: Path = CTD_MODEL_PATH,
        anomaly_model_path: Path = ANOMALY_MODEL_PATH,
        metrics_path: Path = METRICS_REPORT_PATH,
        metadata_path: Path = METADATA_PATH,
    ) -> None:
        if not ctd_model_path.exists() or not anomaly_model_path.exists():
            raise ModelArtifactsMissingError(
                "Trained ML model artifacts not found. Run 'python -m ml.training' first."
            )

        self.ctd_model = joblib.load(ctd_model_path)
        self.anomaly_model = joblib.load(anomaly_model_path)
        self.metrics: Dict[str, Any] = (
            json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else {}
        )
        self.metadata: Dict[str, Any] = (
            json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}
        )

    def predict_ctd_profile(
        self,
        latitude: float,
        longitude: float,
        pressures: List[float],
        observed_at: datetime | None = None,
    ) -> List[Dict[str, float]]:
        """Predict subsurface temperature (°C) and salinity (PSU) at requested pressures."""
        features = build_ctd_feature_frame(
            latitude=latitude,
            longitude=longitude,
            pressures=pressures,
            observed_at=observed_at,
        )
        preds = self.ctd_model.predict(features)
        return [
            {
                "pressure": round(float(p), 2),
                "predicted_temperature": round(float(preds[idx, 0]), 3),
                "predicted_salinity": round(float(preds[idx, 1]), 3),
            }
            for idx, p in enumerate(pressures)
        ]

    def score_anomaly(
        self,
        latitude: float,
        longitude: float,
        pressure: float,
        temperature: float,
        salinity: float,
        observed_at: datetime | None = None,
    ) -> Dict[str, Any]:
        """Score an observed CTD measurement for statistical and physical anomaly."""
        expected = self.predict_ctd_profile(
            latitude=latitude,
            longitude=longitude,
            pressures=[pressure],
            observed_at=observed_at,
        )[0]

        anomaly_features = build_anomaly_feature_frame(
            pressure=pressure,
            temperature=temperature,
            salinity=salinity,
            expected_temperature=expected["predicted_temperature"],
            expected_salinity=expected["predicted_salinity"],
        )
        label = int(self.anomaly_model.predict(anomaly_features)[0])
        decision_score = float(self.anomaly_model.decision_function(anomaly_features)[0])

        delta_temp = round(float(temperature) - expected["predicted_temperature"], 3)
        delta_sal = round(float(salinity) - expected["predicted_salinity"], 3)

        return {
            "is_anomaly": bool(label == -1),
            "anomaly_score": round(decision_score, 4),
            "expected_temperature": expected["predicted_temperature"],
            "expected_salinity": expected["predicted_salinity"],
            "delta_temperature": delta_temp,
            "delta_salinity": delta_sal,
        }
