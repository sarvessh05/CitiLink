import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Numeric,
    String,
    Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.enums import PassStatus, PassType, SosStatus

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.transit import Bus, Route, Stop, TripRun


class TransitPass(Base):
    __tablename__ = "transit_passes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    pass_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        index=True,
        nullable=False
    )
    pass_type: Mapped[PassType] = mapped_column(
        SAEnum(PassType, name="pass_type_enum"),
        default=PassType.STUDENT_CONCESSION,
        nullable=False
    )
    institution_name: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True
    )
    status: Mapped[PassStatus] = mapped_column(
        SAEnum(PassStatus, name="pass_status_enum"),
        default=PassStatus.PENDING,
        nullable=False,
        index=True
    )
    valid_from: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    valid_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    price_paid: Mapped[Optional[float]] = mapped_column(
        Numeric(10, 2),
        nullable=True
    )
    student_id_url: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    bonafide_url: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    rejection_reason: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="passes"
    )


class EmergencySosAlert(Base):
    __tablename__ = "emergency_sos_alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    trip_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("trip_runs.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    bus_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("buses.id", ondelete="SET NULL"),
        nullable=True
    )
    latitude: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )
    longitude: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )
    status: Mapped[SosStatus] = mapped_column(
        SAEnum(SosStatus, name="sos_status_enum"),
        default=SosStatus.TRIGGERED,
        nullable=False,
        index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship(
        "User"
    )
    trip_run: Mapped[Optional["TripRun"]] = relationship(
        "TripRun"
    )
    bus: Mapped[Optional["Bus"]] = relationship(
        "Bus"
    )


class FavoriteRoute(Base):
    __tablename__ = "favorite_routes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("routes.id", ondelete="CASCADE"),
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
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="favorite_routes"
    )
    route: Mapped["Route"] = relationship(
        "Route"
    )
    from_stop: Mapped["Stop"] = relationship(
        "Stop",
        foreign_keys=[from_stop_id]
    )
    to_stop: Mapped["Stop"] = relationship(
        "Stop",
        foreign_keys=[to_stop_id]
    )
