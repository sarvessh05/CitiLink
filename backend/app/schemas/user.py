from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field
from app.models.enums import PassStatus, PassType, TicketStatus, UserRole


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    phone_number: str
    full_name: str
    role: UserRole
    is_senior_citizen: bool
    senior_kyc_verified: bool
    is_active: bool
    created_at: datetime


class ConductorSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    employee_id: str
    depot_name: str
    is_active: bool


class ActiveTicketSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_number: str
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    passenger_count: int
    ticket_status: TicketStatus
    allocated_pin: Optional[str] = None
    is_senior_pool: bool
    valid_until: datetime


class ActivePassSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pass_number: str
    pass_type: PassType
    status: PassStatus
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    phone_number: str
    full_name: str
    role: UserRole
    is_senior_citizen: bool
    senior_kyc_verified: bool
    is_active: bool
    created_at: datetime
    conductor_profile: Optional[ConductorSummary] = None
    active_tickets: List[ActiveTicketSummary] = []
    active_passes: List[ActivePassSummary] = []


class SeniorKycRequest(BaseModel):
    aadhaar_last_4: str = Field(..., pattern=r"^\d{4}$", description="Last 4 digits of Aadhaar card")
    date_of_birth: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Date of birth in YYYY-MM-DD format")
    full_name: Optional[str] = Field(None, max_length=100, description="Full legal name as per government ID")


class SeniorKycResponse(BaseModel):
    success: bool
    message: str
    is_senior_citizen: bool
    senior_kyc_verified: bool
    user_id: uuid.UUID

