"""Create CitiLink transit, ticketing, pass, and SOS schema

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-10-31 10:40:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
import geoalchemy2

# revision identifiers, used by Alembic.
revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enable Required Extensions
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')
    op.execute('CREATE EXTENSION IF NOT EXISTS postgis;')

    # 2. Create Enums
    user_role_enum = sa.Enum("CITIZEN", "CONDUCTOR", "ADMIN", "SUPER_ADMIN", name="user_role_enum")
    passenger_type_enum = sa.Enum("STANDARD", "SENIOR", name="passenger_type_enum")
    ticket_type_enum = sa.Enum("DIGITAL", "CASH", name="ticket_type_enum")
    payment_status_enum = sa.Enum("PENDING", "PAID", "REFUNDED", "FAILED", name="payment_status_enum")
    ticket_status_enum = sa.Enum("BOOKED", "PAID", "BOARDED", "COMPLETED", "CANCELLED", "EXPIRED", "NO_SHOW", name="ticket_status_enum")
    pin_status_enum = sa.Enum("RESERVED", "ACTIVE", "RELEASED", name="pin_status_enum")
    trip_status_enum = sa.Enum("SCHEDULED", "RUNNING", "PAUSED", "COMPLETED", "CANCELLED", name="trip_status_enum")
    trip_direction_enum = sa.Enum("UP", "DOWN", name="trip_direction_enum")
    boarding_method_enum = sa.Enum("TRAVEL_PIN", "QR_SCAN", "MANUAL_LOOKUP", "CASH_ISSUE", name="boarding_method_enum")
    pass_type_enum = sa.Enum("STUDENT_CONCESSION", "MONTHLY_COMMUTER", name="pass_type_enum")
    pass_status_enum = sa.Enum("PENDING", "APPROVED", "ACTIVE", "EXPIRED", "REJECTED", name="pass_status_enum")
    sos_status_enum = sa.Enum("TRIGGERED", "ACKNOWLEDGED", "RESOLVED", name="sos_status_enum")

    # 3. Create Users & Conductor Profiles
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("phone_number", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("full_name", sa.String(100), nullable=False),
        sa.Column("role", user_role_enum, server_default="CITIZEN", nullable=False),
        sa.Column("is_senior_citizen", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("senior_kyc_verified", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "conductor_profiles",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("employee_id", sa.String(50), unique=True, index=True, nullable=False),
        sa.Column("depot_name", sa.String(100), nullable=False),
        sa.Column("secure_pin_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 4. Create Transit Network Tables (Stops, Routes, RouteStops, Buses, TripRuns)
    op.create_table(
        "stops",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("name", sa.String(100), index=True, nullable=False),
        sa.Column("name_local", sa.String(100), nullable=True),
        sa.Column("code", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("coordinates", geoalchemy2.Geometry(geometry_type="POINT", srid=4326), nullable=False),
        sa.Column("terminal_name", sa.String(100), nullable=True),
        sa.Column("stand_label", sa.String(50), nullable=True),
        sa.Column("geofence_radius_meters", sa.Integer(), server_default="35", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.execute("CREATE INDEX IF NOT EXISTS idx_stops_coordinates ON stops USING GIST (coordinates);")

    op.create_table(
        "routes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("route_number", sa.String(20), index=True, nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("direction", trip_direction_enum, server_default="UP", nullable=False),
        sa.Column("corridor_code", sa.String(50), index=True, nullable=True),
        sa.Column("polyline", geoalchemy2.Geometry(geometry_type="LINESTRING", srid=4326), nullable=True),
        sa.Column("base_fare", sa.Numeric(10, 2), server_default="10.00", nullable=False),
        sa.Column("fare_per_km", sa.Numeric(10, 2), server_default="2.50", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("route_number", "direction", name="uq_route_number_direction"),
    )

    op.create_table(
        "route_stops",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("route_id", UUID(as_uuid=True), sa.ForeignKey("routes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("stop_id", UUID(as_uuid=True), sa.ForeignKey("stops.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sequence_order", sa.Integer(), nullable=False),
        sa.Column("distance_from_origin_km", sa.Numeric(6, 2), server_default="0.00", nullable=False),
        sa.Column("stage_fare_inr", sa.Numeric(10, 2), nullable=False),
        sa.UniqueConstraint("route_id", "sequence_order", name="uq_route_stop_sequence"),
        sa.UniqueConstraint("route_id", "stop_id", name="uq_route_stop"),
    )

    op.create_table(
        "buses",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("registration_number", sa.String(20), unique=True, index=True, nullable=False),
        sa.Column("fleet_number", sa.String(20), index=True, nullable=False),
        sa.Column("model", sa.String(50), nullable=True),
        sa.Column("seated_capacity", sa.Integer(), server_default="40", nullable=False),
        sa.Column("standing_capacity", sa.Integer(), server_default="20", nullable=False),
        sa.Column("is_electric", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("gps_imei", sa.String(50), unique=True, index=True, nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "trip_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("route_id", UUID(as_uuid=True), sa.ForeignKey("routes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("bus_id", UUID(as_uuid=True), sa.ForeignKey("buses.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("conductor_id", UUID(as_uuid=True), sa.ForeignKey("conductor_profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("direction", trip_direction_enum, server_default="UP", nullable=False),
        sa.Column("status", trip_status_enum, server_default="SCHEDULED", nullable=False),
        sa.Column("current_stop_sequence", sa.Integer(), server_default="1", nullable=False),
        sa.Column("current_occupancy", sa.Integer(), server_default="0", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    # 5. Create Tickets & PIN Allocations
    op.create_table(
        "tickets",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("ticket_number", sa.String(30), unique=True, index=True, nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("route_id", UUID(as_uuid=True), sa.ForeignKey("routes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("from_stop_id", UUID(as_uuid=True), sa.ForeignKey("stops.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("to_stop_id", UUID(as_uuid=True), sa.ForeignKey("stops.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("from_stop_sequence", sa.Integer(), nullable=False),
        sa.Column("to_stop_sequence", sa.Integer(), nullable=False),
        sa.Column("passenger_count", sa.Integer(), server_default="1", nullable=False),
        sa.Column("passenger_type", passenger_type_enum, server_default="STANDARD", nullable=False),
        sa.Column("ticket_type", ticket_type_enum, server_default="DIGITAL", nullable=False),
        sa.Column("fare_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("payment_status", payment_status_enum, server_default="PENDING", nullable=False),
        sa.Column("payment_id", sa.String(100), nullable=True),
        sa.Column("ticket_status", ticket_status_enum, server_default="BOOKED", index=True, nullable=False),
        sa.Column("allocated_pin", sa.String(4), index=True, nullable=True),
        sa.Column("is_senior_pool", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("bound_trip_run_id", UUID(as_uuid=True), sa.ForeignKey("trip_runs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("qr_code_hash", sa.String(255), unique=True, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("boarded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "pin_allocations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("route_id", UUID(as_uuid=True), sa.ForeignKey("routes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ticket_id", UUID(as_uuid=True), sa.ForeignKey("tickets.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("pin", sa.String(4), index=True, nullable=False),
        sa.Column("pool_type", passenger_type_enum, nullable=False),
        sa.Column("status", pin_status_enum, server_default="ACTIVE", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("route_id", "pin", "status", name="uq_active_route_pin"),
    )
    op.create_index("ix_pin_allocations_lookup", "pin_allocations", ["route_id", "pin", "is_active"])

    # 6. Create Boarding Audit & GPS Telemetry Tables
    op.create_table(
        "boarding_events",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("client_event_id", UUID(as_uuid=True), unique=True, index=True, nullable=False),
        sa.Column("trip_run_id", UUID(as_uuid=True), sa.ForeignKey("trip_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ticket_id", UUID(as_uuid=True), sa.ForeignKey("tickets.id", ondelete="CASCADE"), nullable=True),
        sa.Column("stop_id", UUID(as_uuid=True), sa.ForeignKey("stops.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("validation_method", boarding_method_enum, nullable=False),
        sa.Column("passenger_count", sa.Integer(), server_default="1", nullable=False),
        sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )

    op.create_table(
        "bus_gps_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("bus_id", UUID(as_uuid=True), sa.ForeignKey("buses.id", ondelete="CASCADE"), index=True, nullable=False),
        sa.Column("trip_run_id", UUID(as_uuid=True), sa.ForeignKey("trip_runs.id", ondelete="SET NULL"), index=True, nullable=True),
        sa.Column("location", geoalchemy2.Geometry(geometry_type="POINT", srid=4326), nullable=False),
        sa.Column("speed_kmh", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("heading_deg", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), index=True, nullable=False),
    )
    op.execute("CREATE INDEX IF NOT EXISTS idx_bus_gps_logs_location ON bus_gps_logs USING GIST (location);")

    # 7. Create Passes, SOS & Favorite Route Tables
    op.create_table(
        "transit_passes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False),
        sa.Column("pass_number", sa.String(30), unique=True, index=True, nullable=False),
        sa.Column("pass_type", pass_type_enum, server_default="STUDENT_CONCESSION", nullable=False),
        sa.Column("institution_name", sa.String(150), nullable=True),
        sa.Column("status", pass_status_enum, server_default="PENDING", index=True, nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("price_paid", sa.Numeric(10, 2), nullable=True),
        sa.Column("student_id_url", sa.String(255), nullable=True),
        sa.Column("bonafide_url", sa.String(255), nullable=True),
        sa.Column("rejection_reason", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "emergency_sos_alerts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True),
        sa.Column("trip_run_id", UUID(as_uuid=True), sa.ForeignKey("trip_runs.id", ondelete="SET NULL"), index=True, nullable=True),
        sa.Column("bus_id", UUID(as_uuid=True), sa.ForeignKey("buses.id", ondelete="SET NULL"), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("status", sos_status_enum, server_default="TRIGGERED", index=True, nullable=False),
        sa.Column("notes", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "favorite_routes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("route_id", UUID(as_uuid=True), sa.ForeignKey("routes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_stop_id", UUID(as_uuid=True), sa.ForeignKey("stops.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("to_stop_id", UUID(as_uuid=True), sa.ForeignKey("stops.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("favorite_routes")
    op.drop_table("emergency_sos_alerts")
    op.drop_table("transit_passes")
    op.drop_table("bus_gps_logs")
    op.drop_table("boarding_events")
    op.drop_table("pin_allocations")
    op.drop_table("tickets")
    op.drop_table("trip_runs")
    op.drop_table("buses")
    op.drop_table("route_stops")
    op.drop_table("routes")
    op.drop_table("stops")
    op.drop_table("conductor_profiles")
    op.drop_table("users")

    # Drop Enums
    op.execute("DROP TYPE IF EXISTS sos_status_enum;")
    op.execute("DROP TYPE IF EXISTS pass_status_enum;")
    op.execute("DROP TYPE IF EXISTS pass_type_enum;")
    op.execute("DROP TYPE IF EXISTS boarding_method_enum;")
    op.execute("DROP TYPE IF EXISTS trip_direction_enum;")
    op.execute("DROP TYPE IF EXISTS trip_status_enum;")
    op.execute("DROP TYPE IF EXISTS pin_status_enum;")
    op.execute("DROP TYPE IF EXISTS ticket_status_enum;")
    op.execute("DROP TYPE IF EXISTS payment_status_enum;")
    op.execute("DROP TYPE IF EXISTS ticket_type_enum;")
    op.execute("DROP TYPE IF EXISTS passenger_type_enum;")
    op.execute("DROP TYPE IF EXISTS user_role_enum;")
