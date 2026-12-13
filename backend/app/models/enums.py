from enum import Enum


class UserRole(str, Enum):
    CITIZEN = "CITIZEN"
    CONDUCTOR = "CONDUCTOR"
    ADMIN = "ADMIN"
    SUPER_ADMIN = "SUPER_ADMIN"


class PassengerType(str, Enum):
    STANDARD = "STANDARD"
    SENIOR = "SENIOR"


class TicketType(str, Enum):
    DIGITAL = "DIGITAL"
    CASH = "CASH"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    REFUNDED = "REFUNDED"
    FAILED = "FAILED"


class TicketStatus(str, Enum):
    BOOKED = "BOOKED"
    PAID = "PAID"
    BOARDED = "BOARDED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    NO_SHOW = "NO_SHOW"


class PinStatus(str, Enum):
    RESERVED = "RESERVED"
    ACTIVE = "ACTIVE"
    RELEASED = "RELEASED"


class TripStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class TripDirection(str, Enum):
    UP = "UP"
    DOWN = "DOWN"


class BoardingMethod(str, Enum):
    TRAVEL_PIN = "TRAVEL_PIN"
    QR_SCAN = "QR_SCAN"
    MANUAL_LOOKUP = "MANUAL_LOOKUP"
    CASH_ISSUE = "CASH_ISSUE"


class PassType(str, Enum):
    STUDENT_CONCESSION = "STUDENT_CONCESSION"
    MONTHLY_COMMUTER = "MONTHLY_COMMUTER"


class PassStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    REJECTED = "REJECTED"


class SosStatus(str, Enum):
    TRIGGERED = "TRIGGERED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
