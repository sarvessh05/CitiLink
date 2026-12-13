import asyncio
from datetime import datetime, timedelta
import uuid
import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.enums import PassengerType, PinStatus, TicketStatus
from app.models.ticketing import PinAllocation, Ticket
from app.services.pin_allocator import (
    DualPinPoolManager,
    PinPoolExhaustedError,
    pin_allocator,
)


def test_pool_size_and_string_formatting():
    """Verify dual pool capacities, string lengths, and leading zero preservation."""
    std_candidates = pin_allocator.get_standard_pool_candidates()
    sen_candidates = pin_allocator.get_senior_pool_candidates()

    # Standard: 100 - 999 = 900 unique codes
    assert len(std_candidates) == 900
    assert std_candidates[0] == "100"
    assert std_candidates[-1] == "999"
    for pin in std_candidates:
        assert len(pin) == 3
        assert pin.isdigit()

    # Senior: 10 - 99 = 90 unique codes
    assert len(sen_candidates) == 90
    assert sen_candidates[0] == "10"
    assert sen_candidates[-1] == "99"
    for pin in sen_candidates:
        assert len(pin) == 2
        assert pin.isdigit()

    # Validation helper
    assert pin_allocator.validate_pin_format("142", is_senior=False) is True
    assert pin_allocator.validate_pin_format("42", is_senior=True) is True
    assert pin_allocator.validate_pin_format("142", is_senior=True) is False
    assert pin_allocator.validate_pin_format("42", is_senior=False) is False
    assert pin_allocator.validate_pin_format("07", is_senior=True) is False  # Min senior is 10
    assert pin_allocator.validate_pin_format("abc", is_senior=False) is False


@pytest.mark.asyncio
async def test_allocate_standard_corridor_pin(db_session: AsyncSession):
    """Test allocating a 3-digit standard PIN on Route 12 corridor."""
    route_id = uuid.uuid4()
    ticket_id = uuid.uuid4()

    allocated_pin = await pin_allocator.allocate_corridor_pin(
        db=db_session,
        route_id=route_id,
        is_senior=False,
        ticket_id=ticket_id,
    )

    assert len(allocated_pin) == 3
    assert 100 <= int(allocated_pin) <= 999

    # Verify database record
    stmt = select(PinAllocation).where(
        PinAllocation.route_id == route_id,
        PinAllocation.ticket_id == ticket_id,
    )
    result = await db_session.execute(stmt)
    record = result.scalar_one_or_none()

    assert record is not None
    assert record.pin == allocated_pin
    assert record.pool_type == PassengerType.STANDARD
    assert record.is_active is True
    assert record.status == PinStatus.ACTIVE
    assert record.expires_at > datetime.utcnow()

    # Check active state
    is_active = await pin_allocator.is_pin_active(db_session, route_id, allocated_pin)
    assert is_active is True


@pytest.mark.asyncio
async def test_allocate_senior_corridor_pin(db_session: AsyncSession):
    """Test allocating a 2-digit senior PIN on Route 12 corridor."""
    route_id = uuid.uuid4()
    ticket_id = uuid.uuid4()

    allocated_pin = await pin_allocator.allocate_corridor_pin(
        db=db_session,
        route_id=route_id,
        is_senior=True,
        ticket_id=ticket_id,
    )

    assert len(allocated_pin) == 2
    assert 10 <= int(allocated_pin) <= 99

    # Verify database record
    stmt = select(PinAllocation).where(
        PinAllocation.route_id == route_id,
        PinAllocation.ticket_id == ticket_id,
    )
    result = await db_session.execute(stmt)
    record = result.scalar_one_or_none()

    assert record is not None
    assert record.pin == allocated_pin
    assert record.pool_type == PassengerType.SENIOR
    assert record.is_active is True


