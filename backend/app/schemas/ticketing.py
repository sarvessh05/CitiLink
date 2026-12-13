from datetime import datetime
from decimal import Decimal
from typing import List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import PassengerType, PaymentStatus, TicketStatus, TicketType


class FareEstimateRequest(BaseModel):
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    passenger_count: int = Field(default=1, ge=1, le=10)
    is_senior_citizen: bool = False


class FareEstimateResponse(BaseModel):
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


class TicketBookRequest(BaseModel):
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    passenger_count: int = Field(default=1, ge=1, le=10)
    is_senior_citizen: bool = False


class TicketBookResponse(BaseModel):
    ticket_id: uuid.UUID
    ticket_number: str
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    from_stop_sequence: int
    to_stop_sequence: int
    passenger_count: int
    passenger_type: PassengerType
    fare_amount: float
    allocated_pin: str
    is_senior_pool: bool
    ticket_status: TicketStatus
    payment_status: PaymentStatus
    validity_minutes: int
    valid_until: datetime
    razorpay_order_id: str
    currency: str = "INR"
    message: str = "Corridor PIN allocated. Complete payment within reservation window."


class PaymentVerifyRequest(BaseModel):
    ticket_id: uuid.UUID
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class PaymentVerifyResponse(BaseModel):
    success: bool
    ticket_id: uuid.UUID
    ticket_number: str
    ticket_status: TicketStatus
    payment_status: PaymentStatus
    payment_id: str
    allocated_pin: str
    valid_until: datetime
    qr_code_hash: str
    qr_payload: str
    message: str = "Payment confirmed. Present Travel PIN or QR code to conductor upon boarding."


class ConductorUpiQrGenerateRequest(BaseModel):
    trip_run_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    passenger_count: int = Field(default=1, ge=1, le=10)
    is_senior: bool = False


class ConductorUpiQrResponse(BaseModel):
    txn_id: str
    trip_run_id: uuid.UUID
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    passenger_count: int
    fare_amount: float
    is_senior: bool
    upi_intent_url: str
    expires_in_seconds: int = 300
    created_at: datetime


class ConductorUpiConfirmRequest(BaseModel):
    payment_reference: Optional[str] = None


class ConductorUpiStatusResponse(BaseModel):
    txn_id: str
    status: str  # PENDING, PAID, EXPIRED
    ticket_id: Optional[uuid.UUID] = None
    ticket_number: Optional[str] = None
    fare_amount: float
    passenger_count: int
    current_occupancy: Optional[int] = None
    soundbox_message: Optional[str] = None
    created_at: Optional[datetime] = None


class TicketDetailResponse(BaseModel):
    id: uuid.UUID
    ticket_number: str
    user_id: Optional[uuid.UUID] = None
    route_id: uuid.UUID
    from_stop_id: uuid.UUID
    to_stop_id: uuid.UUID
    from_stop_sequence: int
    to_stop_sequence: int
    passenger_count: int
    passenger_type: PassengerType
    ticket_type: TicketType
    fare_amount: float
    payment_status: PaymentStatus
    payment_id: Optional[str] = None
    ticket_status: TicketStatus
    allocated_pin: Optional[str] = None
    is_senior_pool: bool
    bound_trip_run_id: Optional[uuid.UUID] = None
    qr_code_hash: Optional[str] = None
    qr_payload: Optional[str] = None
    created_at: datetime
    valid_until: datetime
    remaining_seconds: int
    boarded_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TicketHistoryResponse(BaseModel):
    total: int
    limit: int
    offset: int
    tickets: List[TicketDetailResponse]
