"""Pure-Python mirror of the OPA/Rego policies (design section 4 contracts).

The `.rego` files in catalog/policies are the source of truth and run under
`opa test` / the OPA server. This module mirrors the same decision logic in
Python so the system is testable and runnable when the `opa` binary is absent
(see docs/LIMITS.md). `opa.py` picks the OPA server/binary when available and
falls back to these functions otherwise; both honour the same contracts.

All functions FAIL CLOSED on unknown/missing input (NFR-12):
gateway -> block, tiers -> forbidden, approval -> X.
"""

from __future__ import annotations

from typing import Any


def gateway(inp: dict[str, Any]) -> dict[str, Any]:
    """package slaicc.gateway — allow only allowlisted, pinned, non-denylisted items."""
    try:
        name = inp["name"]
        kind = inp["kind"]
        digest = inp["digest"]
        pins = inp.get("pins", {})
        denylist = inp.get("denylist", [])
        allowlist = inp.get("allowlist", [])
    except Exception:
        return {"decision": "block", "reason": "input_error"}

    if digest in denylist:
        return {"decision": "block", "reason": "killswitch"}

    on_list = any(a.get("name") == name and a.get("kind") == kind for a in allowlist)
    if not on_list:
        return {"decision": "block", "reason": "not_on_allowlist"}

    if pins.get(name) != digest:
        return {"decision": "block", "reason": "version_drift"}

    return {"decision": "allow", "reason": "ok"}


def tiers(inp: dict[str, Any]) -> dict[str, Any]:
    """package slaicc.tiers — classify a change into T0..T3 or forbidden."""
    try:
        kind = inp["kind"]
        blast = inp.get("blast_radius", "")
        perms = inp.get("permissions", [])
        touches_policy = bool(inp.get("touches_policy_or_tests", False))
        topic_allowed = bool(inp.get("topic_allowed", False))
    except Exception:
        return {"tier": "forbidden", "rule_ids": ["input_error"]}

    # Anything touching policy/tests/approval rules is forbidden.
    if touches_policy:
        return {"tier": "forbidden", "rule_ids": ["policy_or_tests"]}

    # New tool, adapter/model update, or a permission increase -> T3.
    if kind in ("tool", "adapter") or inp.get("permission_increase") or (
        kind in ("mcp", "plugin", "skill", "repo") and perms
    ):
        return {"tier": "T3", "rule_ids": ["new_capability_or_permission"]}

    # Prompt edit, or a lesson/topic that is not on the allowed list -> T2.
    if kind == "prompt":
        return {"tier": "T2", "rule_ids": ["prompt_edit"]}
    if kind == "memory" and blast == "shared" and not topic_allowed:
        return {"tier": "T2", "rule_ids": ["new_topic"]}

    # Shared lesson in an allowed topic -> T1.
    if kind == "memory" and blast == "shared" and topic_allowed:
        return {"tier": "T1", "rule_ids": ["shared_allowed_topic"]}

    # Per-user memory -> T0.
    if kind == "memory" and blast == "user":
        return {"tier": "T0", "rule_ids": ["per_user_memory"]}

    # Fail closed: anything unrecognised needs human review (treat as T2).
    return {"tier": "T2", "rule_ids": ["unclassified_default"]}


def approval(inp: dict[str, Any]) -> dict[str, Any]:
    """package slaicc.approval — map verifier evidence to decision P|R|F|X."""
    try:
        has_secret = bool(inp.get("has_secret", False))
        has_hidden = bool(inp.get("has_hidden_instruction", False))
        trap_hit = bool(inp.get("trap_hit", False))
        forbidden = bool(inp.get("forbidden", False))
        checks_all_pass = bool(inp.get("checks_all_pass", False))
        cap_delta_empty = bool(inp.get("capability_delta_empty", False))
        new_scope = bool(inp.get("new_scope", False))
        new_tool = bool(inp.get("new_tool", False))
        egress_added = bool(inp.get("egress_added", False))
        new_agent = bool(inp.get("new_agent", False))
        identity_widens = bool(inp.get("identity_widens_scope", False))
        new_publisher = bool(inp.get("new_publisher", False))
        version_bump = inp.get("version_bump", "")
        data_classes = inp.get("data_classes") or []
        scan_warning = bool(inp.get("scan_warning", False))
        sensitive = any(d in ("personal", "health", "claims") for d in data_classes)
    except Exception:
        return {"decision": "X", "reasons": ["input_error"]}

    # X: refused.
    if has_secret or has_hidden or trap_hit or forbidden:
        reasons = [
            r
            for r, c in (
                ("secret", has_secret),
                ("hidden_instruction", has_hidden),
                ("trap_hit", trap_hit),
                ("forbidden", forbidden),
            )
            if c
        ]
        return {"decision": "X", "reasons": reasons}

    # F: four-eyes (a new permission/scope/tool/egress, a new agent, scope-widening
    # identity change, or a touch of personal/health/claims data).
    if new_scope or new_tool or egress_added or new_agent or identity_widens or sensitive:
        reasons = [
            r
            for r, c in (
                ("new_scope", new_scope),
                ("new_tool", new_tool),
                ("egress_added", egress_added),
                ("new_agent", new_agent),
                ("identity_widens_scope", identity_widens),
                ("sensitive_data", sensitive),
            )
            if c
        ]
        return {"decision": "F", "reasons": reasons}

    # R: one reviewer (new publisher, a minor/major bump with no new capability,
    # or a non-blocking scan warning).
    if new_publisher or version_bump in ("minor", "major") or scan_warning:
        reasons = [
            r
            for r, c in (
                ("new_publisher", new_publisher),
                (f"version_bump_{version_bump}", version_bump in ("minor", "major")),
                ("scan_warning", scan_warning),
            )
            if c
        ]
        return {"decision": "R", "reasons": reasons}

    # P: auto-pass ONLY when the observed capability delta is empty AND all checks
    # pass. A patch version string alone never grants P (fail closed otherwise).
    if cap_delta_empty and checks_all_pass:
        return {"decision": "P", "reasons": ["empty_delta_all_checks_pass"]}

    return {"decision": "R", "reasons": ["default_review"]}


POLICIES = {
    "slaicc.gateway": gateway,
    "slaicc.tiers": tiers,
    "slaicc.approval": approval,
}


__all__ = ["gateway", "tiers", "approval", "POLICIES"]
