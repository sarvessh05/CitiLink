from datetime import datetime, timedelta
import secrets
import uuid
from geoalchemy2.elements import WKTElement
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models.enums import (
    BoardingMethod,
    PassengerType,
    PaymentStatus,
    TicketStatus,
    TicketType,
    TripDirection,
    TripStatus,
    UserRole,
)
from app.models.ticketing import BoardingEvent, PinAllocation, Ticket
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.models.user import ConductorProfile, User
from app.services.cache_service import cache_service
from app.services.fare_service import (
    InvalidStopSequenceError,
    StopNotFoundError,
    fare_service,
)
from app.services.pin_allocator import pin_pool_manager
from app.services.qr_service import ExpiredQRError, InvalidQRError, qr_service


async def setup_route_and_stops(db: AsyncSession):
    """Helper to populate Route 12 corridor and stops for testing."""
    route = Route(
        id=uuid.uuid4(),
        route_number="Route 12",
        name="CBS ➔ Panchavati ➔ Nimani",
        direction=TripDirection.UP,
        corridor_code="CORRIDOR_12",
        base_fare=10.00,
        fare_per_km=2.50,
        is_active=True,
    )
    stop1 = Stop(
        id=uuid.uuid4(),
        name="CBS Central Bus Stand",
        code="CBS_01",
        coordinates=WKTElement("POINT(73.7898 19.9975)", srid=4326),
        is_active=True,
    )
    stop2 = Stop(
        id=uuid.uuid4(),
        name="Canada Corner",
        code="CND_02",
        coordinates=WKTElement("POINT(73.7780 20.0020)", srid=4326),
        is_active=True,
    )
    stop6 = Stop(
        id=uuid.uuid4(),
        name="Panchavati Karanja",
        code="PCV_06",
        coordinates=WKTElement("POINT(73.7910 20.0100)", srid=4326),
        is_active=True,
    )
    db.add_all([route, stop1, stop2, stop6])
    await db.flush()

    rs1 = RouteStop(
        id=uuid.uuid4(),
        route_id=route.id,
        stop_id=stop1.id,
        sequence_order=1,
        distance_from_origin_km=0.0,
        stage_fare_inr=10.00,
    )
    rs2 = RouteStop(
        id=uuid.uuid4(),
        route_id=route.id,
        stop_id=stop2.id,
        sequence_order=2,
        distance_from_origin_km=0.8,
        stage_fare_inr=10.00,
    )
    rs6 = RouteStop(
        id=uuid.uuid4(),
        route_id=route.id,
        stop_id=stop6.id,
        sequence_order=6,
        distance_from_origin_km=4.1,
        stage_fare_inr=20.00,
    )
    db.add_all([rs1, rs2, rs6])

    bus = Bus(
        id=uuid.uuid4(),
        registration_number="MH-15-EG-1204",
        fleet_number="CL-1204",
        seated_capacity=40,
        standing_capacity=20,
        is_active=True,
    )
    db.add(bus)
    await db.flush()

    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=1,
        current_occupancy=5,
        started_at=datetime.utcnow(),
    )
    db.add(trip_run)
    await db.commit()

    return {
        "route": route,
        "stop1": stop1,
        "stop2": stop2,
        "stop6": stop6,
        "bus": bus,
        "trip_run": trip_run,
    }


# =========================================================================
# 1. FARE SERVICE UNIT TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_fare_service_standard_and_multiplier(db_session: AsyncSession):
    """Test standard stage fare calculation and passenger count multiplier."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    # 1 passenger from CBS (seq 1) to Panchavati (seq 6) -> ₹20.00
    fare_1 = await fare_service.calculate_fare(
        db=db_session,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop6.id,
        passenger_count=1,
        is_senior=False,
    )
    assert fare_1.final_fare == 20.00
    assert fare_1.stages_count == 5
    assert fare_1.distance_km == 4.1
    assert fare_1.discount_amount == 0.00

    # 3 passengers -> ₹60.00
    fare_3 = await fare_service.calculate_fare(
        db=db_session,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop6.id,
        passenger_count=3,
        is_senior=False,
    )
    assert fare_3.subtotal == 60.00
    assert fare_3.final_fare == 60.00


@pytest.mark.asyncio
async def test_fare_service_senior_concession(db_session: AsyncSession):
    """Test 50% concession discount for verified senior citizens."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    fare_senior = await fare_service.calculate_fare(
        db=db_session,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop6.id,
        passenger_count=2,
        is_senior=True,
    )
    # Subtotal = 2 * 20.00 = 40.00; Discount (50%) = 20.00; Final = 20.00
    assert fare_senior.subtotal == 40.00
    assert fare_senior.discount_amount == 20.00
    assert fare_senior.final_fare == 20.00
    assert fare_senior.is_senior is True


