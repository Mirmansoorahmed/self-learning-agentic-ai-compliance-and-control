"""Tier classification of a (verified) change event."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..config import Config, load_config
from ..ledger import Ledger
from ..models import ChangeEvent
from ..opa import OpaError, evaluate
from .events import verify_event

# Topics an L2 shared lesson may cover without escalating to T2.
ALLOWED_TOPICS = {"storm_claims", "water_claims", "glass_claims", "general_service"}


@dataclass
class ClassifyResult:
    tier: str  # T0|T1|T2|T3|forbidden
    rule_ids: list[str] = field(default_factory=list)
    verified: bool = True
    reasons: list[str] = field(default_factory=list)


def _tier_input(event: ChangeEvent, topic: str | None, touches_policy: bool) -> dict:
    # Map the event kind (L1..L6 / supply-chain) to the policy's coarse kind.
    kind_map = {
        "L1": "memory",
        "L2": "memory",
        "L3": "index",
        "L4": "prompt",
        "L5": "adapter",
        "L6": "tool",
    }
    coarse = kind_map.get(event.kind, event.kind)
    topic_allowed = (topic in ALLOWED_TOPICS) if topic is not None else False
    return {
        "kind": coarse,
        "blast_radius": event.blast_radius,
        "permissions": list(event.permissions),
        "touches_policy_or_tests": touches_policy,
        "topic_allowed": topic_allowed,
        "permission_increase": bool(event.permissions) and coarse in ("prompt", "memory"),
    }


def classify(
    event: ChangeEvent,
    key: str,
    cfg: Config | None = None,
    ledger: Ledger | None = None,
    topic: str | None = None,
    touches_policy: bool = False,
) -> ClassifyResult:
    """Verify the event signature, then classify via the tier policy."""
    cfg = cfg or load_config()

    if not verify_event(event, key):
        if ledger is not None:
            ledger.append_payload(
                event.agent_id or "svc:classifier",
                "classify_refused",
                {"event_id": event.event_id, "reason": "signature_invalid"},
            )
        return ClassifyResult(
            tier="forbidden", rule_ids=["signature_invalid"], verified=False,
            reasons=["signature verification failed"],
        )

    inp = _tier_input(event, topic, touches_policy)
    try:
        out = evaluate("slaicc.tiers", inp, cfg)
        tier = out.get("tier", "forbidden")
        rule_ids = out.get("rule_ids", [])
    except OpaError as exc:  # fail closed: do not auto-promote on unknown
        tier, rule_ids = "T2", [f"opa_error_fail_closed:{exc}"]

    if ledger is not None:
        ledger.append_payload(
            event.agent_id or "svc:classifier",
            "classification",
            {"event_id": event.event_id, "tier": tier, "rule_ids": rule_ids},
        )
    return ClassifyResult(tier=tier, rule_ids=rule_ids, verified=True)


__all__ = ["classify", "ClassifyResult", "ALLOWED_TOPICS"]
