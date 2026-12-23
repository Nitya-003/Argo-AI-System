"""Real NetCDF (.nc) ingestion service persisting normalized ARGO records and job logs."""

from datetime import datetime, timedelta, timezone
import hashlib
import logging
import os
import tempfile
from typing import Any, List, Optional

import netCDF4 as nc
import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.exceptions import DataProcessingError
from backend.models.argo import (
    ARGOCycle,
    ARGOFloat,
    ARGOProfile,
    ARGOTrajectory,
    IngestionJob,
)
from backend.schemas.ingestion import IngestionJobRead, NetCDFIngestionResponse
from backend.services.float_service import get_or_create_data_center

logger = logging.getLogger(__name__)

ARGO_REFERENCE_DATE = datetime(1950, 1, 1, tzinfo=timezone.utc)


def _decode_char_array(value: Any) -> str:
    """Decode NetCDF char/byte arrays or strings cleanly."""
    if value is None:
        return ""
    if isinstance(value, (bytes, np.bytes_)):
        return value.decode("utf-8", errors="ignore").strip()
    if isinstance(value, np.ndarray):
        if value.dtype.kind in ("S", "U"):
            if value.ndim == 0:
                return _decode_char_array(value.item())
            joined = "".join(
                item.decode("utf-8", errors="ignore") if isinstance(item, (bytes, np.bytes_)) else str(item)
                for item in value.flatten()
            )
            return joined.strip()
    return str(value).strip()


def _safe_float(val: Any) -> Optional[float]:
    """Convert scalar NetCDF value to Python float, returning None for masked/NaN values."""
    if val is None or np.ma.is_masked(val):
        return None
    try:
        f = float(val)
        return None if (np.isnan(f) or np.isinf(f) or abs(f) > 1e10) else f
    except (TypeError, ValueError):
        return None


