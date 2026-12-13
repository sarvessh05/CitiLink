from datetime import datetime, timedelta
import uuid
from geoalchemy2.elements import WKTElement
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import (
    BoardingMethod,
    PassengerType,
    PaymentStatus,
    PinStatus,
    TicketStatus,
    TicketType,
    TripDirection,
    TripStatus,
    UserRole,
)
from app.models.ticketing import BusGpsLog, PinAllocation, Ticket
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.models.user import User
from app.services.geofence_service import (
    calculate_haversine_distance,
    extract_stop_coordinates,
    geofence_service,
)
from app.services.occupancy_service import classify_occupancy_tier, occupancy_service
from app.services.pin_allocator import pin_pool_manager


async def setup_test_corridor(db: AsyncSession):
    """Sets up Route 12 with 4 stops and Bus #101 for telemetry tests."""
    route = Route(
        id=uuid.uuid4(),
        route_number="Route 12",
        name="CBS ➔ Ashok Stambh ➔ Panchavati ➔ Nimani",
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
        geofence_radius_meters=35,
        is_active=True,
    )
    stop2 = Stop(
        id=uuid.uuid4(),
        name="Ashok Stambh",
        code="ASH_02",
        coordinates=WKTElement("POINT(73.7850 20.0010)", srid=4326),
        geofence_radius_meters=35,
        is_active=True,
    )
    stop3 = Stop(
        id=uuid.uuid4(),
        name="Panchavati Karanja",
        code="PCV_03",
        coordinates=WKTElement("POINT(73.7910 20.0100)", srid=4326),
        geofence_radius_meters=35,
        is_active=True,
    )
    stop4 = Stop(
        id=uuid.uuid4(),
        name="Nimani Bus Stand",
        code="NMN_04",
        coordinates=WKTElement("POINT(73.7950 20.0150)", srid=4326),
        geofence_radius_meters=35,
        is_active=True,
    )
    db.add_all([route, stop1, stop2, stop3, stop4])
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
    rs4 = RouteStop(
        id=uuid.uuid4(),
        route_id=route.id,
        stop_id=stop4.id,
        sequence_order=4,
        distance_from_origin_km=5.0,
        stage_fare_inr=20.00,
    )
    db.add_all([rs1, rs2, rs3, rs4])

    bus = Bus(
        id=uuid.uuid4(),
        registration_number="MH-15-GV-0101",
        fleet_number="Bus #101",
        seated_capacity=30,
        standing_capacity=20,  # total capacity: 50
        is_electric=True,
        is_active=True,
    )
    db.add(bus)
    await db.commit()

    return {
        "route": route,
        "stops": [stop1, stop2, stop3, stop4],
        "route_stops": [rs1, rs2, rs3, rs4],
        "bus": bus,
    }


# ==============================================================================
# Unit & Algorithm Tests (Task 7.2, 7.3)
# ==============================================================================

def test_haversine_distance_computation():
    """Validates that calculate_haversine_distance computes accurate real-world meter distances."""
    # Distance between CBS (19.9975, 73.7898) and Ashok Stambh (20.0010, 73.7850)
    cbs_lat, cbs_lon = 19.9975, 73.7898
    ash_lat, ash_lon = 20.0010, 73.7850

    distance_m = calculate_haversine_distance(cbs_lat, cbs_lon, ash_lat, ash_lon)
    # Haversine distance between these two Nashik landmarks is approximately 630-640 meters
    assert 600.0 < distance_m < 660.0

    # Same coordinates should return 0.0
    assert calculate_haversine_distance(cbs_lat, cbs_lon, cbs_lat, cbs_lon) == 0.0


