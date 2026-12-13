from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, Field


class GpsIngestRequest(BaseModel):
    """Payload sent by vehicle GPS IoT tracker or driver/conductor smartphone."""
    bus_id: uuid.UUID = Field(..., description="Unique UUID of the transit bus")
    trip_run_id: Optional[uuid.UUID] = Field(
        None,
        description="Active trip run ID if known by telemetry client; resolved automatically if omitted"
    )
    latitude: float = Field(..., ge=-90.0, le=90.0, description="WGS84 latitude coordinate")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="WGS84 longitude coordinate")
    speed_kmh: float = Field(0.0, ge=0.0, description="Vehicle ground speed in km/h")
    heading_deg: float = Field(0.0, ge=0.0, le=360.0, description="Compass heading in degrees (0-360)")
    timestamp: Optional[datetime] = Field(
        None,
        description="Recorded timestamp in UTC; defaults to server UTC if omitted"
    )


class GpsIngestResponse(BaseModel):
    """Response returned upon processing GPS telemetry point."""
    status: str = Field(..., description="Telemetry status: recorded, acknowledged")
    bus_id: uuid.UUID
    trip_run_id: Optional[uuid.UUID] = None
    current_stop_sequence: Optional[int] = None
    current_stop_name: Optional[str] = None
    current_stop_id: Optional[uuid.UUID] = None
    stop_event: Optional[str] = Field(
        None,
        description="Spatial event: ENTERED_STOP, DEPARTED_STOP, IN_TRANSIT, TERMINATED, or NO_ACTIVE_TRIP"
    )
    alighted_count: int = Field(0, description="Passengers automatically alighted upon arriving at stop")
    current_occupancy: int = Field(0, description="Active onboard headcount")
    total_capacity: int = Field(..., description="Total passenger capacity of vehicle")
    occupancy_tier: str = Field("GOOD", description="Availability tier: GOOD, LIMITED, CROWDED")
    occupancy_percentage: float = Field(0.0, description="Current occupancy as percentage of capacity")
    distance_to_stop_meters: Optional[float] = Field(None, description="Distance to matched or active stop in meters")
    recorded_at: datetime


class CorridorBusTelemetry(BaseModel):
    """Telemetry item representing an active bus on a route corridor."""
    bus_id: uuid.UUID
    trip_run_id: Optional[uuid.UUID]
    registration_number: str
    fleet_number: str
    latitude: float
    longitude: float
    speed_kmh: float
    heading_deg: float
    current_stop_sequence: int
    current_stop_name: Optional[str] = None
    current_occupancy: int
    total_capacity: int
    occupancy_tier: str
    occupancy_percentage: float
    last_updated: datetime


class CorridorTelemetryResponse(BaseModel):
    """Real-time corridor fleet telemetry payload for map visualizers and citizen radar."""
    route_id: uuid.UUID
    corridor_code: Optional[str] = None
    active_buses_count: int
    buses: List[CorridorBusTelemetry]


class OccupancyEvaluationResponse(BaseModel):
    """Diagnostic breakdown of onboard passenger headcount and crowd tier."""
    trip_run_id: uuid.UUID
    current_stop_sequence: int
    current_occupancy: int
    total_capacity: int
    occupancy_percentage: float
    occupancy_tier: str
    active_boarded_passengers: int
    alighted_passengers: int


class NoShowScanResponse(BaseModel):
    """Summary of automated no-show detection and travel PIN recycling."""
    scanned_tickets_count: int
    no_show_tickets_count: int
    recycled_pins_count: int
    processed_tickets: List[uuid.UUID]

