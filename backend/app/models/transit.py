import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, List, Optional
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geometry
from app.core.database import Base
from app.models.enums import TripDirection, TripStatus

if TYPE_CHECKING:
    from app.models.user import ConductorProfile
    from app.models.ticketing import Ticket, PinAllocation, BoardingEvent, BusGpsLog


class Stop(Base):
    __tablename__ = "stops"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True
    )
    name_local: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False
    )
    coordinates = Column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False
    )
    terminal_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    stand_label: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    geofence_radius_meters: Mapped[int] = mapped_column(
        Integer,
        default=35,
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    route_stops: Mapped[List["RouteStop"]] = relationship(
        "RouteStop",
        back_populates="stop",
        cascade="all, delete-orphan"
    )


class Route(Base):
    __tablename__ = "routes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    route_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )
    direction: Mapped[TripDirection] = mapped_column(
        SAEnum(TripDirection, name="trip_direction_enum"),
        default=TripDirection.UP,
        nullable=False
    )
    corridor_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True
    )
    polyline = Column(
        Geometry(geometry_type="LINESTRING", srid=4326),
        nullable=True
    )
    base_fare: Mapped[float] = mapped_column(
        Numeric(10, 2),
        default=10.00,
        nullable=False
    )
    fare_per_km: Mapped[float] = mapped_column(
        Numeric(10, 2),
        default=2.50,
        nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("route_number", "direction", name="uq_route_number_direction"),
    )

    # Relationships
    route_stops: Mapped[List["RouteStop"]] = relationship(
        "RouteStop",
        back_populates="route",
        cascade="all, delete-orphan",
        order_by="RouteStop.sequence_order"
    )
    trip_runs: Mapped[List["TripRun"]] = relationship(
        "TripRun",
        back_populates="route"
    )
    tickets: Mapped[List["Ticket"]] = relationship(
        "Ticket",
        back_populates="route"
    )
    pin_allocations: Mapped[List["PinAllocation"]] = relationship(
        "PinAllocation",
        back_populates="route"
    )


class RouteStop(Base):
    __tablename__ = "route_stops"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="CASCADE"),
        nullable=False
    )
    stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stops.id", ondelete="RESTRICT"),
        nullable=False
    )
    sequence_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    distance_from_origin_km: Mapped[float] = mapped_column(
        Numeric(6, 2),
        default=0.00,
        nullable=False
    )
    stage_fare_inr: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("route_id", "sequence_order", name="uq_route_stop_sequence"),
        UniqueConstraint("route_id", "stop_id", name="uq_route_stop"),
    )

    # Relationships
    route: Mapped["Route"] = relationship(
        "Route",
        back_populates="route_stops"
    )
    stop: Mapped["Stop"] = relationship(
        "Stop",
        back_populates="route_stops"
    )


class Bus(Base):
    __tablename__ = "buses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    registration_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True,
        nullable=False
    )
    fleet_number: Mapped[str] = mapped_column(
        String(20),
        index=True,
        nullable=False
    )
    model: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    seated_capacity: Mapped[int] = mapped_column(
        Integer,
        default=40,
        nullable=False
    )
    standing_capacity: Mapped[int] = mapped_column(
        Integer,
        default=20,
        nullable=False
    )
    is_electric: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    gps_imei: Mapped[Optional[str]] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=True
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    @property
    def total_capacity(self) -> int:
        return self.seated_capacity + self.standing_capacity

    # Relationships
    trip_runs: Mapped[List["TripRun"]] = relationship(
        "TripRun",
        back_populates="bus"
    )
    gps_logs: Mapped[List["BusGpsLog"]] = relationship(
        "BusGpsLog",
        back_populates="bus"
    )


class TripRun(Base):
    __tablename__ = "trip_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="RESTRICT"),
        nullable=False
    )
    bus_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("buses.id", ondelete="RESTRICT"),
        nullable=False
    )
    conductor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conductor_profiles.id", ondelete="SET NULL"),
        nullable=True
    )
    direction: Mapped[TripDirection] = mapped_column(
        SAEnum(TripDirection, name="trip_direction_enum"),
        default=TripDirection.UP,
        nullable=False
    )
    status: Mapped[TripStatus] = mapped_column(
        SAEnum(TripStatus, name="trip_status_enum"),
        default=TripStatus.SCHEDULED,
        nullable=False
    )
    current_stop_sequence: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    current_occupancy: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    route: Mapped["Route"] = relationship(
        "Route",
        back_populates="trip_runs"
    )
    bus: Mapped["Bus"] = relationship(
        "Bus",
        back_populates="trip_runs"
    )
    conductor: Mapped[Optional["ConductorProfile"]] = relationship(
        "ConductorProfile",
        back_populates="trip_runs"
    )
    tickets: Mapped[List["Ticket"]] = relationship(
        "Ticket",
        back_populates="bound_trip_run"
    )
    boarding_events: Mapped[List["BoardingEvent"]] = relationship(
        "BoardingEvent",
        back_populates="trip_run"
    )
    gps_logs: Mapped[List["BusGpsLog"]] = relationship(
        "BusGpsLog",
        back_populates="trip_run"
    )
