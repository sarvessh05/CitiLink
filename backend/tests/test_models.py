import uuid
from datetime import datetime, timedelta
from app.models.enums import (
    BoardingMethod,
    PassengerType,
    PassStatus,
    PassType,
    PaymentStatus,
    PinStatus,
    SosStatus,
    TicketStatus,
    TicketType,
    TripDirection,
    TripStatus,
    UserRole,
)
from app.models.user import ConductorProfile, User
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.models.ticketing import BoardingEvent, BusGpsLog, PinAllocation, Ticket
from app.models.pass_and_sos import EmergencySosAlert, FavoriteRoute, TransitPass


def test_user_and_conductor_profile_instantiation():
    user = User(
        phone_number="+919876543210",
        full_name="Rajesh Patil",
        role=UserRole.CONDUCTOR,
        is_senior_citizen=False,
        senior_kyc_verified=False,
        is_active=True,
    )
    assert user.phone_number == "+919876543210"
    assert user.role == UserRole.CONDUCTOR
    assert user.is_senior_citizen is False
    assert user.senior_kyc_verified is False
    assert user.is_active is True

    profile = ConductorProfile(
        user_id=uuid.uuid4(),
        employee_id="EMP-1204",
        depot_name="CBS Central Depot",
        secure_pin_hash="mock_hashed_pin",
        is_active=True,
    )
    assert profile.employee_id == "EMP-1204"
    assert profile.depot_name == "CBS Central Depot"
    assert profile.is_active is True


def test_transit_models_instantiation():
    bus = Bus(
        registration_number="MH-15-GV-0101",
        fleet_number="Bus #101",
        seated_capacity=40,
        standing_capacity=20,
        is_electric=True,
    )
    assert bus.registration_number == "MH-15-GV-0101"
    assert bus.fleet_number == "Bus #101"
    assert bus.seated_capacity == 40
    assert bus.standing_capacity == 20
    assert bus.total_capacity == 60
    assert bus.is_electric is True

    route = Route(
        route_number="Route 12",
        name="CBS ➔ Panchavati Express",
        direction=TripDirection.UP,
        corridor_code="CORRIDOR_12",
        base_fare=10.00,
        fare_per_km=2.50,
    )
    assert route.route_number == "Route 12"
    assert route.direction == TripDirection.UP

    trip_run = TripRun(
        route_id=uuid.uuid4(),
        bus_id=uuid.uuid4(),
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=1,
        current_occupancy=0,
    )
    assert trip_run.status == TripStatus.RUNNING
    assert trip_run.current_occupancy == 0


def test_ticket_and_pin_allocation_instantiation():
    route_id = uuid.uuid4()
    ticket_id = uuid.uuid4()
    from_stop_id = uuid.uuid4()
    to_stop_id = uuid.uuid4()
    now = datetime.utcnow()
    valid_until = now + timedelta(minutes=90)

    ticket = Ticket(
        id=ticket_id,
        ticket_number="TCK-20261031-142A",
        route_id=route_id,
        from_stop_id=from_stop_id,
        to_stop_id=to_stop_id,
        from_stop_sequence=1,
        to_stop_sequence=5,
        passenger_count=2,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=40.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.PAID,
        allocated_pin="142",
        is_senior_pool=False,
        valid_until=valid_until,
    )
    assert ticket.ticket_number == "TCK-20261031-142A"
    assert ticket.allocated_pin == "142"
    assert ticket.passenger_count == 2
    assert ticket.fare_amount == 40.00
    assert ticket.ticket_status == TicketStatus.PAID

    allocation = PinAllocation(
        route_id=route_id,
        ticket_id=ticket_id,
        pin="142",
        pool_type=PassengerType.STANDARD,
        status=PinStatus.ACTIVE,
        is_active=True,
        expires_at=valid_until,
    )
    assert allocation.pin == "142"
    assert allocation.status == PinStatus.ACTIVE
    assert allocation.is_active is True

    event = BoardingEvent(
        client_event_id=uuid.uuid4(),
        trip_run_id=uuid.uuid4(),
        ticket_id=ticket_id,
        stop_id=from_stop_id,
        validation_method=BoardingMethod.TRAVEL_PIN,
        passenger_count=2,
        device_timestamp=now,
    )
    assert event.validation_method == BoardingMethod.TRAVEL_PIN
    assert event.passenger_count == 2


def test_pass_sos_and_favorite_models():
    user_id = uuid.uuid4()
    transit_pass = TransitPass(
        user_id=user_id,
        pass_number="PASS-STUDENT-2026-0042",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="K.T.H.M. College, Nashik",
        status=PassStatus.PENDING,
        student_id_url="media/passes/id_123.jpg",
        bonafide_url="media/passes/bonafide_123.pdf",
    )
    assert transit_pass.pass_number == "PASS-STUDENT-2026-0042"
    assert transit_pass.pass_type == PassType.STUDENT_CONCESSION
    assert transit_pass.status == PassStatus.PENDING
    assert transit_pass.institution_name == "K.T.H.M. College, Nashik"

    sos = EmergencySosAlert(
        user_id=user_id,
        latitude=20.0058,
        longitude=73.7898,
        status=SosStatus.TRIGGERED,
        notes="Medical emergency near Ashok Stambh",
    )
    assert sos.latitude == 20.0058
    assert sos.status == SosStatus.TRIGGERED
    assert sos.notes == "Medical emergency near Ashok Stambh"

    fav = FavoriteRoute(
        user_id=user_id,
        name="Home ➔ College",
        route_id=uuid.uuid4(),
        from_stop_id=uuid.uuid4(),
        to_stop_id=uuid.uuid4(),
    )
    assert fav.name == "Home ➔ College"

