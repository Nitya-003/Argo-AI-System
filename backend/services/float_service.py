"""Service layer for ARGO float CRUD, data centers, proximity search, and trajectories."""

import logging
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import ConflictError, NotFoundError
from backend.models.argo import ARGOFloat, ARGOTrajectory, DataCenter
from backend.schemas.float import (
    ARGOFloatCreate,
    ARGOFloatRead,
    ARGOFloatUpdate,
    FloatListResponse,
    ProximityFloatRead,
    ProximitySearchResponse,
)
from backend.schemas.profile import TrajectoryCreate, TrajectoryRead
from backend.utils.geo import estimate_eta_hours, haversine_km

logger = logging.getLogger(__name__)


def get_or_create_data_center(db: Session, code: Optional[str]) -> Optional[DataCenter]:
    """Resolve or create a normalized DataCenter row by agency code."""
    if not code or not code.strip():
        return None
    normalized = code.strip().upper()
    dc = db.scalar(select(DataCenter).where(DataCenter.code == normalized))
    if not dc:
        dc = DataCenter(code=normalized, name=normalized)
        db.add(dc)
        db.flush()
    return dc


class FloatService:
    """Encapsulates persistence and geospatial operations for ARGO floats."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _get_float_model(self, platform_number: str) -> ARGOFloat:
        float_obj = self.db.scalar(
            select(ARGOFloat)
            .options(joinedload(ARGOFloat.data_center_rel))
            .where(ARGOFloat.platform_number == platform_number)
        )
        if not float_obj:
            raise NotFoundError(f"ARGO float '{platform_number}' not found")
        return float_obj

    def list_floats(
        self,
        ocean: Optional[str] = None,
        status: Optional[str] = None,
        institution: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> FloatListResponse:
        """List ARGO floats with optional filtering and pagination."""
        stmt = select(ARGOFloat).options(joinedload(ARGOFloat.data_center_rel))
        count_stmt = select(func.count(ARGOFloat.id))

        if ocean:
            stmt = stmt.where(ARGOFloat.ocean.ilike(f"%{ocean}%"))
            count_stmt = count_stmt.where(ARGOFloat.ocean.ilike(f"%{ocean}%"))
        if status:
            stmt = stmt.where(ARGOFloat.status == status)
            count_stmt = count_stmt.where(ARGOFloat.status == status)
        if institution:
            stmt = stmt.where(ARGOFloat.institution.ilike(f"%{institution}%"))
            count_stmt = count_stmt.where(ARGOFloat.institution.ilike(f"%{institution}%"))

        total = int(self.db.scalar(count_stmt) or 0)
        rows = self.db.scalars(
            stmt.order_by(ARGOFloat.id.desc()).offset(offset).limit(limit)
        ).all()

        return FloatListResponse(
            total=total,
            limit=limit,
            offset=offset,
            items=[ARGOFloatRead.model_validate(row) for row in rows],
        )

    def get_float(self, platform_number: str) -> ARGOFloatRead:
        """Fetch a single ARGO float by platform number."""
        float_obj = self._get_float_model(platform_number)
        return ARGOFloatRead.model_validate(float_obj)

    def create_float(self, payload: ARGOFloatCreate) -> ARGOFloatRead:
        """Register a new ARGO float and normalized DataCenter link."""
        existing = self.db.scalar(
            select(ARGOFloat).where(ARGOFloat.platform_number == payload.platform_number)
        )
        if existing:
            raise ConflictError(f"ARGO float '{payload.platform_number}' already exists")

        data = payload.model_dump(exclude={"data_center"})
        dc = get_or_create_data_center(self.db, payload.data_center)
        if dc:
            data["data_center_id"] = dc.id

        float_obj = ARGOFloat(**data)
        self.db.add(float_obj)
        self.db.commit()
        self.db.refresh(float_obj)
        logger.info("Created ARGO float platform=%s", float_obj.platform_number)
        return ARGOFloatRead.model_validate(self._get_float_model(float_obj.platform_number))

    def update_float(self, platform_number: str, payload: ARGOFloatUpdate) -> ARGOFloatRead:
        """Update fields of an existing ARGO float."""
        float_obj = self._get_float_model(platform_number)
        updates = payload.model_dump(exclude_unset=True)

        if "data_center" in updates:
            dc_code = updates.pop("data_center")
            dc = get_or_create_data_center(self.db, dc_code)
            float_obj.data_center_id = dc.id if dc else None

        for field, value in updates.items():
            setattr(float_obj, field, value)

        self.db.commit()
        logger.info("Updated ARGO float platform=%s", platform_number)
        return ARGOFloatRead.model_validate(self._get_float_model(platform_number))

    def delete_float(self, platform_number: str) -> None:
        """Delete an ARGO float and its cascaded cycles, profiles, and trajectories."""
        float_obj = self._get_float_model(platform_number)
        self.db.delete(float_obj)
        self.db.commit()
        logger.info("Deleted ARGO float platform=%s", platform_number)

    def find_nearby_floats(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 500.0,
        drift_speed_knots: float = 0.5,
        limit: int = 20,
    ) -> ProximitySearchResponse:
        """Find persisted ARGO floats within radius_km sorted by geodesic distance."""
        candidates = self.db.scalars(
            select(ARGOFloat).where(
                ARGOFloat.latitude.is_not(None),
                ARGOFloat.longitude.is_not(None),
            )
        ).all()

        matches: List[ProximityFloatRead] = []
        for flt in candidates:
            dist = haversine_km(latitude, longitude, flt.latitude, flt.longitude)
            if dist <= radius_km:
                matches.append(
                    ProximityFloatRead(
                        platform_number=flt.platform_number,
                        ocean=flt.ocean,
                        institution=flt.institution,
                        latitude=flt.latitude,
                        longitude=flt.longitude,
                        distance_km=round(dist, 2),
                        estimated_eta_hours=estimate_eta_hours(dist, drift_speed_knots),
                        status=flt.status,
                    )
                )

        matches.sort(key=lambda item: item.distance_km)
        limited = matches[:limit]
        return ProximitySearchResponse(
            target_latitude=latitude,
            target_longitude=longitude,
            radius_km=radius_km,
            count=len(limited),
            floats=limited,
        )

    def list_trajectories(self, platform_number: str) -> List[TrajectoryRead]:
        """Return chronological trajectory track points for a float."""
        float_obj = self._get_float_model(platform_number)
        rows = self.db.scalars(
            select(ARGOTrajectory)
            .options(joinedload(ARGOTrajectory.float))
            .where(ARGOTrajectory.float_id == float_obj.id)
            .order_by(ARGOTrajectory.cycle_number.asc(), ARGOTrajectory.juld.asc())
        ).all()
        return [TrajectoryRead.model_validate(row) for row in rows]

    def add_trajectory(self, platform_number: str, payload: TrajectoryCreate) -> TrajectoryRead:
        """Append a trajectory point to an existing ARGO float."""
        float_obj = self._get_float_model(platform_number)
        data = payload.model_dump(exclude={"platform_number"})
        traj = ARGOTrajectory(float_id=float_obj.id, **data)
        self.db.add(traj)
        self.db.commit()
        self.db.refresh(traj)
        loaded = self.db.scalar(
            select(ARGOTrajectory)
            .options(joinedload(ARGOTrajectory.float))
            .where(ARGOTrajectory.id == traj.id)
        )
        return TrajectoryRead.model_validate(loaded)