def test_classify_occupancy_tiers():
    """Validates crowd tier categorization per CitiLink rules:
    - GOOD: <= 60%
    - LIMITED: 60% - 90%
    - CROWDED: > 90%
    """
    total_capacity = 50

    # 0 pax (0%)
    tier, pct = classify_occupancy_tier(0, total_capacity)
    assert tier == "GOOD"
    assert pct == 0.0

    # 30 pax (60%) -> Boundary condition: GOOD
    tier, pct = classify_occupancy_tier(30, total_capacity)
    assert tier == "GOOD"
    assert pct == 60.0

    # 31 pax (62%) -> LIMITED
    tier, pct = classify_occupancy_tier(31, total_capacity)
    assert tier == "LIMITED"
    assert pct == 62.0

    # 45 pax (90%) -> Boundary condition: LIMITED
    tier, pct = classify_occupancy_tier(45, total_capacity)
    assert tier == "LIMITED"
    assert pct == 90.0

    # 46 pax (92%) -> CROWDED
    tier, pct = classify_occupancy_tier(46, total_capacity)
    assert tier == "CROWDED"
    assert pct == 92.0

    # Over capacity: 55 pax (110%) -> CROWDED
    tier, pct = classify_occupancy_tier(55, total_capacity)
    assert tier == "CROWDED"
    assert pct == 110.0


# ==============================================================================
# GPS Telemetry Ingestion Tests (Task 7.1)
# ==============================================================================

@pytest.mark.asyncio
async def test_gps_telemetry_bus_not_found(client: httpx.AsyncClient):
    """Ingesting telemetry for a non-existent bus returns 404."""
    random_bus_id = str(uuid.uuid4())
    payload = {
        "bus_id": random_bus_id,
        "latitude": 19.9975,
        "longitude": 73.7898,
        "speed_kmh": 22.0,
        "heading_deg": 180.0,
    }
    response = await client.post("/api/v1/gps/telemetry", json=payload)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_gps_telemetry_ingestion_no_active_trip(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """Ingesting telemetry when a bus is not running an active trip returns NO_ACTIVE_TRIP."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]

    payload = {
        "bus_id": str(bus.id),
        "latitude": 19.9975,
        "longitude": 73.7898,
        "speed_kmh": 0.0,
        "heading_deg": 45.0,
    }
    response = await client.post("/api/v1/gps/telemetry", json=payload)
    assert response.status_code == 200
    res_data = response.json()

    assert res_data["status"] == "recorded"
    assert res_data["bus_id"] == str(bus.id)
    assert res_data["trip_run_id"] is None
    assert res_data["stop_event"] == "NO_ACTIVE_TRIP"
    assert res_data["total_capacity"] == 50
    assert res_data["current_occupancy"] == 0
    assert res_data["occupancy_tier"] == "GOOD"

    # Verify database persistence in bus_gps_logs
    stmt = select(BusGpsLog).where(BusGpsLog.bus_id == bus.id)
    log_res = await db_session.execute(stmt)
    saved_log = log_res.scalar_one_or_none()
    assert saved_log is not None
    assert saved_log.speed_kmh == 0.0


# ==============================================================================
# Geofencing & Progression Tests (Task 7.2)
# ==============================================================================

@pytest.mark.asyncio
async def test_gps_telemetry_advances_stop_geofence(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """When a bus enters within 35m of the next route stop, TripRun.current_stop_sequence advances."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]
    stops = data["stops"]

    # Start an active TripRun starting at sequence 1 (CBS)
    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=1,
        current_occupancy=0,
        started_at=datetime.utcnow(),
    )
    db_session.add(trip_run)
    await db_session.commit()

    # Telemetry point 1: Bus is in transit between CBS and Ashok Stambh (no stop geofence matched)
    mid_lat, mid_lon = 19.9990, 73.7870
    payload_mid = {
        "bus_id": str(bus.id),
        "trip_run_id": str(trip_run.id),
        "latitude": mid_lat,
        "longitude": mid_lon,
        "speed_kmh": 32.5,
        "heading_deg": 310.0,
    }
    resp1 = await client.post("/api/v1/gps/telemetry", json=payload_mid)
    assert resp1.status_code == 200
    res1 = resp1.json()
    assert res1["current_stop_sequence"] == 1
    assert res1["stop_event"] == "IN_TRANSIT"

    # Telemetry point 2: Bus arrives at Stop 2 (Ashok Stambh: lat 20.0010, lon 73.7850)
    ash_stop = stops[1]
    payload_stop2 = {
        "bus_id": str(bus.id),
        "trip_run_id": str(trip_run.id),
        "latitude": 20.0010,
        "longitude": 73.7850,
        "speed_kmh": 4.0,
        "heading_deg": 315.0,
    }
    resp2 = await client.post("/api/v1/gps/telemetry", json=payload_stop2)
    assert resp2.status_code == 200
    res2 = resp2.json()

    assert res2["current_stop_sequence"] == 2
    assert res2["current_stop_name"] == "Ashok Stambh"
    assert res2["stop_event"] == "ENTERED_STOP"

    # Verify TripRun updated in database
    await db_session.refresh(trip_run)
    assert trip_run.current_stop_sequence == 2


