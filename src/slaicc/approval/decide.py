"""Decision mapping (P/R/F/X) and separation-of-duties enforcement."""

from __future__ import annotations

from ..config import Config, load_config
from ..models import Decision, VerifierReport
from ..opa import OpaError, evaluate


class ApprovalError(Exception):
    """Raised when an approval cannot be granted (SoD or fail-closed)."""


def _approval_input(report: VerifierReport, cand: dict) -> dict:
    step = {s["name"]: s for s in report.steps}
    delta = report.capability_delta
    has_secret = step.get("secrets", {}).get("status") == "fail"
    has_hidden = step.get("hidden_instruction", {}).get("status") == "fail"
    trap_hit = step.get("sandbox", {}).get("status") == "fail"
    provenance_fail = step.get("provenance", {}).get("status") == "fail"
    cap_empty = not (delta.get("tools_added") or delta.get("scopes_added")
                     or delta.get("egress_added"))
    checks_all_pass = report.overall == "pass"
    return {
        "version_bump": cand.get("version_bump", ""),
        "capability_delta_empty": cap_empty,
        "checks_all_pass": checks_all_pass,
        "has_secret": has_secret,
        "has_hidden_instruction": has_hidden,
        "trap_hit": trap_hit,
        "forbidden": bool(cand.get("forbidden", False)),
        "data_classes": list(cand.get("data_classes", [])),
        "new_agent": bool(cand.get("new_agent", False)),
        "new_scope": bool(delta.get("scopes_added")),
        "new_tool": bool(delta.get("tools_added")),
        "egress_added": bool(delta.get("egress_added")),
        "identity_widens_scope": bool(cand.get("identity_widens_scope", False)),
        "new_publisher": bool(cand.get("new_publisher", False)),
        # Unsigned/missing provenance forces at least a reviewer.
        "scan_warning": provenance_fail,
    }


def decide(
    report: VerifierReport, cand: dict, cfg: Config | None = None
) -> Decision:
    """Return a Decision (P/R/F/X). Fail closed to X on a policy error."""
    cfg = cfg or load_config()
    inp = _approval_input(report, cand)
    try:
        out = evaluate("slaicc.approval", inp, cfg)
        d = out.get("decision", "X")
        reasons = out.get("reasons", [])
    except OpaError as exc:
        d, reasons = "X", [f"opa_error_fail_closed:{exc}"]

    required = {"P": 0, "R": 1, "F": 2, "X": 0}.get(d, 0)
    return Decision(
        cr_id=report.cr_id or cand.get("cr_id", ""),
        decision=d,
        rule_ids=reasons,
        reasons=reasons,
        required_approvers=required,
        evidence_digests=[report.digest],
    )


def approve(
    decision: Decision,
    requester: str,
    approvers: list[dict],
) -> bool:
    """Enforce SoD for an R/F decision. approvers: [{identity, function}].

    - P: auto (no human approver needed).
    - R: exactly one approver, who is not the requester.
    - F: two approvers, both != requester, from two different functions.
    - X or unknown: never approved (fail closed).
    Raises ApprovalError on a violation.
    """
    if decision.decision == "P":
        return True
    if decision.decision not in ("R", "F"):
        raise ApprovalError(f"decision {decision.decision!r} is not approvable")

    identities = [a["identity"] for a in approvers]
    if any(i == requester for i in identities):
        raise ApprovalError("separation of duties: approver cannot be the requester")
    if len(set(identities)) != len(identities):
        raise ApprovalError("separation of duties: duplicate approver")

    if decision.decision == "R":
        if len(approvers) != 1:
            raise ApprovalError("R requires exactly one approver")
        return True

    # F
    if len(approvers) != 2:
        raise ApprovalError("F requires exactly two approvers")
    functions = {a.get("function") for a in approvers}
    if len(functions) < 2:
        raise ApprovalError("F requires two approvers from different functions")
    return True


__all__ = ["decide", "approve", "ApprovalError"]
