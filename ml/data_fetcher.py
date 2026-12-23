"""Fetcher for real Indian Ocean ARGO observations from IFREMER ERDDAP."""

import io
import logging
from pathlib import Path
from typing import Iterable, Tuple

import pandas as pd
import requests

logger = logging.getLogger(__name__)

DEFAULT_WINDOWS: tuple[tuple[str, str], ...] = (
    ("2024-01-10T00:00:00Z", "2024-01-18T00:00:00Z"),
    ("2024-04-10T00:00:00Z", "2024-04-18T00:00:00Z"),
    ("2024-07-10T00:00:00Z", "2024-07-18T00:00:00Z"),
    ("2024-10-10T00:00:00Z", "2024-10-18T00:00:00Z"),
)

DEFAULT_DATASET_PATH = Path("data/raw/indian_ocean_argo_real.csv")


def fetch_indian_ocean_argo_data(
    output_path: Path = DEFAULT_DATASET_PATH,
    windows: Iterable[Tuple[str, str]] = DEFAULT_WINDOWS,
    lat_bounds: Tuple[float, float] = (-25.0, 25.0),
    lon_bounds: Tuple[float, float] = (45.0, 105.0),
    max_pressure: float = 2000.0,
) -> Path:
    """Download real multi-season Indian Ocean ARGO CTD observations from IFREMER ERDDAP."""
    frames = []
    for start, end in windows:
        url = (
            "https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv?"
            "platform_number,time,latitude,longitude,pres,temp,psal,pres_qc,temp_qc,psal_qc"
            f"&latitude>={lat_bounds[0]}&latitude<={lat_bounds[1]}"
            f"&longitude>={lon_bounds[0]}&longitude<={lon_bounds[1]}"
            f"&time>={start}&time<={end}&pres<={max_pressure}"
        )
        logger.info("Fetching real ARGO ERDDAP slice %s to %s", start, end)
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        frames.append(pd.read_csv(io.StringIO(resp.text), skiprows=[1], low_memory=False))

    combined = pd.concat(frames, ignore_index=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(output_path, index=False)
    logger.info("Saved %d real ARGO records to %s", len(combined), output_path)
    return output_path