# ==============================================================================
# Automated Destination Alighting & Occupancy Tests (Task 7.3, 7.4)
# ==============================================================================

@pytest.mark.asyncio
async def test_automated_destination_alighting_worker(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """When a bus arrives at a stop, tickets destined for that stop automatically complete
    and decrement onboard vehicle occupancy."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]
    stops = data["stops"]

    # Active TripRun at Stop 1
    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=1,
        current_occupancy=0,
        started_at=datetime.utcnow(),
    )
    db_session.add(trip_run)

    # Commuter A: Group of 3, travelling CBS (1) ➔ Ashok Stambh (2) [BOARDED]
    ticket_a = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-GRP-001",
        route_id=route.id,
        from_stop_id=stops[0].id,
        to_stop_id=stops[1].id,
        from_stop_sequence=1,
        to_stop_sequence=2,
        passenger_count=3,
        fare_amount=36.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.BOARDED,
        bound_trip_run_id=trip_run.id,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )

    # Commuter B: Solo passenger, travelling CBS (1) ➔ Nimani (4) [BOARDED]
    ticket_b = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-SOLO-002",
        route_id=route.id,
        from_stop_id=stops[0].id,
        to_stop_id=stops[3].id,
        from_stop_sequence=1,
        to_stop_sequence=4,
        passenger_count=1,
        fare_amount=20.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.BOARDED,
        bound_trip_run_id=trip_run.id,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    db_session.add_all([ticket_a, ticket_b])
    await db_session.commit()

    # Initial Occupancy: 3 + 1 = 4 passengers
    await occupancy_service.refresh_trip_occupancy(db_session, trip_run.id)
    await db_session.refresh(trip_run)
    assert trip_run.current_occupancy == 4

    # Bus arrives at Stop 2 (Ashok Stambh: lat 20.0010, lon 73.7850)
    payload_arrive_stop2 = {
        "bus_id": str(bus.id),
        "trip_run_id": str(trip_run.id),
        "latitude": 20.0010,
        "longitude": 73.7850,
        "speed_kmh": 0.0,
    }
    resp = await client.post("/api/v1/gps/telemetry", json=payload_arrive_stop2)
    assert resp.status_code == 200
    res = resp.json()

    # Ticket A (3 passengers) alights!
    assert res["current_stop_sequence"] == 2
    assert res["alighted_count"] == 3
    assert res["current_occupancy"] == 1  # Ticket B remains onboard
    assert res["occupancy_tier"] == "GOOD"
    assert res["occupancy_percentage"] == 2.0  # 1/50 * 100

    # Verify Ticket states in database
    await db_session.refresh(ticket_a)
    await db_session.refresh(ticket_b)
    assert ticket_a.ticket_status == TicketStatus.COMPLETED
    assert ticket_a.completed_at is not None
    assert ticket_b.ticket_status == TicketStatus.BOARDED
    assert ticket_b.completed_at is None


@pytest.mark.asyncio
async def test_automated_alighting_at_terminal_completes_trip(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """When a bus reaches the terminal stop (Stop 4 Nimani), all remaining passengers alight
    and the trip run transitions to COMPLETED."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]
    stops = data["stops"]

    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=3,
        current_occupancy=2,
        started_at=datetime.utcnow() - timedelta(minutes=20),
    )
    db_session.add(trip_run)

    ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-TERMINAL-003",
        route_id=route.id,
        from_stop_id=stops[2].id,
        to_stop_id=stops[3].id,
        from_stop_sequence=3,
        to_stop_sequence=4,
        passenger_count=2,
        fare_amount=24.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.BOARDED,
        bound_trip_run_id=trip_run.id,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    db_session.add(ticket)
    await db_session.commit()

    # Bus arrives at Stop 4 (Nimani: lat 20.0150, lon 73.7950)
    payload_terminal = {
        "bus_id": str(bus.id),
        "trip_run_id": str(trip_run.id),
        "latitude": 20.0150,
        "longitude": 73.7950,
        "speed_kmh": 0.0,
    }
    resp = await client.post("/api/v1/gps/telemetry", json=payload_terminal)
    assert resp.status_code == 200
    res = resp.json()

    assert res["current_stop_sequence"] == 4
    assert res["stop_event"] == "TERMINATED"
    assert res["alighted_count"] == 2
    assert res["current_occupancy"] == 0

    await db_session.refresh(ticket)
    await db_session.refresh(trip_run)
    assert ticket.ticket_status == TicketStatus.COMPLETED
    assert trip_run.status == TripStatus.COMPLETED
    assert trip_run.ended_at is not None


