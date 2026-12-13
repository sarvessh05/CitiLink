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
from app.services.pin_allocator import pin_pool_manager


async def setup_conductor_corridor(db: AsyncSession):
    """Sets up a complete transit corridor with conductor profile for ETM testing."""
    # Route 12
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
        name="Ashok Stambh",
        code="ASH_02",
        coordinates=WKTElement("POINT(73.7850 20.0010)", srid=4326),
        is_active=True,
    )
    stop3 = Stop(
        id=uuid.uuid4(),
        name="Panchavati Karanja",
        code="PCV_03",
        coordinates=WKTElement("POINT(73.7910 20.0100)", srid=4326),
        is_active=True,
    )
    db.add_all([route, stop1, stop2, stop3])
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
        distance_from_origin_km=1.5,
        stage_fare_inr=12.00,
    )
    rs3 = RouteStop(
        id=uuid.uuid4(),
        route_id=route.id,
        stop_id=stop3.id,
        sequence_order=3,
        distance_from_origin_km=3.5,
        stage_fare_inr=15.00,
    )
    db.add_all([rs1, rs2, rs3])

    # Bus #101
    bus = Bus(
        id=uuid.uuid4(),
        registration_number="MH-15-GV-0101",
        fleet_number="Bus #101",
        seated_capacity=30,
        standing_capacity=15,
        is_electric=True,
        is_active=True,
    )
    db.add(bus)

    # Conductor User & Profile
    conductor_user = User(
        id=uuid.uuid4(),
        phone_number="+919876543299",
        full_name="Kisanrao Patil (Conductor)",
        role=UserRole.CONDUCTOR,
        password_hash=get_password_hash("pass123"),
        is_active=True,
    )
    conductor_profile = ConductorProfile(
        id=uuid.uuid4(),
        user_id=conductor_user.id,
        employee_id="EMP-1204",
        depot_name="Nashik CBS Depot",
        secure_pin_hash=get_password_hash("7788"),
        is_active=True,
    )
    db.add_all([conductor_user, conductor_profile])

    # Passenger User
    passenger = User(
        id=uuid.uuid4(),
        phone_number="+919876543111",
        full_name="Amit Deshmukh",
        role=UserRole.CITIZEN,
        password_hash=get_password_hash("pass123"),
        is_active=True,
    )
    db.add(passenger)

    await db.commit()

    token = create_access_token(
        subject=conductor_user.id,
        role=UserRole.CONDUCTOR,
    )
    auth_headers = {"Authorization": f"Bearer {token}"}

    return {
        "route": route,
        "stop1": stop1,
        "stop2": stop2,
        "stop3": stop3,
        "bus": bus,
        "conductor_user": conductor_user,
        "conductor_profile": conductor_profile,
        "passenger": passenger,
        "auth_headers": auth_headers,
    }


