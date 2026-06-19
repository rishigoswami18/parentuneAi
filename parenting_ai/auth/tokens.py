from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone


def _b64_encode(payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def _b64_decode(payload: str) -> dict:
    padding = "=" * (-len(payload) % 4)
    raw = base64.urlsafe_b64decode((payload + padding).encode("utf-8"))
    return json.loads(raw.decode("utf-8"))


def encode_token(payload: dict, secret_key: str, expiry_minutes: int) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    claims = {
        **payload,
        "exp": int(
            (datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)).timestamp()
        ),
    }
    header_segment = _b64_encode(header)
    payload_segment = _b64_encode(claims)
    signing_input = f"{header_segment}.{payload_segment}".encode("utf-8")
    signature = hmac.new(
        secret_key.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    signature_segment = base64.urlsafe_b64encode(signature).decode("utf-8").rstrip("=")
    return f"{header_segment}.{payload_segment}.{signature_segment}"


def decode_token(token: str, secret_key: str) -> dict:
    try:
        header_segment, payload_segment, signature_segment = token.split(".")
    except ValueError as exc:
        raise ValueError("Invalid token format") from exc

    signing_input = f"{header_segment}.{payload_segment}".encode("utf-8")
    expected_signature = base64.urlsafe_b64encode(
        hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    ).decode("utf-8").rstrip("=")
    if not hmac.compare_digest(expected_signature, signature_segment):
        raise ValueError("Invalid token signature")

    payload = _b64_decode(payload_segment)
    if int(payload["exp"]) < int(datetime.now(timezone.utc).timestamp()):
        raise ValueError("Token expired")
    return payload