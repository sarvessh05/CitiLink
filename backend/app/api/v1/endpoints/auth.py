from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.schemas.auth import (
    AdminLoginRequest,
    ConductorLoginRequest,
    OtpRequest,
    OtpResponse,
    OtpVerifyRequest,
    TokenResponse,
)
from app.schemas.user import UserSummary
from app.services.auth_service import auth_service

router = APIRouter()


@router.post(
    "/citizen/otp/request",
    response_model=OtpResponse,
    status_code=status.HTTP_200_OK,
    summary="Request 6-Digit OTP for Citizen Login / Registration",
    description="Generates a 6-digit cryptographic OTP cached in Redis/memory with a 5-minute TTL.",
)
async def request_citizen_otp(payload: OtpRequest):
    otp, ttl = await auth_service.request_otp(payload.phone_number)
    
    # In development or testing environment, include test_otp for ease of testing & evaluation
    test_otp = otp if settings.ENVIRONMENT in ["development", "testing"] else None
    
    return OtpResponse(
        success=True,
        message=f"OTP successfully sent to {payload.phone_number}. Valid for {ttl // 60} minutes.",
        phone_number=payload.phone_number,
        expires_in_seconds=ttl,
        test_otp=test_otp,
    )


@router.post(
    "/citizen/otp/verify",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify Citizen OTP & Generate Access Token",
    description="Validates OTP code, auto-registers citizen if first-time user, and returns JWT access token.",
)
async def verify_citizen_otp(
    payload: OtpVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    user, token, expires_in = await auth_service.verify_otp(
        db=db,
        phone=payload.phone_number,
        otp=payload.otp,
        full_name=payload.full_name,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserSummary.model_validate(user),
    )


@router.post(
    "/conductor/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Conductor ETM Handheld Terminal Login",
    description="Authenticates conductor using employee ID (e.g. EMP-1204) and numeric PIN.",
)
async def conductor_login(
    payload: ConductorLoginRequest,
    db: AsyncSession = Depends(get_db),
):
    user, profile, token, expires_in = await auth_service.verify_conductor_credentials(
        db=db,
        employee_id=payload.employee_id,
        pin=payload.pin,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserSummary.model_validate(user),
    )


@router.post(
    "/admin/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Municipal Depot Administrator Web Portal Login",
    description="Authenticates transit administrator and issues admin JWT token.",
)
async def admin_login(
    payload: AdminLoginRequest,
    db: AsyncSession = Depends(get_db),
):
    user, token, expires_in = await auth_service.admin_login(
        db=db,
        username_or_phone=payload.username_or_phone,
        password=payload.password,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserSummary.model_validate(user),
    )

