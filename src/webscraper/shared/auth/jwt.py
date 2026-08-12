import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

_SECRET: str | None = None


def _get_secret() -> str:
    global _SECRET
    if _SECRET is not None:
        return _SECRET
    _SECRET = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
    return _SECRET


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _sign(header_b64: str, payload_b64: str) -> str:
    message = f"{header_b64}.{payload_b64}".encode()
    sig = hmac.new(_get_secret().encode(), message, hashlib.sha256).digest()
    return _b64url(sig)


def create_token(payload: dict[str, Any], expires_in: int = 3600) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    full_payload = {**payload, "iat": int(time.time()), "exp": int(time.time()) + expires_in}
    header_b64 = _b64url(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url(json.dumps(full_payload, separators=(",", ":")).encode())
    sig = _sign(header_b64, payload_b64)
    return f"{header_b64}.{payload_b64}.{sig}"


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None

        header_b64, payload_b64, sig_b64 = parts

        expected_sig = _sign(header_b64, payload_b64)
        if not hmac.compare_digest(expected_sig, sig_b64):
            return None

        padded = payload_b64 + "=" * (4 - len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))

        if payload.get("exp", 0) < time.time():
            return None

        return payload
    except Exception:
        return None
