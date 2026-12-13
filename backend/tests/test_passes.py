from datetime import datetime, timedelta
import io
import uuid
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.models.enums import PassStatus, PassType, UserRole
from app.models.pass_and_sos import TransitPass
from app.models.user import ConductorProfile, User
from app.services.document_service import document_service
from app.services.pass_service import (
    ExpiredPassError,
    InvalidPassQRError,
    pass_service,
)


# =========================================================================
# 1. DOCUMENT & PASS SERVICE UNIT TESTS
# =========================================================================

def test_document_service_save_and_delete():
    """Validates saving raw document bytes to media and cleaning up."""
    dummy_pdf = b"%PDF-1.4 sample student bonafide content"
    saved_url = document_service.save_bytes(
        content=dummy_pdf,
        filename="test_bonafide.pdf",
        content_type="application/pdf",
        subfolder="passes",
    )
    assert saved_url.startswith("/media/passes/")
    assert saved_url.endswith(".pdf")

    # Deletion test
    deleted = document_service.delete_file(saved_url)
    assert deleted is True


def test_pass_service_anti_fraud_qr_and_color_ring():
    """Validates dynamic rotating color ring, HMAC-SHA256 signature, and tamper detection."""
    pass_id = uuid.uuid4()
    user_id = uuid.uuid4()
    pass_number = "PASS-STU-20261102-A1B2"
    valid_until = datetime.utcnow() + timedelta(days=30)

    # 1. Dynamic color ring rotates and contains required attributes
    ring = pass_service.get_dynamic_color_ring()
    assert "primary_color" in ring
    assert ring["primary_color"].startswith("#")
    assert "color_name" in ring

    # 2. QR Generation
    qr_data = pass_service.generate_pass_qr(
        pass_id=pass_id,
        pass_number=pass_number,
        user_id=user_id,
        passenger_name="Rahul Deshmukh",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="K.T.H.M. College, Nashik",
        valid_until=valid_until,
    )
    assert "qr_payload" in qr_data
    assert "badge_hash" in qr_data
    assert len(qr_data["badge_hash"]) == 16

    # 3. Valid verification
    decoded = pass_service.verify_pass_qr(qr_data["qr_payload"])
    assert decoded["pid"] == str(pass_id)
    assert decoded["pno"] == pass_number
    assert decoded["nam"] == "Rahul Deshmukh"
    assert decoded["typ"] == PassType.STUDENT_CONCESSION.value

    # 4. Tampered payload fails
    tampered = qr_data["qr_payload"][:-6] + "XYZ123"
    with pytest.raises(InvalidPassQRError):
        pass_service.verify_pass_qr(tampered)

    # 5. Expired QR fails
    expired_time = datetime.utcnow() - timedelta(days=1)
    expired_qr = pass_service.generate_pass_qr(
        pass_id=pass_id,
        pass_number=pass_number,
        user_id=user_id,
        passenger_name="Rahul Deshmukh",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="K.T.H.M. College, Nashik",
        valid_until=expired_time,
    )
    with pytest.raises(ExpiredPassError):
        pass_service.verify_pass_qr(expired_qr["qr_payload"])


