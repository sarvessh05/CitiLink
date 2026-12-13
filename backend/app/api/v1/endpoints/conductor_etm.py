from datetime import datetime, timedelta
import secrets
from typing import Any, Dict, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.logging import logger
from app.core.security import require_role
from app.models.enums import (
    BoardingMethod,
    PassengerType,
    PassStatus,
    PaymentStatus,
    TicketStatus,
    TicketType,
    TripDirection,
    TripStatus,
    UserRole,
)
from app.models.pass_and_sos import TransitPass
from app.models.ticketing import BoardingEvent, Ticket
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.models.user import ConductorProfile, User
from app.schemas.conductor_etm import (
    BusOption,
    CashBoardRequest,
    CashBoardResponse,
    ConductorSetupResponse,
    ManifestTicket,
    OfflineSyncEvent,
    OfflineSyncRequest,
    OfflineSyncResponse,
    RouteManifestResponse,
    RouteOption,
    StopBrief,
    TripBoardRequest,
    TripBoardResponse,
    TripStartRequest,
    TripStartResponse,
)
from app.schemas.ticketing import (
    ConductorUpiConfirmRequest,
    ConductorUpiQrGenerateRequest,
    ConductorUpiQrResponse,
    ConductorUpiStatusResponse,
)
from app.schemas.transit_pass import (
    ConductorPassVerifyRequest,
    ConductorPassVerifyResponse,
)
from app.services.cache_service import cache_service
from app.services.fare_service import (
    InvalidStopSequenceError,
    StopNotFoundError,
    fare_service,
)
from app.services.pass_service import (
    ExpiredPassError,
    InvalidPassQRError,
    pass_service,
)
from app.services.pin_allocator import pin_allocator

router = APIRouter()