@pytest.mark.asyncio
async def test_corridor_route_independence(db_session: AsyncSession):
    """Test that independent route corridors can safely allocate identical PINs without conflict."""
    route_12 = uuid.uuid4()
    route_166 = uuid.uuid4()
    ticket_1 = uuid.uuid4()
    ticket_2 = uuid.uuid4()

    # Pre-insert identical PIN on both routes to verify compound partial index handles multiple corridors
    alloc_1 = PinAllocation(
        id=uuid.uuid4(),
        route_id=route_12,
        ticket_id=ticket_1,
        pin="142",
        pool_type=PassengerType.STANDARD,
        status=PinStatus.ACTIVE,
        is_active=True,
        expires_at=datetime.utcnow() + timedelta(minutes=90),
    )
    alloc_2 = PinAllocation(
        id=uuid.uuid4(),
        route_id=route_166,
        ticket_id=ticket_2,
        pin="142",
        pool_type=PassengerType.STANDARD,
        status=PinStatus.ACTIVE,
        is_active=True,
        expires_at=datetime.utcnow() + timedelta(minutes=90),
    )
    db_session.add_all([alloc_1, alloc_2])
    await db_session.commit()

    # Verify both routes have "142" active simultaneously
    assert await pin_allocator.is_pin_active(db_session, route_12, "142") is True
    assert await pin_allocator.is_pin_active(db_session, route_166, "142") is True


@pytest.mark.asyncio
async def test_pin_deallocation_and_recycling(db_session: AsyncSession):
    """Test PIN release upon boarding and subsequent re-allocation recycling."""
    route_id = uuid.uuid4()
    ticket_1 = uuid.uuid4()
    ticket_2 = uuid.uuid4()

    pin = await pin_allocator.allocate_corridor_pin(
        db=db_session,
        route_id=route_id,
        is_senior=False,
        ticket_id=ticket_1,
    )
    assert await pin_allocator.is_pin_active(db_session, route_id, pin) is True

    # Conductor verifies & boards passenger -> release PIN
    released = await pin_allocator.release_pin(db_session, ticket_1)
    assert released is True

    # PIN should no longer be active on this corridor
    assert await pin_allocator.is_pin_active(db_session, route_id, pin) is False

    # Allocate another PIN for ticket 2
    pin_2 = await pin_allocator.allocate_corridor_pin(
        db=db_session,
        route_id=route_id,
        is_senior=False,
        ticket_id=ticket_2,
    )
    assert await pin_allocator.is_pin_active(db_session, route_id, pin_2) is True


@pytest.mark.asyncio
async def test_release_pin_by_code(db_session: AsyncSession):
    """Test releasing an active PIN directly by corridor code."""
    route_id = uuid.uuid4()
    ticket_id = uuid.uuid4()

    pin = await pin_allocator.allocate_corridor_pin(
        db=db_session,
        route_id=route_id,
        is_senior=False,
        ticket_id=ticket_id,
    )

    released = await pin_allocator.release_pin_by_code(db_session, route_id, pin)
    assert released is True
    assert await pin_allocator.is_pin_active(db_session, route_id, pin) is False

    # Attempting to release again returns False
    second_attempt = await pin_allocator.release_pin_by_code(db_session, route_id, pin)
    assert second_attempt is False


@pytest.mark.asyncio
async def test_pool_exhaustion_raises_exception(db_session: AsyncSession):
    """Test that exhausting all 90 codes in the senior pool raises PinPoolExhaustedError."""
    route_id = uuid.uuid4()

    # Fill all 90 senior codes (10 through 99)
    allocations = []
    for code in range(10, 100):
        alloc = PinAllocation(
            id=uuid.uuid4(),
            route_id=route_id,
            ticket_id=uuid.uuid4(),
            pin=f"{code:02d}",
            pool_type=PassengerType.SENIOR,
            status=PinStatus.ACTIVE,
            is_active=True,
            expires_at=datetime.utcnow() + timedelta(minutes=90),
        )
        allocations.append(alloc)
    db_session.add_all(allocations)
    await db_session.commit()

    # The 91st allocation must fail with PinPoolExhaustedError
    with pytest.raises(PinPoolExhaustedError) as exc_info:
        await pin_allocator.allocate_corridor_pin(
            db=db_session,
            route_id=route_id,
            is_senior=True,
            ticket_id=uuid.uuid4(),
        )
    assert "pool exhausted" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_expire_stale_pins_reclamation(db_session: AsyncSession):
    """Test background reclamation of expired unboarded corridor PINs."""
    route_id = uuid.uuid4()
    stale_ticket = uuid.uuid4()

    stale_alloc = PinAllocation(
        id=uuid.uuid4(),
        route_id=route_id,
        ticket_id=stale_ticket,
        pin="142",
        pool_type=PassengerType.STANDARD,
        status=PinStatus.ACTIVE,
        is_active=True,
        created_at=datetime.utcnow() - timedelta(minutes=100),
        expires_at=datetime.utcnow() - timedelta(minutes=10),
    )
    db_session.add(stale_alloc)
    await db_session.commit()

    reclaimed = await pin_allocator.expire_stale_pins(db_session, route_id)
    assert reclaimed == 1
    assert await pin_allocator.is_pin_active(db_session, route_id, "142") is False