# =========================================================================
# 2. CITIZEN PASS APPLICATION REST API TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_citizen_pass_apply_student_success(client: httpx.AsyncClient, db_session: AsyncSession):
    """Citizen applies for student concession pass with multipart ID and bonafide uploads."""
    student_user = User(
        id=uuid.uuid4(),
        phone_number="+919822100001",
        full_name="Tanmay Shirore",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add(student_user)
    await db_session.commit()

    token = create_access_token(subject=str(student_user.id), role=student_user.role.value)

    # Prepare multipart files
    id_card_file = ("student_id.jpg", io.BytesIO(b"fake jpeg content for id card"), "image/jpeg")
    bonafide_file = ("bonafide.pdf", io.BytesIO(b"%PDF-1.4 bonafide certificate"), "application/pdf")

    response = await client.post(
        f"{settings.API_V1_STR}/passes/apply",
        data={
            "pass_type": PassType.STUDENT_CONCESSION.value,
            "institution_name": "K.T.H.M. College, Nashik",
        },
        files={
            "student_id_card": id_card_file,
            "bonafide_certificate": bonafide_file,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == PassStatus.PENDING.value
    assert data["pass_type"] == PassType.STUDENT_CONCESSION.value
    assert data["institution_name"] == "K.T.H.M. College, Nashik"
    assert data["pass_number"].startswith("PASS-STU-")
    assert data["student_id_url"].startswith("/media/passes/")
    assert data["bonafide_url"].startswith("/media/passes/")


@pytest.mark.asyncio
async def test_citizen_pass_apply_validation_and_duplicate_prevention(client: httpx.AsyncClient, db_session: AsyncSession):
    """Ensures student passes require documents, and prevents duplicate active applications."""
    user = User(
        id=uuid.uuid4(),
        phone_number="+919822100002",
        full_name="Aniket Patil",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    token = create_access_token(subject=str(user.id), role=user.role.value)

    # 1. Missing college name & documents
    resp_bad = await client.post(
        f"{settings.API_V1_STR}/passes/apply",
        data={"pass_type": PassType.STUDENT_CONCESSION.value},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp_bad.status_code == 400
    assert "Institution / College name is required" in resp_bad.json()["detail"]

    # 2. Submit valid pass
    id_card = ("id.png", io.BytesIO(b"png data"), "image/png")
    bonafide = ("bonafide.pdf", io.BytesIO(b"%PDF data"), "application/pdf")
    resp_ok = await client.post(
        f"{settings.API_V1_STR}/passes/apply",
        data={
            "pass_type": PassType.STUDENT_CONCESSION.value,
            "institution_name": "B.Y.K. College of Commerce",
        },
        files={"student_id_card": id_card, "bonafide_certificate": bonafide},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp_ok.status_code == 201

    # 3. Duplicate application should be blocked
    id_card2 = ("id2.png", io.BytesIO(b"png data"), "image/png")
    bonafide2 = ("bonafide2.pdf", io.BytesIO(b"%PDF data"), "application/pdf")
    resp_dup = await client.post(
        f"{settings.API_V1_STR}/passes/apply",
        data={
            "pass_type": PassType.STUDENT_CONCESSION.value,
            "institution_name": "B.Y.K. College of Commerce",
        },
        files={"student_id_card": id_card2, "bonafide_certificate": bonafide2},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp_dup.status_code == 400
    assert "already have an existing pending pass" in resp_dup.json()["detail"]


# =========================================================================
# 3. ADMIN REVIEW & APPROVAL QUEUE REST API TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_admin_pending_queue_and_review_workflow(client: httpx.AsyncClient, db_session: AsyncSession):
    """Admin views pending student pass applications, rejects one with reason, and approves another with subsidized fee."""
    admin = User(
        id=uuid.uuid4(),
        phone_number="+919822100099",
        full_name="Depot Manager (Admin)",
        role=UserRole.ADMIN,
        is_active=True,
    )
    student_1 = User(
        id=uuid.uuid4(),
        phone_number="+919822100011",
        full_name="Student One",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    student_2 = User(
        id=uuid.uuid4(),
        phone_number="+919822100012",
        full_name="Student Two",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add_all([admin, student_1, student_2])
    await db_session.flush()

    pass_1 = TransitPass(
        id=uuid.uuid4(),
        user_id=student_1.id,
        pass_number="PASS-STU-001",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="KTHM College",
        status=PassStatus.PENDING,
        student_id_url="/media/passes/id1.jpg",
        bonafide_url="/media/passes/bona1.pdf",
    )
    pass_2 = TransitPass(
        id=uuid.uuid4(),
        user_id=student_2.id,
        pass_number="PASS-STU-002",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="MET Bhujbal Knowledge City",
        status=PassStatus.PENDING,
        student_id_url="/media/passes/id2.jpg",
        bonafide_url="/media/passes/bona2.pdf",
    )
    db_session.add_all([pass_1, pass_2])
    await db_session.commit()

    admin_token = create_access_token(subject=str(admin.id), role=admin.role.value)
    citizen_token = create_access_token(subject=str(student_1.id), role=student_1.role.value)

    # 1. Citizen cannot access admin pending passes queue -> 403 Forbidden
    resp_forbidden = await client.get(
        f"{settings.API_V1_STR}/admin/passes/pending",
        headers={"Authorization": f"Bearer {citizen_token}"},
    )
    assert resp_forbidden.status_code == 403

    # 2. Admin fetches pending queue
    resp_pending = await client.get(
        f"{settings.API_V1_STR}/admin/passes/pending",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp_pending.status_code == 200
    pending_data = resp_pending.json()
    assert pending_data["total"] >= 2
    assert any(p["pass_number"] == "PASS-STU-001" for p in pending_data["passes"])

    # 3. Admin rejects pass_1 without reason -> 400 Bad Request
    resp_rej_bad = await client.post(
        f"{settings.API_V1_STR}/admin/passes/{pass_1.id}/review",
        json={"action": "REJECT"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp_rej_bad.status_code == 400

    # 4. Admin rejects pass_1 with valid reason
    resp_rej_ok = await client.post(
        f"{settings.API_V1_STR}/admin/passes/{pass_1.id}/review",
        json={"action": "REJECT", "rejection_reason": "Illegible college ID photo."},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp_rej_ok.status_code == 200
    assert resp_rej_ok.json()["status"] == PassStatus.REJECTED.value

    # 5. Admin approves pass_2 with 30 days validity and ₹250 fee
    resp_appr = await client.post(
        f"{settings.API_V1_STR}/admin/passes/{pass_2.id}/review",
        json={"action": "APPROVE", "valid_days": 30, "subsidized_fee": 250.00},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp_appr.status_code == 200
    appr_data = resp_appr.json()
    assert appr_data["status"] == PassStatus.APPROVED.value
    assert appr_data["subsidized_fee"] == 250.00
    assert appr_data["valid_until"] is not None


# =========================================================================
# 4. PASS PAYMENT ACTIVATION & DIGITAL PASS RETRIEVAL
# =========================================================================

@pytest.mark.asyncio
async def test_pass_payment_activation_and_anti_fraud_display(client: httpx.AsyncClient, db_session: AsyncSession):
    """Citizen activates approved pass after payment, receiving rotating color ring and signed QR code."""
    student = User(
        id=uuid.uuid4(),
        phone_number="+919822100033",
        full_name="Pooja Gawande",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add(student)
    await db_session.flush()

    approved_pass = TransitPass(
        id=uuid.uuid4(),
        user_id=student.id,
        pass_number="PASS-STU-APPROVED-01",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="NBT Law College, Nashik",
        status=PassStatus.APPROVED,
        price_paid=250.00,
        valid_from=datetime.utcnow(),
        valid_until=datetime.utcnow() + timedelta(days=30),
    )
    db_session.add(approved_pass)
    await db_session.commit()

    token = create_access_token(subject=str(student.id), role=student.role.value)

    # 1. Activate pass
    act_resp = await client.post(
        f"{settings.API_V1_STR}/passes/{approved_pass.id}/activate",
        json={
            "razorpay_order_id": "order_pass_12345",
            "razorpay_payment_id": "pay_pass_998877",
            "razorpay_signature": "sig_mock",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert act_resp.status_code == 200
    act_data = act_resp.json()
    assert act_data["status"] == PassStatus.ACTIVE.value
    assert act_data["price_paid"] == 250.00

    digital_pass = act_data["digital_pass"]
    assert digital_pass["is_active"] is True
    assert digital_pass["remaining_days"] >= 29
    assert digital_pass["qr_payload"] is not None
    assert digital_pass["dynamic_color_ring"] is not None
    assert digital_pass["dynamic_color_ring"]["primary_color"].startswith("#")

    # 2. Retrieve pass via /my
    my_resp = await client.get(
        f"{settings.API_V1_STR}/passes/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert my_resp.status_code == 200
    my_passes = my_resp.json()
    assert len(my_passes) >= 1
    assert my_passes[0]["pass_number"] == "PASS-STU-APPROVED-01"


# =========================================================================
# 5. CONDUCTOR ETM PASS VERIFICATION REST API TESTS
# =========================================================================

@pytest.mark.asyncio
async def test_conductor_etm_pass_verification_all_scenarios(client: httpx.AsyncClient, db_session: AsyncSession):
    """Conductor verifies active student pass via QR scan and manual pass number lookup."""
    conductor = User(
        id=uuid.uuid4(),
        phone_number="+919822100088",
        full_name="Ganesh Jadhav",
        role=UserRole.CONDUCTOR,
        is_active=True,
    )
    profile = ConductorProfile(
        id=uuid.uuid4(),
        user_id=conductor.id,
        employee_id="EMP-2201",
        depot_name="CBS Central Depot",
        secure_pin_hash="mock_pin",
        is_active=True,
    )
    student = User(
        id=uuid.uuid4(),
        phone_number="+919822100055",
        full_name="Harshal Sonawane",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add_all([conductor, profile, student])
    await db_session.flush()

    # Active valid pass
    valid_pass = TransitPass(
        id=uuid.uuid4(),
        user_id=student.id,
        pass_number="PASS-STU-ACTIVE-88",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="Sandip University, Nashik",
        status=PassStatus.ACTIVE,
        student_id_url="/media/passes/harshal_id.jpg",
        valid_from=datetime.utcnow() - timedelta(days=5),
        valid_until=datetime.utcnow() + timedelta(days=25),
        price_paid=250.00,
    )
    # Expired pass
    expired_pass = TransitPass(
        id=uuid.uuid4(),
        user_id=student.id,
        pass_number="PASS-STU-EXPIRED-99",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="Sandip University, Nashik",
        status=PassStatus.ACTIVE,
        valid_from=datetime.utcnow() - timedelta(days=40),
        valid_until=datetime.utcnow() - timedelta(days=10),
    )
    db_session.add_all([valid_pass, expired_pass])
    await db_session.commit()

    conductor_token = create_access_token(subject=str(conductor.id), role=conductor.role.value)

    # 1. Generate legitimate signed QR for valid pass
    qr_data = pass_service.generate_pass_qr(
        pass_id=valid_pass.id,
        pass_number=valid_pass.pass_number,
        user_id=valid_pass.user_id,
        passenger_name=student.full_name,
        pass_type=valid_pass.pass_type,
        institution_name=valid_pass.institution_name,
        valid_until=valid_pass.valid_until,
    )

    # 2. Conductor scans valid QR
    v_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/passes/verify",
        json={"qr_payload": qr_data["qr_payload"]},
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert v_resp.status_code == 200
    v_data = v_resp.json()
    assert v_data["is_valid"] is True
    assert v_data["status"] == "VALID"
    assert v_data["passenger_name"] == "Harshal Sonawane"
    assert v_data["institution_name"] == "Sandip University, Nashik"
    assert v_data["remaining_days"] >= 24

    # 3. Conductor verifies via manual pass number (camera dirty fallback)
    num_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/passes/verify",
        json={"pass_number": "PASS-STU-ACTIVE-88"},
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert num_resp.status_code == 200
    assert num_resp.json()["is_valid"] is True
    assert num_resp.json()["status"] == "VALID"

    # 4. Conductor verifies expired pass
    exp_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/passes/verify",
        json={"pass_number": "PASS-STU-EXPIRED-99"},
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert exp_resp.status_code == 200
    assert exp_resp.json()["is_valid"] is False
    assert exp_resp.json()["status"] == "EXPIRED"

    # 5. Tampered QR code
    tampered_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/passes/verify",
        json={"qr_payload": qr_data["qr_payload"][:-4] + "DEAD"},
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert tampered_resp.status_code == 200
    assert tampered_resp.json()["is_valid"] is False
    assert tampered_resp.json()["status"] == "INVALID"

    # 6. Non-existent pass number
    notfound_resp = await client.post(
        f"{settings.API_V1_STR}/conductor/passes/verify",
        json={"pass_number": "PASS-UNKNOWN-000"},
        headers={"Authorization": f"Bearer {conductor_token}"},
    )
    assert notfound_resp.status_code == 200
    assert notfound_resp.json()["is_valid"] is False
    assert notfound_resp.json()["status"] == "NOT_FOUND"

