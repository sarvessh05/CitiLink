from datetime import datetime
from typing import List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class BusOption(BaseModel):
    id: uuid.UUID
    registration_number: str
    fleet_number: str
    is_electric: bool
    seated_capacity: int
    standing_capacity: int
    total_capacity: int

    model_config = ConfigDict(from_attributes=True)


class StopBrief(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    sequence_order: int
    distance_from_origin_km: float


class RouteOption(BaseModel):
    id: uuid.UUID
    route_number: str
    name: str
    corridor_code: str
    direction: str
    base_fare: float
    fare_per_km: float
    stops: List[StopBrief]


class ConductorSetupResponse(BaseModel):
    conductor_name: str
    employee_id: str
    depot_name: str
    buses: List[BusOption]
    routes: List[RouteOption]


class TripStartRequest(BaseModel):
    bus_id: uuid.UUID
    route_id: uuid.UUID
    direction: str = "UP"


class TripStartResponse(BaseModel):
    trip_run_id: uuid.UUID
    bus_id: uuid.UUID
    route_id: uuid.UUID
    bus_registration: str
    bus_fleet: str
    route_number: str
    route_name: str
    direction: str
    current_occupancy: int
    total_capacity: int
    started_at: datetime
    manifest_count: int


class ManifestTicket(BaseModel):
    ticket_id: uuid.UUID
    ticket_number: str
    allocated_pin: Optional[str]
    is_senior_pool: bool
    passenger_name: str
    passenger_phone: str
    passenger_count: int
    from_stop_id: uuid.UUID
    from_stop_name: str
    to_stop_id: uuid.UUID
    to_stop_name: str
    from_stop_sequence: int
    to_stop_sequence: int
    fare_amount: float
    ticket_status: str
    payment_status: str
    valid_until: datetime


class RouteManifestResponse(BaseModel):
    route_id: uuid.UUID
    route_number: str
    total_active_tickets: int
    generated_at: datetime
    tickets: List[ManifestTicket]


class TripBoardRequest(BaseModel):
    trip_run_id: uuid.UUID
    pin: Optional[str] = None
    ticket_id: Optional[uuid.UUID] = None
    current_stop_id: Optional[uuid.UUID] = None


class TripBoardResponse(BaseModel):
    success: bool
    message: str
    ticket_id: Optional[uuid.UUID] = None
    ticket_number: Optional[str] = None
    allocated_pin: Optional[str] = None
    passenger_name: Optional[str] = None
    passenger_count: int = 1
    is_senior_pool: bool = False
    from_stop_name: Optional[str] = None
    to_stop_name: Optional[str] = None
    fare_amount: Optional[float] = None
    current_occupancy: int
    total_capacity: int
    audio_feedback: str = "BEEP_CONFIRM"


class CashBoardRequest(BaseModel):
    trip_run_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    passenger_count: int = Field(default=1, ge=1, le=10)
    is_senior: bool = False


class CashBoardResponse(BaseModel):
    success: bool
    ticket_id: uuid.UUID
    ticket_number: str
    fare_amount: float
    passenger_count: int
    current_occupancy: int
    total_capacity: int
    soundbox_message: str
    issued_at: datetime


class OfflineSyncEvent(BaseModel):
    client_event_id: uuid.UUID
    event_type: str  # BOARD, CASH_BOARD
    ticket_id: Optional[uuid.UUID] = None
    pin: Optional[str] = None
    from_stop_id: uuid.UUID
    to_stop_id: Optional[uuid.UUID] = None
    passenger_count: int = 1
    fare_amount: Optional[float] = None
    is_senior: bool = False
    device_timestamp: datetime


class OfflineSyncRequest(BaseModel):
    trip_run_id: uuid.UUID
    events: List[OfflineSyncEvent]


class OfflineSyncResponse(BaseModel):
    success: bool
    synced_count: int
    skipped_count: int
    current_occupancy: int
    synced_client_event_ids: List[uuid.UUID]

