import asyncio
from datetime import datetime, timedelta
import secrets
from typing import Dict, List, Optional, Set, Tuple
import uuid

from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.enums import PassengerType, PinStatus, TicketStatus
from app.models.ticketing import PinAllocation, Ticket


class PinPoolExhaustedError(Exception):
    """Raised when all PINs in a route corridor pool are currently allocated."""
    pass


class InvalidPinFormatError(Exception):
    """Raised when a PIN string does not conform to 2-digit senior or 3-digit standard format."""
    pass


class DualPinPoolManager:
    """Manages the Route-Corridor Dual Travel PIN Pools (Standard 100-999, Senior 10-99).
    
    In high-frequency transit corridors (such as Route 12 CBS ➔ Panchavati), PINs are
    allocated per Route Corridor, enabling passengers to board ANY arriving bus serving that route.
    """

    # Standard Citizen Pool: 3-digit integers (100 - 999 = 900 unique codes)
    STANDARD_MIN: int = 100
    STANDARD_MAX: int = 999
    STANDARD_TOTAL: int = STANDARD_MAX - STANDARD_MIN + 1  # 900

    # Senior Citizen Pool: 2-digit integers (10 - 99 = 90 unique codes)
    SENIOR_MIN: int = 10
    SENIOR_MAX: int = 99
    SENIOR_TOTAL: int = SENIOR_MAX - SENIOR_MIN + 1  # 90

    # Default PIN corridor reservation validity
    DEFAULT_VALIDITY_MINUTES: int = 90

    def __init__(self):
        # Per-route async locks to serialize high-concurrency requests on the same corridor
        self._route_locks: Dict[uuid.UUID, asyncio.Lock] = {}
        self._global_lock = asyncio.Lock()

    async def _get_route_lock(self, route_id: uuid.UUID) -> asyncio.Lock:
        """Retrieves or creates a dedicated async Lock for the given route corridor."""
        if route_id not in self._route_locks:
            async with self._global_lock:
                if route_id not in self._route_locks:
                    self._route_locks[route_id] = asyncio.Lock()
        return self._route_locks[route_id]

    @classmethod
    def get_standard_pool_candidates(cls) -> List[str]:
        """Returns the full list of 3-digit standard PIN strings ('100' to '999')."""
        return [f"{code:03d}" for code in range(cls.STANDARD_MIN, cls.STANDARD_MAX + 1)]

    @classmethod
    def get_senior_pool_candidates(cls) -> List[str]:
        """Returns the full list of 2-digit senior PIN strings ('10' to '99') preserving leading zeros."""
        return [f"{code:02d}" for code in range(cls.SENIOR_MIN, cls.SENIOR_MAX + 1)]

    @classmethod
    def validate_pin_format(cls, pin: str, is_senior: bool) -> bool:
        """Validates that a PIN matches the required corridor pool digits."""
        if not pin or not pin.isdigit():
            return False
        if is_senior:
            return len(pin) == 2 and cls.SENIOR_MIN <= int(pin) <= cls.SENIOR_MAX
        else:
            return len(pin) == 3 and cls.STANDARD_MIN <= int(pin) <= cls.STANDARD_MAX

    async def allocate_corridor_pin(
        self,
        db: AsyncSession,
        route_id: uuid.UUID,
        is_senior: bool,
        ticket_id: uuid.UUID,
        validity_minutes: int = DEFAULT_VALIDITY_MINUTES,
    ) -> str:
        """Atomically allocates a collision-free PIN from the route corridor pool.
        
        Guarantees:
        - At any moment T, a PIN belongs to AT MOST ONE active unboarded ticket on route_id.
        - Different route corridors (e.g. Route 12 vs Route 166) allocate independently without collision.
        - High concurrency safety under burst loads (e.g. 200 simultaneous bookings).
        """
        route_lock = await self._get_route_lock(route_id)
        async with route_lock:
            pool_type = PassengerType.SENIOR if is_senior else PassengerType.STANDARD
            all_candidates = self.get_senior_pool_candidates() if is_senior else self.get_standard_pool_candidates()

            # Query all currently active PINs on this route corridor for this pool type
            stmt = select(PinAllocation.pin).where(
                and_(
                    PinAllocation.route_id == route_id,
                    PinAllocation.pool_type == pool_type,
                    PinAllocation.is_active == True,
                )
            )
            result = await db.execute(stmt)
            active_pins: Set[str] = set(result.scalars().all())

            # Identify free candidate PINs
            available_pins = [p for p in all_candidates if p not in active_pins]
            if not available_pins:
                pool_name = "Senior (2-digit)" if is_senior else "Standard (3-digit)"
                logger.error(f"PIN pool exhausted on Route {route_id} for {pool_name} pool!")
                raise PinPoolExhaustedError(
                    f"Route corridor PIN pool exhausted for route {route_id} ({pool_name}). "
                    f"All {len(all_candidates)} codes are currently active."
                )

            # Choose next available PIN (round-robin / pseudo-random selection to distribute load)
            chosen_pin = secrets.choice(available_pins)

            now = datetime.utcnow()
            expires_at = now + timedelta(minutes=validity_minutes)

            # Insert allocation record
            allocation = PinAllocation(
                id=uuid.uuid4(),
                route_id=route_id,
                ticket_id=ticket_id,
                pin=chosen_pin,
                pool_type=pool_type,
                status=PinStatus.ACTIVE,
                is_active=True,
                created_at=now,
                expires_at=expires_at,
            )
            db.add(allocation)

            # If associated ticket exists in the current session, update its allocated_pin
            ticket_stmt = select(Ticket).where(Ticket.id == ticket_id)
            ticket_res = await db.execute(ticket_stmt)
            ticket = ticket_res.scalar_one_or_none()
            if ticket:
                ticket.allocated_pin = chosen_pin
                ticket.is_senior_pool = is_senior
                db.add(ticket)

            await db.commit()
            logger.info(
                f"Allocated PIN '{chosen_pin}' on Route {route_id} for Ticket {ticket_id} "
                f"({'Senior' if is_senior else 'Standard'}). Active: {len(active_pins) + 1}/{len(all_candidates)}"
            )
            return chosen_pin

    async def release_pin(self, db: AsyncSession, ticket_id: uuid.UUID) -> bool:
        """Frees an allocated corridor PIN back to the pool upon boarding, completion, or cancellation."""
        stmt = select(PinAllocation).where(
            and_(
                PinAllocation.ticket_id == ticket_id,
                PinAllocation.is_active == True,
            )
        )
        result = await db.execute(stmt)
        allocation = result.scalar_one_or_none()

        if not allocation:
            logger.warning(f"No active PIN allocation found to release for Ticket {ticket_id}")
            return False

        route_lock = await self._get_route_lock(allocation.route_id)
        async with route_lock:
            allocation.is_active = False
            allocation.status = PinStatus.RELEASED
            allocation.released_at = datetime.utcnow()
            db.add(allocation)
            await db.commit()
            logger.info(f"Released PIN '{allocation.pin}' for Ticket {ticket_id} back to Route {allocation.route_id} pool.")
            return True

    async def release_pin_by_code(self, db: AsyncSession, route_id: uuid.UUID, pin: str) -> bool:
        """Frees an active PIN by route corridor and PIN code."""
        stmt = select(PinAllocation).where(
            and_(
                PinAllocation.route_id == route_id,
                PinAllocation.pin == pin.strip(),
                PinAllocation.is_active == True,
            )
        )
        result = await db.execute(stmt)
        allocation = result.scalar_one_or_none()

        if not allocation:
            logger.warning(f"No active PIN allocation found for Route {route_id} with PIN '{pin}'")
            return False

        route_lock = await self._get_route_lock(route_id)
        async with route_lock:
            allocation.is_active = False
            allocation.status = PinStatus.RELEASED
            allocation.released_at = datetime.utcnow()
            db.add(allocation)
            await db.commit()
            logger.info(f"Released PIN '{pin}' on Route {route_id} by code.")
            return True

    async def is_pin_active(self, db: AsyncSession, route_id: uuid.UUID, pin: str) -> bool:
        """Checks if a PIN is currently active on the route corridor."""
        stmt = select(PinAllocation).where(
            and_(
                PinAllocation.route_id == route_id,
                PinAllocation.pin == pin.strip(),
                PinAllocation.is_active == True,
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def get_active_allocation(
        self, db: AsyncSession, route_id: uuid.UUID, pin: str
    ) -> Optional[PinAllocation]:
        """Looks up the active PinAllocation on a route corridor by PIN code."""
        stmt = select(PinAllocation).where(
            and_(
                PinAllocation.route_id == route_id,
                PinAllocation.pin == pin.strip(),
                PinAllocation.is_active == True,
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def expire_stale_pins(
        self, db: AsyncSession, route_id: Optional[uuid.UUID] = None
    ) -> int:
        """Reclaims active allocations that have passed their expiration timestamp without boarding."""
        now = datetime.utcnow()
        conditions = [
            PinAllocation.is_active == True,
            PinAllocation.expires_at < now,
        ]
        if route_id:
            conditions.append(PinAllocation.route_id == route_id)

        stmt = select(PinAllocation).where(and_(*conditions))
        result = await db.execute(stmt)
        stale_allocations = result.scalars().all()

        count = 0
        for alloc in stale_allocations:
            alloc.is_active = False
            alloc.status = PinStatus.RELEASED
            alloc.released_at = now
            db.add(alloc)
            count += 1

        if count > 0:
            await db.commit()
            logger.info(f"Expired and recycled {count} stale route corridor PINs.")
        return count

    async def get_corridor_pool_stats(
        self, db: AsyncSession, route_id: uuid.UUID
    ) -> Dict[str, any]:
        """Calculates real-time occupancy and capacity metrics for both PIN pools on a corridor."""
        stmt = select(PinAllocation.pool_type, PinAllocation.pin).where(
            and_(
                PinAllocation.route_id == route_id,
                PinAllocation.is_active == True,
            )
        )
        result = await db.execute(stmt)
        rows = result.all()

        std_active = sum(1 for r in rows if r[0] == PassengerType.STANDARD)
        sen_active = sum(1 for r in rows if r[0] == PassengerType.SENIOR)

        return {
            "route_id": str(route_id),
            "standard_pool": {
                "total_capacity": self.STANDARD_TOTAL,
                "active_allocated": std_active,
                "available": self.STANDARD_TOTAL - std_active,
                "utilization_percent": round((std_active / self.STANDARD_TOTAL) * 100, 2),
            },
            "senior_pool": {
                "total_capacity": self.SENIOR_TOTAL,
                "active_allocated": sen_active,
                "available": self.SENIOR_TOTAL - sen_active,
                "utilization_percent": round((sen_active / self.SENIOR_TOTAL) * 100, 2),
            },
            "total_active_passengers": std_active + sen_active,
        }


# Global singleton allocator engine
pin_allocator = DualPinPoolManager()
pin_pool_manager = pin_allocator

