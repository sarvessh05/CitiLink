import asyncio
from datetime import datetime
from typing import List, Optional
import uuid

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import BaseModel
from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import logger
from app.models.enums import TripDirection, TripStatus
from app.models.ticketing import BusGpsLog
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.schemas.telemetry import CorridorBusTelemetry, CorridorTelemetryResponse
from app.services.geofence_service import extract_stop_coordinates
from app.services.occupancy_service import classify_occupancy_tier
from app.services.pubsub_service import pubsub_service

router = APIRouter()


class RouteStopDetail(BaseModel):
    id: uuid.UUID
    stop_id: uuid.UUID
    stop_name: str
    stop_code: str
    sequence_order: int
    distance_from_origin_km: float
    stage_fare_inr: float
    latitude: float
    longitude: float


class RouteDetailResponse(BaseModel):
    id: uuid.UUID
    route_number: str
    name: str
    direction: TripDirection
    corridor_code: Optional[str] = None
    base_fare: float
    fare_per_km: float
    stops: List[RouteStopDetail]


async def fetch_corridor_telemetry_snapshot(route_id: uuid.UUID, db: AsyncSession) -> CorridorTelemetryResponse:
    """Helper to query current snapshot of all active running buses on a corridor."""
    route_stmt = select(Route).where(Route.id == route_id)
    route_res = await db.execute(route_stmt)
    route = route_res.scalar_one_or_none()
    if not route:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Route '{route_id}' not found",
        )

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

    rs_stmt = (
        select(RouteStop, Stop)
        .join(Stop, RouteStop.stop_id == Stop.id)
        .where(RouteStop.route_id == route_id)
        .order_by(RouteStop.sequence_order)
    )
    rs_res = await db.execute(rs_stmt)
    route_stops = {rs.sequence_order: stop for rs, stop in rs_res.all()}

    buses_list: List[CorridorBusTelemetry] = []
    for trip_run, bus in running_trips:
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
            dummy_stop = Stop(coordinates=latest_log.location)
            lat, lon = extract_stop_coordinates(dummy_stop)
            speed = latest_log.speed_kmh
            heading = latest_log.heading_deg
            updated = latest_log.recorded_at
        elif curr_stop:
            lat, lon = extract_stop_coordinates(curr_stop)
            speed = 0.0
            heading = 0.0
            updated = trip_run.started_at or trip_run.created_at
        else:
            lat, lon = 19.9975, 73.7898
            speed = 0.0
            heading = 0.0
            updated = trip_run.created_at

        tier, percentage = classify_occupancy_tier(trip_run.current_occupancy, bus.total_capacity)

        buses_list.append(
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
        active_buses_count=len(buses_list),
        buses=buses_list,
    )


@router.get("", response_model=List[RouteDetailResponse])
async def list_routes(db: AsyncSession = Depends(get_db)):
    """Lists all active transit routes with full stop sequences."""
    routes_res = await db.execute(select(Route).where(Route.is_active == True))
    routes = routes_res.scalars().all()

    response: List[RouteDetailResponse] = []
    for r in routes:
        rs_res = await db.execute(
            select(RouteStop, Stop)
            .join(Stop, RouteStop.stop_id == Stop.id)
            .where(RouteStop.route_id == r.id)
            .order_by(RouteStop.sequence_order)
        )
        stop_details: List[RouteStopDetail] = []
        for rs, s in rs_res.all():
            lat, lon = extract_stop_coordinates(s)
            stop_details.append(
                RouteStopDetail(
                    id=rs.id,
                    stop_id=s.id,
                    stop_name=s.name,
                    stop_code=s.code,
                    sequence_order=rs.sequence_order,
                    distance_from_origin_km=float(rs.distance_from_origin_km),
                    stage_fare_inr=float(rs.stage_fare_inr),
                    latitude=lat,
                    longitude=lon,
                )
            )
        response.append(
            RouteDetailResponse(
                id=r.id,
                route_number=r.route_number,
                name=r.name,
                direction=r.direction,
                corridor_code=r.corridor_code,
                base_fare=float(r.base_fare),
                fare_per_km=float(r.fare_per_km),
                stops=stop_details,
            )
        )
    return response


@router.get("/{route_id}", response_model=RouteDetailResponse)
async def get_route(route_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Retrieves route details with all ordered stops."""
    r_res = await db.execute(select(Route).where(Route.id == route_id))
    r = r_res.scalar_one_or_none()
    if not r:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Route '{route_id}' not found",
        )

    rs_res = await db.execute(
        select(RouteStop, Stop)
        .join(Stop, RouteStop.stop_id == Stop.id)
        .where(RouteStop.route_id == r.id)
        .order_by(RouteStop.sequence_order)
    )
    stop_details: List[RouteStopDetail] = []
    for rs, s in rs_res.all():
        lat, lon = extract_stop_coordinates(s)
        stop_details.append(
            RouteStopDetail(
                id=rs.id,
                stop_id=s.id,
                stop_name=s.name,
                stop_code=s.code,
                sequence_order=rs.sequence_order,
                distance_from_origin_km=float(rs.distance_from_origin_km),
                stage_fare_inr=float(rs.stage_fare_inr),
                latitude=lat,
                longitude=lon,
            )
        )

    return RouteDetailResponse(
        id=r.id,
        route_number=r.route_number,
        name=r.name,
        direction=r.direction,
        corridor_code=r.corridor_code,
        base_fare=float(r.base_fare),
        fare_per_km=float(r.fare_per_km),
        stops=stop_details,
    )


@router.websocket("/{route_id}/stream")
async def route_corridor_telemetry_stream(
    websocket: WebSocket,
    route_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Live Route Corridor Bus WebSocket Stream (Task 8.2).
    
    Streams real-time vehicle positions, arrivals, and crowd tiers for all buses
    operating on this corridor. Pushes instant telemetry fixes via PubSub or heartbeats
    every 3 seconds.
    """
    await websocket.accept()
    logger.info(f"Client connected to corridor stream for Route {route_id}.")

    channel = pubsub_service.route_telemetry_channel(route_id)

    try:
        # Push initial fleet snapshot using injected session
        snapshot = await fetch_corridor_telemetry_snapshot(route_id, db)
        await websocket.send_json({
            "event": "SNAPSHOT",
            "route_id": str(route_id),
            "corridor_code": snapshot.corridor_code,
            "active_buses_count": snapshot.active_buses_count,
            "buses": [b.model_dump(mode="json") for b in snapshot.buses],
        })

        async with pubsub_service.listen(channel) as queue:
            while True:
                try:
                    # Wait for telemetry update or 3-second heartbeat timeout
                    message = await asyncio.wait_for(queue.get(), timeout=3.0)
                    await websocket.send_json({
                        "event": "BUS_UPDATE",
                        "data": message,
                    })
                except asyncio.TimeoutError:
                    # Heartbeat tick every 3 seconds
                    await websocket.send_json({
                        "event": "HEARTBEAT",
                        "route_id": str(route_id),
                        "timestamp": datetime.utcnow().isoformat(),
                    })
    except WebSocketDisconnect:
        logger.info(f"Client disconnected from Route {route_id} corridor stream.")
    except Exception as e:
        logger.warning(f"Error in Route {route_id} corridor stream: {e}")