class IngestionService:
    """Parses real ARGO NetCDF files and persists normalized entities + audit job logs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def ingest_netcdf_bytes(
        self,
        file_name: str,
        raw_bytes: bytes,
        user_id: Optional[int] = None,
    ) -> NetCDFIngestionResponse:
        """Parse an uploaded .nc binary file and persist extracted ARGO records atomically."""
        if not raw_bytes:
            raise DataProcessingError("Uploaded NetCDF file is empty")

        file_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        job = IngestionJob(
            user_id=user_id,
            file_name=file_name,
            file_sha256=file_sha256,
            status="processing",
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)

        tmp_path = None
        warnings: List[str] = []
        try:
            with tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as tmp:
                tmp.write(raw_bytes)
                tmp_path = tmp.name

            with nc.Dataset(tmp_path, "r") as ds:
                platform_number = self._extract_platform_number(ds)
                if not platform_number:
                    raise DataProcessingError("NetCDF file does not contain a valid PLATFORM_NUMBER")

                ocean = _decode_char_array(getattr(ds, "ocean", "")) or "Indian Ocean"
                data_center_code = _decode_char_array(
                    ds.variables["DATA_CENTRE"][0]
                    if "DATA_CENTRE" in ds.variables
                    else getattr(ds, "data_center", "")
                )
                institution = _decode_char_array(getattr(ds, "institution", "")) or data_center_code

                lat_arr = ds.variables["LATITUDE"][:] if "LATITUDE" in ds.variables else []
                lon_arr = ds.variables["LONGITUDE"][:] if "LONGITUDE" in ds.variables else []
                juld_arr = ds.variables["JULD"][:] if "JULD" in ds.variables else []
                cycle_arr = ds.variables["CYCLE_NUMBER"][:] if "CYCLE_NUMBER" in ds.variables else []

                pres_var = ds.variables.get("PRES_ADJUSTED") or ds.variables.get("PRES")
                temp_var = ds.variables.get("TEMP_ADJUSTED") or ds.variables.get("TEMP")
                psal_var = ds.variables.get("PSAL_ADJUSTED") or ds.variables.get("PSAL")
                doxy_var = ds.variables.get("DOXY_ADJUSTED") or ds.variables.get("DOXY")
                chla_var = ds.variables.get("CHLA_ADJUSTED") or ds.variables.get("CHLA")
                nitrate_var = ds.variables.get("NITRATE_ADJUSTED") or ds.variables.get("NITRATE")

                if pres_var is None and temp_var is None and psal_var is None:
                    raise DataProcessingError("NetCDF file lacks PRES, TEMP, and PSAL measurement variables")

                first_lat = _safe_float(lat_arr[0]) if len(lat_arr) > 0 else None
                first_lon = _safe_float(lon_arr[0]) if len(lon_arr) > 0 else None
                first_juld = self._parse_juld(juld_arr[0] if len(juld_arr) > 0 else None)

                dc = get_or_create_data_center(self.db, data_center_code)
                argo_float = self.db.scalar(
                    select(ARGOFloat).where(ARGOFloat.platform_number == platform_number)
                )
                if not argo_float:
                    argo_float = ARGOFloat(
                        platform_number=platform_number,
                        data_center_id=dc.id if dc else None,
                        ocean=ocean,
                        institution=institution or None,
                        latitude=first_lat,
                        longitude=first_lon,
                        juld=first_juld,
                        file_name=file_name,
                        status="Active",
                    )
                    self.db.add(argo_float)
                    self.db.flush()
                else:
                    if dc and argo_float.data_center_id is None:
                        argo_float.data_center_id = dc.id
                    if first_lat is not None:
                        argo_float.latitude = first_lat
                    if first_lon is not None:
                        argo_float.longitude = first_lon
                    if first_juld is not None:
                        argo_float.juld = first_juld

                pres_data = pres_var[:] if pres_var is not None else None
                temp_data = temp_var[:] if temp_var is not None else None
                psal_data = psal_var[:] if psal_var is not None else None
                doxy_data = doxy_var[:] if doxy_var is not None else None
                chla_data = chla_var[:] if chla_var is not None else None
                nitrate_data = nitrate_var[:] if nitrate_var is not None else None

                ref_arr = pres_data if pres_data is not None else (temp_data if temp_data is not None else psal_data)
                if ref_arr.ndim == 1:
                    n_prof, n_levels = 1, ref_arr.shape[0]
                else:
                    n_prof, n_levels = ref_arr.shape[0], ref_arr.shape[1]

                profiles_inserted = 0
                trajectories_inserted = 0

                for p_idx in range(n_prof):
                    cycle_num = (
                        int(cycle_arr[p_idx])
                        if len(cycle_arr) > p_idx and not np.ma.is_masked(cycle_arr[p_idx])
                        else p_idx + 1
                    )
                    plat_lat = _safe_float(lat_arr[p_idx]) if len(lat_arr) > p_idx else None
                    plat_lon = _safe_float(lon_arr[p_idx]) if len(lon_arr) > p_idx else None
                    meas_dt = self._parse_juld(juld_arr[p_idx] if len(juld_arr) > p_idx else None) or datetime.now(
                        timezone.utc
                    )

                    if plat_lat is not None and plat_lon is not None:
                        existing_traj = self.db.scalar(
                            select(ARGOTrajectory).where(
                                ARGOTrajectory.float_id == argo_float.id,
                                ARGOTrajectory.cycle_number == cycle_num,
                                ARGOTrajectory.juld == meas_dt,
                            )
                        )
                        if not existing_traj:
                            self.db.add(
                                ARGOTrajectory(
                                    float_id=argo_float.id,
                                    cycle_number=cycle_num,
                                    latitude=plat_lat,
                                    longitude=plat_lon,
                                    juld=meas_dt,
                                )
                            )
                            trajectories_inserted += 1

                    cycle = self.db.scalar(
                        select(ARGOCycle).where(
                            ARGOCycle.float_id == argo_float.id,
                            ARGOCycle.cycle_number == cycle_num,
                            ARGOCycle.direction == "A",
                        )
                    )
                    if not cycle:
                        cycle = ARGOCycle(
                            float_id=argo_float.id,
                            ingestion_job_id=job.id,
                            cycle_number=cycle_num,
                            direction="A",
                            latitude=plat_lat,
                            longitude=plat_lon,
                            measured_at=meas_dt,
                        )
                        self.db.add(cycle)
                        self.db.flush()

                    for lvl in range(n_levels):
                        p_val = self._read_cell(pres_data, p_idx, lvl)
                        t_val = self._read_cell(temp_data, p_idx, lvl)
                        s_val = self._read_cell(psal_data, p_idx, lvl)
                        o_val = self._read_cell(doxy_data, p_idx, lvl)
                        c_val = self._read_cell(chla_data, p_idx, lvl)
                        n_val = self._read_cell(nitrate_data, p_idx, lvl)

                        if all(v is None for v in (p_val, t_val, s_val, o_val, c_val, n_val)):
                            continue

                        self.db.add(
                            ARGOProfile(
                                cycle_id=cycle.id,
                                level=lvl,
                                pressure=p_val,
                                temperature=t_val,
                                salinity=s_val,
                                doxy=o_val,
                                chla=c_val,
                                nitrate=n_val,
                            )
                        )
                        profiles_inserted += 1

                job.platform_number = platform_number
                job.cycles_processed = n_prof
                job.profiles_inserted = profiles_inserted
                job.trajectories_inserted = trajectories_inserted
                job.status = "completed"
                self.db.commit()

                logger.info(
                    "Ingested NetCDF job=%s file=%s platform=%s profiles=%d trajectories=%d",
                    job.id,
                    file_name,
                    platform_number,
                    profiles_inserted,
                    trajectories_inserted,
                )
                return NetCDFIngestionResponse(
                    ingestion_job_id=job.id,
                    file_name=file_name,
                    file_sha256=file_sha256,
                    platform_number=platform_number,
                    cycles_processed=n_prof,
                    profiles_inserted=profiles_inserted,
                    trajectories_inserted=trajectories_inserted,
                    warnings=warnings,
                )
        except Exception as exc:
            self.db.rollback()
            failed_job = self.db.scalar(select(IngestionJob).where(IngestionJob.id == job.id))
            if failed_job:
                failed_job.status = "failed"
                failed_job.error_message = str(exc)
                self.db.commit()
            if isinstance(exc, DataProcessingError):
                raise
            logger.exception("NetCDF ingestion failed for %s: %s", file_name, exc)
            raise DataProcessingError(f"Failed to parse NetCDF file '{file_name}': {exc}") from exc
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

    def _extract_platform_number(self, ds: nc.Dataset) -> str:
        if "PLATFORM_NUMBER" in ds.variables:
            raw = ds.variables["PLATFORM_NUMBER"][:]
            if raw.ndim >= 2:
                return _decode_char_array(raw[0])
            return _decode_char_array(raw)
        return _decode_char_array(getattr(ds, "PLATFORM_NUMBER", ""))

    def _parse_juld(self, juld_val: Any) -> Optional[datetime]:
        days = _safe_float(juld_val)
        if days is None:
            return None
        return ARGO_REFERENCE_DATE + timedelta(days=days)

    def _read_cell(self, arr: Any, row_idx: int, col_idx: int) -> Optional[float]:
        if arr is None:
            return None
        if arr.ndim == 1:
            return _safe_float(arr[col_idx])
        return _safe_float(arr[row_idx, col_idx])

    def list_jobs(self, limit: int = 20) -> List[IngestionJobRead]:
        """Return recent NetCDF ingestion jobs persisted in the database."""
        rows = self.db.scalars(
            select(IngestionJob).order_by(IngestionJob.created_at.desc()).limit(limit)
        ).all()
        return [IngestionJobRead.model_validate(row) for row in rows]
