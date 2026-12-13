import secrets
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.logging import logger
from app.core.security import create_access_token, verify_password
from app.models.enums import UserRole
from app.models.user import ConductorProfile, User
from app.schemas.auth import normalize_indian_phone
from app.services.cache_service import cache_service


class AuthService:
    """Core transit authentication and identity engine."""

    async def request_otp(self, phone: str) -> Tuple[str, int]:
        """Generates a 6-digit cryptographic OTP and caches it in Redis/memory with 5-minute TTL."""
        normalized_phone = normalize_indian_phone(phone)
        # 6-digit cryptographic random OTP (100000 - 999999)
        otp = f"{secrets.randbelow(900000) + 100000}"
        ttl = settings.OTP_EXPIRE_SECONDS

        await cache_service.set_otp(normalized_phone, otp, ttl_seconds=ttl)
        logger.info(f"Generated transit OTP for {normalized_phone} with {ttl}s TTL")
        return otp, ttl

    async def verify_otp(
        self,
        db: AsyncSession,
        phone: str,
        otp: str,
        full_name: Optional[str] = None,
    ) -> Tuple[User, str, int]:
        """Validates OTP, creates citizen User if new, and returns authenticated JWT access token."""
        normalized_phone = normalize_indian_phone(phone)
        cached_otp = await cache_service.get_otp(normalized_phone)

        if not cached_otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OTP code has expired or was not requested. Please request a new OTP.",
            )

        if cached_otp != otp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid OTP code. Please enter the correct 6-digit verification code.",
            )

        # Clear used OTP
        await cache_service.delete_otp(normalized_phone)

        # Look up or create Citizen User
        stmt = (
            select(User)
            .where(User.phone_number == normalized_phone)
            .options(selectinload(User.conductor_profile))
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            # Auto-register new citizen
            default_name = full_name.strip() if full_name and full_name.strip() else f"Citizen {normalized_phone[-4:]}"
            user = User(
                phone_number=normalized_phone,
                full_name=default_name,
                role=UserRole.CITIZEN,
                is_senior_citizen=False,
                senior_kyc_verified=False,
                is_active=True,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            logger.info(f"Auto-registered new citizen user: {user.phone_number} ({user.id})")
        else:
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Citizen account is deactivated. Contact depot transit helpline.",
                )
            if full_name and full_name.strip() and user.full_name.startswith("Citizen "):
                user.full_name = full_name.strip()
                db.add(user)
                await db.commit()
                await db.refresh(user)

        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        extra_claims = {
            "phone": user.phone_number,
            "full_name": user.full_name,
            "is_senior": user.is_senior_citizen,
            "senior_kyc_verified": user.senior_kyc_verified,
        }
        token = create_access_token(
            subject=user.id,
            role=user.role,
            extra_claims=extra_claims,
        )
        return user, token, expires_in

    async def verify_conductor_credentials(
        self,
        db: AsyncSession,
        employee_id: str,
        pin: str,
    ) -> Tuple[User, ConductorProfile, str, int]:
        """Validates Conductor ETM credentials (badge employee_id + PIN) and returns Conductor JWT."""
        emp_id = employee_id.strip()
        stmt = (
            select(ConductorProfile)
            .where(ConductorProfile.employee_id == emp_id)
            .options(selectinload(ConductorProfile.user))
        )
        result = await db.execute(stmt)
        profile = result.scalar_one_or_none()

        if not profile:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid conductor employee ID or PIN.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not profile.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Conductor profile is deactivated. Please contact depot supervisor.",
            )

        if not verify_password(pin, profile.secure_pin_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid conductor employee ID or PIN.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user = profile.user
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Conductor user account is inactive.",
            )

        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        extra_claims = {
            "phone": user.phone_number,
            "full_name": user.full_name,
            "conductor_id": str(profile.id),
            "employee_id": profile.employee_id,
            "depot_name": profile.depot_name,
        }
        token = create_access_token(
            subject=user.id,
            role=UserRole.CONDUCTOR,
            extra_claims=extra_claims,
        )
        return user, profile, token, expires_in

    async def admin_login(
        self,
        db: AsyncSession,
        username_or_phone: str,
        password: str,
    ) -> Tuple[User, str, int]:
        """Validates municipal depot administrator credentials and issues an admin token."""
        identifier = username_or_phone.strip()

        # Try matching by normalized phone number or by username/full_name
        possible_phone = None
        try:
            possible_phone = normalize_indian_phone(identifier)
        except ValueError:
            pass

        conditions = [User.full_name == identifier]
        if possible_phone:
            conditions.append(User.phone_number == possible_phone)
        if identifier.lower() == "admin":
            conditions.append(User.role.in_([UserRole.ADMIN, UserRole.SUPER_ADMIN]))

        stmt = (
            select(User)
            .where(
                or_(*conditions),
                User.role.in_([UserRole.ADMIN, UserRole.SUPER_ADMIN]),
            )
        )
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid administrator credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrator account is deactivated.",
            )

        # Check password against stored password_hash or fallback to configured default password
        is_valid_password = False
        if user.password_hash:
            is_valid_password = verify_password(password, user.password_hash)
        elif settings.ADMIN_DEFAULT_PASSWORD:
            is_valid_password = (password == settings.ADMIN_DEFAULT_PASSWORD)

        if not is_valid_password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid administrator credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        extra_claims = {
            "phone": user.phone_number,
            "full_name": user.full_name,
        }
        token = create_access_token(
            subject=user.id,
            role=user.role,
            extra_claims=extra_claims,
        )
        return user, token, expires_in


auth_service = AuthService()

