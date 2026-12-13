from datetime import datetime
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from geoalchemy2.elements import WKTElement
from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import logger
from app.models.enums import TripStatus
from app.models.ticketing import BusGpsLog
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.schemas.telemetry import (
    CorridorBusTelemetry,
    CorridorTelemetryResponse,
    GpsIngestRequest,
    GpsIngestResponse,
    NoShowScanResponse,
    OccupancyEvaluationResponse,
)
from app.services.geofence_service import (
    extract_stop_coordinates,
    geofence_service,
)
from app.services.noshow_service import noshow_service
from app.services.occupancy_service import (
    classify_occupancy_tier,
    occupancy_service,
)
from app.services.pubsub_service import pubsub_service

router = APIRouter()


@router.post("/telemetry", response_model=GpsIngestResponse, status_code=status.HTTP_200_OK)
async def ingest_bus_gps_telemetry(
    payload: GpsIngestRequest,
    db: AsyncSession = Depends(get_db),
):
    """High-frequency GPS Telemetry Ingestion API (Task 7.1 & 7.2).
    
    Accepts latitude/longitude from onboard IoT devices or conductor ETM terminals,
    persists coordinates to bus_gps_logs, matches against 35m route stop geofences,
    advances trip sequences, executes automated passenger alighting, and recalculates
    sensorless vehicle occupancy.
    """
    # 1. Validate Bus existence
    bus_stmt = select(Bus).where(Bus.id == payload.bus_id)
    bus_res = await db.execute(bus_stmt)
    bus = bus_res.scalar_one_or_none()
    if not bus:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bus with ID '{payload.bus_id}' not found",
        )

    # 2. Resolve Active TripRun
    trip_run: Optional[TripRun] = None
    if payload.trip_run_id:
        trip_stmt = select(TripRun).where(TripRun.id == payload.trip_run_id)
        trip_res = await db.execute(trip_stmt)
        trip_run = trip_res.scalar_one_or_none()
    else:
        # Find currently RUNNING trip for this bus
        trip_stmt = select(TripRun).where(
            and_(
                TripRun.bus_id == payload.bus_id,
                TripRun.status == TripStatus.RUNNING,
            )
        )
        trip_res = await db.execute(trip_stmt)
        trip_run = trip_res.scalar_one_or_none()

    rec_time = payload.timestamp or datetime.utcnow()

    # 3. Persist GPS entry to bus_gps_logs
    gps_log = BusGpsLog(
        bus_id=bus.id,
        trip_run_id=trip_run.id if trip_run else None,
        location=WKTElement(f"POINT({payload.longitude} {payload.latitude})", srid=4326),
        speed_kmh=payload.speed_kmh,
        heading_deg=payload.heading_deg,
        recorded_at=rec_time,
    )
    db.add(gps_log)
    await db.commit()

    # 4. If an active trip run is present, evaluate spatial geofencing & occupancy
    if trip_run and trip_run.status == TripStatus.RUNNING:
        geo_result = await geofence_service.evaluate_bus_location(
            db=db,
            trip_run_id=trip_run.id,
            latitude=payload.latitude,
            longitude=payload.longitude,
            speed_kmh=payload.speed_kmh,
        )

        occ_result = await occupancy_service.refresh_trip_occupancy(
            db=db,
            trip_run_id=trip_run.id,
        )

        response_payload = GpsIngestResponse(
            status="recorded",
            bus_id=bus.id,
            trip_run_id=trip_run.id,
            current_stop_sequence=geo_result["current_stop_sequence"],
            current_stop_name=geo_result["current_stop_name"],
            current_stop_id=geo_result["current_stop_id"],
            stop_event=geo_result["stop_event"],
            alighted_count=geo_result["alighted_count"],
            current_occupancy=occ_result["current_occupancy"],
            total_capacity=bus.total_capacity,
            occupancy_tier=occ_result["occupancy_tier"],
            occupancy_percentage=occ_result["occupancy_percentage"],
            distance_to_stop_meters=geo_result["distance_to_stop_meters"],
            recorded_at=rec_time,
        )

        # Broadcast live telemetry update over Route Corridor PubSub channel
        await pubsub_service.publish(
            channel=pubsub_service.route_telemetry_channel(trip_run.route_id),
            payload={
                "event": "BUS_TELEMETRY",
                "bus_id": str(bus.id),
                "fleet_number": bus.fleet_number,
                "registration_number": bus.registration_number,
                "trip_run_id": str(trip_run.id),
                "latitude": payload.latitude,
                "longitude": payload.longitude,
                "speed_kmh": payload.speed_kmh,
                "heading_deg": payload.heading_deg,
                "current_stop_sequence": geo_result["current_stop_sequence"],
                "current_stop_name": geo_result["current_stop_name"],
                "stop_event": geo_result["stop_event"],
                "alighted_count": geo_result["alighted_count"],
                "current_occupancy": occ_result["current_occupancy"],
                "total_capacity": bus.total_capacity,
                "occupancy_tier": occ_result["occupancy_tier"],
                "occupancy_percentage": occ_result["occupancy_percentage"],
                "distance_to_stop_meters": geo_result["distance_to_stop_meters"],
                "recorded_at": rec_time.isoformat(),
            },
        )

        return response_payload

    # Bus is active but not bound to a running trip
    tier, percentage = classify_occupancy_tier(0, bus.total_capacity)
    return GpsIngestResponse(
        status="recorded",
        bus_id=bus.id,
        trip_run_id=None,
        current_stop_sequence=None,
        current_stop_name=None,
        current_stop_id=None,
        stop_event="NO_ACTIVE_TRIP",
        alighted_count=0,
        current_occupancy=0,
        total_capacity=bus.total_capacity,
        occupancy_tier=tier,
        occupancy_percentage=percentage,
        distance_to_stop_meters=None,
        recorded_at=rec_time,
    )


