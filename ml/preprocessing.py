"""Data cleaning, quality-flag filtering, and feature engineering for ARGO ML models."""

from datetime import datetime, timezone
from typing import Iterable, List, Tuple

import numpy as np
import pandas as pd

CTD_FEATURE_COLUMNS: List[str] = [
    "latitude",
    "longitude",
    "pressure",
    "log1p_pressure",
    "day_of_year_sin",
    "day_of_year_cos",
]

CTD_TARGET_COLUMNS: List[str] = ["temperature", "salinity"]

ANOMALY_FEATURE_COLUMNS: List[str] = [
    "pressure",
    "temperature",
    "salinity",
    "residual_temperature",
    "residual_salinity",
]


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    renamed = df.rename(
        columns={
            "pres": "pressure",
            "temp": "temperature",
            "psal": "salinity",
        }
    ).copy()
    for col in ("platform_number", "latitude", "longitude", "pressure", "temperature", "salinity", "time"):
        if col not in renamed.columns:
            raise ValueError(f"Missing required column '{col}' in ARGO dataset")
    return renamed


def _apply_cyclical_time_features(df: pd.DataFrame) -> pd.DataFrame:
    parsed_time = pd.to_datetime(df["time"], utc=True, errors="coerce")
    day_of_year = parsed_time.dt.day_of_year.astype(float)
    angle = 2.0 * np.pi * (day_of_year - 1.0) / 365.25
    df["day_of_year_sin"] = np.sin(angle)
    df["day_of_year_cos"] = np.cos(angle)
    return df


def prepare_training_datasets(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Clean raw ARGO observations into:
    1. clean_df: QC-good/probably-good observations within physical bounds for supervised & normal fitting.
    2. flagged_df: Real ARGO rows marked bad/probably-bad by ARGO QC flags (3 or 4) for anomaly evaluation.
    """
    df = _normalize_columns(raw_df)
    for num_col in ("latitude", "longitude", "pressure", "temperature", "salinity"):
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    df["platform_number"] = df["platform_number"].astype(str).str.strip()
    df = df.dropna(subset=["platform_number", "time", "latitude", "longitude", "pressure", "temperature", "salinity"])

    df = _apply_cyclical_time_features(df)
    df = df.dropna(subset=["day_of_year_sin", "day_of_year_cos"])

    df["log1p_pressure"] = np.log1p(df["pressure"].clip(lower=0.0))

    physical_mask = (
        df["latitude"].between(-90.0, 90.0)
        & df["longitude"].between(-180.0, 180.0)
        & df["pressure"].between(0.0, 2500.0)
        & df["temperature"].between(-2.0, 36.0)
        & df["salinity"].between(25.0, 42.0)
    )
    bounded = df[physical_mask].copy()

    if {"pres_qc", "temp_qc", "psal_qc"}.issubset(bounded.columns):
        p_qc = pd.to_numeric(bounded["pres_qc"], errors="coerce")
        t_qc = pd.to_numeric(bounded["temp_qc"], errors="coerce")
        s_qc = pd.to_numeric(bounded["psal_qc"], errors="coerce")

        good_mask = p_qc.isin([1, 2]) & t_qc.isin([1, 2]) & s_qc.isin([1, 2])
        bad_mask = p_qc.isin([3, 4]) | t_qc.isin([3, 4]) | s_qc.isin([3, 4])

        clean_df = bounded[good_mask].reset_index(drop=True)
        flagged_df = bounded[bad_mask].reset_index(drop=True)
    else:
        clean_df = bounded.reset_index(drop=True)
        flagged_df = bounded.iloc[0:0].copy()

    return clean_df, flagged_df


def build_ctd_feature_frame(
    latitude: float,
    longitude: float,
    pressures: Iterable[float],
    observed_at: datetime | None = None,
) -> pd.DataFrame:
    """Build deterministic inference feature matrix for one or more pressures."""
    dt = observed_at or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    day_of_year = float(dt.timetuple().tm_yday)
    angle = 2.0 * np.pi * (day_of_year - 1.0) / 365.25
    sin_day = float(np.sin(angle))
    cos_day = float(np.cos(angle))

    p_list = [float(p) for p in pressures]
    return pd.DataFrame(
        {
            "latitude": [float(latitude)] * len(p_list),
            "longitude": [float(longitude)] * len(p_list),
            "pressure": p_list,
            "log1p_pressure": [float(np.log1p(max(p, 0.0))) for p in p_list],
            "day_of_year_sin": [sin_day] * len(p_list),
            "day_of_year_cos": [cos_day] * len(p_list),
        },
        columns=CTD_FEATURE_COLUMNS,
    )


def build_anomaly_feature_frame(
    pressure: float,
    temperature: float,
    salinity: float,
    expected_temperature: float,
    expected_salinity: float,
) -> pd.DataFrame:
    """Build deterministic physical + CTD-residual feature vector for anomaly scoring."""
    return pd.DataFrame(
        {
            "pressure": [float(pressure)],
            "temperature": [float(temperature)],
            "salinity": [float(salinity)],
            "residual_temperature": [float(temperature) - float(expected_temperature)],
            "residual_salinity": [float(salinity) - float(expected_salinity)],
        },
        columns=ANOMALY_FEATURE_COLUMNS,
    )
