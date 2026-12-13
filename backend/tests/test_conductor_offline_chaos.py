"""CitiLink Phase 11.3 - Conductor ETM Offline Chaos Test
======================================================
Simulates severe real-world network degradation & cellular blackout:
1. Conductor enters a rural / tunnel blackout zone (e.g., Anjaneri Hills) for 20 minutes.
2. ETM continues operating completely offline:
   - Issues 20 offline Cash tickets locally (with client-side timestamps & UUIDs)
   - Validates 15 offline Digital PIN tickets locally against cached manifest
3. Network connectivity is restored -> ETM batches all 35 offline events to `/conductor/sync`.
4. Chaos Test 1 (Data Reconciliation): 100% of tickets and boardings persist without error.
5. Chaos Test 2 (Network Flap / Duplicate Resend): Network drops during acknowledgment;
   ETM resends the exact same 35-event payload -> Verified 100% idempotent deduplication via
   `client_event_id` (0 duplicates inserted, 35 skipped).
6. Chaos Test 3 (Fiscal Audit): Exact cash collected equals the sum of offline cash tickets,
   no shrinkage or ghost balances in vault reconciliation.
"""

from datetime import datetime, timedelta
import secrets
import uuid
from geoalchemy2.elements import WKTElement
import httpx
import pytest
from sqlalchemy import func, select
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


