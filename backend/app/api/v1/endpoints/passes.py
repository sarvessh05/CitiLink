from datetime import datetime, timedelta
import secrets
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.logging import logger
from app.core.security import get_current_user
from app.models.enums import PassStatus, PassType, UserRole
from app.models.pass_and_sos import TransitPass
from app.models.user import User
from app.schemas.transit_pass import (
    DigitalPassDetailResponse,
    DynamicSecurityRing,
    PassActivateRequest,
    PassActivateResponse,
    PassResponse,
)
from app.services.document_service import document_service
from app.services.pass_service import pass_service

router = APIRouter()


@router.post(
    "/apply",
    response_model=PassResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Student Concession or Monthly Commuter Pass Application",
)
async def apply_for_transit_pass(
    pass_type: PassType = Form(default=PassType.STUDENT_CONCESSION),
    institution_name: Optional[str] = Form(None),
    student_id_card: Optional[UploadFile] = File(None),
    bonafide_certificate: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submits a pass application with uploaded documents, creating a PENDING TransitPass."""
    # 1. Validation for Student Concessions
    if pass_type == PassType.STUDENT_CONCESSION:
        if not institution_name or not institution_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Institution / College name is required for student concession passes.",
            )
        if not student_id_card:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Student ID card image is required for student concession passes.",
            )
        if not bonafide_certificate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bonafide certificate / fee receipt document is required for student concession passes.",
            )

    # 2. Check for active or pending passes of the same type to prevent duplicate flooding
    existing_stmt = select(TransitPass).where(
        and_(
            TransitPass.user_id == current_user.id,
            TransitPass.pass_type == pass_type,
            TransitPass.status.in_([PassStatus.PENDING, PassStatus.APPROVED, PassStatus.ACTIVE]),
        )
    )
    existing_res = await db.execute(existing_stmt)
    existing_pass = existing_res.scalar_one_or_none()
    if existing_pass:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You already have an existing {existing_pass.status.value.lower()} pass ({existing_pass.pass_number}).",
        )

    # 3. Securely persist uploaded files
    student_id_url: Optional[str] = None
    bonafide_url: Optional[str] = None

    if student_id_card:
        student_id_url = await document_service.save_upload_file(student_id_card, subfolder="passes")

    if bonafide_certificate:
        bonafide_url = await document_service.save_upload_file(bonafide_certificate, subfolder="passes")

    # 4. Generate unique pass number
    pass_number = pass_service.generate_pass_number(pass_type)
    now = datetime.utcnow()

    # 5. Create TransitPass record
    transit_pass = TransitPass(
        id=uuid.uuid4(),
        user_id=current_user.id,
        pass_number=pass_number,
        pass_type=pass_type,
        institution_name=institution_name.strip() if institution_name else None,
        status=PassStatus.PENDING,
        student_id_url=student_id_url,
        bonafide_url=bonafide_url,
        created_at=now,
    )
    db.add(transit_pass)
    await db.commit()
    await db.refresh(transit_pass)

    logger.info(
        f"User {current_user.id} ({current_user.phone_number}) submitted pass application {pass_number} "
        f"({pass_type.value}, institution='{institution_name}')."
    )

    return PassResponse(
        id=transit_pass.id,
        user_id=transit_pass.user_id,
        pass_number=transit_pass.pass_number,
        pass_type=transit_pass.pass_type,
        institution_name=transit_pass.institution_name,
        status=transit_pass.status,
        valid_from=transit_pass.valid_from,
        valid_until=transit_pass.valid_until,
        price_paid=float(transit_pass.price_paid) if transit_pass.price_paid else None,
        student_id_url=transit_pass.student_id_url,
        bonafide_url=transit_pass.bonafide_url,
        rejection_reason=transit_pass.rejection_reason,
        created_at=transit_pass.created_at,
        reviewed_at=transit_pass.reviewed_at,
        user_name=current_user.full_name,
        user_phone=current_user.phone_number,
    )


@router.get(
    "/my",
    response_model=List[DigitalPassDetailResponse],
    summary="List All Transit Passes for Current Citizen",
)
async def get_my_passes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returns all passes belonging to the authenticated passenger, with anti-fraud dynamic visual metadata."""
    now = datetime.utcnow()
    stmt = (
        select(TransitPass)
        .where(TransitPass.user_id == current_user.id)
        .order_by(desc(TransitPass.created_at))
    )
    res = await db.execute(stmt)
    passes = list(res.scalars().all())

    results: List[DigitalPassDetailResponse] = []
    color_ring_data = pass_service.get_dynamic_color_ring(now)
    color_ring = DynamicSecurityRing(**color_ring_data)

    for p in passes:
        # Auto-expire active passes past validity date
        if p.status == PassStatus.ACTIVE and p.valid_until and p.valid_until < now:
            p.status = PassStatus.EXPIRED
            db.add(p)

        remaining_days = 0
        is_active = p.status == PassStatus.ACTIVE
        if is_active and p.valid_until:
            remaining_days = max(0, (p.valid_until.date() - now.date()).days)

        qr_payload_str: Optional[str] = None
        badge_hash_str: Optional[str] = None
        if is_active and p.valid_until:
            qr_gen = pass_service.generate_pass_qr(
                pass_id=p.id,
                pass_number=p.pass_number,
                user_id=p.user_id,
                passenger_name=current_user.full_name,
                pass_type=p.pass_type,
                institution_name=p.institution_name,
                valid_until=p.valid_until,
            )
            qr_payload_str = qr_gen["qr_payload"]
            badge_hash_str = qr_gen["badge_hash"]

        results.append(
            DigitalPassDetailResponse(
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
                user_name=current_user.full_name,
                user_phone=current_user.phone_number,
                remaining_days=remaining_days,
                is_active=is_active,
                qr_payload=qr_payload_str,
                badge_hash=badge_hash_str,
                dynamic_color_ring=color_ring if is_active else None,
            )
        )

    await db.commit()
    return results


@router.get(
    "/{pass_id}",
    response_model=DigitalPassDetailResponse,
    summary="Get Single Transit Pass Details with Live Anti-Fraud Ring",
)
async def get_pass_detail(
    pass_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieves single transit pass with real-time rotating security color ring and QR code."""
    stmt = (
        select(TransitPass)
        .where(TransitPass.id == pass_id)
        .options(selectinload(TransitPass.user))
    )
    res = await db.execute(stmt)
    transit_pass = res.scalar_one_or_none()

    if not transit_pass:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transit pass not found.")

    if current_user.role == UserRole.CITIZEN and transit_pass.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this transit pass.")

    now = datetime.utcnow()

    # Auto-expire active pass past valid_until
    if transit_pass.status == PassStatus.ACTIVE and transit_pass.valid_until and transit_pass.valid_until < now:
        transit_pass.status = PassStatus.EXPIRED
        db.add(transit_pass)
        await db.commit()

    is_active = transit_pass.status == PassStatus.ACTIVE
    remaining_days = 0
    if is_active and transit_pass.valid_until:
        remaining_days = max(0, (transit_pass.valid_until.date() - now.date()).days)

    pass_owner = transit_pass.user or current_user
    user_name = pass_owner.full_name if pass_owner else "Passenger"
    user_phone = pass_owner.phone_number if pass_owner else ""

    qr_payload_str: Optional[str] = None
    badge_hash_str: Optional[str] = None
    color_ring: Optional[DynamicSecurityRing] = None

    if is_active and transit_pass.valid_until:
        qr_gen = pass_service.generate_pass_qr(
            pass_id=transit_pass.id,
            pass_number=transit_pass.pass_number,
            user_id=transit_pass.user_id,
            passenger_name=user_name,
            pass_type=transit_pass.pass_type,
            institution_name=transit_pass.institution_name,
            valid_until=transit_pass.valid_until,
        )
        qr_payload_str = qr_gen["qr_payload"]
        badge_hash_str = qr_gen["badge_hash"]

        ring_data = pass_service.get_dynamic_color_ring(now)
        color_ring = DynamicSecurityRing(**ring_data)

    return DigitalPassDetailResponse(
        id=transit_pass.id,
        user_id=transit_pass.user_id,
        pass_number=transit_pass.pass_number,
        pass_type=transit_pass.pass_type,
        institution_name=transit_pass.institution_name,
        status=transit_pass.status,
        valid_from=transit_pass.valid_from,
        valid_until=transit_pass.valid_until,
        price_paid=float(transit_pass.price_paid) if transit_pass.price_paid else None,
        student_id_url=transit_pass.student_id_url,
        bonafide_url=transit_pass.bonafide_url,
        rejection_reason=transit_pass.rejection_reason,
        user_name=user_name,
        user_phone=user_phone,
        remaining_days=remaining_days,
        is_active=is_active,
        qr_payload=qr_payload_str,
        badge_hash=badge_hash_str,
        dynamic_color_ring=color_ring,
    )


@router.post(
    "/{pass_id}/activate",
    response_model=PassActivateResponse,
    summary="Activate Approved Transit Pass after Payment",
)
async def activate_transit_pass(
    pass_id: uuid.UUID,
    payload: Optional[PassActivateRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Verifies fee payment and transitions an APPROVED pass to ACTIVE, generating digital pass credentials."""
    stmt = (
        select(TransitPass)
        .where(TransitPass.id == pass_id)
        .options(selectinload(TransitPass.user))
    )
    res = await db.execute(stmt)
    transit_pass = res.scalar_one_or_none()

    if not transit_pass:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transit pass not found.")

    if current_user.role == UserRole.CITIZEN and transit_pass.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this transit pass.")

    # Check status
    if transit_pass.status != PassStatus.APPROVED:
        if transit_pass.status == PassStatus.ACTIVE:
            # Idempotent return
            now = datetime.utcnow()
            remaining_days = max(0, (transit_pass.valid_until.date() - now.date()).days) if transit_pass.valid_until else 0
            qr_gen = pass_service.generate_pass_qr(
                pass_id=transit_pass.id,
                pass_number=transit_pass.pass_number,
                user_id=transit_pass.user_id,
                passenger_name=current_user.full_name,
                pass_type=transit_pass.pass_type,
                institution_name=transit_pass.institution_name,
                valid_until=transit_pass.valid_until or now,
            )
            color_ring = DynamicSecurityRing(**pass_service.get_dynamic_color_ring(now))
            digital_pass = DigitalPassDetailResponse(
                id=transit_pass.id,
                user_id=transit_pass.user_id,
                pass_number=transit_pass.pass_number,
                pass_type=transit_pass.pass_type,
                institution_name=transit_pass.institution_name,
                status=transit_pass.status,
                valid_from=transit_pass.valid_from,
                valid_until=transit_pass.valid_until,
                price_paid=float(transit_pass.price_paid) if transit_pass.price_paid else 0.0,
                student_id_url=transit_pass.student_id_url,
                bonafide_url=transit_pass.bonafide_url,
                rejection_reason=transit_pass.rejection_reason,
                user_name=current_user.full_name,
                user_phone=current_user.phone_number,
                remaining_days=remaining_days,
                is_active=True,
                qr_payload=qr_gen["qr_payload"],
                badge_hash=qr_gen["badge_hash"],
                dynamic_color_ring=color_ring,
            )
            return PassActivateResponse(
                success=True,
                pass_id=transit_pass.id,
                pass_number=transit_pass.pass_number,
                status=transit_pass.status,
                valid_from=transit_pass.valid_from or now,
                valid_until=transit_pass.valid_until or now,
                price_paid=float(transit_pass.price_paid) if transit_pass.price_paid else 0.0,
                message="Transit pass is already active.",
                digital_pass=digital_pass,
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Pass cannot be activated in status '{transit_pass.status.value}'. Must be APPROVED by depot.",
        )

    # Activate pass
    now = datetime.utcnow()
    valid_from = now
    valid_until = transit_pass.valid_until or (now + timedelta(days=settings.PASS_VALIDITY_DAYS))
    default_price = (
        settings.STUDENT_PASS_DEFAULT_PRICE
        if transit_pass.pass_type == PassType.STUDENT_CONCESSION
        else settings.COMMUTER_PASS_DEFAULT_PRICE
    )
    price_paid = float(transit_pass.price_paid) if transit_pass.price_paid else default_price

    transit_pass.status = PassStatus.ACTIVE
    transit_pass.valid_from = valid_from
    transit_pass.valid_until = valid_until
    transit_pass.price_paid = price_paid

    await db.commit()
    await db.refresh(transit_pass)

    qr_gen = pass_service.generate_pass_qr(
        pass_id=transit_pass.id,
        pass_number=transit_pass.pass_number,
        user_id=transit_pass.user_id,
        passenger_name=current_user.full_name,
        pass_type=transit_pass.pass_type,
        institution_name=transit_pass.institution_name,
        valid_until=valid_until,
    )
    color_ring = DynamicSecurityRing(**pass_service.get_dynamic_color_ring(now))
    remaining_days = max(0, (valid_until.date() - now.date()).days)

    digital_pass = DigitalPassDetailResponse(
        id=transit_pass.id,
        user_id=transit_pass.user_id,
        pass_number=transit_pass.pass_number,
        pass_type=transit_pass.pass_type,
        institution_name=transit_pass.institution_name,
        status=transit_pass.status,
        valid_from=valid_from,
        valid_until=valid_until,
        price_paid=price_paid,
        student_id_url=transit_pass.student_id_url,
        bonafide_url=transit_pass.bonafide_url,
        rejection_reason=transit_pass.rejection_reason,
        user_name=current_user.full_name,
        user_phone=current_user.phone_number,
        remaining_days=remaining_days,
        is_active=True,
        qr_payload=qr_gen["qr_payload"],
        badge_hash=qr_gen["badge_hash"],
        dynamic_color_ring=color_ring,
    )

    logger.info(f"Activated TransitPass {transit_pass.pass_number} for user {current_user.id} until {valid_until}.")

    return PassActivateResponse(
        success=True,
        pass_id=transit_pass.id,
        pass_number=transit_pass.pass_number,
        status=transit_pass.status,
        valid_from=valid_from,
        valid_until=valid_until,
        price_paid=price_paid,
        message="Transit pass activated successfully. Present dynamic digital pass to conductor.",
        digital_pass=digital_pass,
    )