@router.post(
    "/upi-qr/generate",
    response_model=ConductorUpiQrResponse,
    summary="Generate Dynamic On-Bus NPCI UPI QR for Walk-in Passengers",
)
async def generate_conductor_upi_qr(
    payload: ConductorUpiQrGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Generates an on-bus dynamic UPI intent QR code displayed on the conductor's ETM terminal."""
    # 1. Fetch TripRun
    trip_stmt = select(TripRun).where(TripRun.id == payload.trip_run_id)
    trip_res = await db.execute(trip_stmt)
    trip_run = trip_res.scalar_one_or_none()

    if not trip_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip run not found.")

    # 2. Calculate Journey Stage Fare
    try:
        fare_breakdown = await fare_service.calculate_fare(
            db=db,
            route_id=trip_run.route_id,
            from_stop_id=payload.from_stop_id,
            to_stop_id=payload.to_stop_id,
            passenger_count=payload.passenger_count,
            is_senior=payload.is_senior,
        )
    except StopNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStopSequenceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # 3. Create Unique UPI Transaction Reference
    txn_id = f"TXN_{uuid.uuid4().hex[:12].upper()}"
    fare_amount = fare_breakdown.final_fare

    # 4. Standard NPCI UPI Intent Format
    upi_intent_url = (
        f"upi://pay?pa=citilink@upi"
        f"&pn=CitiLink+Nashik"
        f"&am={fare_amount:.2f}"
        f"&cu=INR"
        f"&tr={txn_id}"
        f"&tn=CitiLink+Bus+Ticket+{txn_id}"
    )

    now = datetime.utcnow()
    expires_in_seconds = 300  # 5 minutes QR validity

    # 5. Store pending dynamic UPI transaction in cache
    txn_data: Dict[str, Any] = {
        "txn_id": txn_id,
        "trip_run_id": str(trip_run.id),
        "route_id": str(trip_run.route_id),
        "from_stop_id": str(payload.from_stop_id),
        "to_stop_id": str(payload.to_stop_id),
        "from_sequence": fare_breakdown.from_sequence,
        "to_sequence": fare_breakdown.to_sequence,
        "passenger_count": payload.passenger_count,
        "is_senior": payload.is_senior,
        "fare_amount": fare_amount,
        "status": "PENDING",
        "ticket_id": None,
        "ticket_number": None,
        "created_at": now.isoformat(),
    }
    await cache_service.set(f"conductor_upi:{txn_id}", txn_data, ttl_seconds=expires_in_seconds)

    logger.info(
        f"Conductor {current_conductor.id} generated dynamic UPI QR {txn_id} "
        f"for TripRun {trip_run.id}: ₹{fare_amount} for {payload.passenger_count} pax."
    )

    return ConductorUpiQrResponse(
        txn_id=txn_id,
        trip_run_id=trip_run.id,
        route_id=trip_run.route_id,
        from_stop_id=payload.from_stop_id,
        to_stop_id=payload.to_stop_id,
        passenger_count=payload.passenger_count,
        fare_amount=fare_amount,
        is_senior=payload.is_senior,
        upi_intent_url=upi_intent_url,
        expires_in_seconds=expires_in_seconds,
        created_at=now,
    )


@router.get(
    "/upi-qr/{txn_id}/status",
    response_model=ConductorUpiStatusResponse,
    summary="Poll ETM UPI Payment Confirmation Status",
)
async def get_conductor_upi_status(
    txn_id: str,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """ETM polling endpoint to detect instantaneous UPI payment completion."""
    cache_key = f"conductor_upi:{txn_id}"
    txn_data = await cache_service.get(cache_key)

    if not txn_data:
        # Check if already confirmed in database
        stmt = select(Ticket).where(Ticket.payment_id == txn_id)
        res = await db.execute(stmt)
        ticket = res.scalar_one_or_none()
        if ticket:
            return ConductorUpiStatusResponse(
                txn_id=txn_id,
                status="PAID",
                ticket_id=ticket.id,
                ticket_number=ticket.ticket_number,
                fare_amount=float(ticket.fare_amount),
                passenger_count=ticket.passenger_count,
                soundbox_message=f"CitiLink वर ₹{float(ticket.fare_amount):.2f} प्राप्त झाले (Payment Received)",
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="UPI transaction expired or not found.",
        )

    ticket_id_val = uuid.UUID(txn_data["ticket_id"]) if txn_data.get("ticket_id") else None
    occupancy_val = txn_data.get("current_occupancy")
    soundbox_msg = None
    if txn_data.get("status") == "PAID":
        soundbox_msg = f"CitiLink वर ₹{txn_data['fare_amount']:.2f} प्राप्त झाले (Payment of ₹{txn_data['fare_amount']:.2f} received on CitiLink)"

    return ConductorUpiStatusResponse(
        txn_id=txn_id,
        status=txn_data["status"],
        ticket_id=ticket_id_val,
        ticket_number=txn_data.get("ticket_number"),
        fare_amount=txn_data["fare_amount"],
        passenger_count=txn_data["passenger_count"],
        current_occupancy=occupancy_val,
        soundbox_message=soundbox_msg,
        created_at=datetime.fromisoformat(txn_data["created_at"]) if txn_data.get("created_at") else None,
    )


@router.post(
    "/upi-qr/{txn_id}/confirm",
    response_model=ConductorUpiStatusResponse,
    summary="Confirm On-Bus UPI Payment & Issue Boarded Ticket",
)
async def confirm_conductor_upi_payment(
    txn_id: str,
    payload: Optional[ConductorUpiConfirmRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Simulates/confirms UPI payment receipt, issues instant BOARDED ticket, and increments occupancy."""
    cache_key = f"conductor_upi:{txn_id}"
    txn_data = await cache_service.get(cache_key)

    if not txn_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="UPI transaction expired or not found.",
        )

    # Idempotent check
    if txn_data.get("status") == "PAID":
        ticket_id_val = uuid.UUID(txn_data["ticket_id"]) if txn_data.get("ticket_id") else None
        return ConductorUpiStatusResponse(
            txn_id=txn_id,
            status="PAID",
            ticket_id=ticket_id_val,
            ticket_number=txn_data.get("ticket_number"),
            fare_amount=txn_data["fare_amount"],
            passenger_count=txn_data["passenger_count"],
            current_occupancy=txn_data.get("current_occupancy"),
            soundbox_message=f"CitiLink वर ₹{txn_data['fare_amount']:.2f} प्राप्त झाले (Payment Received)",
        )

    # 1. Fetch TripRun and update occupancy
    trip_run_id = uuid.UUID(txn_data["trip_run_id"])
    trip_stmt = select(TripRun).where(TripRun.id == trip_run_id)
    trip_res = await db.execute(trip_stmt)
    trip_run = trip_res.scalar_one_or_none()

    if not trip_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated TripRun not found.")

    pax_count = txn_data["passenger_count"]
    trip_run.current_occupancy += pax_count

    now = datetime.utcnow()
    ticket_id = uuid.uuid4()
    ticket_number = f"ETM-{now.strftime('%Y%m%d%H%M')}-{secrets.token_hex(2).upper()}"

    passenger_type = PassengerType.SENIOR if txn_data.get("is_senior") else PassengerType.STANDARD

    # 2. Issue BOARDED Ticket directly (passenger is already on the bus)
    ticket = Ticket(
        id=ticket_id,
        ticket_number=ticket_number,
        user_id=None,  # Walk-in passenger on bus
        route_id=uuid.UUID(txn_data["route_id"]),
        from_stop_id=uuid.UUID(txn_data["from_stop_id"]),
        to_stop_id=uuid.UUID(txn_data["to_stop_id"]),
        from_stop_sequence=txn_data["from_sequence"],
        to_stop_sequence=txn_data["to_sequence"],
        passenger_count=pax_count,
        passenger_type=passenger_type,
        ticket_type=TicketType.DIGITAL,
        fare_amount=txn_data["fare_amount"],
        payment_status=PaymentStatus.PAID,
        payment_id=txn_id,
        ticket_status=TicketStatus.BOARDED,
        is_senior_pool=txn_data.get("is_senior", False),
        bound_trip_run_id=trip_run.id,
        boarded_at=now,
        created_at=now,
        valid_until=now + timedelta(minutes=90),
    )
    db.add(ticket)

    # 3. Create BoardingEvent Audit Record
    boarding_event = BoardingEvent(
        id=uuid.uuid4(),
        client_event_id=uuid.uuid4(),
        trip_run_id=trip_run.id,
        ticket_id=ticket.id,
        stop_id=uuid.UUID(txn_data["from_stop_id"]),
        validation_method=BoardingMethod.QR_SCAN,
        passenger_count=pax_count,
        device_timestamp=now,
        synced_at=now,
    )
    db.add(boarding_event)

    await db.commit()
    await db.refresh(trip_run)
    await db.refresh(ticket)

    # 4. Update transaction status in cache
    txn_data["status"] = "PAID"
    txn_data["ticket_id"] = str(ticket.id)
    txn_data["ticket_number"] = ticket.ticket_number
    txn_data["current_occupancy"] = trip_run.current_occupancy
    await cache_service.set(cache_key, txn_data, ttl_seconds=3600)

    logger.info(
        f"ETM Payment Confirmed for {txn_id}: Issued Ticket {ticket.ticket_number}, "
        f"Occupancy on TripRun {trip_run.id} updated to {trip_run.current_occupancy}."
    )

    soundbox_msg = f"CitiLink वर ₹{txn_data['fare_amount']:.2f} प्राप्त झाले (Payment of ₹{txn_data['fare_amount']:.2f} received on CitiLink)"

    return ConductorUpiStatusResponse(
        txn_id=txn_id,
        status="PAID",
        ticket_id=ticket.id,
        ticket_number=ticket.ticket_number,
        fare_amount=txn_data["fare_amount"],
        passenger_count=pax_count,
        current_occupancy=trip_run.current_occupancy,
        soundbox_message=soundbox_msg,
        created_at=datetime.fromisoformat(txn_data["created_at"]) if txn_data.get("created_at") else None,
    )


@router.post(
    "/passes/verify",
    response_model=ConductorPassVerifyResponse,
    summary="Conductor ETM Digital Pass QR & Number Verification",
)
async def verify_conductor_transit_pass(
    payload: ConductorPassVerifyRequest,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Conductor scans a student or commuter pass QR code on the ETM, returning instantaneous validity & credentials."""
    if not payload.qr_payload and not payload.pass_number:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either qr_payload or pass_number must be provided for pass verification.",
        )

    transit_pass: Optional[TransitPass] = None

    # 1. Scanned QR verification path
    if payload.qr_payload:
        try:
            decoded = pass_service.verify_pass_qr(payload.qr_payload)
            pass_id = uuid.UUID(decoded["pid"])
            stmt = (
                select(TransitPass)
                .where(TransitPass.id == pass_id)
                .options(selectinload(TransitPass.user))
            )
            res = await db.execute(stmt)
            transit_pass = res.scalar_one_or_none()
        except InvalidPassQRError:
            return ConductorPassVerifyResponse(
                is_valid=False,
                status="INVALID",
                message="Invalid or tampered digital pass QR code.",
            )
        except ExpiredPassError:
            return ConductorPassVerifyResponse(
                is_valid=False,
                status="EXPIRED",
                message="Transit pass has expired.",
            )

    # 2. Manual pass number fallback path
    elif payload.pass_number:
        stmt = (
            select(TransitPass)
            .where(TransitPass.pass_number == payload.pass_number.strip().upper())
            .options(selectinload(TransitPass.user))
        )
        res = await db.execute(stmt)
        transit_pass = res.scalar_one_or_none()

    if not transit_pass:
        return ConductorPassVerifyResponse(
            is_valid=False,
            status="NOT_FOUND",
            message="Transit pass record not found in system.",
        )

    now = datetime.utcnow()
    user = transit_pass.user
    p_name = user.full_name if user else "Passenger"
    p_phone = user.phone_number if user else ""

    # 3. Check pass status and expiration
    if transit_pass.status == PassStatus.PENDING:
        return ConductorPassVerifyResponse(
            is_valid=False,
            status="PENDING",
            message="Pass application is pending depot review.",
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            passenger_name=p_name,
            passenger_phone=p_phone,
            pass_type=transit_pass.pass_type,
            institution_name=transit_pass.institution_name,
            student_id_url=transit_pass.student_id_url,
        )

    if transit_pass.status == PassStatus.REJECTED:
        return ConductorPassVerifyResponse(
            is_valid=False,
            status="REJECTED",
            message=f"Pass application was rejected: {transit_pass.rejection_reason or 'Eligibility criteria not met'}",
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            passenger_name=p_name,
            passenger_phone=p_phone,
            pass_type=transit_pass.pass_type,
            institution_name=transit_pass.institution_name,
            student_id_url=transit_pass.student_id_url,
        )

    if transit_pass.status == PassStatus.APPROVED:
        return ConductorPassVerifyResponse(
            is_valid=False,
            status="APPROVED_UNPAID",
            message="Pass approved but not yet activated (payment pending).",
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            passenger_name=p_name,
            passenger_phone=p_phone,
            pass_type=transit_pass.pass_type,
            institution_name=transit_pass.institution_name,
            student_id_url=transit_pass.student_id_url,
            valid_until=transit_pass.valid_until,
        )

    if transit_pass.status == PassStatus.EXPIRED or (transit_pass.valid_until and transit_pass.valid_until < now):
        transit_pass.status = PassStatus.EXPIRED
        await db.commit()
        return ConductorPassVerifyResponse(
            is_valid=False,
            status="EXPIRED",
            message=f"Transit pass expired on {transit_pass.valid_until.strftime('%d %b %Y') if transit_pass.valid_until else 'N/A'}.",
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            passenger_name=p_name,
            passenger_phone=p_phone,
            pass_type=transit_pass.pass_type,
            institution_name=transit_pass.institution_name,
            student_id_url=transit_pass.student_id_url,
            valid_until=transit_pass.valid_until,
            remaining_days=0,
        )

    if transit_pass.status == PassStatus.ACTIVE:
        remaining_days = max(0, (transit_pass.valid_until.date() - now.date()).days) if transit_pass.valid_until else 0
        logger.info(
            f"Conductor {current_conductor.id} verified valid pass {transit_pass.pass_number} "
            f"({transit_pass.pass_type.value}) for {p_name}."
        )
        return ConductorPassVerifyResponse(
            is_valid=True,
            status="VALID",
            message="Valid active transit pass.",
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            passenger_name=p_name,
            passenger_phone=p_phone,
            pass_type=transit_pass.pass_type,
            institution_name=transit_pass.institution_name,
            student_id_url=transit_pass.student_id_url,
            valid_from=transit_pass.valid_from,
            valid_until=transit_pass.valid_until,
            remaining_days=remaining_days,
        )

    return ConductorPassVerifyResponse(
        is_valid=False,
        status=transit_pass.status.value,
        message=f"Pass is in inactive status '{transit_pass.status.value}'.",
    )


@router.get(
    "/setup-data",
    response_model=ConductorSetupResponse,
    summary="Fetch ETM Initial Setup Data (Buses, Routes, Stops)",
)
async def get_conductor_setup_data(
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Returns active buses, routes with stops, and conductor profile info for ETM trip setup."""
    # Fetch buses
    bus_stmt = select(Bus).where(Bus.is_active == True).order_by(Bus.fleet_number)
    bus_res = await db.execute(bus_stmt)
    buses = bus_res.scalars().all()

    # Fetch routes with route_stops and stop
    route_stmt = (
        select(Route)
        .where(Route.is_active == True)
        .options(
            selectinload(Route.route_stops).selectinload(RouteStop.stop)
        )
        .order_by(Route.route_number)
    )
    route_res = await db.execute(route_stmt)
    routes = route_res.scalars().all()

    # Get conductor profile
    cond_stmt = select(ConductorProfile).where(ConductorProfile.user_id == current_conductor.id)
    cond_res = await db.execute(cond_stmt)
    cond_profile = cond_res.scalar_one_or_none()

    employee_id = cond_profile.employee_id if cond_profile else f"EMP-{str(current_conductor.id)[:6].upper()}"
    depot_name = cond_profile.depot_name if cond_profile else "Nashik Central CBS Depot"

    bus_options = [
        BusOption(
            id=b.id,
            registration_number=b.registration_number,
            fleet_number=b.fleet_number,
            is_electric=b.is_electric,
            seated_capacity=b.seated_capacity,
            standing_capacity=b.standing_capacity,
            total_capacity=b.total_capacity,
        )
        for b in buses
    ]

    route_options = []
    for r in routes:
        sorted_stops = sorted(r.route_stops, key=lambda s: s.sequence_order)
        stop_briefs = [
            StopBrief(
                id=rs.stop.id,
                name=rs.stop.name,
                code=rs.stop.code,
                sequence_order=rs.sequence_order,
                distance_from_origin_km=float(rs.distance_from_origin_km),
            )
            for rs in sorted_stops
            if rs.stop
        ]
        route_options.append(
            RouteOption(
                id=r.id,
                route_number=r.route_number,
                name=r.name,
                corridor_code=r.corridor_code,
                direction=r.direction,
                base_fare=float(r.base_fare),
                fare_per_km=float(r.fare_per_km),
                stops=stop_briefs,
            )
        )

    return ConductorSetupResponse(
        conductor_name=current_conductor.full_name,
        employee_id=employee_id,
        depot_name=depot_name,
        buses=bus_options,
        routes=route_options,
    )


@router.post(
    "/trips/start",
    response_model=TripStartResponse,
    summary="Start Trip Run on ETM & Initialize Corridor Manifest",
)
async def start_trip_run(
    payload: TripStartRequest,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Initializes an active TripRun on this bus, downloading the initial corridor manifest."""
    bus_stmt = select(Bus).where(Bus.id == payload.bus_id)
    bus_res = await db.execute(bus_stmt)
    bus = bus_res.scalar_one_or_none()
    if not bus:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bus not found.")

    route_stmt = select(Route).where(Route.id == payload.route_id)
    route_res = await db.execute(route_stmt)
    route = route_res.scalar_one_or_none()
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found.")

    cond_stmt = select(ConductorProfile).where(ConductorProfile.user_id == current_conductor.id)
    cond_res = await db.execute(cond_stmt)
    cond_profile = cond_res.scalar_one_or_none()
    cond_id = cond_profile.id if cond_profile else None

    dir_val = TripDirection.UP if payload.direction.upper() == "UP" else TripDirection.DOWN

    now = datetime.utcnow()
    trip_run = TripRun(
        id=uuid.uuid4(),
        route_id=route.id,
        bus_id=bus.id,
        conductor_id=cond_id,
        direction=dir_val,
        status=TripStatus.RUNNING,
        current_stop_sequence=1,
        current_occupancy=0,
        started_at=now,
        created_at=now,
    )
    db.add(trip_run)
    await db.commit()
    await db.refresh(trip_run)

    # Active ticket manifest count
    manifest_stmt = select(Ticket).where(
        Ticket.route_id == route.id,
        Ticket.ticket_status == TicketStatus.PAID,
        Ticket.valid_until > now,
    )
    manifest_res = await db.execute(manifest_stmt)
    active_tickets = manifest_res.scalars().all()

    logger.info(
        f"TripRun {trip_run.id} started by Conductor {current_conductor.full_name} "
        f"on {bus.fleet_number} for {route.route_number} ({len(active_tickets)} manifest tickets)."
    )

    return TripStartResponse(
        trip_run_id=trip_run.id,
        bus_id=bus.id,
        route_id=route.id,
        bus_registration=bus.registration_number,
        bus_fleet=bus.fleet_number,
        route_number=route.route_number,
        route_name=route.name,
        direction=payload.direction.upper(),
        current_occupancy=0,
        total_capacity=bus.total_capacity,
        started_at=now,
        manifest_count=len(active_tickets),
    )


@router.get(
    "/routes/{route_id}/manifest",
    response_model=RouteManifestResponse,
    summary="Download Active Route Corridor Manifest for ETM Offline Room Cache",
)
async def get_route_manifest(
    route_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Downloads all active unboarded tickets on this route corridor for sub-50ms local verification."""
    route_stmt = select(Route).where(Route.id == route_id)
    route_res = await db.execute(route_stmt)
    route = route_res.scalar_one_or_none()
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found.")

    now = datetime.utcnow()
    stmt = (
        select(Ticket)
        .where(
            Ticket.route_id == route_id,
            Ticket.ticket_status == TicketStatus.PAID,
            Ticket.valid_until > now,
        )
        .options(
            selectinload(Ticket.user),
            selectinload(Ticket.from_stop),
            selectinload(Ticket.to_stop),
        )
    )
    res = await db.execute(stmt)
    tickets = res.scalars().all()

    manifest_items = []
    for t in tickets:
        p_name = t.user.full_name if t.user else "Passenger"
        p_phone = t.user.phone_number if t.user else ""
        from_name = t.from_stop.name if t.from_stop else f"Stop #{t.from_stop_sequence}"
        to_name = t.to_stop.name if t.to_stop else f"Stop #{t.to_stop_sequence}"
        manifest_items.append(
            ManifestTicket(
                ticket_id=t.id,
                ticket_number=t.ticket_number,
                allocated_pin=t.allocated_pin,
                is_senior_pool=t.is_senior_pool,
                passenger_name=p_name,
                passenger_phone=p_phone,
                passenger_count=t.passenger_count,
                from_stop_id=t.from_stop_id,
                from_stop_name=from_name,
                to_stop_id=t.to_stop_id,
                to_stop_name=to_name,
                from_stop_sequence=t.from_stop_sequence,
                to_stop_sequence=t.to_stop_sequence,
                fare_amount=float(t.fare_amount),
                ticket_status=t.ticket_status.value,
                payment_status=t.payment_status.value,
                valid_until=t.valid_until,
            )
        )

    return RouteManifestResponse(
        route_id=route_id,
        route_number=route.route_number,
        total_active_tickets=len(manifest_items),
        generated_at=now,
        tickets=manifest_items,
    )


@router.post(
    "/trips/board",
    response_model=TripBoardResponse,
    summary="Validate PIN/Ticket & Board Passenger (Atomic Vehicle Binding & Occupancy Increment)",
)
async def board_passenger(
    payload: TripBoardRequest,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Conductor enters 2-digit senior or 3-digit standard PIN, binding ticket to bus and incrementing occupancy."""
    trip_stmt = (
        select(TripRun)
        .where(TripRun.id == payload.trip_run_id)
        .options(selectinload(TripRun.bus))
    )
    trip_res = await db.execute(trip_stmt)
    trip_run = trip_res.scalar_one_or_none()
    if not trip_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip run not found.")

    bus_capacity = trip_run.bus.total_capacity if trip_run.bus else 60

    if not payload.pin and not payload.ticket_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Either pin or ticket_id must be provided.")

    ticket: Optional[Ticket] = None
    if payload.pin:
        cleaned_pin = payload.pin.strip()
        t_stmt = (
            select(Ticket)
            .where(
                Ticket.route_id == trip_run.route_id,
                Ticket.allocated_pin == cleaned_pin,
            )
            .options(
                selectinload(Ticket.user),
                selectinload(Ticket.from_stop),
                selectinload(Ticket.to_stop),
            )
            .order_by(Ticket.created_at.desc())
        )
        t_res = await db.execute(t_stmt)
        ticket = t_res.scalar_one_or_none()
    elif payload.ticket_id:
        t_stmt = (
            select(Ticket)
            .where(Ticket.id == payload.ticket_id)
            .options(
                selectinload(Ticket.user),
                selectinload(Ticket.from_stop),
                selectinload(Ticket.to_stop),
            )
        )
        t_res = await db.execute(t_stmt)
        ticket = t_res.scalar_one_or_none()

    if not ticket:
        return TripBoardResponse(
            success=False,
            message="No active ticket found for this PIN on Route corridor.",
            current_occupancy=trip_run.current_occupancy,
            total_capacity=bus_capacity,
            audio_feedback="BEEP_ERROR",
        )

    # Check status
    if ticket.ticket_status == TicketStatus.BOARDED:
        return TripBoardResponse(
            success=False,
            message=f"Ticket {ticket.ticket_number} has ALREADY been boarded on another bus.",
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            current_occupancy=trip_run.current_occupancy,
            total_capacity=bus_capacity,
            audio_feedback="BEEP_WARNING",
        )

    if ticket.ticket_status != TicketStatus.PAID:
        return TripBoardResponse(
            success=False,
            message=f"Ticket is not paid (Current status: {ticket.ticket_status.value}).",
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            current_occupancy=trip_run.current_occupancy,
            total_capacity=bus_capacity,
            audio_feedback="BEEP_ERROR",
        )

    now = datetime.utcnow()
    if ticket.valid_until < now:
        ticket.ticket_status = TicketStatus.EXPIRED
        await db.commit()
        return TripBoardResponse(
            success=False,
            message="Ticket validity period has expired.",
            ticket_id=ticket.id,
            ticket_number=ticket.ticket_number,
            current_occupancy=trip_run.current_occupancy,
            total_capacity=bus_capacity,
            audio_feedback="BEEP_ERROR",
        )

    # Transition to BOARDED
    ticket.ticket_status = TicketStatus.BOARDED
    ticket.bound_trip_run_id = trip_run.id
    ticket.boarded_at = now

    trip_run.current_occupancy += ticket.passenger_count

    # Boarding event
    stop_id = payload.current_stop_id or ticket.from_stop_id
    boarding_event = BoardingEvent(
        id=uuid.uuid4(),
        client_event_id=uuid.uuid4(),
        trip_run_id=trip_run.id,
        ticket_id=ticket.id,
        stop_id=stop_id,
        validation_method=BoardingMethod.TRAVEL_PIN if payload.pin else BoardingMethod.QR_SCAN,
        passenger_count=ticket.passenger_count,
        device_timestamp=now,
        synced_at=now,
    )
    db.add(boarding_event)

    # Release PIN back to corridor pool
    await pin_allocator.release_pin(db, ticket.id)

    await db.commit()
    await db.refresh(trip_run)
    await db.refresh(ticket)

    p_name = ticket.user.full_name if ticket.user else "Passenger"
    from_name = ticket.from_stop.name if ticket.from_stop else "Origin Stop"
    to_name = ticket.to_stop.name if ticket.to_stop else "Destination Stop"

    logger.info(
        f"Passenger {p_name} boarded TripRun {trip_run.id} with PIN {ticket.allocated_pin}. "
        f"Occupancy: {trip_run.current_occupancy}/{bus_capacity}."
    )

    return TripBoardResponse(
        success=True,
        message=f"Boarded successfully: {ticket.passenger_count} passenger(s).",
        ticket_id=ticket.id,
        ticket_number=ticket.ticket_number,
        allocated_pin=ticket.allocated_pin,
        passenger_name=p_name,
        passenger_count=ticket.passenger_count,
        is_senior_pool=ticket.is_senior_pool,
        from_stop_name=from_name,
        to_stop_name=to_name,
        fare_amount=float(ticket.fare_amount),
        current_occupancy=trip_run.current_occupancy,
        total_capacity=bus_capacity,
        audio_feedback="BEEP_CONFIRM",
    )


@router.post(
    "/tickets/cash",
    response_model=CashBoardResponse,
    summary="Issue Quick Cash Ticket on ETM (2-Tap Boarding)",
)
async def issue_cash_ticket(
    payload: CashBoardRequest,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Issues an instant cash ticket on the handheld ETM, updating bus occupancy."""
    trip_stmt = (
        select(TripRun)
        .where(TripRun.id == payload.trip_run_id)
        .options(selectinload(TripRun.bus))
    )
    trip_res = await db.execute(trip_stmt)
    trip_run = trip_res.scalar_one_or_none()
    if not trip_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip run not found.")

    bus_capacity = trip_run.bus.total_capacity if trip_run.bus else 60

    try:
        fare_breakdown = await fare_service.calculate_fare(
            db=db,
            route_id=trip_run.route_id,
            from_stop_id=payload.from_stop_id,
            to_stop_id=payload.to_stop_id,
            passenger_count=payload.passenger_count,
            is_senior=payload.is_senior,
        )
    except StopNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except InvalidStopSequenceError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    now = datetime.utcnow()
    ticket_id = uuid.uuid4()
    ticket_number = f"CSH-{now.strftime('%Y%m%d%H%M')}-{secrets.token_hex(2).upper()}"

    trip_run.current_occupancy += payload.passenger_count

    ticket = Ticket(
        id=ticket_id,
        ticket_number=ticket_number,
        user_id=None,
        route_id=trip_run.route_id,
        from_stop_id=payload.from_stop_id,
        to_stop_id=payload.to_stop_id,
        from_stop_sequence=fare_breakdown.from_sequence,
        to_stop_sequence=fare_breakdown.to_sequence,
        passenger_count=payload.passenger_count,
        passenger_type=PassengerType.SENIOR if payload.is_senior else PassengerType.STANDARD,
        ticket_type=TicketType.CASH,
        fare_amount=fare_breakdown.final_fare,
        payment_status=PaymentStatus.PAID,
        payment_id=f"CASH_{secrets.token_hex(4).upper()}",
        ticket_status=TicketStatus.BOARDED,
        is_senior_pool=payload.is_senior,
        bound_trip_run_id=trip_run.id,
        boarded_at=now,
        created_at=now,
        valid_until=now + timedelta(minutes=90),
    )
    db.add(ticket)

    boarding_event = BoardingEvent(
        id=uuid.uuid4(),
        client_event_id=uuid.uuid4(),
        trip_run_id=trip_run.id,
        ticket_id=ticket.id,
        stop_id=payload.from_stop_id,
        validation_method=BoardingMethod.CASH_ISSUE,
        passenger_count=payload.passenger_count,
        device_timestamp=now,
        synced_at=now,
    )
    db.add(boarding_event)

    await db.commit()
    await db.refresh(trip_run)

    soundbox_msg = f"रोख ₹{fare_breakdown.final_fare:.2f} प्राप्त (Cash ₹{fare_breakdown.final_fare:.2f} received)"

    logger.info(
        f"Cash ticket {ticket.ticket_number} issued on TripRun {trip_run.id}: "
        f"₹{fare_breakdown.final_fare} for {payload.passenger_count} pax. "
        f"Occupancy: {trip_run.current_occupancy}/{bus_capacity}."
    )

    return CashBoardResponse(
        success=True,
        ticket_id=ticket.id,
        ticket_number=ticket.ticket_number,
        fare_amount=fare_breakdown.final_fare,
        passenger_count=payload.passenger_count,
        current_occupancy=trip_run.current_occupancy,
        total_capacity=bus_capacity,
        soundbox_message=soundbox_msg,
        issued_at=now,
    )


@router.post(
    "/sync",
    response_model=OfflineSyncResponse,
    summary="Batch Synchronize ETM Offline Boarding & Cash Event Queue (Idempotent)",
)
async def sync_etm_offline_events(
    payload: OfflineSyncRequest,
    db: AsyncSession = Depends(get_db),
    current_conductor: User = Depends(require_role(UserRole.CONDUCTOR, UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Flushes local events queued while the bus was in a network dead zone."""
    trip_stmt = select(TripRun).where(TripRun.id == payload.trip_run_id)
    trip_res = await db.execute(trip_stmt)
    trip_run = trip_res.scalar_one_or_none()
    if not trip_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip run not found.")

    synced_ids = []
    skipped_count = 0

    now = datetime.utcnow()

    for ev in payload.events:
        # Check idempotency: does client_event_id already exist?
        existing_stmt = select(BoardingEvent).where(BoardingEvent.client_event_id == ev.client_event_id)
        existing_res = await db.execute(existing_stmt)
        if existing_res.scalar_one_or_none():
            skipped_count += 1
            synced_ids.append(ev.client_event_id)
            continue

        if ev.event_type == "BOARD":
            t_stmt = None
            if ev.ticket_id:
                t_stmt = select(Ticket).where(Ticket.id == ev.ticket_id)
            elif ev.pin:
                t_stmt = select(Ticket).where(
                    Ticket.route_id == trip_run.route_id,
                    Ticket.allocated_pin == ev.pin.strip(),
                )

            if t_stmt is not None:
                t_res = await db.execute(t_stmt)
                ticket = t_res.scalar_one_or_none()
                if ticket and ticket.ticket_status != TicketStatus.BOARDED:
                    ticket.ticket_status = TicketStatus.BOARDED
                    ticket.bound_trip_run_id = trip_run.id
                    ticket.boarded_at = ev.device_timestamp
                    trip_run.current_occupancy += ticket.passenger_count
                    await pin_allocator.release_pin(db, ticket.id)

                    b_event = BoardingEvent(
                        id=uuid.uuid4(),
                        client_event_id=ev.client_event_id,
                        trip_run_id=trip_run.id,
                        ticket_id=ticket.id,
                        stop_id=ev.from_stop_id,
                        validation_method=BoardingMethod.TRAVEL_PIN if ev.pin else BoardingMethod.QR_SCAN,
                        passenger_count=ticket.passenger_count,
                        device_timestamp=ev.device_timestamp,
                        synced_at=now,
                    )
                    db.add(b_event)
                    synced_ids.append(ev.client_event_id)
                    continue

        elif ev.event_type == "CASH_BOARD":
            fare = ev.fare_amount if ev.fare_amount is not None else 15.00
            t_number = f"CSH-OFF-{now.strftime('%Y%m%d%H%M')}-{secrets.token_hex(2).upper()}"
            ticket = Ticket(
                id=uuid.uuid4(),
                ticket_number=t_number,
                user_id=None,
                route_id=trip_run.route_id,
                from_stop_id=ev.from_stop_id,
                to_stop_id=ev.to_stop_id or ev.from_stop_id,
                from_stop_sequence=1,
                to_stop_sequence=2,
                passenger_count=ev.passenger_count,
                passenger_type=PassengerType.SENIOR if ev.is_senior else PassengerType.STANDARD,
                ticket_type=TicketType.CASH,
                fare_amount=fare,
                payment_status=PaymentStatus.PAID,
                payment_id=f"CASH_{secrets.token_hex(4).upper()}",
                ticket_status=TicketStatus.BOARDED,
                is_senior_pool=ev.is_senior,
                bound_trip_run_id=trip_run.id,
                boarded_at=ev.device_timestamp,
                created_at=ev.device_timestamp,
                valid_until=ev.device_timestamp + timedelta(minutes=90),
            )
            db.add(ticket)
            trip_run.current_occupancy += ev.passenger_count

            b_event = BoardingEvent(
                id=uuid.uuid4(),
                client_event_id=ev.client_event_id,
                trip_run_id=trip_run.id,
                ticket_id=ticket.id,
                stop_id=ev.from_stop_id,
                validation_method=BoardingMethod.CASH_ISSUE,
                passenger_count=ev.passenger_count,
                device_timestamp=ev.device_timestamp,
                synced_at=now,
            )
            db.add(b_event)
            synced_ids.append(ev.client_event_id)
            continue

        skipped_count += 1

    await db.commit()
    await db.refresh(trip_run)

    return OfflineSyncResponse(
        success=True,
        synced_count=len(synced_ids) - skipped_count,
        skipped_count=skipped_count,
        current_occupancy=trip_run.current_occupancy,
        synced_client_event_ids=synced_ids,
    )


