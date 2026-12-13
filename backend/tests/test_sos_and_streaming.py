import asyncio
from datetime import datetime, timedelta
import uuid
from geoalchemy2.elements import WKTElement
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.testclient import TestClient

from app.core.database import get_db
from app.main import app
from app.models.enums import (
    PassengerType,
    PaymentStatus,
    SosStatus,
    TicketStatus,
    TripDirection,
    TripStatus,
    UserRole,
)
from app.models.pass_and_sos import EmergencySosAlert
from app.models.ticketing import BusGpsLog
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.models.user import User
from app.services.pubsub_service import pubsub_service


async def setup_sos_test_environment(db: AsyncSession):
    """Sets up user, route, bus, and trip run for SOS and streaming tests."""
    user = User(
        id=uuid.uuid4(),
        phone_number="+919822099999",
        full_name="Pooja Shinde",
        role=UserRole.CITIZEN,
        is_active=True,
    )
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
        name="Panchavati Karanja",
        code="PCV_02",
        coordinates=WKTElement("POINT(73.7910 20.0100)", srid=4326),
        is_active=True,
    )
    db.add_all([user, route, stop1, stop2])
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
        distance_from_origin_km=3.5,
        stage_fare_inr=15.00,
    )
    bus = Bus(
        id=uuid.uuid4(),
        registration_number="MH-15-GV-0101",
        fleet_number="Bus #101",
        seated_capacity=30,
        standing_capacity=15,
        is_electric=True,
        is_active=True,
    )
    db.add_all([rs1, rs2, bus])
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
        "user": user,
        "route": route,
        "stops": [stop1, stop2],
        "bus": bus,
        "trip_run": trip_run,
    }


# ==============================================================================
# Task 8.1: Redis PubSub Event Bus Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_pubsub_service_in_memory_broadcast():
    """Validates that PubSubService broadcasts messages to local async queue subscribers."""
    channel = "test:channel:broadcast"
    queue = pubsub_service.subscribe(channel)

    test_payload = {
        "event": "TEST_ALERT",
        "timestamp": datetime.utcnow().isoformat(),
        "details": "Checking dual-engine pubsub queue delivery",
    }

    try:
        await pubsub_service.publish(channel, test_payload)
        received = await asyncio.wait_for(queue.get(), timeout=1.0)
        assert received["event"] == "TEST_ALERT"
        assert received["details"] == test_payload["details"]
    finally:
        pubsub_service.unsubscribe(channel, queue)


# ==============================================================================
# Task 8.3: Emergency SOS Distress API Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_trigger_emergency_sos_basic(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """POST /api/v1/sos/trigger creates an EmergencySosAlert in state TRIGGERED."""
    data = await setup_sos_test_environment(db_session)
    user = data["user"]

    payload = {
        "latitude": 19.9975,
        "longitude": 73.7898,
        "user_id": str(user.id),
        "notes": "Medical emergency on bus",
    }
    resp = await client.post("/api/v1/sos/trigger", json=payload)
    assert resp.status_code == 201
    res_data = resp.json()

    assert res_data["status"] == "TRIGGERED"
    assert res_data["latitude"] == 19.9975
    assert res_data["longitude"] == 73.7898
    assert res_data["notes"] == "Medical emergency on bus"
    assert res_data["user_name"] == "Pooja Shinde"
    assert res_data["user_phone"] == "+919822099999"

    # Verify DB persistence
    alert_id = uuid.UUID(res_data["id"])
    stmt = select(EmergencySosAlert).where(EmergencySosAlert.id == alert_id)
    alert_res = await db_session.execute(stmt)
    saved = alert_res.scalar_one_or_none()
    assert saved is not None
    assert saved.status == SosStatus.TRIGGERED


