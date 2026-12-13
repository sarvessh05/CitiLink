import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.corridor import (
    CorridorStatusResponse,
    PinVerificationRequest,
    PinVerificationResponse,
)
from app.services.pin_allocator import pin_allocator

router = APIRouter()


@router.get(
    "/{route_id}/pin-status",
    response_model=CorridorStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Route Corridor PIN Pool Utilization & Available Capacity",
    description="Returns real-time capacity and active counts for both Standard (3-digit) and Senior (2-digit) PIN pools.",
)
async def get_corridor_pin_status(
    route_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    stats = await pin_allocator.get_corridor_pool_stats(db=db, route_id=route_id)
    return CorridorStatusResponse(
        route_id=route_id,
        standard_pool=stats["standard_pool"],
        senior_pool=stats["senior_pool"],
        total_active_passengers=stats["total_active_passengers"],
    )


@router.post(
    "/{route_id}/verify-pin",
    response_model=PinVerificationResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify Travel PIN on Route Corridor",
    description="Validates whether a 2-digit or 3-digit PIN is currently active and unboarded along this corridor.",
)
async def verify_corridor_pin(
    route_id: uuid.UUID,
    payload: PinVerificationRequest,
    db: AsyncSession = Depends(get_db),
):
    alloc = await pin_allocator.get_active_allocation(
        db=db,
        route_id=route_id,
        pin=payload.pin,
    )
    if not alloc:
        return PinVerificationResponse(
            is_active=False,
            pin=payload.pin,
            route_id=route_id,
            ticket_id=None,
            passenger_type=None,
            expires_at=None,
        )

    return PinVerificationResponse(
        is_active=True,
        pin=alloc.pin,
        route_id=route_id,
        ticket_id=alloc.ticket_id,
        passenger_type=alloc.pool_type.value,
        expires_at=alloc.expires_at,
    )