@router.get("/corridor/{route_id}/buses", response_model=CorridorTelemetryResponse)
async def get_corridor_active_buses(
    route_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Corridor Fleet Radar & Live Bus Telemetry API.
    
    Returns the real-time position, occupancy tier, and stop progression
    of all active buses serving the specified route corridor.
    """
    route_stmt = select(Route).where(Route.id == route_id)
    route_res = await db.execute(route_stmt)
    route = route_res.scalar_one_or_none()
    if not route:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Route '{route_id}' not found",
        )

    # Fetch active running trip runs on this route
    trips_stmt = (
        select(TripRun, Bus)
        .join(Bus, TripRun.bus_id == Bus.id)
        .where(
            and_(
                TripRun.route_id == route_id,
                TripRun.status == TripStatus.RUNNING,
            )
        )
    )
    trips_res = await db.execute(trips_stmt)
    running_trips = trips_res.all()

    # Load route stops for name resolution and fallback coordinates
    rs_stmt = (
        select(RouteStop, Stop)
        .join(Stop, RouteStop.stop_id == Stop.id)
        .where(RouteStop.route_id == route_id)
        .order_by(RouteStop.sequence_order)
    )
    rs_res = await db.execute(rs_stmt)
    route_stops = {rs.sequence_order: stop for rs, stop in rs_res.all()}

    bus_telemetry_list: List[CorridorBusTelemetry] = []

    for trip_run, bus in running_trips:
        # Get latest GPS log for this bus
        latest_gps_stmt = (
            select(BusGpsLog)
            .where(BusGpsLog.bus_id == bus.id)
            .order_by(desc(BusGpsLog.recorded_at))
            .limit(1)
        )
        gps_res = await db.execute(latest_gps_stmt)
        latest_log = gps_res.scalar_one_or_none()

        curr_stop = route_stops.get(trip_run.current_stop_sequence)
        stop_name = curr_stop.name if curr_stop else None

        if latest_log:
            from app.services.geofence_service import extract_stop_coordinates
            # Parse lat/lon from latest_log.location
            dummy_stop = Stop(coordinates=latest_log.location)
            lat, lon = extract_stop_coordinates(dummy_stop)
            speed = latest_log.speed_kmh
            heading = latest_log.heading_deg
            updated = latest_log.recorded_at
        elif curr_stop:
            # Fallback to stop coordinates
            lat, lon = extract_stop_coordinates(curr_stop)
            speed = 0.0
            heading = 0.0
            updated = trip_run.started_at or trip_run.created_at
        else:
            lat, lon = 19.9975, 73.7898  # Central CBS coordinates
            speed = 0.0
            heading = 0.0
            updated = trip_run.created_at

        tier, percentage = classify_occupancy_tier(trip_run.current_occupancy, bus.total_capacity)

        bus_telemetry_list.append(
            CorridorBusTelemetry(
                bus_id=bus.id,
                trip_run_id=trip_run.id,
                registration_number=bus.registration_number,
                fleet_number=bus.fleet_number,
                latitude=lat,
                longitude=lon,
                speed_kmh=speed,
                heading_deg=heading,
                current_stop_sequence=trip_run.current_stop_sequence,
                current_stop_name=stop_name,
                current_occupancy=trip_run.current_occupancy,
                total_capacity=bus.total_capacity,
                occupancy_tier=tier,
                occupancy_percentage=percentage,
                last_updated=updated,
            )
        )

    return CorridorTelemetryResponse(
        route_id=route.id,
        corridor_code=route.corridor_code,
        active_buses_count=len(bus_telemetry_list),
        buses=bus_telemetry_list,
    )


@router.get("/trip/{trip_run_id}/occupancy", response_model=OccupancyEvaluationResponse)
async def evaluate_trip_occupancy(
    trip_run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Diagnostic endpoint to inspect onboard passenger headcount and occupancy tier."""
    stmt = (
        select(TripRun, Bus)
        .join(Bus, TripRun.bus_id == Bus.id)
        .where(TripRun.id == trip_run_id)
    )
    res = await db.execute(stmt)
    row = res.first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"TripRun '{trip_run_id}' not found",
        )
    trip_run, bus = row

    occ = await occupancy_service.refresh_trip_occupancy(db, trip_run_id)

    # Count alighted tickets
    from app.models.enums import TicketStatus
    from app.models.ticketing import Ticket
    from sqlalchemy import func

    alighted_stmt = select(func.coalesce(func.sum(Ticket.passenger_count), 0)).where(
        and_(
            Ticket.bound_trip_run_id == trip_run_id,
            Ticket.ticket_status == TicketStatus.COMPLETED,
        )
    )
    alighted_res = await db.execute(alighted_stmt)
    alighted_count = int(alighted_res.scalar() or 0)

    return OccupancyEvaluationResponse(
        trip_run_id=trip_run.id,
        current_stop_sequence=trip_run.current_stop_sequence,
        current_occupancy=occ["current_occupancy"],
        total_capacity=bus.total_capacity,
        occupancy_percentage=occ["occupancy_percentage"],
        occupancy_tier=occ["occupancy_tier"],
        active_boarded_passengers=occ["current_occupancy"],
        alighted_passengers=alighted_count,
    )


@router.post("/no-show/scan", response_model=NoShowScanResponse)
async def trigger_no_show_scan(
    route_id: Optional[uuid.UUID] = Query(None, description="Optional route UUID filter"),
    buffer_stops: int = Query(2, ge=1, le=10, description="Buffer stops past origin before marking no-show"),
    db: AsyncSession = Depends(get_db),
):
    """Triggers the automated No-Show scanner daemon (Task 7.5).
    
    Identifies unboarded PAID tickets where corridor buses have passed origin by
    the configured buffer stops, transitions them to NO_SHOW, and recycles their
    PINs back to the route corridor pool.
    """
    result = await noshow_service.scan_corridor_no_shows(
        db=db,
        route_id=route_id,
        buffer_stops=buffer_stops,
    )
    return NoShowScanResponse(
        scanned_tickets_count=result["scanned_tickets_count"],
        no_show_tickets_count=result["no_show_tickets_count"],
        recycled_pins_count=result["recycled_pins_count"],
        processed_tickets=result["processed_tickets"],
    )

