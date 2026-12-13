from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


class PinPoolMetrics(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_capacity: int
    active_allocated: int
    available: int
    utilization_percent: float


class CorridorStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    route_id: uuid.UUID
    standard_pool: PinPoolMetrics
    senior_pool: PinPoolMetrics
    total_active_passengers: int


class PinVerificationRequest(BaseModel):
    pin: str = Field(..., min_length=2, max_length=4, description="Numeric travel PIN spoken by passenger (e.g. '142' or '42')")


class PinVerificationResponse(BaseModel):
    is_active: bool
    pin: str
    route_id: uuid.UUID
    ticket_id: Optional[uuid.UUID] = None
    passenger_type: Optional[str] = None
    expires_at: Optional[datetime] = None

