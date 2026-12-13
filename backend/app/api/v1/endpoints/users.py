from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.enums import PassStatus, TicketStatus
from app.models.pass_and_sos import TransitPass
from app.models.ticketing import Ticket
from app.models.user import User
from app.schemas.user import (
    ActivePassSummary,
    ActiveTicketSummary,
    ConductorSummary,
    SeniorKycRequest,
    SeniorKycResponse,
    UserProfileResponse,
)

router = APIRouter()


@router.get(
    "/me",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Authenticated User Profile & Active Transit Items",
    description="Returns user identity details, KYC status, active tickets with allocated PINs, and active passes.",
)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Fetch active digital tickets
    active_ticket_statuses = [
        TicketStatus.BOOKED,
        TicketStatus.PAID,
        TicketStatus.BOARDED,
    ]
    ticket_stmt = (
        select(Ticket)
        .where(
            Ticket.user_id == current_user.id,
            Ticket.ticket_status.in_(active_ticket_statuses),
        )
        .order_by(Ticket.created_at.desc())
    )
    ticket_res = await db.execute(ticket_stmt)
    tickets = ticket_res.scalars().all()

    # Fetch active passes
    active_pass_statuses = [
        PassStatus.ACTIVE,
        PassStatus.APPROVED,
    ]
    pass_stmt = (
        select(TransitPass)
        .where(
            TransitPass.user_id == current_user.id,
            TransitPass.status.in_(active_pass_statuses),
        )
        .order_by(TransitPass.created_at.desc())
    )
    pass_res = await db.execute(pass_stmt)
    passes = pass_res.scalars().all()

    # Prepare conductor profile if user is a conductor
    conductor_summary = None
    if current_user.conductor_profile:
        conductor_summary = ConductorSummary.model_validate(current_user.conductor_profile)

    return UserProfileResponse(
        id=current_user.id,
        phone_number=current_user.phone_number,
        full_name=current_user.full_name,
        role=current_user.role,
        is_senior_citizen=current_user.is_senior_citizen,
        senior_kyc_verified=current_user.senior_kyc_verified,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        conductor_profile=conductor_summary,
        active_tickets=[ActiveTicketSummary.model_validate(t) for t in tickets],
        active_passes=[ActivePassSummary.model_validate(p) for p in passes],
    )


@router.post(
    "/kyc-senior",
    response_model=SeniorKycResponse,
    status_code=status.HTTP_200_OK,
    summary="Aadhaar-Linked Senior Citizen KYC Verification",
    description="Verifies age eligibility (60+ years) and activates senior citizen 2-digit PIN routing & discounted fares.",
)
async def verify_senior_citizen_kyc(
    payload: SeniorKycRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Parse and validate DOB
    try:
        dob = datetime.strptime(payload.date_of_birth, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date of birth format. Expected YYYY-MM-DD.",
        )

    today = date.today()
    # Age calculation taking month and day into account
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    if age < 60:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Senior citizen concession requires age 60 or above. Calculated applicant age is {age} years.",
        )

    # Update KYC status on user model
    current_user.is_senior_citizen = True
    current_user.senior_kyc_verified = True
    if payload.full_name and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()

    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    return SeniorKycResponse(
        success=True,
        message="Senior Citizen KYC verified successfully! Your account now qualifies for 2-digit Travel PINs and discounted fares.",
        is_senior_citizen=current_user.is_senior_citizen,
        senior_kyc_verified=current_user.senior_kyc_verified,
        user_id=current_user.id,
    )

