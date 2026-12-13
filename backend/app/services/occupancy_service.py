import uuid
from typing import Dict, Optional, Tuple
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.enums import TicketStatus
from app.models.ticketing import Ticket
from app.models.transit import Bus, TripRun


class OccupancyTier:
    GOOD = "GOOD"         # <= 60%
    LIMITED = "LIMITED"   # 60% - 90%
    CROWDED = "CROWDED"   # > 90%


def classify_occupancy_tier(current_occupancy: int, total_capacity: int) -> Tuple[str, float]:
    """Classifies crowd availability tier into GOOD, LIMITED, or CROWDED.
    
    Tiers (per CitiLink Specification):
    - 🟢 GOOD: Occupancy <= 60% of total vehicle capacity.
    - 🟡 LIMITED: 60% < Occupancy <= 90% (standing room only).
    - 🔴 CROWDED: Occupancy > 90% (near or over capacity).
    """
    safe_capacity = max(total_capacity, 1)
    percentage = round((current_occupancy / safe_capacity) * 100.0, 1)
    
    if percentage <= 60.0:
        tier = OccupancyTier.GOOD
    elif percentage <= 90.0:
        tier = OccupancyTier.LIMITED
    else:
        tier = OccupancyTier.CROWDED
        
    return tier, percentage


class OccupancyService:
    """Sensorless Segment Occupancy Engine.
    
    Derives live and segment vehicle headcounts mathematically by synthesizing:
    1. Pre-booked digital tickets validated by conductor ETM (status=BOARDED)
    2. Dynamic on-bus UPI QR sales (status=BOARDED)
    3. Quick cash conductor tickets (status=BOARDED)
    
    Subtracts automated alighting upon arrival at destination stops.
    Eliminates expensive automated passenger counting (APC) cameras.
    """

    @staticmethod
    async def get_active_headcount(
        db: AsyncSession,
        trip_run_id: uuid.UUID
    ) -> int:
        """Sums passenger_count for all currently onboard tickets on this trip run."""
        stmt = select(func.coalesce(func.sum(Ticket.passenger_count), 0)).where(
            and_(
                Ticket.bound_trip_run_id == trip_run_id,
                Ticket.ticket_status == TicketStatus.BOARDED,
            )
        )
        result = await db.execute(stmt)
        headcount = result.scalar() or 0
        return int(headcount)

    @classmethod
    async def refresh_trip_occupancy(
        cls,
        db: AsyncSession,
        trip_run_id: uuid.UUID
    ) -> Dict[str, object]:
        """Calculates current onboard headcount and syncs TripRun.current_occupancy in DB.
        
        Returns occupancy diagnostics including tier, percentage, and capacity.
        """
        # Fetch TripRun and associated Bus
        stmt = (
            select(TripRun, Bus)
            .join(Bus, TripRun.bus_id == Bus.id)
            .where(TripRun.id == trip_run_id)
        )
        res = await db.execute(stmt)
        row = res.first()
        if not row:
            raise ValueError(f"TripRun {trip_run_id} not found")
        
        trip_run, bus = row
        active_headcount = await cls.get_active_headcount(db, trip_run_id)

        # Sync back to database column
        trip_run.current_occupancy = active_headcount
        db.add(trip_run)
        await db.commit()

        tier, percentage = classify_occupancy_tier(active_headcount, bus.total_capacity)

        logger.debug(
            f"TripRun {trip_run_id} Occupancy updated: {active_headcount}/{bus.total_capacity} "
            f"({percentage}% - {tier})"
        )

        return {
            "trip_run_id": trip_run_id,
            "current_stop_sequence": trip_run.current_stop_sequence,
            "current_occupancy": active_headcount,
            "total_capacity": bus.total_capacity,
            "occupancy_percentage": percentage,
            "occupancy_tier": tier,
        }

    @staticmethod
    async def calculate_segment_occupancy(
        db: AsyncSession,
        trip_run_id: uuid.UUID,
        segment_stop_sequence: int
    ) -> int:
        """Computes onboard headcount on segment (S_k -> S_k+1).
        
        A passenger occupies segment k if:
            from_stop_sequence <= k < to_stop_sequence
        """
        stmt = select(func.coalesce(func.sum(Ticket.passenger_count), 0)).where(
            and_(
                Ticket.bound_trip_run_id == trip_run_id,
                Ticket.ticket_status == TicketStatus.BOARDED,
                Ticket.from_stop_sequence <= segment_stop_sequence,
                Ticket.to_stop_sequence > segment_stop_sequence,
            )
        )
        result = await db.execute(stmt)
        return int(result.scalar() or 0)


occupancy_service = OccupancyService()