@pytest.mark.asyncio
async def test_conductor_setup_data_endpoint(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor ETM fetches initial setup data (buses, routes with stops, profile)."""
    data = await setup_conductor_corridor(db_session)
    headers = data["auth_headers"]

    resp = await client.get("/api/v1/conductor/setup-data", headers=headers)
    assert resp.status_code == 200
    res = resp.json()

    assert res["conductor_name"] == "Kisanrao Patil (Conductor)"
    assert res["employee_id"] == "EMP-1204"
    assert res["depot_name"] == "Nashik CBS Depot"
    assert len(res["buses"]) >= 1
    assert any(b["fleet_number"] == "Bus #101" for b in res["buses"])
    assert len(res["routes"]) >= 1
    route_match = next(r for r in res["routes"] if r["route_number"] == "Route 12")
    assert len(route_match["stops"]) == 3
    assert route_match["stops"][0]["name"] == "CBS Central Bus Stand"


@pytest.mark.asyncio
async def test_conductor_trip_start_endpoint(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor selects bus and route, starts trip run, receives active manifest count."""
    data = await setup_conductor_corridor(db_session)
    headers = data["auth_headers"]
    route = data["route"]
    bus = data["bus"]

    payload = {
        "bus_id": str(bus.id),
        "route_id": str(route.id),
        "direction": "UP",
    }
    resp = await client.post("/api/v1/conductor/trips/start", json=payload, headers=headers)
    assert resp.status_code == 200
    res = resp.json()

    assert res["route_number"] == "Route 12"
    assert res["bus_fleet"] == "Bus #101"
    assert res["direction"] == "UP"
    assert res["current_occupancy"] == 0
    assert res["total_capacity"] == 45
    assert "trip_run_id" in res


@pytest.mark.asyncio
async def test_conductor_route_manifest_download(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor ETM downloads active route corridor manifest for offline Room caching."""
    data = await setup_conductor_corridor(db_session)
    headers = data["auth_headers"]
    route = data["route"]
    stop1 = data["stop1"]
    stop3 = data["stop3"]
    passenger = data["passenger"]

    # Pre-populate a paid ticket with PIN '142'
    now = datetime.utcnow()
    ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-20261102-142",
        user_id=passenger.id,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop3.id,
        from_stop_sequence=1,
        to_stop_sequence=3,
        passenger_count=2,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=30.00,
        payment_status=PaymentStatus.PAID,
        payment_id="PAY_142",
        ticket_status=TicketStatus.PAID,
        allocated_pin="142",
        is_senior_pool=False,
        valid_until=now + timedelta(minutes=90),
        created_at=now,
    )
    db_session.add(ticket)
    await db_session.commit()

    resp = await client.get(f"/api/v1/conductor/routes/{route.id}/manifest", headers=headers)
    assert resp.status_code == 200
    res = resp.json()

    assert res["route_id"] == str(route.id)
    assert res["route_number"] == "Route 12"
    assert res["total_active_tickets"] >= 1
    t_match = next(t for t in res["tickets"] if t["ticket_id"] == str(ticket.id))
    assert t_match["allocated_pin"] == "142"
    assert t_match["passenger_name"] == "Amit Deshmukh"
    assert t_match["passenger_count"] == 2
    assert t_match["fare_amount"] == 30.00


@pytest.mark.asyncio
async def test_conductor_pin_boarding_success_and_occupancy(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor types PIN '142' on ETM, boards passengers, increments occupancy, recycles PIN."""
    data = await setup_conductor_corridor(db_session)
    headers = data["auth_headers"]
    route = data["route"]
    bus = data["bus"]
    stop1 = data["stop1"]
    stop3 = data["stop3"]
    passenger = data["passenger"]

    # Start Trip
    start_resp = await client.post(
        "/api/v1/conductor/trips/start",
        json={"bus_id": str(bus.id), "route_id": str(route.id), "direction": "UP"},
        headers=headers,
    )
    trip_run_id = start_resp.json()["trip_run_id"]

    # Create Ticket with PIN '142' and active PinAllocation
    now = datetime.utcnow()
    ticket_id = uuid.uuid4()
    ticket = Ticket(
        id=ticket_id,
        ticket_number="TK-20261102-142B",
        user_id=passenger.id,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop3.id,
        from_stop_sequence=1,
        to_stop_sequence=3,
        passenger_count=3,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=45.00,
        payment_status=PaymentStatus.PAID,
        payment_id="PAY_142B",
        ticket_status=TicketStatus.PAID,
        allocated_pin="142",
        is_senior_pool=False,
        valid_until=now + timedelta(minutes=90),
        created_at=now,
    )
    pin_alloc = PinAllocation(
        id=uuid.uuid4(),
        route_id=route.id,
        ticket_id=ticket.id,
        pin="142",
        pool_type="STANDARD",
        status="ACTIVE",
        is_active=True,
        created_at=now,
        expires_at=now + timedelta(minutes=90),
    )
    db_session.add_all([ticket, pin_alloc])
    await db_session.commit()

    # Board by typing PIN '142'
    board_payload = {
        "trip_run_id": trip_run_id,
        "pin": "142",
        "current_stop_id": str(stop1.id),
    }
    board_resp = await client.post("/api/v1/conductor/trips/board", json=board_payload, headers=headers)
    assert board_resp.status_code == 200
    res = board_resp.json()

    assert res["success"] is True
    assert res["passenger_name"] == "Amit Deshmukh"
    assert res["passenger_count"] == 3
    assert res["current_occupancy"] == 3
    assert res["audio_feedback"] == "BEEP_CONFIRM"

    # Verify ticket state in DB
    t_db = await db_session.get(Ticket, ticket_id)
    assert t_db.ticket_status == TicketStatus.BOARDED
    assert str(t_db.bound_trip_run_id) == trip_run_id

    # Verify PIN was released in allocation table
    pa_stmt = select(PinAllocation).where(PinAllocation.ticket_id == ticket_id)
    pa_res = await db_session.execute(pa_stmt)
    pa_db = pa_res.scalar_one_or_none()
    assert pa_db.is_active is False
    assert pa_db.status == "RELEASED"

    # Try boarding again -> should be rejected (already boarded)
    double_board_resp = await client.post("/api/v1/conductor/trips/board", json=board_payload, headers=headers)
    assert double_board_resp.status_code == 200
    d_res = double_board_resp.json()
    assert d_res["success"] is False
    assert "ALREADY been boarded" in d_res["message"]
    assert d_res["audio_feedback"] == "BEEP_WARNING"


@pytest.mark.asyncio
async def test_conductor_cash_ticket_issue(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor issues 2-tap cash ticket on ETM; updates occupancy and returns soundbox chime."""
    data = await setup_conductor_corridor(db_session)
    headers = data["auth_headers"]
    route = data["route"]
    bus = data["bus"]
    stop1 = data["stop1"]
    stop2 = data["stop2"]

    # Start Trip
    start_resp = await client.post(
        "/api/v1/conductor/trips/start",
        json={"bus_id": str(bus.id), "route_id": str(route.id), "direction": "UP"},
        headers=headers,
    )
    trip_run_id = start_resp.json()["trip_run_id"]

    cash_payload = {
        "trip_run_id": trip_run_id,
        "from_stop_id": str(stop1.id),
        "to_stop_id": str(stop2.id),
        "passenger_count": 2,
        "is_senior": False,
    }
    cash_resp = await client.post("/api/v1/conductor/tickets/cash", json=cash_payload, headers=headers)
    assert cash_resp.status_code == 200
    res = cash_resp.json()

    assert res["success"] is True
    assert res["passenger_count"] == 2
    assert res["fare_amount"] == 24.00  # 12.00 * 2
    assert res["current_occupancy"] == 2
    assert "रोख ₹24.00 प्राप्त" in res["soundbox_message"]
    assert res["ticket_number"].startswith("CSH-")


@pytest.mark.asyncio
async def test_conductor_offline_sync_idempotent(client: httpx.AsyncClient, db_session: AsyncSession):
    """ETM flushes offline queued boarding and cash events; deduplicates idempotently via client_event_id."""
    data = await setup_conductor_corridor(db_session)
    headers = data["auth_headers"]
    route = data["route"]
    bus = data["bus"]
    stop1 = data["stop1"]
    stop3 = data["stop3"]
    passenger = data["passenger"]

    # Start Trip
    start_resp = await client.post(
        "/api/v1/conductor/trips/start",
        json={"bus_id": str(bus.id), "route_id": str(route.id), "direction": "UP"},
        headers=headers,
    )
    trip_run_id = start_resp.json()["trip_run_id"]

    # Paid ticket for offline board
    now = datetime.utcnow()
    ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-OFFLINE-SYNC",
        user_id=passenger.id,
        route_id=route.id,
        from_stop_id=stop1.id,
        to_stop_id=stop3.id,
        from_stop_sequence=1,
        to_stop_sequence=3,
        passenger_count=1,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=15.00,
        payment_status=PaymentStatus.PAID,
        payment_id="PAY_OFF",
        ticket_status=TicketStatus.PAID,
        allocated_pin="215",
        is_senior_pool=False,
        valid_until=now + timedelta(minutes=90),
        created_at=now,
    )
    db_session.add(ticket)
    await db_session.commit()

    ev1_id = uuid.uuid4()
    ev2_id = uuid.uuid4()

    sync_payload = {
        "trip_run_id": trip_run_id,
        "events": [
            {
                "client_event_id": str(ev1_id),
                "event_type": "BOARD",
                "ticket_id": str(ticket.id),
                "pin": "215",
                "from_stop_id": str(stop1.id),
                "to_stop_id": str(stop3.id),
                "passenger_count": 1,
                "fare_amount": 15.00,
                "is_senior": False,
                "device_timestamp": now.isoformat(),
            },
            {
                "client_event_id": str(ev2_id),
                "event_type": "CASH_BOARD",
                "ticket_id": None,
                "pin": None,
                "from_stop_id": str(stop1.id),
                "to_stop_id": str(stop3.id),
                "passenger_count": 2,
                "fare_amount": 30.00,
                "is_senior": False,
                "device_timestamp": now.isoformat(),
            },
        ],
    }

    resp = await client.post("/api/v1/conductor/sync", json=sync_payload, headers=headers)
    assert resp.status_code == 200
    res = resp.json()
    assert res["synced_count"] == 2
    assert res["skipped_count"] == 0
    assert res["current_occupancy"] == 3  # 1 digital + 2 cash

    # Send exact same payload again -> Idempotent skip
    resp2 = await client.post("/api/v1/conductor/sync", json=sync_payload, headers=headers)
    assert resp2.status_code == 200
    res2 = resp2.json()
    assert res2["skipped_count"] == 2
    assert res2["synced_count"] == 0
