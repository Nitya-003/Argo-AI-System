"""Normalized SQLAlchemy 2.0 ORM models for ARGO oceanography & audit persistence."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base, TimestampMixin, utcnow

if TYPE_CHECKING:
    from backend.models.user import User

JSONVariant = JSON()


class DataCenter(TimestampMixin, Base):
    """Normalized ARGO data center / oceanographic agency lookup table."""

    __tablename__ = "data_centers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    repository_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    floats: Mapped[List["ARGOFloat"]] = relationship(back_populates="data_center_rel")


class ARGOFloat(TimestampMixin, Base):
    """ARGO autonomous profiling float metadata."""

    __tablename__ = "argo_floats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    data_center_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("data_centers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    wmo_platform_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    pi_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    institution: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    profiler_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    ocean: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Indian Ocean",
        server_default=text("'Indian Ocean'"),
    )

    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    juld: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    juld_qc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    position_qc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    positioning_system: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    file_name: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="Active",
        server_default=text("'Active'"),
    )
    additional_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONVariant, nullable=True)

    data_center_rel: Mapped[Optional["DataCenter"]] = relationship(back_populates="floats")
    cycles: Mapped[List["ARGOCycle"]] = relationship(
        back_populates="float",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    trajectories: Mapped[List["ARGOTrajectory"]] = relationship(
        back_populates="float",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def data_center(self) -> Optional[str]:
        """Return the linked data center code."""
        return self.data_center_rel.code if self.data_center_rel else None

    __table_args__ = (
        CheckConstraint("latitude IS NULL OR (latitude >= -90 AND latitude <= 90)", name="valid_float_lat"),
        CheckConstraint("longitude IS NULL OR (longitude >= -180 AND longitude <= 180)", name="valid_float_lon"),
        CheckConstraint(
            "status IN ('Active', 'Inactive', 'Maintenance', 'Retired')",
            name="valid_float_status",
        ),
        Index("idx_argo_floats_lat_lon", "latitude", "longitude"),
        Index("idx_argo_floats_ocean_status", "ocean", "status"),
    )


class IngestionJob(TimestampMixin, Base):
    """Persistent audit log of NetCDF file ingestion runs."""

    __tablename__ = "ingestion_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    platform_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    cycles_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    profiles_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    trajectories_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="completed",
        server_default=text("'completed'"),
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped[Optional["User"]] = relationship(back_populates="ingestion_jobs")
    cycles: Mapped[List["ARGOCycle"]] = relationship(back_populates="ingestion_job")

    __table_args__ = (
        CheckConstraint("status IN ('processing', 'completed', 'failed')", name="valid_ingestion_status"),
    )


class ARGOCycle(TimestampMixin, Base):
    """Normalized ARGO float measurement cycle header."""

    __tablename__ = "argo_cycles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    float_id: Mapped[int] = mapped_column(
        ForeignKey("argo_floats.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ingestion_job_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("ingestion_jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False)
    direction: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="A",
        server_default=text("'A'"),
    )
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=func.now(),
        nullable=False,
    )
    data_mode: Mapped[str] = mapped_column(
        String(4),
        nullable=False,
        default="R",
        server_default=text("'R'"),
    )

    float: Mapped["ARGOFloat"] = relationship(back_populates="cycles")
    ingestion_job: Mapped[Optional["IngestionJob"]] = relationship(back_populates="cycles")
    profiles: Mapped[List["ARGOProfile"]] = relationship(
        back_populates="cycle",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        UniqueConstraint("float_id", "cycle_number", "direction", name="uq_argo_cycles_float_cycle_dir"),
        CheckConstraint("cycle_number >= 0", name="non_negative_cycle"),
        CheckConstraint("direction IN ('A', 'D')", name="valid_cycle_direction"),
        CheckConstraint("data_mode IN ('R', 'A', 'D')", name="valid_data_mode"),
        Index("idx_argo_cycles_measured_at", "measured_at"),
        Index("idx_argo_cycles_float_cycle", "float_id", "cycle_number"),
    )


class ARGOProfile(TimestampMixin, Base):
    """Normalized depth-level measurement belonging to an ARGO cycle."""

    __tablename__ = "argo_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cycle_id: Mapped[int] = mapped_column(
        ForeignKey("argo_cycles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))

    pressure: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pressure_qc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temperature_qc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    salinity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    salinity_qc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # BGC parameters
    doxy: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    chla: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    bbp700: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    nitrate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ph_in_situ_total: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    additional_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONVariant, nullable=True)

    cycle: Mapped["ARGOCycle"] = relationship(back_populates="profiles")

    @property
    def platform_number(self) -> Optional[str]:
        """Return the parent float platform number."""
        return self.cycle.float.platform_number if self.cycle and self.cycle.float else None

    @property
    def cycle_number(self) -> int:
        """Return the parent cycle number."""
        return self.cycle.cycle_number if self.cycle else 0

    @property
    def direction(self) -> str:
        """Return the parent cycle direction."""
        return self.cycle.direction if self.cycle else "A"

    @property
    def measured_at(self) -> datetime:
        """Return the parent cycle measurement timestamp."""
        return self.cycle.measured_at if self.cycle else self.created_at

    __table_args__ = (
        UniqueConstraint("cycle_id", "level", name="uq_argo_profiles_cycle_level"),
        CheckConstraint("level >= 0", name="non_negative_level"),
        CheckConstraint("pressure IS NULL OR (pressure >= 0 AND pressure <= 12000)", name="valid_pressure"),
        CheckConstraint(
            "temperature IS NULL OR (temperature >= -5 AND temperature <= 45)",
            name="valid_temperature",
        ),
        CheckConstraint("salinity IS NULL OR (salinity >= 0 AND salinity <= 50)", name="valid_salinity"),
        Index("idx_argo_profiles_pressure", "pressure"),
        Index("idx_argo_profiles_cycle_pressure", "cycle_id", "pressure"),
    )


class ARGOTrajectory(TimestampMixin, Base):
    """Historical geospatial track point for an ARGO float."""

    __tablename__ = "argo_trajectories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    float_id: Mapped[int] = mapped_column(
        ForeignKey("argo_floats.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    juld: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    position_qc: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    trajectory_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONVariant, nullable=True)

    float: Mapped["ARGOFloat"] = relationship(back_populates="trajectories")

    @property
    def platform_number(self) -> Optional[str]:
        """Return the parent float platform number."""
        return self.float.platform_number if self.float else None

    __table_args__ = (
        UniqueConstraint("float_id", "cycle_number", "juld", name="uq_argo_traj_float_cycle_juld"),
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="valid_traj_lat"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="valid_traj_lon"),
        Index("idx_argo_trajectories_float_juld", "float_id", "juld"),
    )


class QueryLog(Base):
    """Persistent audit log of natural-language queries executed against ARGO data."""

    __tablename__ = "query_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    user_query: Mapped[str] = mapped_column(Text, nullable=False)
    generated_sql: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    response_summary: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONVariant, nullable=True)
    execution_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default=text("0"))
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    user: Mapped[Optional["User"]] = relationship(back_populates="query_logs")
