from datetime import datetime
import math
from typing import Dict, List, Optional, Tuple
import uuid
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.models.enums import TripStatus
from app.models.transit import RouteStop, Stop, TripRun
from app.services.alighting_service import alighting_service
from app.services.occupancy_service import occupancy_service


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates great-circle distance between two GPS coordinates in meters using Haversine formula."""
    R = 6371000.0  # Earth's radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def extract_stop_coordinates(stop: Stop) -> Tuple[float, float]:
    """Safely extracts (latitude, longitude) from a Stop's geometry column across PostGIS and SQLite."""
    coords = stop.coordinates
    if coords is None:
        return 0.0, 0.0

    # If coordinates already have x/y attributes
    if hasattr(coords, "x") and hasattr(coords, "y"):
        return float(coords.y), float(coords.x)

    # Try GeoAlchemy2 to_shape
    try:
        from geoalchemy2.shape import to_shape
        shape = to_shape(coords)
        return float(shape.y), float(shape.x)
    except Exception:
        pass

    # Fallback to string representation parsing (e.g., 'SRID=4326;POINT(73.7898 19.9975)')
    try:
        s = str(coords)
        if "POINT" in s:
            inner = s[s.find("(") + 1 : s.find(")")].strip()
            parts = inner.split()
            if len(parts) >= 2:
                lon, lat = float(parts[0]), float(parts[1])
                return lat, lon
    except Exception:
        pass

    return 0.0, 0.0


class GeofenceService:
    """Spatial Geofencing & Trip Progression Worker.
    
    Monitors high-frequency GPS fixes against route stop geofences (35m radius).
    When a bus enters a stop's geofence radius:
    1. Advances TripRun.current_stop_sequence to the matched stop.
    2. Triggers automated destination alighting for completed journeys.
    3. Triggers trip completion if reaching route terminal stop.
    """

    DEFAULT_GEOFENCE_RADIUS_METERS: float = 35.0

    @classmethod
    async def evaluate_bus_location(
        cls,
        db: AsyncSession,
        trip_run_id: uuid.UUID,
        latitude: float,
        longitude: float,
        speed_kmh: float = 0.0,
    ) -> Dict[str, object]:
        """Evaluates a bus GPS coordinate against its route stops and updates trip progression."""
        stmt = select(TripRun).where(TripRun.id == trip_run_id)
        res = await db.execute(stmt)
        trip_run = res.scalar_one_or_none()

        if not trip_run:
            raise ValueError(f"TripRun {trip_run_id} not found")

        # Load ordered route stops
        rs_stmt = (
            select(RouteStop, Stop)
            .join(Stop, RouteStop.stop_id == Stop.id)
            .where(RouteStop.route_id == trip_run.route_id)
            .order_by(RouteStop.sequence_order)
        )
        rs_result = await db.execute(rs_stmt)
        ordered_stops = rs_result.all()

        if not ordered_stops:
            return {
                "trip_run_id": trip_run.id,
                "current_stop_sequence": trip_run.current_stop_sequence,
                "stop_event": "IN_TRANSIT",
                "alighted_count": 0,
                "distance_to_stop_meters": None,
                "current_stop_name": None,
                "current_stop_id": None,
            }

        max_sequence = max(rs.sequence_order for rs, _ in ordered_stops)
        current_seq = trip_run.current_stop_sequence

        # Calculate distances to all upcoming stops
        entered_stop: Optional[Stop] = None
        entered_sequence: Optional[int] = None
        min_distance = float("inf")
        nearest_stop_name = None
        nearest_stop_id = None

        for route_stop, stop in ordered_stops:
            stop_lat, stop_lon = extract_stop_coordinates(stop)
            dist = calculate_haversine_distance(latitude, longitude, stop_lat, stop_lon)
            radius = float(stop.geofence_radius_meters or cls.DEFAULT_GEOFENCE_RADIUS_METERS)

            if dist < min_distance:
                min_distance = dist
                nearest_stop_name = stop.name
                nearest_stop_id = stop.id

            # Check if within stop geofence
            if dist <= radius:
                # We prioritize the furthest reached sequence order
                if entered_sequence is None or route_stop.sequence_order > entered_sequence:
                    entered_stop = stop
                    entered_sequence = route_stop.sequence_order

        stop_event = "IN_TRANSIT"
        alighted_count = 0

        # Progression logic
        if entered_sequence is not None:
            if entered_sequence > current_seq:
                # Bus advanced to a new stop!
                trip_run.current_stop_sequence = entered_sequence
                db.add(trip_run)
                await db.commit()

                # Trigger automated alighting for tickets completing at or before this stop
                alighted_count, _ = await alighting_service.process_destination_alightings(
                    db, trip_run.id, entered_sequence
                )

                if entered_sequence >= max_sequence:
                    stop_event = "TERMINATED"
                    trip_run.status = TripStatus.COMPLETED
                    trip_run.ended_at = datetime.utcnow()
                    db.add(trip_run)
                    await db.commit()
                else:
                    stop_event = "ENTERED_STOP"

                logger.info(
                    f"TripRun {trip_run.id} entered stop '{entered_stop.name}' "
                    f"(Seq {entered_sequence}/{max_sequence}). Event: {stop_event}"
                )
            else:
                # Still within the current stop geofence
                stop_event = "ENTERED_STOP"
        else:
            # Not in any stop geofence
            stop_event = "IN_TRANSIT"

        # Find current stop object
        active_stop_record = next(
            (stop for rs, stop in ordered_stops if rs.sequence_order == trip_run.current_stop_sequence),
            None
        )

        return {
            "trip_run_id": trip_run.id,
            "current_stop_sequence": trip_run.current_stop_sequence,
            "current_stop_name": active_stop_record.name if active_stop_record else nearest_stop_name,
            "current_stop_id": active_stop_record.id if active_stop_record else nearest_stop_id,
            "stop_event": stop_event,
            "alighted_count": alighted_count,
            "distance_to_stop_meters": round(min_distance, 1) if min_distance != float("inf") else None,
        }


geofence_service = GeofenceService()

