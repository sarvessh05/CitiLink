from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
import uuid

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.transit import Route, RouteStop, Stop


class StopNotFoundError(Exception):
    """Raised when a specified stop is not part of the route."""
    pass


class InvalidStopSequenceError(Exception):
    """Raised when the destination stop does not follow the origin stop."""
    pass


@dataclass
class FareBreakdown:
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    from_sequence: int
    to_sequence: int
    distance_km: float
    stages_count: int
    base_stage_fare: float
    passenger_count: int
    is_senior: bool
    subtotal: float
    discount_amount: float
    final_fare: float


class FareService:
    """CitiLink Dynamic Fare Calculation Engine.
    
    Computes stage-based bus transit fares across Nashik municipal corridors.
    Enforces:
    - Stage fare computation between route stop sequences.
    - Distance-based stage slabs with route base fare floor (minimum ₹10.00).
    - Passenger count multiplier: fare = stage_rate * passenger_count.
    - 50% concession for verified Senior Citizens.
    """

    # Senior Citizen Concession discount rate: 50% off
    SENIOR_DISCOUNT_PERCENT: float = 0.50

    # Default minimum base fare for CitiLink buses
    MINIMUM_BASE_FARE: float = 10.00

    @classmethod
    def _compute_unit_stage_fare(
        cls,
        route_base_fare: float,
        route_fare_per_km: float,
        from_rs: RouteStop,
        to_rs: RouteStop,
    ) -> float:
        """Determines the single-passenger stage fare between two route stops.
        
        Fare rules:
        1. If boarding at corridor origin (sequence 1), uses destination's designated stage fare.
        2. For intermediate boarding, calculates distance-based stage tariff:
           - <= 2.0 km: Base fare (default ₹10.00)
           - 2.0 km - 4.0 km: ₹15.00
           - 4.0 km - 6.0 km: ₹20.00
           - 6.0 km - 10.0 km: ₹30.00
           - 10.0 km - 20.0 km: ₹45.00
           - > 20.0 km: Base fare + distance * fare_per_km
        3. Enforces base fare floor so no ticket is below route.base_fare.
        """
        distance_km = abs(float(to_rs.distance_from_origin_km) - float(from_rs.distance_from_origin_km))
        base_floor = max(float(route_base_fare), cls.MINIMUM_BASE_FARE)

        # Origin boarding
        if from_rs.sequence_order == 1 and to_rs.stage_fare_inr is not None:
            return max(float(to_rs.stage_fare_inr), base_floor)

        # Intermediate boarding
        if distance_km <= 2.0:
            unit_fare = base_floor
        elif distance_km <= 4.0:
            unit_fare = max(15.00, base_floor)
        elif distance_km <= 6.0:
            unit_fare = max(20.00, base_floor)
        elif distance_km <= 10.0:
            unit_fare = max(30.00, base_floor)
        elif distance_km <= 20.0:
            unit_fare = max(45.00, base_floor)
        else:
            unit_fare = max(base_floor, round(base_floor + (distance_km * float(route_fare_per_km)), 2))

        return unit_fare

    async def calculate_fare(
        self,
        db: AsyncSession,
        route_id: uuid.UUID,
        from_stop_id: uuid.UUID,
        to_stop_id: uuid.UUID,
        passenger_count: int = 1,
        is_senior: bool = False,
    ) -> FareBreakdown:
        """Calculates detailed fare breakdown for a journey on route_id."""
        if passenger_count < 1:
            raise ValueError("Passenger count must be at least 1.")

        if from_stop_id == to_stop_id:
            raise InvalidStopSequenceError("Boarding stop and destination stop cannot be the same.")

        # 1. Fetch Route
        route_stmt = select(Route).where(Route.id == route_id)
        route_res = await db.execute(route_stmt)
        route = route_res.scalar_one_or_none()

        base_fare = float(route.base_fare) if route and route.base_fare else self.MINIMUM_BASE_FARE
        fare_per_km = float(route.fare_per_km) if route and route.fare_per_km else 2.50

        # 2. Query RouteStops for boarding and destination
        stops_stmt = select(RouteStop).where(
            and_(
                RouteStop.route_id == route_id,
                RouteStop.stop_id.in_([from_stop_id, to_stop_id]),
            )
        )
        stops_res = await db.execute(stops_stmt)
        route_stops = list(stops_res.scalars().all())

        from_rs: Optional[RouteStop] = next((rs for rs in route_stops if rs.stop_id == from_stop_id), None)
        to_rs: Optional[RouteStop] = next((rs for rs in route_stops if rs.stop_id == to_stop_id), None)

        if not from_rs:
            raise StopNotFoundError(f"Boarding stop {from_stop_id} is not part of route {route_id}.")
        if not to_rs:
            raise StopNotFoundError(f"Destination stop {to_stop_id} is not part of route {route_id}.")

        if to_rs.sequence_order <= from_rs.sequence_order:
            raise InvalidStopSequenceError(
                f"Destination stop (seq {to_rs.sequence_order}) must be after "
                f"boarding stop (seq {from_rs.sequence_order}) on this route corridor."
            )

        # 3. Calculate distance and stage count
        distance_km = round(abs(float(to_rs.distance_from_origin_km) - float(from_rs.distance_from_origin_km)), 2)
        stages_count = to_rs.sequence_order - from_rs.sequence_order

        # 4. Compute unit fare
        unit_stage_fare = self._compute_unit_stage_fare(base_fare, fare_per_km, from_rs, to_rs)

        # 5. Multiply by passenger count
        subtotal = round(unit_stage_fare * passenger_count, 2)

        # 6. Apply senior citizen 50% discount if eligible
        if is_senior:
            discount_amount = round(subtotal * self.SENIOR_DISCOUNT_PERCENT, 2)
            final_fare = round(subtotal - discount_amount, 2)
        else:
            discount_amount = 0.00
            final_fare = subtotal

        logger.info(
            f"Calculated fare for Route {route_id}: {passenger_count} pax, "
            f"seq {from_rs.sequence_order} -> {to_rs.sequence_order} ({distance_km} km): "
            f"₹{final_fare} (senior={is_senior}, discount=₹{discount_amount})"
        )

        return FareBreakdown(
            route_id=route_id,
            from_stop_id=from_stop_id,
            to_stop_id=to_stop_id,
            from_sequence=from_rs.sequence_order,
            to_sequence=to_rs.sequence_order,
            distance_km=distance_km,
            stages_count=stages_count,
            base_stage_fare=unit_stage_fare,
            passenger_count=passenger_count,
            is_senior=is_senior,
            subtotal=subtotal,
            discount_amount=discount_amount,
            final_fare=final_fare,
        )


fare_service = FareService()

