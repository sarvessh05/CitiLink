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
from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import logger
from app.models.enums import SosStatus, TripStatus
from app.models.pass_and_sos import EmergencySosAlert
from app.models.transit import Bus, Route, TripRun
from app.models.user import User
from app.schemas.sos import (
    SosAlertResponse,
    SosResolveRequest,
    SosTriggerRequest,
)
from app.services.pubsub_service import pubsub_service

router = APIRouter()


async def build_sos_response(alert: EmergencySosAlert, db: AsyncSession) -> SosAlertResponse:
    """Enriches an EmergencySosAlert model with passenger, bus, and corridor info."""
    user_name = None
    user_phone = None
    if alert.user_id:
        u_res = await db.execute(select(User).where(User.id == alert.user_id))
        user = u_res.scalar_one_or_none()
        if user:
            user_name = user.full_name
            user_phone = user.phone_number

    bus_reg = None
    bus_fleet = None
    if alert.bus_id:
        b_res = await db.execute(select(Bus).where(Bus.id == alert.bus_id))
        bus = b_res.scalar_one_or_none()
        if bus:
            bus_reg = bus.registration_number
            bus_fleet = bus.fleet_number

    route_num = None
    route_name = None
    if alert.trip_run_id:
        tr_res = await db.execute(select(TripRun).where(TripRun.id == alert.trip_run_id))
        trip_run = tr_res.scalar_one_or_none()
        if trip_run:
            r_res = await db.execute(select(Route).where(Route.id == trip_run.route_id))
            route = r_res.scalar_one_or_none()
            if route:
                route_num = route.route_number
                route_name = route.name

    return SosAlertResponse(
        id=alert.id,
        user_id=alert.user_id,
        user_phone=user_phone,
        user_name=user_name,
        trip_run_id=alert.trip_run_id,
        bus_id=alert.bus_id,
        bus_registration=bus_reg,
        bus_fleet_number=bus_fleet,
        route_number=route_num,
        route_name=route_name,
        latitude=alert.latitude,
        longitude=alert.longitude,
        status=alert.status,
        notes=alert.notes,
        created_at=alert.created_at,
        resolved_at=alert.resolved_at,
    )


@router.post("/trigger", response_model=SosAlertResponse, status_code=status.HTTP_201_CREATED)
async def trigger_emergency_sos(
    payload: SosTriggerRequest,
    db: AsyncSession = Depends(get_db),
):
    """Emergency SOS Distress API (Task 8.3).
    
    Triggered when a passenger or crew member activates the red SOS distress beacon.
    Creates an EmergencySosAlert in state TRIGGERED, resolves transit context,
    and immediately broadcasts high-priority push events to the Depot Admin Console
    and conductor ETM via Redis PubSub and WebSockets.
    """
    resolved_bus_id = payload.bus_id
    resolved_trip_run_id = payload.trip_run_id

    # If trip_run_id provided, infer bus_id
    if resolved_trip_run_id and not resolved_bus_id:
        tr_res = await db.execute(select(TripRun).where(TripRun.id == resolved_trip_run_id))
        trip_run = tr_res.scalar_one_or_none()
        if trip_run:
            resolved_bus_id = trip_run.bus_id

    # If bus_id provided, infer running trip_run_id
    elif resolved_bus_id and not resolved_trip_run_id:
        tr_res = await db.execute(
            select(TripRun).where(
                and_(
                    TripRun.bus_id == resolved_bus_id,
                    TripRun.status == TripStatus.RUNNING,
                )
            )
        )
        trip_run = tr_res.scalar_one_or_none()
        if trip_run:
            resolved_trip_run_id = trip_run.id

    alert = EmergencySosAlert(
        id=uuid.uuid4(),
        user_id=payload.user_id,
        trip_run_id=resolved_trip_run_id,
        bus_id=resolved_bus_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        status=SosStatus.TRIGGERED,
        notes=payload.notes,
        created_at=datetime.utcnow(),
    )
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    # Enrich response
    response_payload = await build_sos_response(alert, db)

    # Broadcast distress alert immediately to Redis PubSub & WebSocket stream
    await pubsub_service.publish(
        channel=pubsub_service.sos_channel(),
        payload=response_payload.model_dump(),
    )

    logger.critical(
        f"🚨 EMERGENCY SOS TRIGGERED: Alert ID {alert.id} | Bus: {response_payload.bus_fleet_number} "
        f"| Lat/Lon: ({alert.latitude}, {alert.longitude}) | Notes: {alert.notes}"
    )

    return response_payload


