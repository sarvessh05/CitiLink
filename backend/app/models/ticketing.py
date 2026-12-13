import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, List, Optional
from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Index,
    Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geometry
from app.core.database import Base
from app.models.enums import (
    BoardingMethod,
    PassengerType,
    PaymentStatus,
    PinStatus,
    TicketStatus,
    TicketType,
)

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.transit import Bus, Route, Stop, TripRun


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    ticket_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        index=True,
        nullable=False
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="RESTRICT"),
        nullable=False
    )
    from_stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stops.id", ondelete="RESTRICT"),
        nullable=False
    )
    to_stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stops.id", ondelete="RESTRICT"),
        nullable=False
    )
    from_stop_sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    to_stop_sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    passenger_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    passenger_type: Mapped[PassengerType] = mapped_column(
        SAEnum(PassengerType, name="passenger_type_enum"),
        default=PassengerType.STANDARD,
        nullable=False
    )
    ticket_type: Mapped[TicketType] = mapped_column(
        SAEnum(TicketType, name="ticket_type_enum"),
        default=TicketType.DIGITAL,
        nullable=False
    )
    fare_amount: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )
    payment_status: Mapped[PaymentStatus] = mapped_column(
        SAEnum(PaymentStatus, name="payment_status_enum"),
        default=PaymentStatus.PENDING,
        nullable=False
    )
    payment_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    ticket_status: Mapped[TicketStatus] = mapped_column(
        SAEnum(TicketStatus, name="ticket_status_enum"),
        default=TicketStatus.BOOKED,
        nullable=False,
        index=True
    )
    allocated_pin: Mapped[Optional[str]] = mapped_column(
        String(4),
        nullable=True,
        index=True
    )
    is_senior_pool: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )
    bound_trip_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trip_runs.id", ondelete="SET NULL"),
        nullable=True
    )
    qr_code_hash: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
    valid_until: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    boarded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="tickets"
    )
    route: Mapped["Route"] = relationship(
        "Route",
        back_populates="tickets"
    )
    from_stop: Mapped["Stop"] = relationship(
        "Stop",
        foreign_keys=[from_stop_id]
    )
    to_stop: Mapped["Stop"] = relationship(
        "Stop",
        foreign_keys=[to_stop_id]
    )
    bound_trip_run: Mapped[Optional["TripRun"]] = relationship(
        "TripRun",
        back_populates="tickets"
    )
    pin_allocation: Mapped[Optional["PinAllocation"]] = relationship(
        "PinAllocation",
        back_populates="ticket",
        uselist=False,
        cascade="all, delete-orphan"
    )
    boarding_events: Mapped[List["BoardingEvent"]] = relationship(
        "BoardingEvent",
        back_populates="ticket"
    )


class PinAllocation(Base):
    __tablename__ = "pin_allocations"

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
    ticket_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tickets.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    pin: Mapped[str] = mapped_column(
        String(4),
        nullable=False,
        index=True
    )
    pool_type: Mapped[PassengerType] = mapped_column(
        SAEnum(PassengerType, name="passenger_type_enum"),
        nullable=False
    )
    status: Mapped[PinStatus] = mapped_column(
        SAEnum(PinStatus, name="pin_status_enum"),
        default=PinStatus.ACTIVE,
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
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    released_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    __table_args__ = (
        Index(
            "uq_active_route_pin",
            "route_id",
            "pin",
            unique=True,
            postgresql_where=(is_active == True),
            sqlite_where=(is_active == True),
        ),
    )

    # Relationships
    route: Mapped["Route"] = relationship(
        "Route",
        back_populates="pin_allocations"
    )
    ticket: Mapped["Ticket"] = relationship(
        "Ticket",
        back_populates="pin_allocation"
    )


class BoardingEvent(Base):
    __tablename__ = "boarding_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    client_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        unique=True,
        nullable=False,
        index=True
    )
    trip_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trip_runs.id", ondelete="CASCADE"),
        nullable=False
    )
    ticket_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=True
    )
    stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stops.id", ondelete="RESTRICT"),
        nullable=False
    )
    validation_method: Mapped[BoardingMethod] = mapped_column(
        SAEnum(BoardingMethod, name="boarding_method_enum"),
        nullable=False
    )
    passenger_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )
    device_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    trip_run: Mapped["TripRun"] = relationship(
        "TripRun",
        back_populates="boarding_events"
    )
    ticket: Mapped[Optional["Ticket"]] = relationship(
        "Ticket",
        back_populates="boarding_events"
    )
    stop: Mapped["Stop"] = relationship(
        "Stop"
    )


class BusGpsLog(Base):
    __tablename__ = "bus_gps_logs"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True
    )
    bus_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("buses.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    trip_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trip_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    location = Column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False
    )
    speed_kmh: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False
    )
    heading_deg: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        index=True
    )

    # Relationships
    bus: Mapped["Bus"] = relationship(
        "Bus",
        back_populates="gps_logs"
    )
    trip_run: Mapped[Optional["TripRun"]] = relationship(
        "TripRun",
        back_populates="gps_logs"
    )
