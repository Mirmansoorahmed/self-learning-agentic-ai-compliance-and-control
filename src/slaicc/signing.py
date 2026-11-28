"""HMAC signing for slaicc (PROPOSED demo).

HMAC-SHA256 over canonical JSON / strings using clearly-fake demo keys. This
demonstrates the control (signed change events, signed evidence); it is NOT
production cryptography and uses no real PKI (see docs/LIMITS.md).
"""

from __future__ import annotations

import hashlib
import hmac

from .models import canonical_json


def _key_bytes(key: str) -> bytes:
    return key.encode("utf-8")


def sign(payload: str, key: str) -> str:
    """Return a hex HMAC-SHA256 signature over a string payload."""
    return hmac.new(_key_bytes(key), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def sign_obj(obj, key: str) -> str:
    """Sign a dataclass or plain object by its canonical JSON."""
    return sign(canonical_json(obj), key)


def verify(payload: str, signature: str, key: str) -> bool:
    """Constant-time verify of a string payload's signature."""
    expected = sign(payload, key)
    return hmac.compare_digest(expected, signature)


def verify_obj(obj, signature: str, key: str) -> bool:
    """Verify a dataclass or plain object's signature."""
    return verify(canonical_json(obj), signature, key)


def is_fake_key(key: str) -> bool:
    """Demo keys must be obviously fake (NFR-3)."""
    return key.startswith("FAKE-")


__all__ = ["sign", "sign_obj", "verify", "verify_obj", "is_fake_key"]