@router.get("/active", response_model=List[SosAlertResponse])
async def list_active_sos_alerts(
    db: AsyncSession = Depends(get_db),
):
    """Returns all currently active (TRIGGERED or ACKNOWLEDGED) SOS distress alerts for the Depot Console."""
    stmt = (
        select(EmergencySosAlert)
        .where(EmergencySosAlert.status != SosStatus.RESOLVED)
        .order_by(desc(EmergencySosAlert.created_at))
    )
    res = await db.execute(stmt)
    alerts = res.scalars().all()

    return [await build_sos_response(a, db) for a in alerts]


@router.get("/{alert_id}", response_model=SosAlertResponse)
async def get_sos_alert(
    alert_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Inspects a single emergency distress alert."""
    stmt = select(EmergencySosAlert).where(EmergencySosAlert.id == alert_id)
    res = await db.execute(stmt)
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emergency SOS alert '{alert_id}' not found",
        )
    return await build_sos_response(alert, db)


@router.post("/{alert_id}/acknowledge", response_model=SosAlertResponse)
async def acknowledge_sos_alert(
    alert_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Conductor or Depot dispatcher acknowledges receipt of an emergency distress beacon."""
    stmt = select(EmergencySosAlert).where(EmergencySosAlert.id == alert_id)
    res = await db.execute(stmt)
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emergency SOS alert '{alert_id}' not found",
        )

    alert.status = SosStatus.ACKNOWLEDGED
    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    response_payload = await build_sos_response(alert, db)
    await pubsub_service.publish(
        channel=pubsub_service.sos_channel(),
        payload=response_payload.model_dump(),
    )
    return response_payload


@router.post("/{alert_id}/resolve", response_model=SosAlertResponse)
async def resolve_sos_alert(
    alert_id: uuid.UUID,
    payload: Optional[SosResolveRequest] = None,
    db: AsyncSession = Depends(get_db),
):
    """Admin or transit police officer marks an SOS distress alert as RESOLVED."""
    stmt = select(EmergencySosAlert).where(EmergencySosAlert.id == alert_id)
    res = await db.execute(stmt)
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Emergency SOS alert '{alert_id}' not found",
        )

    alert.status = SosStatus.RESOLVED
    alert.resolved_at = datetime.utcnow()
    if payload and payload.notes:
        alert.notes = payload.notes

    db.add(alert)
    await db.commit()
    await db.refresh(alert)

    response_payload = await build_sos_response(alert, db)
    await pubsub_service.publish(
        channel=pubsub_service.sos_channel(),
        payload=response_payload.model_dump(),
    )
    logger.info(f"Emergency SOS alert {alert_id} RESOLVED: {alert.notes}")
    return response_payload


@router.websocket("/stream")
async def sos_alerts_websocket_stream(
    websocket: WebSocket,
    db: AsyncSession = Depends(get_db),
):
    """WebSocket stream for real-time emergency distress alerts.
    
    Depot consoles and conductor ETMs subscribe to this stream to receive instant
    distress alarms without polling.
    """
    await websocket.accept()
    logger.info("Client connected to Emergency SOS WebSocket stream.")

    try:
        # Push initial snapshot of active alerts using injected session
        active_stmt = (
            select(EmergencySosAlert)
            .where(EmergencySosAlert.status != SosStatus.RESOLVED)
            .order_by(desc(EmergencySosAlert.created_at))
        )
        res = await db.execute(active_stmt)
        active_alerts = res.scalars().all()
        snapshot = [await build_sos_response(a, db) for a in active_alerts]

        await websocket.send_json({
            "event": "SNAPSHOT",
            "count": len(snapshot),
            "alerts": [a.model_dump(mode="json") for a in snapshot],
        })

        # Listen for real-time SOS events from PubSub
        async with pubsub_service.listen(pubsub_service.sos_channel()) as queue:
            while True:
                msg = await queue.get()
                await websocket.send_json({
                    "event": "SOS_UPDATE",
                    "alert": msg,
                })
    except WebSocketDisconnect:
        logger.info("Client disconnected from Emergency SOS WebSocket stream.")
    except Exception as e:
        logger.warning(f"Error in Emergency SOS WebSocket stream: {e}")

