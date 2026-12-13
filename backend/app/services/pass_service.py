import base64
from datetime import datetime
import hashlib
import hmac
import json
import secrets
from typing import Any, Dict, Optional, Tuple
import uuid

from app.core.config import settings
from app.core.logging import logger
from app.models.enums import PassStatus, PassType


class InvalidPassQRError(Exception):
    """Raised when a digital transit pass QR code signature is invalid."""
    pass


class ExpiredPassError(Exception):
    """Raised when a digital transit pass has expired."""
    pass


# Dynamic security color palette for rotating visual ring (changes every 5 minutes)
SECURITY_COLOR_PALETTE = [
    {"code": "TEAL", "hex": "#00E5FF", "secondary": "#1DE9B6"},
    {"code": "EMERALD", "hex": "#00E676", "secondary": "#69F0AE"},
    {"code": "AMBER", "hex": "#FF9100", "secondary": "#FFD740"},
    {"code": "PURPLE", "hex": "#D500F9", "secondary": "#EA80FC"},
    {"code": "CRIMSON", "hex": "#FF1744", "secondary": "#FF5252"},
    {"code": "INDIGO", "hex": "#3D5AFE", "secondary": "#8C9EFF"},
]


class PassService:
    """Anti-Fraud Digital Transit Pass Generation & Conductor Verification Engine.
    
    Implements:
    - Rotating dynamic visual security color ring synced with server timestamps.
    - Cryptographically signed (HMAC-SHA256) offline-verifiable QR payloads.
    - Conductor scan validation for student and commuter passes.
    """

    def __init__(self, secret_key: str = settings.SECRET_KEY):
        self._secret = secret_key.encode("utf-8")

    def generate_pass_number(self, pass_type: PassType) -> str:
        """Generates a human-readable unique pass identifier."""
        prefix = "STU" if pass_type == PassType.STUDENT_CONCESSION else "COM"
        date_str = datetime.utcnow().strftime("%Y%m%d")
        rand_suffix = secrets.token_hex(2).upper()
        return f"PASS-{prefix}-{date_str}-{rand_suffix}"

    def get_dynamic_color_ring(self, timestamp: Optional[datetime] = None) -> Dict[str, str]:
        """Calculates current dynamic security ring color based on synchronized 5-minute epochs.
        
        Conductors glance at the pulsating security ring to instantly detect forged static screenshots.
        """
        now = timestamp or datetime.utcnow()
        epoch_index = (int(now.timestamp()) // 300) % len(SECURITY_COLOR_PALETTE)
        palette = SECURITY_COLOR_PALETTE[epoch_index]
        return {
            "epoch_index": str(epoch_index),
            "primary_color": palette["hex"],
            "secondary_color": palette["secondary"],
            "color_name": palette["code"],
            "server_timestamp": now.isoformat(),
        }

    def generate_pass_qr(
        self,
        pass_id: uuid.UUID,
        pass_number: str,
        user_id: uuid.UUID,
        passenger_name: str,
        pass_type: PassType,
        institution_name: Optional[str],
        valid_until: datetime,
    ) -> Dict[str, str]:
        """Generates a tamper-proof HMAC-SHA256 signed QR payload for offline conductor scanning."""
        payload_dict = {
            "pid": str(pass_id),
            "pno": pass_number,
            "uid": str(user_id),
            "nam": passenger_name,
            "typ": pass_type.value,
            "ins": institution_name or "",
            "exp": int(valid_until.timestamp()),
            "iat": int(datetime.utcnow().timestamp()),
            "nonce": secrets.token_hex(4),
        }

        # Encode JSON payload to base64url
        payload_bytes = json.dumps(payload_dict, separators=(",", ":"), sort_keys=True).encode("utf-8")
        payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("utf-8").rstrip("=")

        # Compute HMAC signature
        signature = hmac.new(self._secret, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
        qr_payload = f"{payload_b64}.{signature}"

        # 16-character short visual anti-screenshot badge
        raw_badge = f"{pass_id}:{pass_number}:{int(valid_until.timestamp())}:{settings.SECRET_KEY}"
        badge_hash = hashlib.sha256(raw_badge.encode("utf-8")).hexdigest()[:16].upper()

        return {
            "qr_payload": qr_payload,
            "badge_hash": badge_hash,
        }

    def verify_pass_qr(self, qr_payload: str) -> Dict[str, Any]:
        """Decodes and cryptographically verifies an anti-fraud pass QR token."""
        if not qr_payload or "." not in qr_payload:
            raise InvalidPassQRError("Malformed transit pass QR payload format.")

        parts = qr_payload.split(".", 1)
        if len(parts) != 2:
            raise InvalidPassQRError("Invalid transit pass QR token structure.")

        payload_b64, signature = parts

        # Verify cryptographic HMAC signature
        expected_sig = hmac.new(self._secret, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected_sig):
            logger.warning("Transit pass QR signature mismatch! Forgery detected.")
            raise InvalidPassQRError("Pass signature verification failed. Untrusted QR payload.")

        # Decode JSON payload
        try:
            pad_len = 4 - (len(payload_b64) % 4)
            if pad_len != 4:
                payload_b64 += "=" * pad_len
            payload_bytes = base64.urlsafe_b64decode(payload_b64.encode("utf-8"))
            data = json.loads(payload_bytes.decode("utf-8"))
        except Exception as e:
            raise InvalidPassQRError(f"Failed to parse pass QR data: {str(e)}")

        # Check expiration date
        exp_ts = data.get("exp")
        if not exp_ts:
            raise InvalidPassQRError("Missing expiration timestamp in pass token.")

        if datetime.utcnow().timestamp() > exp_ts:
            logger.info(f"Verified pass {data.get('pno')} is expired.")
            raise ExpiredPassError(f"Transit pass expired at {datetime.utcfromtimestamp(exp_ts).isoformat()} UTC.")

        return data


pass_service = PassService()

