from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
import re
from app.schemas.user import UserSummary


def normalize_indian_phone(v: str) -> str:
    """Normalizes Indian and international phone numbers to standard format (+91...)."""
    cleaned = re.sub(r"[\s\-\(\)]", "", v)
    if cleaned.startswith("+91") and len(cleaned) == 13:
        return cleaned
    if cleaned.startswith("0") and len(cleaned) == 11:
        return "+91" + cleaned[1:]
    if len(cleaned) == 10 and cleaned.isdigit():
        return "+91" + cleaned
    if cleaned.startswith("+") and len(cleaned) >= 11:
        return cleaned
    raise ValueError("Phone number must be a valid 10-digit mobile number (e.g., 9822044102 or +919822044102).")


class OtpRequest(BaseModel):
    phone_number: str = Field(..., description="10-digit Indian mobile number or E.164 formatted number")

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_indian_phone(v)


class OtpResponse(BaseModel):
    success: bool = True
    message: str
    phone_number: str
    expires_in_seconds: int = 300
    test_otp: Optional[str] = None


class OtpVerifyRequest(BaseModel):
    phone_number: str = Field(..., description="Mobile number for which OTP was requested")
    otp: str = Field(..., pattern=r"^\d{6}$", description="6-digit verification code")
    full_name: Optional[str] = Field(None, max_length=100, description="Full name for first-time registration")

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalize_indian_phone(v)


class ConductorLoginRequest(BaseModel):
    employee_id: str = Field(..., min_length=3, max_length=50, description="Unique conductor employee badge ID (e.g. EMP-1204)")
    pin: str = Field(..., min_length=4, max_length=20, description="Conductor numeric secure PIN or password")


class AdminLoginRequest(BaseModel):
    username_or_phone: str = Field(..., min_length=3, max_length=100, description="Admin mobile number or depot username")
    password: str = Field(..., min_length=4, description="Depot administrator master password")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary

