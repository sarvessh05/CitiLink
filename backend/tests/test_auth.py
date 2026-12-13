import uuid
from datetime import datetime, timedelta
import pytest
import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models.enums import PassStatus, PassType, TicketStatus, UserRole
from app.models.pass_and_sos import TransitPass
from app.models.ticketing import Ticket
from app.models.user import ConductorProfile, User
from app.services.cache_service import cache_service


@pytest.mark.asyncio
async def test_citizen_otp_request_success(client: httpx.AsyncClient):
    """Test requesting a 6-digit OTP for a valid Indian phone number."""
    response = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/request",
        json={"phone_number": "9822011223"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["phone_number"] == "+919822011223"
    assert data["expires_in_seconds"] == 300
    assert "test_otp" in data
    assert len(data["test_otp"]) == 6
    assert data["test_otp"].isdigit()

    # Verify cached in cache service
    cached_otp = await cache_service.get_otp("+919822011223")
    assert cached_otp == data["test_otp"]


@pytest.mark.asyncio
async def test_citizen_otp_request_invalid_phone(client: httpx.AsyncClient):
    """Test requesting OTP with invalid phone numbers."""
    # Less than 10 digits
    resp1 = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/request",
        json={"phone_number": "12345"},
    )
    assert resp1.status_code == 422

    # Alphabetical input
    resp2 = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/request",
        json={"phone_number": "invalidphone"},
    )
    assert resp2.status_code == 422


@pytest.mark.asyncio
async def test_citizen_otp_verify_new_user_registration(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test OTP verification auto-registers new Citizen and issues JWT token."""
    phone = "9822099999"
    normalized_phone = "+919822099999"

    # Step 1: Request OTP
    req_resp = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/request",
        json={"phone_number": phone},
    )
    assert req_resp.status_code == 200
    otp = req_resp.json()["test_otp"]

    # Step 2: Verify OTP
    verify_resp = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/verify",
        json={
            "phone_number": phone,
            "otp": otp,
            "full_name": "Suresh Deshmukh",
        },
    )
    assert verify_resp.status_code == 200
    token_data = verify_resp.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    assert token_data["user"]["phone_number"] == normalized_phone
    assert token_data["user"]["full_name"] == "Suresh Deshmukh"
    assert token_data["user"]["role"] == "CITIZEN"
    assert token_data["user"]["is_senior_citizen"] is False

    # Confirm user created in DB
    result = await db_session.execute(select(User).where(User.phone_number == normalized_phone))
    created_user = result.scalar_one_or_none()
    assert created_user is not None
    assert created_user.full_name == "Suresh Deshmukh"


@pytest.mark.asyncio
async def test_citizen_otp_verify_invalid_and_expired(client: httpx.AsyncClient):
    """Test OTP verification failures with incorrect and unrequested OTPs."""
    phone = "9822011223"
    await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/request",
        json={"phone_number": phone},
    )

    # Wrong OTP
    bad_resp = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/verify",
        json={"phone_number": phone, "otp": "000000"},
    )
    assert bad_resp.status_code == 400
    assert "Invalid OTP code" in bad_resp.json()["detail"]

    # Non-existent/Expired OTP for unrequested phone
    unreq_resp = await client.post(
        f"{settings.API_V1_STR}/auth/citizen/otp/verify",
        json={"phone_number": "9822088888", "otp": "123456"},
    )
    assert unreq_resp.status_code == 400
    assert "expired or was not requested" in unreq_resp.json()["detail"]


@pytest.mark.asyncio
async def test_conductor_login_flow(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test Conductor ETM login with badge ID and secure PIN."""
    # Seed conductor user and profile
    conductor_user = User(
        id=uuid.uuid4(),
        phone_number="+919876543201",
        full_name="Rahul Gavit",
        role=UserRole.CONDUCTOR,
        is_active=True,
    )
    db_session.add(conductor_user)
    await db_session.flush()

    conductor_profile = ConductorProfile(
        id=uuid.uuid4(),
        user_id=conductor_user.id,
        employee_id="EMP-1204",
        depot_name="Takkar Bazaar Central Depot",
        secure_pin_hash=get_password_hash("7788"),
        is_active=True,
    )
    db_session.add(conductor_profile)
    await db_session.commit()

    # Success login
    login_resp = await client.post(
        f"{settings.API_V1_STR}/auth/conductor/login",
        json={"employee_id": "EMP-1204", "pin": "7788"},
    )
    assert login_resp.status_code == 200
    data = login_resp.json()
    assert "access_token" in data
    assert data["user"]["role"] == "CONDUCTOR"
    assert data["user"]["full_name"] == "Rahul Gavit"

    # Wrong PIN
    wrong_pin_resp = await client.post(
        f"{settings.API_V1_STR}/auth/conductor/login",
        json={"employee_id": "EMP-1204", "pin": "9999"},
    )
    assert wrong_pin_resp.status_code == 401

    # Non-existent Employee ID
    unknown_resp = await client.post(
        f"{settings.API_V1_STR}/auth/conductor/login",
        json={"employee_id": "EMP-9999", "pin": "7788"},
    )
    assert unknown_resp.status_code == 401

    # Inactive Conductor
    conductor_profile.is_active = False
    db_session.add(conductor_profile)
    await db_session.commit()

    inactive_resp = await client.post(
        f"{settings.API_V1_STR}/auth/conductor/login",
        json={"employee_id": "EMP-1204", "pin": "7788"},
    )
    assert inactive_resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_login_flow(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test Municipal Depot Admin Web login."""
    admin_user = User(
        id=uuid.uuid4(),
        phone_number="+919876543000",
        full_name="Depot General Controller",
        role=UserRole.ADMIN,
        password_hash=get_password_hash("Admin@123"),
        is_active=True,
    )
    db_session.add(admin_user)
    await db_session.commit()

    # Admin login with phone
    resp1 = await client.post(
        f"{settings.API_V1_STR}/auth/admin/login",
        json={"username_or_phone": "+919876543000", "password": "Admin@123"},
    )
    assert resp1.status_code == 200
    assert resp1.json()["user"]["role"] == "ADMIN"

    # Admin login with "admin" keyword
    resp2 = await client.post(
        f"{settings.API_V1_STR}/auth/admin/login",
        json={"username_or_phone": "admin", "password": "Admin@123"},
    )
    assert resp2.status_code == 200
    assert resp2.json()["user"]["role"] == "ADMIN"

    # Wrong password
    resp_bad_pwd = await client.post(
        f"{settings.API_V1_STR}/auth/admin/login",
        json={"username_or_phone": "admin", "password": "WrongPassword"},
    )
    assert resp_bad_pwd.status_code == 401


@pytest.mark.asyncio
async def test_user_me_profile_and_active_items(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test GET /api/v1/users/me returning user profile, active tickets and passes."""
    user = User(
        id=uuid.uuid4(),
        phone_number="+919822011223",
        full_name="Priya Shinde",
        role=UserRole.CITIZEN,
        is_senior_citizen=False,
        senior_kyc_verified=False,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()

    # Create active ticket for user
    ticket = Ticket(
        id=uuid.uuid4(),
        ticket_number="TCK-TEST-142",
        user_id=user.id,
        route_id=uuid.uuid4(),
        from_stop_id=uuid.uuid4(),
        to_stop_id=uuid.uuid4(),
        from_stop_sequence=1,
        to_stop_sequence=5,
        passenger_count=1,
        fare_amount=15.00,
        ticket_status=TicketStatus.PAID,
        allocated_pin="142",
        is_senior_pool=False,
        valid_until=datetime.utcnow() + timedelta(minutes=90),
    )
    # Create active student pass
    pass_item = TransitPass(
        id=uuid.uuid4(),
        user_id=user.id,
        pass_number="PASS-STU-2026-001",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="KTHM College Nashik",
        status=PassStatus.ACTIVE,
        valid_from=datetime.utcnow() - timedelta(days=5),
        valid_until=datetime.utcnow() + timedelta(days=25),
        price_paid=250.00,
    )
    db_session.add_all([ticket, pass_item])
    await db_session.commit()

    token = create_access_token(subject=user.id, role=user.role)

    # Call /users/me
    response = await client.get(
        f"{settings.API_V1_STR}/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "Priya Shinde"
    assert data["phone_number"] == "+919822011223"
    assert len(data["active_tickets"]) == 1
    assert data["active_tickets"][0]["allocated_pin"] == "142"
    assert len(data["active_passes"]) == 1
    assert data["active_passes"][0]["pass_number"] == "PASS-STU-2026-001"


@pytest.mark.asyncio
async def test_senior_citizen_kyc_verification(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test Senior Citizen KYC verification for eligible (60+) and ineligible ages."""
    user = User(
        id=uuid.uuid4(),
        phone_number="+919822099887",
        full_name="Eknathrao Deshmukh",
        role=UserRole.CITIZEN,
        is_senior_citizen=False,
        senior_kyc_verified=False,
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(subject=user.id, role=user.role)

    # Case 1: Ineligible (<60 years old, DOB 2005-01-01)
    reject_resp = await client.post(
        f"{settings.API_V1_STR}/users/kyc-senior",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "aadhaar_last_4": "4412",
            "date_of_birth": "2005-01-01",
        },
    )
    assert reject_resp.status_code == 400
    assert "requires age 60 or above" in reject_resp.json()["detail"]

    # Case 2: Eligible (65 years old, DOB 1959-05-12)
    success_resp = await client.post(
        f"{settings.API_V1_STR}/users/kyc-senior",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "aadhaar_last_4": "4412",
            "date_of_birth": "1959-05-12",
            "full_name": "Eknathrao B. Deshmukh",
        },
    )
    assert success_resp.status_code == 200
    kyc_data = success_resp.json()
    assert kyc_data["success"] is True
    assert kyc_data["is_senior_citizen"] is True
    assert kyc_data["senior_kyc_verified"] is True

    # Verify user profile in DB was updated
    await db_session.refresh(user)
    assert user.is_senior_citizen is True
    assert user.senior_kyc_verified is True
    assert user.full_name == "Eknathrao B. Deshmukh"


@pytest.mark.asyncio
async def test_rbac_and_token_protection(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test Role-Based Access Control and token validation edge cases."""
    # Unauthorized without token
    no_token_resp = await client.get(f"{settings.API_V1_STR}/users/me")
    assert no_token_resp.status_code == 401

    # Malformed token
    bad_token_resp = await client.get(
        f"{settings.API_V1_STR}/users/me",
        headers={"Authorization": "Bearer invalid_garbage_token"},
    )
    assert bad_token_resp.status_code == 401

    # Expired token
    expired_token = create_access_token(
        subject=uuid.uuid4(),
        role=UserRole.CITIZEN,
        expires_delta=timedelta(seconds=-10),
    )
    expired_resp = await client.get(
        f"{settings.API_V1_STR}/users/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_resp.status_code == 401
    assert "expired" in expired_resp.json()["detail"]


# Test router to verify require_role middleware directly
from fastapi import APIRouter, Depends
from app.core.security import require_role
from app.main import app

rbac_test_router = APIRouter()


@rbac_test_router.get(f"{settings.API_V1_STR}/test/admin-only")
async def _test_admin_endpoint(user: User = Depends(require_role([UserRole.ADMIN, UserRole.SUPER_ADMIN]))):
    return {"message": "admin_granted", "user_id": str(user.id)}


@rbac_test_router.get(f"{settings.API_V1_STR}/test/conductor-only")
async def _test_conductor_endpoint(user: User = Depends(require_role([UserRole.CONDUCTOR]))):
    return {"message": "conductor_granted", "user_id": str(user.id)}


app.include_router(rbac_test_router)


@pytest.mark.asyncio
async def test_require_role_rbac_restrictions(client: httpx.AsyncClient, db_session: AsyncSession):
    """Verify require_role middleware enforces role isolation between Citizen, Conductor, and Admin."""
    citizen = User(
        id=uuid.uuid4(),
        phone_number="+919822000001",
        full_name="Citizen Tester",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    conductor = User(
        id=uuid.uuid4(),
        phone_number="+919822000002",
        full_name="Conductor Tester",
        role=UserRole.CONDUCTOR,
        is_active=True,
    )
    admin = User(
        id=uuid.uuid4(),
        phone_number="+919822000003",
        full_name="Admin Tester",
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add_all([citizen, conductor, admin])
    await db_session.commit()

    citizen_token = create_access_token(subject=citizen.id, role=citizen.role)
    conductor_token = create_access_token(subject=conductor.id, role=conductor.role)
    admin_token = create_access_token(subject=admin.id, role=admin.role)

    # 1. Citizen accessing Admin-only endpoint -> 403 Forbidden
    res_cit_admin = await client.get(
        f"{settings.API_V1_STR}/test/admin-only",
        headers={"Authorization": f"Bearer {citizen_token}"},
    )
    assert res_cit_admin.status_code == 403
    assert "Access forbidden" in res_cit_admin.json()["detail"]

    # 2. Conductor accessing Admin-only endpoint -> 403 Forbidden
    res_cond_admin = await client.get(
        f"{settings.API_V1_STR}/test/admin-only",
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert res_cond_admin.status_code == 403

    # 3. Admin accessing Admin-only endpoint -> 200 OK
    res_adm_admin = await client.get(
        f"{settings.API_V1_STR}/test/admin-only",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res_adm_admin.status_code == 200
    assert res_adm_admin.json()["message"] == "admin_granted"

    # 4. Citizen accessing Conductor-only endpoint -> 403 Forbidden
    res_cit_cond = await client.get(
        f"{settings.API_V1_STR}/test/conductor-only",
        headers={"Authorization": f"Bearer {citizen_token}"},
    )
    assert res_cit_cond.status_code == 403

    # 5. Conductor accessing Conductor-only endpoint -> 200 OK
    res_cond_cond = await client.get(
        f"{settings.API_V1_STR}/test/conductor-only",
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert res_cond_cond.status_code == 200
    assert res_cond_cond.json()["message"] == "conductor_granted"

