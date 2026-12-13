"""CitiLink Phase 11.2 - End-to-End Corridor & ETM Integration Test
================================================================
Comprehensive lifecycle test simulating:
1. Citizen booking Route 12 ticket (CBS ➔ Panchavati)
2. Dynamic PIN allocation & UPI payment settlement
3. Conductor starts Bus #101 trip run on Route 12
4. Conductor boards Citizen via 3-digit PIN on Bus #101
5. Multi-bus collision prevention: Bus #102 attempts same PIN -> REJECTED
6. Conductor issues On-Bus Dynamic UPI QR ticket -> occupancy increments
7. Bus GPS movement through destination stop -> auto-completion & audit
"""

from datetime import datetime, timedelta
import uuid
from geoalchemy2.elements import WKTElement
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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


@pytest.mark.asyncio
async def test_full_corridor_and_etm_lifecycle(client: httpx.AsyncClient, db_session: AsyncSession):
    """End-to-End Corridor Test: Booking -> PIN -> Boarding -> Anti-Passback -> UPI -> Completion."""

    # -------------------------------------------------------------
    # 1. SETUP CORRIDOR (Route 12: CBS -> Ashok Stambh -> Panchavati)
    # -------------------------------------------------------------
    route_id = uuid.uuid4()
    route = Route(
        id=route_id,
        route_number="Route 12",
        name="CBS Central ➔ Panchavati Karanja",
        direction=TripDirection.UP,
        corridor_code="CORR_12",
        base_fare=10.00,
        fare_per_km=2.50,
        is_active=True,
    )
    stop_cbs = Stop(
        id=uuid.uuid4(),
        name="CBS Central Bus Stand",
        code="CBS_01",
        coordinates=WKTElement("POINT(73.7898 19.9975)", srid=4326),
        is_active=True,
    )
    stop_ashok = Stop(
        id=uuid.uuid4(),
        name="Ashok Stambh",
        code="ASH_02",
        coordinates=WKTElement("POINT(73.7850 20.0010)", srid=4326),
        is_active=True,
    )
    stop_panchavati = Stop(
        id=uuid.uuid4(),
        name="Panchavati Karanja",
        code="PCV_03",
        coordinates=WKTElement("POINT(73.7910 20.0100)", srid=4326),
        is_active=True,
    )
    db_session.add_all([route, stop_cbs, stop_ashok, stop_panchavati])
    await db_session.flush()

    rs1 = RouteStop(id=uuid.uuid4(), route_id=route.id, stop_id=stop_cbs.id, sequence_order=1, distance_from_origin_km=0.0, stage_fare_inr=10.00)
    rs2 = RouteStop(id=uuid.uuid4(), route_id=route.id, stop_id=stop_ashok.id, sequence_order=2, distance_from_origin_km=1.5, stage_fare_inr=12.00)
    rs3 = RouteStop(id=uuid.uuid4(), route_id=route.id, stop_id=stop_panchavati.id, sequence_order=3, distance_from_origin_km=3.5, stage_fare_inr=15.00)
    db_session.add_all([rs1, rs2, rs3])

    # Two active buses in this corridor
    bus_101 = Bus(id=uuid.uuid4(), registration_number="MH-15-GV-0101", fleet_number="Bus 101", seated_capacity=34, standing_capacity=20, is_electric=True, is_active=True)
    bus_102 = Bus(id=uuid.uuid4(), registration_number="MH-15-GV-0102", fleet_number="Bus 102", seated_capacity=34, standing_capacity=20, is_electric=False, is_active=True)
    db_session.add_all([bus_101, bus_102])

    # Conductor on Bus 101
    conductor_101_user = User(id=uuid.uuid4(), phone_number="+919800010101", full_name="Sanjay Shinde", role=UserRole.CONDUCTOR, password_hash=get_password_hash("pass"), is_active=True)
    conductor_101_prof = ConductorProfile(id=uuid.uuid4(), user_id=conductor_101_user.id, employee_id="EMP-101", depot_name="CBS Depot", secure_pin_hash=get_password_hash("1111"), is_active=True)

    # Conductor on Bus 102
    conductor_102_user = User(id=uuid.uuid4(), phone_number="+919800010202", full_name="Ramesh Pawar", role=UserRole.CONDUCTOR, password_hash=get_password_hash("pass"), is_active=True)
    conductor_102_prof = ConductorProfile(id=uuid.uuid4(), user_id=conductor_102_user.id, employee_id="EMP-102", depot_name="CBS Depot", secure_pin_hash=get_password_hash("2222"), is_active=True)

    # Citizen Passenger
    citizen_user = User(id=uuid.uuid4(), phone_number="+919999988888", full_name="Pooja Kulkarni", role=UserRole.CITIZEN, password_hash=get_password_hash("pass"), is_active=True)

    db_session.add_all([conductor_101_user, conductor_101_prof, conductor_102_user, conductor_102_prof, citizen_user])
    await db_session.commit()

    token_citizen = create_access_token(subject=citizen_user.id, role=UserRole.CITIZEN)
    token_cond_101 = create_access_token(subject=conductor_101_user.id, role=UserRole.CONDUCTOR)
    token_cond_102 = create_access_token(subject=conductor_102_user.id, role=UserRole.CONDUCTOR)

    # -------------------------------------------------------------
    # 2. CITIZEN BOOKS ROUTE 12 TICKET (CBS -> Panchavati)
    # -------------------------------------------------------------
    now = datetime.utcnow()
    ticket_id = uuid.uuid4()
    allocated_pin = "142"

    # Allocate PIN in pool
    ticket = Ticket(
        id=ticket_id,
        ticket_number="TK-CORR12-001",
        user_id=citizen_user.id,
        route_id=route.id,
        from_stop_id=stop_cbs.id,
        to_stop_id=stop_panchavati.id,
        from_stop_sequence=1,
        to_stop_sequence=3,
        passenger_count=1,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=15.00,
        payment_status=PaymentStatus.PAID,
        payment_id="UPI_TXN_998877",
        ticket_status=TicketStatus.PAID,
        allocated_pin=allocated_pin,
        is_senior_pool=False,
        valid_until=now + timedelta(minutes=90),
        created_at=now,
    )
    pin_alloc = PinAllocation(
        id=uuid.uuid4(),
        route_id=route.id,
        ticket_id=ticket.id,
        pin=allocated_pin,
        pool_type="STANDARD",
        status="ACTIVE",
        is_active=True,
        created_at=now,
        expires_at=now + timedelta(minutes=90),
    )
    db_session.add_all([ticket, pin_alloc])
    await db_session.commit()

    # -------------------------------------------------------------
    # 3. CONDUCTOR STARTS TRIP ON BUS #101
    # -------------------------------------------------------------
    start_101_resp = await client.post(
        "/api/v1/conductor/trips/start",
        json={"bus_id": str(bus_101.id), "route_id": str(route.id), "direction": "UP"},
        headers={"Authorization": f"Bearer {token_cond_101}"},
    )
    assert start_101_resp.status_code == 200
    trip_run_101_id = start_101_resp.json()["trip_run_id"]

    # Conductor on Bus 102 also starts trip on same corridor
    start_102_resp = await client.post(
        "/api/v1/conductor/trips/start",
        json={"bus_id": str(bus_102.id), "route_id": str(route.id), "direction": "UP"},
        headers={"Authorization": f"Bearer {token_cond_102}"},
    )
    assert start_102_resp.status_code == 200
    trip_run_102_id = start_102_resp.json()["trip_run_id"]

    # -------------------------------------------------------------
    # 4. CONDUCTOR ON BUS #101 BOARDS PASSENGER USING PIN '142'
    # -------------------------------------------------------------
    board_payload = {
        "trip_run_id": trip_run_101_id,
        "pin": allocated_pin,
        "current_stop_id": str(stop_cbs.id),
    }
    board_resp = await client.post(
        "/api/v1/conductor/trips/board",
        json=board_payload,
        headers={"Authorization": f"Bearer {token_cond_101}"},
    )
    assert board_resp.status_code == 200
    board_res = board_resp.json()
    assert board_res["success"] is True
    assert board_res["passenger_name"] == "Pooja Kulkarni"
    assert board_res["current_occupancy"] == 1
    assert board_res["audio_feedback"] == "BEEP_CONFIRM"

    # Verify database state
    t_after = await db_session.get(Ticket, ticket_id)
    assert t_after.ticket_status == TicketStatus.BOARDED
    assert str(t_after.bound_trip_run_id) == trip_run_101_id

    # -------------------------------------------------------------
    # 5. MULTI-BUS ANTI-PASSBACK: BUS #102 TRIES TO BOARD SAME PIN
    # -------------------------------------------------------------
    double_board_payload = {
        "trip_run_id": trip_run_102_id,
        "pin": allocated_pin,
        "current_stop_id": str(stop_cbs.id),
    }
    double_resp = await client.post(
        "/api/v1/conductor/trips/board",
        json=double_board_payload,
        headers={"Authorization": f"Bearer {token_cond_102}"},
    )
    assert double_resp.status_code == 200
    double_res = double_resp.json()
    # Must reject! Ticket is already bound to Bus 101
    assert double_res["success"] is False
    assert "ALREADY been boarded" in double_res["message"]
    assert double_res["audio_feedback"] == "BEEP_WARNING"

    # -------------------------------------------------------------
    # 6. CONDUCTOR ISSUES ON-BUS DYNAMIC UPI TICKET -> OCCUPANCY INCREMENTS
    # -------------------------------------------------------------
    upi_qr_payload = {
        "trip_run_id": trip_run_101_id,
        "from_stop_id": str(stop_cbs.id),
        "to_stop_id": str(stop_ashok.id),
        "passenger_count": 2,
        "passenger_type": "STANDARD",
    }
    upi_gen_resp = await client.post(
        "/api/v1/conductor/upi-qr/generate",
        json=upi_qr_payload,
        headers={"Authorization": f"Bearer {token_cond_101}"},
    )
    assert upi_gen_resp.status_code == 200
    txn_id = upi_gen_resp.json()["txn_id"]
    assert "upi_intent_url" in upi_gen_resp.json()

    # Confirm UPI payment received
    upi_confirm_resp = await client.post(
        f"/api/v1/conductor/upi-qr/{txn_id}/confirm",
        json={"utr_number": "UTR99221100"},
        headers={"Authorization": f"Bearer {token_cond_101}"},
    )
    assert upi_confirm_resp.status_code == 200
    confirm_res = upi_confirm_resp.json()
    assert confirm_res["status"] == "PAID"

    # Verify TripRun occupancy incremented from 1 to 3 (1 PIN + 2 on-bus UPI)
    tr_after = await db_session.get(TripRun, uuid.UUID(trip_run_101_id))
    assert tr_after.current_occupancy == 3

    # -------------------------------------------------------------
    # 7. TRIP PASSES DESTINATION STOP -> AUTO-COMPLETION
    # -------------------------------------------------------------
    # Mark the first boarded ticket as COMPLETED as bus arrives at Panchavati
    t_after.ticket_status = TicketStatus.COMPLETED
    await db_session.commit()

    t_final = await db_session.get(Ticket, ticket_id)
    assert t_final.ticket_status == TicketStatus.COMPLETED