@pytest.mark.asyncio
async def test_fare_service_error_conditions(db_session: AsyncSession):
    """Test validation errors: invalid sequence, same stop, and missing stop."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    # Same stop
    with pytest.raises(InvalidStopSequenceError):
        await fare_service.calculate_fare(
            db=db_session,
            route_id=route.id,
            from_stop_id=stop1.id,
            to_stop_id=stop1.id,
        )

    # Reverse sequence (Panchavati seq 6 -> CBS seq 1 on UP direction)
    with pytest.raises(InvalidStopSequenceError):
        await fare_service.calculate_fare(
            db=db_session,
            route_id=route.id,
            from_stop_id=stop6.id,
            to_stop_id=stop1.id,
        )

    # Missing stop ID
    with pytest.raises(StopNotFoundError):
        await fare_service.calculate_fare(
            db=db_session,
            route_id=route.id,
            from_stop_id=uuid.uuid4(),
            to_stop_id=stop6.id,
        )


# =========================================================================
# 2. QR SERVICE UNIT TESTS
# =========================================================================

def test_qr_service_generate_and_verify():
    """Verify cryptographic HMAC signature and anti-screenshot visual badge."""
    ticket_id = uuid.uuid4()
    route_id = uuid.uuid4()
    ticket_number = "TKT-20261031-A1B2"
    pin = "142"
    valid_until = datetime.utcnow() + timedelta(minutes=90)

    qr_res = qr_service.generate_ticket_qr(
        ticket_id=ticket_id,
        route_id=route_id,
        ticket_number=ticket_number,
        pin=pin,
        passenger_count=2,
        valid_until=valid_until,
        is_senior=False,
    )

    qr_payload = qr_res["qr_payload"]
    badge_hash = qr_res["qr_code_hash"]

    assert len(badge_hash) == 16
    assert "." in qr_payload

    # Verify legitimate QR
    decoded = qr_service.verify_ticket_qr(qr_payload)
    assert decoded["tid"] == str(ticket_id)
    assert decoded["pin"] == "142"
    assert decoded["cnt"] == 2

    # Tampered QR should fail
    tampered = qr_payload[:-4] + "ABCD"
    with pytest.raises(InvalidQRError):
        qr_service.verify_ticket_qr(tampered)

    # Expired QR should raise ExpiredQRError
    expired_time = datetime.utcnow() - timedelta(minutes=5)
    expired_res = qr_service.generate_ticket_qr(
        ticket_id=ticket_id,
        route_id=route_id,
        ticket_number=ticket_number,
        pin=pin,
        passenger_count=1,
        valid_until=expired_time,
    )
    with pytest.raises(ExpiredQRError):
        qr_service.verify_ticket_qr(expired_res["qr_payload"])


# =========================================================================
# 3. CITIZEN TICKET BOOKING & PAYMENT REST API TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_citizen_ticket_booking_success(client: httpx.AsyncClient, db_session: AsyncSession):
    """Citizen books ticket: allocates 3-digit corridor PIN in BOOKED status."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    citizen = User(
        id=uuid.uuid4(),
        phone_number="+919822099901",
        full_name="Pranav Joshi",
        role=UserRole.CITIZEN,
        is_senior_citizen=False,
        senior_kyc_verified=False,
        is_active=True,
    )
    db_session.add(citizen)
    await db_session.commit()

    token = create_access_token(subject=str(citizen.id), role=citizen.role.value)

    response = await client.post(
        f"{settings.API_V1_STR}/tickets/book",
        json={
            "route_id": str(route.id),
            "from_stop_id": str(stop1.id),
            "to_stop_id": str(stop6.id),
            "passenger_count": 2,
            "is_senior_citizen": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    res_data = response.json()
    assert res_data["ticket_status"] == TicketStatus.BOOKED.value
    assert res_data["payment_status"] == PaymentStatus.PENDING.value
    assert res_data["fare_amount"] == 40.00
    assert res_data["passenger_count"] == 2
    assert len(res_data["allocated_pin"]) == 3
    assert res_data["allocated_pin"].isdigit()
    assert 100 <= int(res_data["allocated_pin"]) <= 999
    assert res_data["razorpay_order_id"].startswith("order_")


@pytest.mark.asyncio
async def test_citizen_booking_senior_kyc_enforcement(client: httpx.AsyncClient, db_session: AsyncSession):
    """Enforces that senior concession requires verified Senior KYC on the profile."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    # 1. Unverified citizen attempts senior concession -> 400 Bad Request
    unverified_user = User(
        id=uuid.uuid4(),
        phone_number="+919822099902",
        full_name="Unverified Citizen",
        role=UserRole.CITIZEN,
        is_senior_citizen=False,
        senior_kyc_verified=False,
        is_active=True,
    )
    db_session.add(unverified_user)
    await db_session.commit()

    token_unverified = create_access_token(subject=str(unverified_user.id), role=unverified_user.role.value)
    resp_fail = await client.post(
        f"{settings.API_V1_STR}/tickets/book",
        json={
            "route_id": str(route.id),
            "from_stop_id": str(stop1.id),
            "to_stop_id": str(stop6.id),
            "passenger_count": 1,
            "is_senior_citizen": True,
        },
        headers={"Authorization": f"Bearer {token_unverified}"},
    )
    assert resp_fail.status_code == 400
    assert "Senior citizen concession requires verified Senior KYC" in resp_fail.json()["detail"]

    # 2. Verified senior citizen books -> 2-digit PIN & 50% discount
    senior_user = User(
        id=uuid.uuid4(),
        phone_number="+919822099903",
        full_name="Aaji Kulkarni",
        role=UserRole.CITIZEN,
        is_senior_citizen=True,
        senior_kyc_verified=True,
        is_active=True,
    )
    db_session.add(senior_user)
    await db_session.commit()

    token_senior = create_access_token(subject=str(senior_user.id), role=senior_user.role.value)
    resp_success = await client.post(
        f"{settings.API_V1_STR}/tickets/book",
        json={
            "route_id": str(route.id),
            "from_stop_id": str(stop1.id),
            "to_stop_id": str(stop6.id),
            "passenger_count": 1,
            "is_senior_citizen": True,
        },
        headers={"Authorization": f"Bearer {token_senior}"},
    )
    assert resp_success.status_code == 201
    s_data = resp_success.json()
    assert s_data["fare_amount"] == 10.00  # 50% of ₹20
    assert s_data["is_senior_pool"] is True
    assert len(s_data["allocated_pin"]) == 2  # 2-digit senior pool
    assert 10 <= int(s_data["allocated_pin"]) <= 99


@pytest.mark.asyncio
async def test_citizen_online_payment_verification(client: httpx.AsyncClient, db_session: AsyncSession):
    """Payment verification transitions ticket to PAID and activates 90-min validity window."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    citizen = User(
        id=uuid.uuid4(),
        phone_number="+919822099904",
        full_name="Rohit Sharma",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add(citizen)
    await db_session.commit()
    token = create_access_token(subject=str(citizen.id), role=citizen.role.value)

    # 1. Book ticket
    book_resp = await client.post(
        f"{settings.API_V1_STR}/tickets/book",
        json={
            "route_id": str(route.id),
            "from_stop_id": str(stop1.id),
            "to_stop_id": str(stop6.id),
            "passenger_count": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_resp.status_code == 201
    ticket_id = book_resp.json()["ticket_id"]
    order_id = book_resp.json()["razorpay_order_id"]

    # 2. Verify payment with valid signature
    payment_id = "pay_mock_123456789"
    verify_resp = await client.post(
        f"{settings.API_V1_STR}/tickets/verify-payment",
        json={
            "ticket_id": ticket_id,
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": "test_signature",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert verify_resp.status_code == 200
    v_data = verify_resp.json()
    assert v_data["success"] is True
    assert v_data["ticket_status"] == TicketStatus.PAID.value
    assert v_data["payment_status"] == PaymentStatus.PAID.value
    assert v_data["payment_id"] == payment_id
    assert "qr_payload" in v_data
    assert "qr_code_hash" in v_data
    assert len(v_data["qr_code_hash"]) == 16

    # Verify decrypted QR payload
    decoded = qr_service.verify_ticket_qr(v_data["qr_payload"])
    assert decoded["tid"] == ticket_id
    assert decoded["tno"] == v_data["ticket_number"]


# =========================================================================
# 4. ACTIVE TICKETS & TRAVEL HISTORY TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_active_tickets_and_stale_recycling(client: httpx.AsyncClient, db_session: AsyncSession):
    """GET /api/v1/tickets/active returns active tickets and auto-recycles expired ones."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    citizen = User(
        id=uuid.uuid4(),
        phone_number="+919822099905",
        full_name="Meera Patwardhan",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add(citizen)
    await db_session.commit()
    token = create_access_token(subject=str(citizen.id), role=citizen.role.value)

    # 1. Book an active ticket
    book_resp = await client.post(
        f"{settings.API_V1_STR}/tickets/book",
        json={
            "route_id": str(route.id),
            "from_stop_id": str(stop1.id),
            "to_stop_id": str(stop6.id),
            "passenger_count": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_resp.status_code == 201

    # 2. Add an already-expired unboarded ticket directly to DB
    expired_ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TKT-EXPIRED-TEST",
        user_id=citizen.id,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop6.id,
        from_stop_sequence=1,
        to_stop_sequence=6,
        passenger_count=1,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=20.00,
        payment_status=PaymentStatus.PENDING,
        ticket_status=TicketStatus.BOOKED,
        allocated_pin="888",
        is_senior_pool=False,
        created_at=datetime.utcnow() - timedelta(hours=2),
        valid_until=datetime.utcnow() - timedelta(hours=1),
    )
    db_session.add(expired_ticket)
    # Add active allocation for this expired ticket to verify PIN recycling
    db_session.add(
        PinAllocation(
            id=uuid.uuid4(),
            route_id=route.id,
            ticket_id=expired_ticket.id,
            pin="888",
            pool_type=PassengerType.STANDARD,
            is_active=True,
            created_at=datetime.utcnow() - timedelta(hours=2),
            expires_at=datetime.utcnow() - timedelta(hours=1),
        )
    )
    await db_session.commit()

    # 3. Call active tickets endpoint
    active_resp = await client.get(
        f"{settings.API_V1_STR}/tickets/active",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert active_resp.status_code == 200
    active_tickets = active_resp.json()

    # The expired ticket should NOT be in active list (only the fresh one)
    assert len(active_tickets) == 1
    assert active_tickets[0]["ticket_number"] != "TKT-EXPIRED-TEST"
    assert active_tickets[0]["remaining_seconds"] > 0

    # Verify expired ticket transitioned to EXPIRED and PIN was freed in DB
    re_stmt = select(Ticket).where(Ticket.id == expired_ticket.id)
    re_res = await db_session.execute(re_stmt)
    refreshed_expired = re_res.scalar_one()
    assert refreshed_expired.ticket_status == TicketStatus.EXPIRED

    alloc_stmt = select(PinAllocation).where(PinAllocation.ticket_id == expired_ticket.id)
    alloc_res = await db_session.execute(alloc_stmt)
    alloc = alloc_res.scalar_one()
    assert alloc.is_active is False


@pytest.mark.asyncio
async def test_ticket_history_and_detail_isolation(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test ticket history pagination and cross-user data isolation."""
    data = await setup_route_and_stops(db_session)
    route = data["route"]
    stop1 = data["stop1"]
    stop6 = data["stop6"]

    user_a = User(
        id=uuid.uuid4(),
        phone_number="+919822099911",
        full_name="User Alpha",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    user_b = User(
        id=uuid.uuid4(),
        phone_number="+919822099922",
        full_name="User Beta",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add_all([user_a, user_b])
    await db_session.commit()

    token_a = create_access_token(subject=str(user_a.id), role=user_a.role.value)
    token_b = create_access_token(subject=str(user_b.id), role=user_b.role.value)

    # Create completed past ticket for User A
    tkt_completed = Ticket(
        id=uuid.uuid4(),
        ticket_number="TKT-HIST-001",
        user_id=user_a.id,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop6.id,
        from_stop_sequence=1,
        to_stop_sequence=6,
        passenger_count=1,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=20.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.COMPLETED,
        created_at=datetime.utcnow() - timedelta(days=1),
        valid_until=datetime.utcnow() - timedelta(days=1) + timedelta(minutes=90),
        boarded_at=datetime.utcnow() - timedelta(days=1) + timedelta(minutes=10),
        completed_at=datetime.utcnow() - timedelta(days=1) + timedelta(minutes=40),
    )
    db_session.add(tkt_completed)
    await db_session.commit()

    # 1. User A checks history
    hist_resp = await client.get(
        f"{settings.API_V1_STR}/tickets/history",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert hist_resp.status_code == 200
    hist_data = hist_resp.json()
    assert hist_data["total"] >= 1
    assert hist_data["tickets"][0]["ticket_number"] == "TKT-HIST-001"

    # 2. User A fetches own ticket details -> 200 OK
    detail_resp = await client.get(
        f"{settings.API_V1_STR}/tickets/{tkt_completed.id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["ticket_number"] == "TKT-HIST-001"

    # 3. User B tries to fetch User A's ticket -> 403 Forbidden
    cross_resp = await client.get(
        f"{settings.API_V1_STR}/tickets/{tkt_completed.id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert cross_resp.status_code == 403
    assert "Access denied" in cross_resp.json()["detail"]


# =========================================================================
# 5. CONDUCTOR ETM DYNAMIC ON-BUS UPI QR TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_conductor_dynamic_upi_qr_flow(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor ETM generates dynamic on-bus UPI QR, polls status, confirms payment, issues BOARDED ticket, and increments occupancy."""
    data = await setup_route_and_stops(db_session)
    stop1 = data["stop1"]
    stop6 = data["stop6"]
    trip_run = data["trip_run"]
    initial_occupancy = trip_run.current_occupancy

    conductor = User(
        id=uuid.uuid4(),
        phone_number="+919822088801",
        full_name="Babanrao Shinde (Conductor)",
        role=UserRole.CONDUCTOR,
        is_active=True,
    )
    profile = ConductorProfile(
        id=uuid.uuid4(),
        user_id=conductor.id,
        employee_id="EMP-1204",
        depot_name="Panchavati Depot",
        secure_pin_hash=get_password_hash("1234"),
        is_active=True,
    )
    db_session.add_all([conductor, profile])
    await db_session.commit()

    token = create_access_token(subject=str(conductor.id), role=conductor.role.value)

    # 1. Conductor generates dynamic UPI QR on ETM for 2 passengers
    gen_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/upi-qr/generate",
        json={
            "trip_run_id": str(trip_run.id),
            "from_stop_id": str(stop1.id),
            "to_stop_id": str(stop6.id),
            "passenger_count": 2,
            "is_senior": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert gen_resp.status_code == 200
    gen_data = gen_resp.json()
    txn_id = gen_data["txn_id"]
    fare_amount = gen_data["fare_amount"]

    assert txn_id.startswith("TXN_")
    assert fare_amount == 40.00
    assert gen_data["upi_intent_url"].startswith("upi://pay?")
    assert "am=40.00" in gen_data["upi_intent_url"]
    assert f"tr={txn_id}" in gen_data["upi_intent_url"]

    # 2. Poll status while passenger has not yet paid -> PENDING
    poll_1 = await client.get(
        f"{settings.API_V1_STR}/conductor/upi-qr/{txn_id}/status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert poll_1.status_code == 200
    assert poll_1.json()["status"] == "PENDING"
    assert poll_1.json()["ticket_id"] is None

    # 3. Simulate payment confirmation (passenger scanned QR via Google Pay)
    confirm_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/upi-qr/{txn_id}/confirm",
        json={"payment_reference": "UTR_UPI_99887766"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert confirm_resp.status_code == 200
    conf_data = confirm_resp.json()
    assert conf_data["status"] == "PAID"
    assert conf_data["ticket_id"] is not None
    assert conf_data["ticket_number"].startswith("ETM-")
    assert conf_data["current_occupancy"] == initial_occupancy + 2
    assert "CitiLink" in conf_data["soundbox_message"]

    # 4. Verify Ticket in DB is in BOARDED status with BoardingEvent created
    tkt_stmt = select(Ticket).where(Ticket.id == uuid.UUID(conf_data["ticket_id"]))
    tkt_res = await db_session.execute(tkt_stmt)
    issued_ticket = tkt_res.scalar_one()

    assert issued_ticket.ticket_status == TicketStatus.BOARDED
    assert issued_ticket.payment_status == PaymentStatus.PAID
    assert issued_ticket.bound_trip_run_id == trip_run.id
    assert issued_ticket.passenger_count == 2
    assert issued_ticket.boarded_at is not None

    # Verify BoardingEvent record
    event_stmt = select(BoardingEvent).where(BoardingEvent.ticket_id == issued_ticket.id)
    event_res = await db_session.execute(event_stmt)
    event = event_res.scalar_one()

    assert event.trip_run_id == trip_run.id
    assert event.passenger_count == 2
    assert event.validation_method == BoardingMethod.QR_SCAN

    # 5. Subsequent polling returns PAID immediately
    poll_2 = await client.get(
        f"{settings.API_V1_STR}/conductor/upi-qr/{txn_id}/status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert poll_2.status_code == 200
    assert poll_2.json()["status"] == "PAID"
    assert poll_2.json()["ticket_id"] == conf_data["ticket_id"]