@pytest.mark.asyncio
async def test_corridor_status_and_verification_endpoints(client: httpx.AsyncClient, db_session: AsyncSession):
    """Test GET /api/v1/corridor/{route_id}/pin-status and verify-pin endpoints."""
    route_id = uuid.uuid4()
    ticket_id = uuid.uuid4()

    # Allocate a PIN
    pin = await pin_allocator.allocate_corridor_pin(
        db=db_session,
        route_id=route_id,
        is_senior=False,
        ticket_id=ticket_id,
    )

    # 1. GET status
    status_resp = await client.get(f"{settings.API_V1_STR}/corridor/{route_id}/pin-status")
    assert status_resp.status_code == 200
    stats = status_resp.json()
    assert stats["standard_pool"]["active_allocated"] == 1
    assert stats["standard_pool"]["available"] == 899
    assert stats["total_active_passengers"] == 1

    # 2. POST verify active pin
    verify_resp = await client.post(
        f"{settings.API_V1_STR}/corridor/{route_id}/verify-pin",
        json={"pin": pin},
    )
    assert verify_resp.status_code == 200
    vdata = verify_resp.json()
    assert vdata["is_active"] is True
    assert vdata["pin"] == pin
    assert vdata["ticket_id"] == str(ticket_id)

    # 3. POST verify non-existent pin
    fake_resp = await client.post(
        f"{settings.API_V1_STR}/corridor/{route_id}/verify-pin",
        json={"pin": "999"},
    )
    assert fake_resp.status_code == 200
    assert fake_resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_high_concurrency_corridor_pin_stress(db_session: AsyncSession):
    """Task 3.5 Core Verification: Spawn 200 concurrent async allocation requests on Route 12.
    
    Asserts:
    1. Zero collisions (all 200 allocations are unique).
    2. Correct 3-digit length and range [100 - 999].
    3. Exactly 200 distinct active allocations registered in the database.
    """
    route_id = uuid.uuid4()
    total_concurrency = 200

    tasks = [
        pin_allocator.allocate_corridor_pin(
            db=db_session,
            route_id=route_id,
            is_senior=False,
            ticket_id=uuid.uuid4(),
        )
        for _ in range(total_concurrency)
    ]

    allocated_pins = await asyncio.gather(*tasks)

    # 1. Assert exactly 200 results returned
    assert len(allocated_pins) == total_concurrency

    # 2. Assert zero collisions: 200 unique PINs
    unique_pins = set(allocated_pins)
    assert len(unique_pins) == total_concurrency, f"Collision detected! Expected {total_concurrency} unique, got {len(unique_pins)}"

    # 3. Assert correct 3-digit string format
    for pin in allocated_pins:
        assert len(pin) == 3
        assert 100 <= int(pin) <= 999

    # 4. Verify in database: exactly 200 active records on route_id
    stats = await pin_allocator.get_corridor_pool_stats(db_session, route_id)
    assert stats["standard_pool"]["active_allocated"] == 200
    assert stats["standard_pool"]["available"] == 700
    assert stats["total_active_passengers"] == 200

