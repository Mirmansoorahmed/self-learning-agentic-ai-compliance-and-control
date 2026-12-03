"""Build, sign and verify change events (HMAC with a fake demo key)."""

from __future__ import annotations

from datetime import datetime, timezone

from ..models import ChangeEvent
from ..signing import sign_obj, verify_obj


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def build_event(
    event_id: str,
    agent_id: str,
    kind: str,
    change_type: str,
    target: str,
    content_digest: str,
    blast_radius: str = "user",
    permissions: list[str] | None = None,
    provenance: dict | None = None,
    timestamp: str | None = None,
) -> ChangeEvent:
    return ChangeEvent(
        event_id=event_id,
        agent_id=agent_id,
        kind=kind,
        change_type=change_type,
        target=target,
        content_digest=content_digest,
        blast_radius=blast_radius,
        permissions=list(permissions or []),
        provenance=dict(provenance or {}),
        timestamp=timestamp or _now(),
        signature="",
    )


def _unsigned_view(event: ChangeEvent) -> dict:
    data = event.to_dict()
    data.pop("signature", None)
    return data


def sign_event(event: ChangeEvent, key: str) -> ChangeEvent:
    """Return a copy of the event with an HMAC signature over its unsigned view."""
    event.signature = sign_obj(_unsigned_view(event), key)
    return event


def verify_event(event: ChangeEvent, key: str) -> bool:
    """Verify the signature. A tampered field or signature fails."""
    if not event.signature:
        return False
    return verify_obj(_unsigned_view(event), event.signature, key)


__all__ = ["build_event", "sign_event", "verify_event"]