@pytest.mark.asyncio
async def test_conductor_etm_offline_chaos_reconciliation(client: httpx.AsyncClient, db_session: AsyncSession):
    """Chaos test: 20-min cellular blackout, 20 cash + 15 digital validations, duplicate sync retry."""

    # -------------------------------------------------------------
    # 1. SETUP ROUTE 166 (CBS ➔ Trimbakeshwar / Anjaneri Ghat)
    # -------------------------------------------------------------
    route = Route(
        id=uuid.uuid4(),
        route_number="Route 166",
        name="CBS ➔ Anjaneri ➔ Trimbakeshwar",
        direction=TripDirection.UP,
        corridor_code="CORR_166",
        base_fare=15.00,
        fare_per_km=2.00,
        is_active=True,
    )
    stop_origin = Stop(
        id=uuid.uuid4(),
        name="Takkar Bazaar Hub",
        code="TKR_01",
        coordinates=WKTElement("POINT(73.7845 19.9975)", srid=4326),
        is_active=True,
    )
    stop_ghat = Stop(
        id=uuid.uuid4(),
        name="Anjaneri Ghat Point",
        code="ANJ_02",
        coordinates=WKTElement("POINT(73.5820 19.9540)", srid=4326),
        is_active=True,
    )
    stop_dest = Stop(
        id=uuid.uuid4(),
        name="Trimbakeshwar Stand",
        code="TRB_03",
        coordinates=WKTElement("POINT(73.5310 19.9340)", srid=4326),
        is_active=True,
    )
    db_session.add_all([route, stop_origin, stop_ghat, stop_dest])
    await db_session.flush()

    rs1 = RouteStop(id=uuid.uuid4(), route_id=route.id, stop_id=stop_origin.id, sequence_order=1, distance_from_origin_km=0.0, stage_fare_inr=15.00)
    rs2 = RouteStop(id=uuid.uuid4(), route_id=route.id, stop_id=stop_ghat.id, sequence_order=2, distance_from_origin_km=18.0, stage_fare_inr=35.00)
    rs3 = RouteStop(id=uuid.uuid4(), route_id=route.id, stop_id=stop_dest.id, sequence_order=3, distance_from_origin_km=28.0, stage_fare_inr=50.00)
    db_session.add_all([rs1, rs2, rs3])

    bus = Bus(id=uuid.uuid4(), registration_number="MH-15-EF-2201", fleet_number="Bus 201", seated_capacity=45, standing_capacity=25, is_electric=False, is_active=True)
    conductor_user = User(id=uuid.uuid4(), phone_number="+919811223344", full_name="Vitthalrao Khare", role=UserRole.CONDUCTOR, password_hash=get_password_hash("pass"), is_active=True)
    conductor_prof = ConductorProfile(id=uuid.uuid4(), user_id=conductor_user.id, employee_id="EMP-201", depot_name="Takkar Bazaar", secure_pin_hash=get_password_hash("9999"), is_active=True)
    db_session.add_all([bus, conductor_user, conductor_prof])

    # -------------------------------------------------------------
    # 2. PRE-CREATE 15 DIGITAL TICKETS WITH KNOWN PINS IN DB (before entering blackout)
    # -------------------------------------------------------------
    digital_tickets = []
    base_time = datetime.utcnow()
    for i in range(15):
        pin_num = f"{100 + i}"
        t = Ticket(
            id=uuid.uuid4(),
            ticket_number=f"TK-DIG-{100 + i}",
            user_id=conductor_user.id,
            route_id=route.id,
            from_stop_id=stop_origin.id,
            to_stop_id=stop_dest.id,
            from_stop_sequence=1,
            to_stop_sequence=3,
            passenger_count=1,
            passenger_type=PassengerType.STANDARD,
            ticket_type=TicketType.DIGITAL,
            fare_amount=50.00,
            payment_status=PaymentStatus.PAID,
            payment_id=f"PAY_DIG_{i}",
            ticket_status=TicketStatus.PAID,
            allocated_pin=pin_num,
            is_senior_pool=False,
            valid_until=base_time + timedelta(hours=2),
            created_at=base_time,
        )
        p_alloc = PinAllocation(
            id=uuid.uuid4(),
            route_id=route.id,
            ticket_id=t.id,
            pin=pin_num,
            pool_type="STANDARD",
            status="ACTIVE",
            is_active=True,
            created_at=base_time,
            expires_at=base_time + timedelta(hours=2),
        )
        digital_tickets.append((t, p_alloc))
        db_session.add_all([t, p_alloc])

    await db_session.commit()

    token = create_access_token(subject=conductor_user.id, role=UserRole.CONDUCTOR)
    headers = {"Authorization": f"Bearer {token}"}

    # Start Trip Run online before blackout
    start_resp = await client.post(
        "/api/v1/conductor/trips/start",
        json={"bus_id": str(bus.id), "route_id": str(route.id), "direction": "UP"},
        headers=headers,
    )
    assert start_resp.status_code == 200
    trip_run_id = start_resp.json()["trip_run_id"]

    # -------------------------------------------------------------
    # 3. 20-MINUTE CELLULAR BLACKOUT SIMULATION
    #    (Conductor generates events purely locally on SQLite/Room DB)
    # -------------------------------------------------------------
    offline_events = []
    expected_total_cash = 0.0
    expected_total_passengers = 0

    # 15 Digital PIN Boardings validated offline
    for i in range(15):
        t, _ = digital_tickets[i]
        event_time = base_time + timedelta(minutes=1 + i)
        offline_events.append({
            "client_event_id": str(uuid.uuid4()),
            "event_type": "BOARD",
            "ticket_id": str(t.id),
            "pin": t.allocated_pin,
            "from_stop_id": str(stop_origin.id),
            "to_stop_id": str(stop_dest.id),
            "passenger_count": 1,
            "fare_amount": 50.00,
            "is_senior": False,
            "device_timestamp": event_time.isoformat(),
        })
        expected_total_passengers += 1

    # 20 Cash Tickets issued offline
    for j in range(20):
        event_time = base_time + timedelta(minutes=5 + (j % 15))
        fare = 35.00 if (j % 2 == 0) else 50.00
        pax = 1 if (j % 3 != 0) else 2
        offline_events.append({
            "client_event_id": str(uuid.uuid4()),
            "event_type": "CASH_BOARD",
            "ticket_id": None,
            "pin": None,
            "from_stop_id": str(stop_origin.id),
            "to_stop_id": str(stop_ghat.id if fare == 35.0 else stop_dest.id),
            "passenger_count": pax,
            "fare_amount": fare * pax,
            "is_senior": False,
            "device_timestamp": event_time.isoformat(),
        })
        expected_total_cash += (fare * pax)
        expected_total_passengers += pax

    assert len(offline_events) == 35

    # -------------------------------------------------------------
    # 4. NETWORK RECONNECT: BATCH SYNC OF ALL 35 OFFLINE EVENTS
    # -------------------------------------------------------------
    sync_payload = {
        "trip_run_id": trip_run_id,
        "events": offline_events,
    }

    sync_resp = await client.post("/api/v1/conductor/sync", json=sync_payload, headers=headers)
    assert sync_resp.status_code == 200
    sync_res = sync_resp.json()

    # Assert 100% reconciliation
    assert sync_res["synced_count"] == 35
    assert sync_res["skipped_count"] == 0
    assert sync_res["current_occupancy"] == expected_total_passengers

    # -------------------------------------------------------------
    # 5. CHAOS TEST: DUPLICATE RETRY / NETWORK FLAP
    #    (ETM retries exact same batch because ACK was dropped)
    # -------------------------------------------------------------
    retry_resp = await client.post("/api/v1/conductor/sync", json=sync_payload, headers=headers)
    assert retry_resp.status_code == 200
    retry_res = retry_resp.json()

    # All 35 must be skipped via client_event_id deduplication!
    assert retry_res["synced_count"] == 0
    assert retry_res["skipped_count"] == 35
    assert retry_res["current_occupancy"] == expected_total_passengers

    # -------------------------------------------------------------
    # 6. FISCAL RECONCILIATION AUDIT IN DATABASE
    # -------------------------------------------------------------
    # Count BoardingEvent records in DB
    events_stmt = select(func.count(BoardingEvent.id)).where(BoardingEvent.trip_run_id == uuid.UUID(trip_run_id))
    events_res = await db_session.execute(events_stmt)
    total_db_events = events_res.scalar_one()
    # 35 unique events persisted
    assert total_db_events == 35

    # Verify all 15 digital tickets transitioned to BOARDED
    for t, _ in digital_tickets:
        t_refreshed = await db_session.get(Ticket, t.id)
        assert t_refreshed.ticket_status == TicketStatus.BOARDED
        assert str(t_refreshed.bound_trip_run_id) == trip_run_id

    # Verify cash tickets created in DB
    cash_stmt = select(func.sum(Ticket.fare_amount)).where(
        Ticket.bound_trip_run_id == uuid.UUID(trip_run_id),
        Ticket.ticket_type == TicketType.CASH,
    )
    cash_res = await db_session.execute(cash_stmt)
    db_total_cash = float(cash_res.scalar_one() or 0.0)
    assert db_total_cash == expected_total_cash