# ==============================================================================
# Corridor Telemetry Radar & Occupancy Diagnostic (Task 7.1, 7.3)
# ==============================================================================

@pytest.mark.asyncio
async def test_corridor_active_buses_radar_endpoint(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """GET /api/v1/gps/corridor/{route_id}/buses returns live fleet coordinates and occupancy tiers."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]

    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=2,
        current_occupancy=32,  # 32/50 = 64% -> LIMITED
        started_at=datetime.utcnow(),
    )
    db_session.add(trip_run)

    # Add latest GPS log
    log = BusGpsLog(
        bus_id=bus.id,
        trip_run_id=trip_run.id,
        location=WKTElement("POINT(73.7850 20.0010)", srid=4326),
        speed_kmh=18.5,
        heading_deg=320.0,
        recorded_at=datetime.utcnow(),
    )
    db_session.add(log)
    await db_session.commit()

    resp = await client.get(f"/api/v1/gps/corridor/{route.id}/buses")
    assert resp.status_code == 200
    res = resp.json()

    assert res["route_id"] == str(route.id)
    assert res["corridor_code"] == "CORRIDOR_12"
    assert res["active_buses_count"] == 1

    bus_item = res["buses"][0]
    assert bus_item["bus_id"] == str(bus.id)
    assert bus_item["registration_number"] == "MH-15-GV-0101"
    assert bus_item["fleet_number"] == "Bus #101"
    assert bus_item["speed_kmh"] == 18.5
    assert bus_item["current_stop_sequence"] == 2
    assert bus_item["current_occupancy"] == 32
    assert bus_item["occupancy_tier"] == "LIMITED"
    assert bus_item["occupancy_percentage"] == 64.0


@pytest.mark.asyncio
async def test_trip_occupancy_diagnostic_endpoint(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """GET /api/v1/gps/trip/{trip_run_id}/occupancy provides a complete crowd and alighting breakdown."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]
    stops = data["stops"]

    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=2,
        current_occupancy=0,
        started_at=datetime.utcnow(),
    )
    db_session.add(trip_run)

    # 1 boarded ticket (4 pax)
    t_boarded = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-BRD-4",
        route_id=route.id,
        from_stop_id=stops[1].id,
        to_stop_id=stops[3].id,
        from_stop_sequence=2,
        to_stop_sequence=4,
        passenger_count=4,
        fare_amount=40.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.BOARDED,
        bound_trip_run_id=trip_run.id,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    # 1 completed ticket (2 pax)
    t_completed = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-CMP-2",
        route_id=route.id,
        from_stop_id=stops[0].id,
        to_stop_id=stops[1].id,
        from_stop_sequence=1,
        to_stop_sequence=2,
        passenger_count=2,
        fare_amount=20.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.COMPLETED,
        bound_trip_run_id=trip_run.id,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    db_session.add_all([t_boarded, t_completed])
    await db_session.commit()

    resp = await client.get(f"/api/v1/gps/trip/{trip_run.id}/occupancy")
    assert resp.status_code == 200
    res = resp.json()

    assert res["trip_run_id"] == str(trip_run.id)
    assert res["current_stop_sequence"] == 2
    assert res["current_occupancy"] == 4
    assert res["total_capacity"] == 50
    assert res["occupancy_percentage"] == 8.0
    assert res["occupancy_tier"] == "GOOD"
    assert res["active_boarded_passengers"] == 4
    assert res["alighted_passengers"] == 2


