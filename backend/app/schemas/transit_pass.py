from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import PassStatus, PassType


class PassApplyForm(BaseModel):
    pass_type: PassType = Field(default=PassType.STUDENT_CONCESSION)
    institution_name: Optional[str] = Field(None, max_length=150)


class PassResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    pass_number: str
    pass_type: PassType
    institution_name: Optional[str] = None
    status: PassStatus
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    price_paid: Optional[float] = None
    student_id_url: Optional[str] = None
    bonafide_url: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    user_name: Optional[str] = None
    user_phone: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DynamicSecurityRing(BaseModel):
    epoch_index: str
    primary_color: str
    secondary_color: str
    color_name: str
    server_timestamp: str


class DigitalPassDetailResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    pass_number: str
    pass_type: PassType
    institution_name: Optional[str] = None
    status: PassStatus
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    price_paid: Optional[float] = None
    student_id_url: Optional[str] = None
    bonafide_url: Optional[str] = None
    rejection_reason: Optional[str] = None
    user_name: str
    user_phone: str
    remaining_days: int
    is_active: bool
    qr_payload: Optional[str] = None
    badge_hash: Optional[str] = None
    dynamic_color_ring: Optional[DynamicSecurityRing] = None

    model_config = ConfigDict(from_attributes=True)


class AdminPassReviewRequest(BaseModel):
    action: str = Field(..., pattern=r"^(APPROVE|REJECT)$", description="'APPROVE' or 'REJECT'")
    valid_days: int = Field(default=30, ge=1, le=365, description="Pass validity duration in days if approved")
    subsidized_fee: Optional[float] = Field(None, ge=0.0, description="Custom subsidized fee amount (INR)")
    rejection_reason: Optional[str] = Field(None, max_length=255, description="Reason required when rejecting application")


class AdminPassReviewResponse(BaseModel):
    success: bool
    pass_id: uuid.UUID
    pass_number: str
    status: PassStatus
    message: str
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    subsidized_fee: Optional[float] = None
    rejection_reason: Optional[str] = None


class PassActivateRequest(BaseModel):
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    razorpay_signature: Optional[str] = None


class PassActivateResponse(BaseModel):
    success: bool
    pass_id: uuid.UUID
    pass_number: str
    status: PassStatus
    valid_from: datetime
    valid_until: datetime
    price_paid: float
    message: str
    digital_pass: DigitalPassDetailResponse


class ConductorPassVerifyRequest(BaseModel):
    qr_payload: Optional[str] = Field(None, description="Scanned HMAC-signed QR code string")
    pass_number: Optional[str] = Field(None, description="Alphanumeric pass ID for manual lookup")


class ConductorPassVerifyResponse(BaseModel):
    is_valid: bool
    status: str  # VALID, EXPIRED, NOT_FOUND, REJECTED, PENDING
    message: str
    pass_id: Optional[uuid.UUID] = None
    pass_number: Optional[str] = None
    passenger_name: Optional[str] = None
    passenger_phone: Optional[str] = None
    pass_type: Optional[PassType] = None
    institution_name: Optional[str] = None
    student_id_url: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    remaining_days: int = 0


class AdminPendingPassesResponse(BaseModel):
    total: int
    limit: int
    offset: int
    passes: List[PassResponse]