@pytest.mark.asyncio
async def test_trigger_emergency_sos_with_trip_and_bus_inference(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """POST /api/v1/sos/trigger infers vehicle registration and corridor when trip_run_id is supplied."""
    data = await setup_sos_test_environment(db_session)
    user = data["user"]
    trip_run = data["trip_run"]

    payload = {
        "latitude": 20.0010,
        "longitude": 73.7850,
        "user_id": str(user.id),
        "trip_run_id": str(trip_run.id),
        "notes": "Harassment report in rear section",
    }
    resp = await client.post("/api/v1/sos/trigger", json=payload)
    assert resp.status_code == 201
    res = resp.json()

    assert res["trip_run_id"] == str(trip_run.id)
    assert res["bus_registration"] == "MH-15-GV-0101"
    assert res["bus_fleet_number"] == "Bus #101"
    assert res["route_number"] == "Route 12"
    assert res["route_name"] == "CBS ➔ Panchavati ➔ Nimani"


@pytest.mark.asyncio
async def test_list_active_sos_alerts(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """GET /api/v1/sos/active returns all non-resolved distress alerts."""
    data = await setup_sos_test_environment(db_session)

    alert_active = EmergencySosAlert(
        id=uuid.uuid4(),
        latitude=19.9975,
        longitude=73.7898,
        status=SosStatus.TRIGGERED,
        notes="Active Alert 1",
    )
    alert_ack = EmergencySosAlert(
        id=uuid.uuid4(),
        latitude=20.0010,
        longitude=73.7850,
        status=SosStatus.ACKNOWLEDGED,
        notes="Acknowledged Alert 2",
    )
    alert_resolved = EmergencySosAlert(
        id=uuid.uuid4(),
        latitude=20.0100,
        longitude=73.7910,
        status=SosStatus.RESOLVED,
        notes="Resolved Alert 3",
        resolved_at=datetime.utcnow(),
    )
    db_session.add_all([alert_active, alert_ack, alert_resolved])
    await db_session.commit()

    resp = await client.get("/api/v1/sos/active")
    assert resp.status_code == 200
    res = resp.json()

    # Must contain only TRIGGERED and ACKNOWLEDGED (not RESOLVED)
    assert len(res) == 2
    statuses = [a["status"] for a in res]
    assert "TRIGGERED" in statuses
    assert "ACKNOWLEDGED" in statuses
    assert "RESOLVED" not in statuses


@pytest.mark.asyncio
async def test_acknowledge_and_resolve_sos_workflow(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """Tests the full lifecycle: TRIGGERED ➔ ACKNOWLEDGED ➔ RESOLVED."""
    alert = EmergencySosAlert(
        id=uuid.uuid4(),
        latitude=19.9975,
        longitude=73.7898,
        status=SosStatus.TRIGGERED,
        notes="Panic button pressed",
    )
    db_session.add(alert)
    await db_session.commit()

    # Step 1: Acknowledge
    ack_resp = await client.post(f"/api/v1/sos/{alert.id}/acknowledge")
    assert ack_resp.status_code == 200
    assert ack_resp.json()["status"] == "ACKNOWLEDGED"

    # Verify DB
    await db_session.refresh(alert)
    assert alert.status == SosStatus.ACKNOWLEDGED

    # Step 2: Resolve
    resolve_resp = await client.post(
        f"/api/v1/sos/{alert.id}/resolve",
        json={"notes": "Transit police dispatched; passenger safely assisted"},
    )
    assert resolve_resp.status_code == 200
    res = resolve_resp.json()
    assert res["status"] == "RESOLVED"
    assert res["resolved_at"] is not None
    assert "Transit police dispatched" in res["notes"]

    # Verify DB
    await db_session.refresh(alert)
    assert alert.status == SosStatus.RESOLVED
    assert alert.resolved_at is not None


@pytest.mark.asyncio
async def test_get_sos_alert_not_found(client: httpx.AsyncClient):
    """GET /api/v1/sos/{random_id} returns 404 Not Found."""
    random_id = uuid.uuid4()
    resp = await client.get(f"/api/v1/sos/{random_id}")
    assert resp.status_code == 404


# ==============================================================================
# Task 8.2: Live Route Corridor Bus WebSocket Stream & Route APIs
# ==============================================================================

@pytest.mark.asyncio
async def test_routes_list_and_detail_endpoints(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
):
    """GET /api/v1/routes and GET /api/v1/routes/{id} return complete stop sequences."""
    data = await setup_sos_test_environment(db_session)
    route = data["route"]

    # 1. List routes
    resp1 = await client.get("/api/v1/routes")
    assert resp1.status_code == 200
    routes_list = resp1.json()
    assert len(routes_list) >= 1
    assert routes_list[0]["route_number"] == "Route 12"
    assert len(routes_list[0]["stops"]) == 2

    # 2. Single route detail
    resp2 = await client.get(f"/api/v1/routes/{route.id}")
    assert resp2.status_code == 200
    detail = resp2.json()
    assert detail["id"] == str(route.id)
    assert detail["name"] == "CBS ➔ Panchavati ➔ Nimani"
    assert detail["stops"][0]["stop_name"] == "CBS Central Bus Stand"
    assert detail["stops"][1]["stop_name"] == "Panchavati Karanja"


@pytest.mark.asyncio
async def test_corridor_websocket_stream_snapshot_and_live_update(
    db_session: AsyncSession,
    sync_test_client: TestClient,
):
    """WS /api/v1/routes/{route_id}/stream pushes initial SNAPSHOT and real-time BUS_UPDATE."""
    data = await setup_sos_test_environment(db_session)
    route = data["route"]
    bus = data["bus"]
    trip_run = data["trip_run"]

    with sync_test_client.websocket_connect(f"/api/v1/routes/{route.id}/stream") as websocket:
        # 1. First frame MUST be SNAPSHOT
        frame1 = websocket.receive_json()
        assert frame1["event"] == "SNAPSHOT"
        assert frame1["route_id"] == str(route.id)
        assert frame1["active_buses_count"] == 1
        assert frame1["buses"][0]["bus_id"] == str(bus.id)
        assert frame1["buses"][0]["fleet_number"] == "Bus #101"

        # 2. Simulate bus sending GPS fix by publishing to the route PubSub channel
        telemetry_payload = {
            "bus_id": str(bus.id),
            "trip_run_id": str(trip_run.id),
            "fleet_number": "Bus #101",
            "registration_number": "MH-15-GV-0101",
            "latitude": 20.0010,
            "longitude": 73.7850,
            "speed_kmh": 25.0,
            "heading_deg": 315.0,
            "current_stop_sequence": 2,
            "current_stop_name": "Panchavati Karanja",
            "current_occupancy": 8,
            "occupancy_tier": "GOOD",
        }
        await pubsub_service.publish(
            channel=pubsub_service.route_telemetry_channel(route.id),
            payload=telemetry_payload,
        )

        # 3. WebSocket client should immediately receive BUS_UPDATE
        frame2 = websocket.receive_json()
        assert frame2["event"] == "BUS_UPDATE"
        assert frame2["data"]["fleet_number"] == "Bus #101"
        assert frame2["data"]["current_stop_sequence"] == 2
        assert frame2["data"]["current_occupancy"] == 8


@pytest.mark.asyncio
async def test_sos_websocket_alerts_stream(
    db_session: AsyncSession,
    sync_test_client: TestClient,
):
    """WS /api/v1/sos/stream pushes initial SNAPSHOT and real-time SOS_UPDATE."""
    data = await setup_sos_test_environment(db_session)
    user = data["user"]
    bus = data["bus"]

    with sync_test_client.websocket_connect("/api/v1/sos/stream") as websocket:
        # 1. Initial snapshot frame
        frame1 = websocket.receive_json()
        assert frame1["event"] == "SNAPSHOT"
        assert "alerts" in frame1

        # 2. Trigger SOS beacon by publishing to sos:alerts
        sos_payload = {
            "id": str(uuid.uuid4()),
            "user_name": "Pooja Shinde",
            "bus_fleet_number": "Bus #101",
            "latitude": 19.9975,
            "longitude": 73.7898,
            "status": "TRIGGERED",
            "notes": "Emergency passenger assistance required",
            "created_at": datetime.utcnow().isoformat(),
        }
        await pubsub_service.publish(
            channel=pubsub_service.sos_channel(),
            payload=sos_payload,
        )

        # 3. WebSocket client should immediately receive SOS_UPDATE
        frame2 = websocket.receive_json()
        assert frame2["event"] == "SOS_UPDATE"
        assert frame2["alert"]["bus_fleet_number"] == "Bus #101"
        assert frame2["alert"]["status"] == "TRIGGERED"

