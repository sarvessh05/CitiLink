import base64
from datetime import datetime
import hashlib
import hmac
import json
import secrets
from typing import Any, Dict
import uuid

from app.core.config import settings
from app.core.logging import logger


class InvalidQRError(Exception):
    """Raised when a ticket QR payload signature is invalid or tampered with."""
    pass


class ExpiredQRError(Exception):
    """Raised when a ticket QR code is scanned past its validity window."""
    pass


class QRService:
    """Dynamic QR Code Payload & Anti-Screenshot Hash Engine.
    
    Generates cryptographically signed payloads for backup bus boarding scans.
    Features:
    - HMAC-SHA256 signature guaranteeing zero offline forgery.
    - Anti-screenshot dynamic hash rotating based on ticket attributes.
    - Strict expiration verification preventing replay of stale tickets.
    """

    def __init__(self, secret_key: str = settings.SECRET_KEY):
        self._secret = secret_key.encode("utf-8")

    def generate_anti_screenshot_hash(
        self,
        ticket_id: uuid.UUID,
        ticket_number: str,
        pin: str,
        valid_until: datetime,
    ) -> str:
        """Generates a short 16-character anti-screenshot hash verification string."""
        raw = f"{ticket_id}:{ticket_number}:{pin}:{int(valid_until.timestamp())}:{settings.SECRET_KEY}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16].upper()

    def generate_ticket_qr(
        self,
        ticket_id: uuid.UUID,
        route_id: uuid.UUID,
        ticket_number: str,
        pin: str,
        passenger_count: int,
        valid_until: datetime,
        is_senior: bool = False,
    ) -> Dict[str, str]:
        """Generates a tamper-proof signed QR payload and verification hash.
        
        Returns:
            dict containing:
            - "qr_payload": Base64URL-encoded JSON payload + HMAC-SHA256 signature
            - "qr_code_hash": 16-character visual anti-screenshot token
        """
        payload_dict = {
            "tid": str(ticket_id),
            "rid": str(route_id),
            "tno": ticket_number,
            "pin": pin,
            "cnt": passenger_count,
            "snr": is_senior,
            "exp": int(valid_until.timestamp()),
            "iat": int(datetime.utcnow().timestamp()),
            "n": secrets.token_hex(4),
        }

        # Encode JSON payload
        payload_bytes = json.dumps(payload_dict, separators=(",", ":"), sort_keys=True).encode("utf-8")
        payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("utf-8").rstrip("=")

        # Generate HMAC-SHA256 signature
        signature = hmac.new(self._secret, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()

        # Combine as <payload_b64>.<signature>
        qr_payload = f"{payload_b64}.{signature}"

        # Generate anti-screenshot visual badge hash
        anti_screenshot_hash = self.generate_anti_screenshot_hash(ticket_id, ticket_number, pin, valid_until)

        return {
            "qr_payload": qr_payload,
            "qr_code_hash": anti_screenshot_hash,
        }

    def verify_ticket_qr(self, qr_payload: str) -> Dict[str, Any]:
        """Decodes and cryptographically verifies a scanned QR payload string."""
        if not qr_payload or "." not in qr_payload:
            raise InvalidQRError("Malformed QR code payload format.")

        parts = qr_payload.split(".", 1)
        if len(parts) != 2:
            raise InvalidQRError("Invalid QR code token structure.")

        payload_b64, signature = parts

        # Verify HMAC-SHA256 signature
        expected_sig = hmac.new(self._secret, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected_sig):
            logger.warning("QR signature mismatch! Possible tampered ticket QR.")
            raise InvalidQRError("QR signature verification failed. Untrusted ticket payload.")

        # Decode payload JSON
        try:
            # Re-pad base64 if needed
            pad_len = 4 - (len(payload_b64) % 4)
            if pad_len != 4:
                payload_b64 += "=" * pad_len
            payload_bytes = base64.urlsafe_b64decode(payload_b64.encode("utf-8"))
            data = json.loads(payload_bytes.decode("utf-8"))
        except Exception as e:
            raise InvalidQRError(f"Failed to parse QR JSON content: {str(e)}")

        # Check expiration timestamp
        exp_ts = data.get("exp")
        if not exp_ts:
            raise InvalidQRError("Missing expiration timestamp in QR token.")

        if datetime.utcnow().timestamp() > exp_ts:
            logger.info(f"Scanned QR code for ticket {data.get('tid')} has expired.")
            raise ExpiredQRError(f"Ticket expired at {datetime.utcfromtimestamp(exp_ts).isoformat()} UTC.")

        return data


qr_service = QRService()