# ==============================================================================
# Automated No-Show Daemon Tests (Task 7.5)
# ==============================================================================

@pytest.mark.asyncio
async def test_noshow_service_scans_and_recycles_pin(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """When all active corridor buses pass a passenger's origin stop by +2 buffer stops,
    the ticket transitions to NO_SHOW and the travel PIN is recycled back to the pool."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]
    stops = data["stops"]

    # Ticket booked at Stop 1 CBS (from_stop_sequence = 1)
    ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-NOSHOW-001",
        route_id=route.id,
        from_stop_id=stops[0].id,
        to_stop_id=stops[3].id,
        from_stop_sequence=1,
        to_stop_sequence=4,
        passenger_count=1,
        fare_amount=20.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.PAID,
        bound_trip_run_id=None,  # unboarded
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    db_session.add(ticket)
    await db_session.flush()

    # Allocate PIN "142" to this ticket
    allocated_pin = await pin_pool_manager.allocate_corridor_pin(
        db=db_session,
        route_id=route.id,
        is_senior=False,
        ticket_id=ticket.id,
    )
    assert allocated_pin is not None

    # Bus is active on Route 12 and has reached Stop 4 Nimani:
    # 4 > (origin 1 + buffer 2) => True!
    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=4,
        current_occupancy=0,
        started_at=datetime.utcnow(),
    )
    db_session.add(trip_run)
    await db_session.commit()

    # Run the No-Show daemon scan
    resp = await client.post(f"/api/v1/gps/no-show/scan?route_id={route.id}&buffer_stops=2")
    assert resp.status_code == 200
    res = resp.json()

    assert res["scanned_tickets_count"] == 1
    assert res["no_show_tickets_count"] == 1
    assert res["recycled_pins_count"] == 1
    assert str(ticket.id) in res["processed_tickets"]

    # Verify ticket status in database
    await db_session.refresh(ticket)
    assert ticket.ticket_status == TicketStatus.NO_SHOW

    # Verify PIN is released and recycled
    pin_stmt = select(PinAllocation).where(PinAllocation.ticket_id == ticket.id)
    pin_res = await db_session.execute(pin_stmt)
    pin_alloc = pin_res.scalar_one_or_none()
    assert pin_alloc is not None
    assert pin_alloc.status == PinStatus.RELEASED
    assert pin_alloc.is_active is False
    assert pin_alloc.released_at is not None


@pytest.mark.asyncio
async def test_noshow_service_preserves_tickets_within_buffer(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """Tickets where buses have only advanced by +1 stop (within buffer 2) are NOT marked no-show."""
    data = await setup_test_corridor(db_session)
    bus = data["bus"]
    route = data["route"]
    stops = data["stops"]

    # Ticket booked at Stop 2 (from_stop_sequence = 2)
    ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TK-VALID-002",
        route_id=route.id,
        from_stop_id=stops[1].id,
        to_stop_id=stops[3].id,
        from_stop_sequence=2,
        to_stop_sequence=4,
        passenger_count=1,
        fare_amount=15.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.PAID,
        bound_trip_run_id=None,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    db_session.add(ticket)
    await db_session.flush()

    pin = await pin_pool_manager.allocate_corridor_pin(
        db=db_session,
        route_id=route.id,
        is_senior=False,
        ticket_id=ticket.id,
    )

    # Bus is at Stop 3 (only +1 stop ahead of origin stop 2, buffer is 2)
    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=3,
        current_occupancy=0,
        started_at=datetime.utcnow(),
    )
    db_session.add(trip_run)
    await db_session.commit()

    resp = await client.post(f"/api/v1/gps/no-show/scan?route_id={route.id}&buffer_stops=2")
    assert resp.status_code == 200
    res = resp.json()

    assert res["no_show_tickets_count"] == 0
    assert res["recycled_pins_count"] == 0

    await db_session.refresh(ticket)
    assert ticket.ticket_status == TicketStatus.PAID

