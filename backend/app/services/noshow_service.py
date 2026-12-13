from datetime import datetime
from typing import Dict, List, Optional
import uuid
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.enums import TicketStatus, TripStatus
from app.models.ticketing import Ticket
from app.models.transit import TripRun
from app.services.pin_allocator import pin_allocator


class NoShowAutomationService:
    """Background No-Show Automation Daemon.
    
    Identifies unboarded PAID tickets where:
    1. All active corridor buses have passed the passenger's origin stop by +2 buffer stops, OR
    2. The 90-minute corridor validity window has expired.
    
    Transitions the ticket to NO_SHOW and recycles the Travel PIN back to the route corridor pool.
    """

    DEFAULT_BUFFER_STOPS: int = 2

    @classmethod
    async def scan_corridor_no_shows(
        cls,
        db: AsyncSession,
        route_id: Optional[uuid.UUID] = None,
        buffer_stops: int = DEFAULT_BUFFER_STOPS,
    ) -> Dict[str, object]:
        """Scans and transitions eligible unboarded tickets to NO_SHOW, recycling their PINs."""
        # Query unboarded PAID tickets
        query = select(Ticket).where(
            and_(
                Ticket.ticket_status == TicketStatus.PAID,
                Ticket.bound_trip_run_id == None,
            )
        )
        if route_id is not None:
            query = query.where(Ticket.route_id == route_id)

        res = await db.execute(query)
        candidates = res.scalars().all()

        scanned_count = len(candidates)
        no_show_ids: List[uuid.UUID] = []
        recycled_pins_count = 0
        now = datetime.utcnow()

        # Cache active trip minimum sequences per route to avoid redundant queries
        active_buses_cache: Dict[uuid.UUID, List[int]] = {}

        for ticket in candidates:
            r_id = ticket.route_id
            if r_id not in active_buses_cache:
                trip_stmt = select(TripRun.current_stop_sequence).where(
                    and_(
                        TripRun.route_id == r_id,
                        TripRun.status == TripStatus.RUNNING,
                    )
                )
                trip_res = await db.execute(trip_stmt)
                active_buses_cache[r_id] = [seq for seq in trip_res.scalars().all()]

            running_sequences = active_buses_cache[r_id]
            is_no_show = False

            # Condition 1: 90-minute corridor validity expired
            if ticket.valid_until and ticket.valid_until < now:
                is_no_show = True
                logger.debug(f"Ticket {ticket.id} expired at {ticket.valid_until} (now: {now})")

            # Condition 2: All active corridor buses passed origin by +buffer stops
            elif running_sequences:
                min_bus_seq = min(running_sequences)
                if min_bus_seq > (ticket.from_stop_sequence + buffer_stops):
                    is_no_show = True
                    logger.debug(
                        f"Ticket {ticket.id} passed: origin={ticket.from_stop_sequence}, "
                        f"min_bus={min_bus_seq}, buffer={buffer_stops}"
                    )

            if is_no_show:
                ticket.ticket_status = TicketStatus.NO_SHOW
                db.add(ticket)
                no_show_ids.append(ticket.id)

                # Release corridor PIN back to pool
                released = await pin_allocator.release_pin(db, ticket.id)
                if released:
                    recycled_pins_count += 1

        if no_show_ids:
            await db.commit()
            logger.info(
                f"No-Show Daemon: Processed {len(no_show_ids)} tickets, "
                f"recycled {recycled_pins_count} PINs across {scanned_count} scanned."
            )

        return {
            "scanned_tickets_count": scanned_count,
            "no_show_tickets_count": len(no_show_ids),
            "recycled_pins_count": recycled_pins_count,
            "processed_tickets": no_show_ids,
        }


noshow_service = NoShowAutomationService()

