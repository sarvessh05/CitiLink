from datetime import datetime
from typing import Optional
import uuid
from pydantic import BaseModel, Field

from app.models.enums import SosStatus


class SosTriggerRequest(BaseModel):
    """Payload to trigger an Emergency Distress SOS alert from citizen app or conductor ETM."""
    latitude: float = Field(..., ge=-90.0, le=90.0, description="GPS latitude of distress event")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="GPS longitude of distress event")
    user_id: Optional[uuid.UUID] = Field(None, description="Citizen UUID if logged in")
    trip_run_id: Optional[uuid.UUID] = Field(None, description="Active trip run UUID if passenger is onboard")
    bus_id: Optional[uuid.UUID] = Field(None, description="Bus UUID if known")
    notes: Optional[str] = Field("Emergency SOS triggered", max_length=255, description="Brief description or context")


class SosResolveRequest(BaseModel):
    """Payload submitted by depot admin or transit police upon resolving alert."""
    notes: Optional[str] = Field("Resolved by depot controller", max_length=255)


class SosAlertResponse(BaseModel):
    """Broadcast and REST payload for an emergency distress alert."""
    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    user_phone: Optional[str] = None
    user_name: Optional[str] = None
    trip_run_id: Optional[uuid.UUID] = None
    bus_id: Optional[uuid.UUID] = None
    bus_registration: Optional[str] = None
    bus_fleet_number: Optional[str] = None
    route_number: Optional[str] = None
    route_name: Optional[str] = None
    latitude: float
    longitude: float
    status: SosStatus
    notes: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None

