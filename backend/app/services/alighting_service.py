from datetime import datetime
from typing import List, Tuple
import uuid
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.enums import TicketStatus
from app.models.ticketing import Ticket
from app.models.transit import TripRun
from app.services.occupancy_service import occupancy_service


class AlightingService:
    """Automated Destination Alighting Worker.
    
    When a bus arrives at or advances past a passenger's destination stop (to_stop_sequence <= current_stop_sequence),
    this service automatically:
    1. Transitions ticket status from BOARDED to COMPLETED.
    2. Records completed_at timestamp.
    3. Decrements vehicle onboard occupancy and reclaims seat/standing capacity.
    """

    @classmethod
    async def process_destination_alightings(
        cls,
        db: AsyncSession,
        trip_run_id: uuid.UUID,
        current_stop_sequence: int
    ) -> Tuple[int, List[uuid.UUID]]:
        """Scans and completes all tickets whose destination has been reached or passed.
        
        Returns:
            Tuple[int, List[uuid.UUID]]: (total_alighted_passengers, list_of_completed_ticket_ids)
        """
        stmt = select(Ticket).where(
            and_(
                Ticket.bound_trip_run_id == trip_run_id,
                Ticket.ticket_status == TicketStatus.BOARDED,
                Ticket.to_stop_sequence <= current_stop_sequence,
            )
        )
        result = await db.execute(stmt)
        alighting_tickets = result.scalars().all()

        if not alighting_tickets:
            return 0, []

        now = datetime.utcnow()
        total_alighted_headcount = 0
        completed_ids: List[uuid.UUID] = []

        for ticket in alighting_tickets:
            ticket.ticket_status = TicketStatus.COMPLETED
            ticket.completed_at = now
            total_alighted_headcount += ticket.passenger_count
            completed_ids.append(ticket.id)
            db.add(ticket)

        await db.commit()

        # Recalculate and persist fresh occupancy on the TripRun
        await occupancy_service.refresh_trip_occupancy(db, trip_run_id)

        logger.info(
            f"TripRun {trip_run_id} StopSeq {current_stop_sequence}: "
            f"Alighted {total_alighted_headcount} passengers across {len(completed_ids)} tickets."
        )

        return total_alighted_headcount, completed_ids


alighting_service = AlightingService()

