from datetime import datetime, timedelta
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.logging import logger
from app.core.security import require_role
from app.models.enums import PassStatus, PassType, UserRole
from app.models.pass_and_sos import TransitPass
from app.models.user import User
from app.schemas.transit_pass import (
    AdminPassReviewRequest,
    AdminPassReviewResponse,
    AdminPendingPassesResponse,
    PassResponse,
)

router = APIRouter()


@router.get(
    "/pending",
    response_model=AdminPendingPassesResponse,
    summary="List Pending Transit Pass Applications for Depot Review",
)
async def get_pending_pass_applications(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    pass_type: Optional[PassType] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_role(UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Admin endpoint to retrieve student and commuter pass applications awaiting document review."""
    filters = [TransitPass.status == PassStatus.PENDING]
    if pass_type:
        filters.append(TransitPass.pass_type == pass_type)

    # Count total
    count_stmt = select(func.count(TransitPass.id)).where(and_(*filters))
    count_res = await db.execute(count_stmt)
    total_count = count_res.scalar_one() or 0

    # Query items with user profile loaded
    query = (
        select(TransitPass)
        .where(and_(*filters))
        .options(selectinload(TransitPass.user))
        .order_by(desc(TransitPass.created_at))
        .offset(offset)
        .limit(limit)
    )
    res = await db.execute(query)
    passes = list(res.scalars().all())

    items = [
        PassResponse(
            id=p.id,
            user_id=p.user_id,
            pass_number=p.pass_number,
            pass_type=p.pass_type,
            institution_name=p.institution_name,
            status=p.status,
            valid_from=p.valid_from,
            valid_until=p.valid_until,
            price_paid=float(p.price_paid) if p.price_paid else None,
            student_id_url=p.student_id_url,
            bonafide_url=p.bonafide_url,
            rejection_reason=p.rejection_reason,
            created_at=p.created_at,
            reviewed_at=p.reviewed_at,
            user_name=p.user.full_name if p.user else None,
            user_phone=p.user.phone_number if p.user else None,
        )
        for p in passes
    ]

    return AdminPendingPassesResponse(
        total=total_count,
        limit=limit,
        offset=offset,
        passes=items,
    )


@router.post(
    "/{pass_id}/review",
    response_model=AdminPassReviewResponse,
    summary="Approve or Reject Student / Commuter Pass Application",
)
async def review_pass_application(
    pass_id: uuid.UUID,
    payload: AdminPassReviewRequest,
    db: AsyncSession = Depends(get_db),
    admin_user: User = Depends(require_role(UserRole.ADMIN, UserRole.SUPER_ADMIN)),
):
    """Depot administrator review action for submitted bonafide documents and student credentials."""
    stmt = (
        select(TransitPass)
        .where(TransitPass.id == pass_id)
        .options(selectinload(TransitPass.user))
    )
    res = await db.execute(stmt)
    transit_pass = res.scalar_one_or_none()

    if not transit_pass:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transit pass application not found.")

    if transit_pass.status != PassStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Pass is not pending review. Current status is '{transit_pass.status.value}'.",
        )

    now = datetime.utcnow()

    if payload.action == "APPROVE":
        valid_from = now
        valid_until = now + timedelta(days=payload.valid_days)
        default_price = (
            settings.STUDENT_PASS_DEFAULT_PRICE
            if transit_pass.pass_type == PassType.STUDENT_CONCESSION
            else settings.COMMUTER_PASS_DEFAULT_PRICE
        )
        subsidized_fee = payload.subsidized_fee if payload.subsidized_fee is not None else default_price

        transit_pass.status = PassStatus.APPROVED
        transit_pass.reviewed_at = now
        transit_pass.valid_from = valid_from
        transit_pass.valid_until = valid_until
        transit_pass.price_paid = subsidized_fee
        transit_pass.rejection_reason = None

        await db.commit()
        await db.refresh(transit_pass)

        logger.info(
            f"Admin {admin_user.id} APPROVED TransitPass {transit_pass.pass_number} "
            f"(Fee: ₹{subsidized_fee}, Valid: {payload.valid_days} days)."
        )

        return AdminPassReviewResponse(
            success=True,
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            status=transit_pass.status,
            message="Transit pass application approved successfully.",
            valid_from=valid_from,
            valid_until=valid_until,
            subsidized_fee=subsidized_fee,
        )

    elif payload.action == "REJECT":
        if not payload.rejection_reason or not payload.rejection_reason.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rejection reason is mandatory when rejecting a pass application.",
            )

        transit_pass.status = PassStatus.REJECTED
        transit_pass.reviewed_at = now
        transit_pass.rejection_reason = payload.rejection_reason.strip()

        await db.commit()
        await db.refresh(transit_pass)

        logger.info(
            f"Admin {admin_user.id} REJECTED TransitPass {transit_pass.pass_number}: "
            f"'{transit_pass.rejection_reason}'."
        )

        return AdminPassReviewResponse(
            success=True,
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            status=transit_pass.status,
            message="Transit pass application rejected.",
            rejection_reason=transit_pass.rejection_reason,
        )

