"""Service layer for normalized ARGO cycle/profile persistence and analytics."""

import csv
from datetime import datetime, timezone
import io
import logging
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import NotFoundError, ValidationError
from backend.models.argo import ARGOCycle, ARGOFloat, ARGOProfile
from backend.schemas.profile import (
    ARGOProfileCreate,
    ARGOProfileRead,
    BGCComparisonResponse,
    ParameterSummary,
    ProfileListResponse,
    ProfileStatsRead,
)

logger = logging.getLogger(__name__)

VALID_BGC_PARAMS = {
    "temperature",
    "salinity",
    "pressure",
    "doxy",
    "chla",
    "bbp700",
    "nitrate",
    "ph_in_situ_total",
}


def _csv_safe(value: Any) -> Any:
    """Neutralize spreadsheet formula triggers on string CSV fields."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value


def _summarize_series(series: pd.Series) -> ParameterSummary:
    """Compute descriptive statistics for a numeric pandas Series."""
    clean = series.dropna()
    if clean.empty:
        return ParameterSummary(count=0)
    std_val = float(clean.std()) if len(clean) > 1 else 0.0
    return ParameterSummary(
        count=int(len(clean)),
        mean=round(float(clean.mean()), 4),
        min=round(float(clean.min()), 4),
        max=round(float(clean.max()), 4),
        std=round(std_val, 4),
    )


class ProfileService:
    """Encapsulates normalized ARGO depth profile persistence and analytics."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _filtered_select(
        self,
        platform_number: Optional[str] = None,
        ocean: Optional[str] = None,
        cycle_number: Optional[int] = None,
        min_pressure: Optional[float] = None,
        max_pressure: Optional[float] = None,
    ):
        stmt = (
            select(ARGOProfile)
            .join(ARGOCycle, ARGOProfile.cycle_id == ARGOCycle.id)
            .join(ARGOFloat, ARGOCycle.float_id == ARGOFloat.id)
        )
        if platform_number:
            stmt = stmt.where(ARGOFloat.platform_number == platform_number)
        if ocean:
            stmt = stmt.where(ARGOFloat.ocean.ilike(f"%{ocean}%"))
        if cycle_number is not None:
            stmt = stmt.where(ARGOCycle.cycle_number == cycle_number)
        if min_pressure is not None:
            stmt = stmt.where(ARGOProfile.pressure >= min_pressure)
        if max_pressure is not None:
            stmt = stmt.where(ARGOProfile.pressure <= max_pressure)
        return stmt

    def list_profiles(
        self,
        platform_number: Optional[str] = None,
        ocean: Optional[str] = None,
        cycle_number: Optional[int] = None,
        min_pressure: Optional[float] = None,
        max_pressure: Optional[float] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> ProfileListResponse:
        """Query ARGO profiles with depth, platform, cycle, and basin filters."""
        base_stmt = self._filtered_select(
            platform_number, ocean, cycle_number, min_pressure, max_pressure
        )
        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = int(self.db.scalar(count_stmt) or 0)

        rows = self.db.scalars(
            base_stmt.options(joinedload(ARGOProfile.cycle).joinedload(ARGOCycle.float))
            .order_by(ARGOFloat.platform_number.asc(), ARGOCycle.cycle_number.asc(), ARGOProfile.pressure.asc())
            .offset(offset)
            .limit(limit)
        ).all()

        return ProfileListResponse(
            total=total,
            limit=limit,
            offset=offset,
            items=[ARGOProfileRead.model_validate(row) for row in rows],
        )

    def create_profile(self, payload: ARGOProfileCreate) -> ARGOProfileRead:
        """Persist a depth-level measurement linked to its parent float and cycle."""
        parent_float = self.db.scalar(
            select(ARGOFloat).where(ARGOFloat.platform_number == payload.platform_number)
        )
        if not parent_float:
            raise NotFoundError(
                f"Cannot create profile: parent ARGO float '{payload.platform_number}' does not exist"
            )

        direction = (payload.direction or "A").upper()
        cycle = self.db.scalar(
            select(ARGOCycle).where(
                ARGOCycle.float_id == parent_float.id,
                ARGOCycle.cycle_number == payload.cycle_number,
                ARGOCycle.direction == direction,
            )
        )
        if not cycle:
            cycle = ARGOCycle(
                float_id=parent_float.id,
                cycle_number=payload.cycle_number,
                direction=direction,
                latitude=parent_float.latitude,
                longitude=parent_float.longitude,
                measured_at=payload.measured_at or datetime.now(timezone.utc),
            )
            self.db.add(cycle)
            self.db.flush()

        measurement_data = payload.model_dump(
            exclude={"platform_number", "cycle_number", "direction", "measured_at"},
            exclude_none=True,
        )
        profile = ARGOProfile(cycle_id=cycle.id, **measurement_data)
        self.db.add(profile)
        self.db.commit()

        loaded = self.db.scalar(
            select(ARGOProfile)
            .options(joinedload(ARGOProfile.cycle).joinedload(ARGOCycle.float))
            .where(ARGOProfile.id == profile.id)
        )
        return ARGOProfileRead.model_validate(loaded)

    def get_statistics(
        self,
        platform_number: Optional[str] = None,
        ocean: Optional[str] = None,
    ) -> ProfileStatsRead:
        """Compute aggregate statistics over persisted ARGO profile records."""
        stmt = self._filtered_select(platform_number=platform_number, ocean=ocean).options(
            joinedload(ARGOProfile.cycle).joinedload(ARGOCycle.float)
        )
        rows = self.db.scalars(stmt).all()
        if not rows:
            empty = ParameterSummary(count=0)
            return ProfileStatsRead(
                total_profiles=0,
                unique_platforms=0,
                temperature=empty,
                salinity=empty,
                pressure=empty,
                doxy=empty,
                chla=empty,
            )

        df = pd.DataFrame([
            {
                "platform_number": r.platform_number,
                "temperature": r.temperature,
                "salinity": r.salinity,
                "pressure": r.pressure,
                "doxy": r.doxy,
                "chla": r.chla,
            }
            for r in rows
        ])
        return ProfileStatsRead(
            total_profiles=len(df),
            unique_platforms=int(df["platform_number"].nunique()),
            temperature=_summarize_series(df["temperature"]),
            salinity=_summarize_series(df["salinity"]),
            pressure=_summarize_series(df["pressure"]),
            doxy=_summarize_series(df["doxy"]),
            chla=_summarize_series(df["chla"]),
        )

    def compare_bgc(
        self,
        platforms: List[str],
        parameters: List[str],
    ) -> BGCComparisonResponse:
        """Compute multi-platform BGC summaries and Pearson correlation matrix from DB rows."""
        invalid = [p for p in parameters if p not in VALID_BGC_PARAMS]
        if invalid:
            raise ValidationError(
                f"Unsupported BGC parameters: {', '.join(invalid)}",
                details={"allowed": sorted(VALID_BGC_PARAMS)},
            )

        stmt = (
            select(ARGOProfile)
            .join(ARGOCycle, ARGOProfile.cycle_id == ARGOCycle.id)
            .join(ARGOFloat, ARGOCycle.float_id == ARGOFloat.id)
            .options(joinedload(ARGOProfile.cycle).joinedload(ARGOCycle.float))
        )
        if platforms:
            stmt = stmt.where(ARGOFloat.platform_number.in_(platforms))
        rows = self.db.scalars(stmt).all()

        if not rows:
            return BGCComparisonResponse(
                platforms=platforms,
                parameters=parameters,
                total_samples=0,
                summary_by_parameter={p: ParameterSummary(count=0) for p in parameters},
                correlations={},
            )

        df = pd.DataFrame([
            {param: getattr(row, param) for param in parameters}
            for row in rows
        ])

        summary = {param: _summarize_series(df[param]) for param in parameters}
        corr_df = df[parameters].corr()
        correlations: Dict[str, Dict[str, Optional[float]]] = {}
        for row_name in parameters:
            correlations[row_name] = {}
            for col_name in parameters:
                val = corr_df.loc[row_name, col_name] if row_name in corr_df.index and col_name in corr_df.columns else None
                correlations[row_name][col_name] = None if pd.isna(val) else round(float(val), 4)

        actual_platforms = sorted({r.platform_number for r in rows if r.platform_number})
        return BGCComparisonResponse(
            platforms=actual_platforms,
            parameters=parameters,
            total_samples=len(df),
            summary_by_parameter=summary,
            correlations=correlations,
        )

    def export_profiles_csv(
        self,
        platform_number: Optional[str] = None,
        ocean: Optional[str] = None,
        limit: int = 5000,
    ) -> str:
        """Serialize queried ARGO profile rows to CSV text."""
        rows = self.db.scalars(
            self._filtered_select(platform_number=platform_number, ocean=ocean)
            .options(joinedload(ARGOProfile.cycle).joinedload(ARGOCycle.float))
            .order_by(ARGOFloat.platform_number.asc(), ARGOCycle.cycle_number.asc(), ARGOProfile.pressure.asc())
            .limit(limit)
        ).all()
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([
            "id",
            "platform_number",
            "cycle_number",
            "direction",
            "level",
            "pressure",
            "temperature",
            "salinity",
            "doxy",
            "chla",
            "nitrate",
            "ph_in_situ_total",
            "measured_at",
        ])
        for r in rows:
            writer.writerow([
                r.id,
                _csv_safe(r.platform_number),
                r.cycle_number,
                _csv_safe(r.direction),
                r.level,
                r.pressure,
                r.temperature,
                r.salinity,
                r.doxy,
                r.chla,
                r.nitrate,
                r.ph_in_situ_total,
                r.measured_at.isoformat() if r.measured_at else "",
            ])
        return buffer.getvalue()
