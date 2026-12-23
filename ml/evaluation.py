"""Evaluation metrics for ARGO CTD regression and anomaly detection models."""

from typing import Any, Dict, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score, root_mean_squared_error


def _regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    return {
        "rmse": round(float(root_mean_squared_error(y_true, y_pred)), 4),
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


def evaluate_ctd_regressor(
    y_true: pd.DataFrame,
    y_pred: np.ndarray,
    pressures: pd.Series,
) -> Dict[str, Any]:
    """Compute overall and depth-zone-stratified RMSE, MAE, and R² metrics."""
    temp_true = y_true["temperature"].to_numpy()
    sal_true = y_true["salinity"].to_numpy()
    temp_pred = y_pred[:, 0]
    sal_pred = y_pred[:, 1]

    report: Dict[str, Any] = {
        "sample_count": int(len(y_true)),
        "overall": {
            "temperature": _regression_metrics(temp_true, temp_pred),
            "salinity": _regression_metrics(sal_true, sal_pred),
        },
        "by_depth_zone": {},
    }

    zones = {
        "surface_0_100_dbar": (pressures >= 0.0) & (pressures <= 100.0),
        "thermocline_100_500_dbar": (pressures > 100.0) & (pressures <= 500.0),
        "deep_500_plus_dbar": pressures > 500.0,
    }
    for zone_name, mask in zones.items():
        idx = mask.to_numpy()
        if int(idx.sum()) >= 10:
            report["by_depth_zone"][zone_name] = {
                "sample_count": int(idx.sum()),
                "temperature": _regression_metrics(temp_true[idx], temp_pred[idx]),
                "salinity": _regression_metrics(sal_true[idx], sal_pred[idx]),
            }

    return report


def evaluate_anomaly_detector(
    detector_pipeline: Any,
    X_normal: pd.DataFrame,
    X_flagged: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Evaluate IsolationForest specificity on unseen normal profiles and recall/AUC on QC-flagged rows."""
    normal_preds = detector_pipeline.predict(X_normal)
    normal_scores = detector_pipeline.decision_function(X_normal)

    inlier_rate = float((normal_preds == 1).mean())
    metrics: Dict[str, Any] = {
        "normal_test_samples": int(len(X_normal)),
        "normal_inlier_rate": round(inlier_rate, 4),
        "normal_false_positive_rate": round(1.0 - inlier_rate, 4),
        "normal_score_mean": round(float(np.mean(normal_scores)), 4),
        "normal_score_p05": round(float(np.percentile(normal_scores, 5)), 4),
    }

    if X_flagged is not None and len(X_flagged) >= 5:
        flagged_preds = detector_pipeline.predict(X_flagged)
        flagged_scores = detector_pipeline.decision_function(X_flagged)
        recall = float((flagged_preds == -1).mean())

        y_true = np.concatenate([np.zeros(len(normal_scores)), np.ones(len(flagged_scores))])
        # Lower decision_function means more anomalous, so negate for anomaly probability score
        anomaly_severity = np.concatenate([-normal_scores, -flagged_scores])
        auc = float(roc_auc_score(y_true, anomaly_severity))

        metrics["qc_flagged_samples"] = int(len(X_flagged))
        metrics["qc_flagged_detection_rate"] = round(recall, 4)
        metrics["roc_auc_vs_qc_flagged"] = round(auc, 4)
    else:
        metrics["qc_flagged_samples"] = 0
        metrics["note"] = "Insufficient real QC-flagged samples in dataset for ROC-AUC computation."

    return metrics
