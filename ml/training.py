"""Model training pipeline for ARGO CTD profile estimation and residual anomaly detection."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, IsolationForest
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_predict
from sklearn.multioutput import MultiOutputRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.data_fetcher import DEFAULT_DATASET_PATH, fetch_indian_ocean_argo_data
from ml.evaluation import evaluate_anomaly_detector, evaluate_ctd_regressor
from ml.preprocessing import (
    ANOMALY_FEATURE_COLUMNS,
    CTD_FEATURE_COLUMNS,
    CTD_TARGET_COLUMNS,
    prepare_training_datasets,
)

logger = logging.getLogger(__name__)

ARTIFACTS_DIR = Path("ml/artifacts")
CTD_MODEL_PATH = ARTIFACTS_DIR / "ctd_regressor.joblib"
ANOMALY_MODEL_PATH = ARTIFACTS_DIR / "anomaly_detector.joblib"
METRICS_REPORT_PATH = ARTIFACTS_DIR / "metrics_report.json"
METADATA_PATH = ARTIFACTS_DIR / "model_metadata.json"


def _attach_residual_features(df: pd.DataFrame, preds: np.ndarray) -> pd.DataFrame:
    out = pd.DataFrame(
        {
            "pressure": df["pressure"].to_numpy(dtype=float),
            "temperature": df["temperature"].to_numpy(dtype=float),
            "salinity": df["salinity"].to_numpy(dtype=float),
            "residual_temperature": df["temperature"].to_numpy(dtype=float) - preds[:, 0],
            "residual_salinity": df["salinity"].to_numpy(dtype=float) - preds[:, 1],
        },
        columns=ANOMALY_FEATURE_COLUMNS,
    )
    return out


def train_and_save_models(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    artifacts_dir: Path = ARTIFACTS_DIR,
    fetch_if_missing: bool = False,
) -> Dict[str, Any]:
    """Train CTD regression and residual-aware anomaly detection models on real ARGO data."""
    if not dataset_path.exists():
        if fetch_if_missing:
            fetch_indian_ocean_argo_data(output_path=dataset_path)
        else:
            raise FileNotFoundError(
                f"Training dataset not found at '{dataset_path}'. Run ml.data_fetcher first."
            )

    raw_df = pd.read_csv(dataset_path, low_memory=False)
    clean_df, flagged_df = prepare_training_datasets(raw_df)
    if len(clean_df) < 100 or clean_df["platform_number"].nunique() < 2:
        raise ValueError("Insufficient multi-platform ARGO records for group-split training")

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(splitter.split(clean_df, groups=clean_df["platform_number"]))

    train_df = clean_df.iloc[train_idx].reset_index(drop=True)
    test_df = clean_df.iloc[test_idx].reset_index(drop=True)

    # 1. Multi-Output HistGradientBoostingRegressor for (temperature, salinity)
    base_estimator = HistGradientBoostingRegressor(
        max_iter=300,
        learning_rate=0.06,
        max_leaf_nodes=63,
        min_samples_leaf=30,
        l2_regularization=0.1,
        random_state=42,
    )
    ctd_model = MultiOutputRegressor(base_estimator)

    # Out-of-fold predictions on train_df so anomaly residuals reflect realistic unseen-float error
    n_splits = min(5, int(train_df["platform_number"].nunique()))
    oof_preds = cross_val_predict(
        ctd_model,
        train_df[CTD_FEATURE_COLUMNS],
        train_df[CTD_TARGET_COLUMNS],
        groups=train_df["platform_number"],
        cv=GroupKFold(n_splits=n_splits),
    )

    ctd_model.fit(train_df[CTD_FEATURE_COLUMNS], train_df[CTD_TARGET_COLUMNS])
    y_pred_test = ctd_model.predict(test_df[CTD_FEATURE_COLUMNS])
    ctd_metrics = evaluate_ctd_regressor(
        y_true=test_df[CTD_TARGET_COLUMNS],
        y_pred=y_pred_test,
        pressures=test_df["pressure"],
    )

    # 2. Residual-aware IsolationForest Anomaly Detector Pipeline fitted on normal profiles
    train_anom_X = _attach_residual_features(train_df, oof_preds)
    test_anom_X = _attach_residual_features(test_df, y_pred_test)

    anomaly_pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "detector",
                IsolationForest(
                    n_estimators=200,
                    contamination=0.02,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    anomaly_pipeline.fit(train_anom_X)

    X_flagged = None
    if not flagged_df.empty:
        flagged_preds = ctd_model.predict(flagged_df[CTD_FEATURE_COLUMNS])
        X_flagged = _attach_residual_features(flagged_df, flagged_preds)

    anomaly_metrics = evaluate_anomaly_detector(
        detector_pipeline=anomaly_pipeline,
        X_normal=test_anom_X,
        X_flagged=X_flagged,
    )

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    ctd_path = artifacts_dir / "ctd_regressor.joblib"
    anomaly_path = artifacts_dir / "anomaly_detector.joblib"
    metrics_path = artifacts_dir / "metrics_report.json"
    meta_path = artifacts_dir / "model_metadata.json"

    joblib.dump(ctd_model, ctd_path)
    joblib.dump(anomaly_pipeline, anomaly_path)

    metrics_report: Dict[str, Any] = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(dataset_path),
        "split_strategy": "GroupShuffleSplit(test_size=0.2, group_by=platform_number)",
        "total_raw_rows": int(len(raw_df)),
        "clean_qc_rows": int(len(clean_df)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_platforms": int(train_df["platform_number"].nunique()),
        "test_platforms": int(test_df["platform_number"].nunique()),
        "ctd_regression": ctd_metrics,
        "anomaly_detection": anomaly_metrics,
    }
    metrics_path.write_text(json.dumps(metrics_report, indent=2), encoding="utf-8")

    metadata: Dict[str, Any] = {
        "model_version": "1.1.0",
        "trained_at_utc": metrics_report["trained_at_utc"],
        "data_source": "IFREMER ARGO ERDDAP (Indian Ocean, 2024 multi-season observations)",
        "ctd_model": {
            "algorithm": "MultiOutputRegressor(HistGradientBoostingRegressor)",
            "features": CTD_FEATURE_COLUMNS,
            "targets": CTD_TARGET_COLUMNS,
        },
        "anomaly_model": {
            "algorithm": "Pipeline(StandardScaler, IsolationForest) with out-of-fold CTD residuals",
            "features": ANOMALY_FEATURE_COLUMNS,
            "contamination": 0.02,
        },
        "limitations": [
            "Trained on 2024 Indian Ocean observations (25S to 25N, 45E to 105E, 0-2000 dbar); predictions outside this basin or depth horizon extrapolate.",
            "Does not model inter-annual climate shifts (e.g., El Nino / IOD anomalies) beyond seasonal day-of-year cycles.",
            "IsolationForest flags statistical deviations relative to CTD model expectations rather than certified delayed-mode physical QC.",
            "BGC variables (DOXY, CHLA, Nitrate) are excluded from supervised targets where sparse across core floats.",
        ],
    }
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    logger.info("Saved trained ML artifacts to %s", artifacts_dir)
    return {
        "metrics": metrics_report,
        "metadata": metadata,
        "ctd_model_path": str(ctd_path),
        "anomaly_model_path": str(anomaly_path),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = train_and_save_models(fetch_if_missing=True)
    print(json.dumps(result["metrics"], indent=2))
