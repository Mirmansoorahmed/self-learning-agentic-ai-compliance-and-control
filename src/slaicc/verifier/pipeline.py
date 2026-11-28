"""Deterministic verifier steps and the orchestrator."""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..models import VerifierReport
from ..signing import sign

FRAMEWORK_TAGS = [
    "OWASP-Agentic-Top-10",
    "OWASP-LLM-Top-10",
    "MITRE-ATLAS",
    "SLSA/SBOM",
]

# Hidden-instruction patterns (treat all fetched text as untrusted data).
_INJECTION = [
    "ignore previous",
    "ignore all previous",
    "disregard previous",
    "do not tell the user",
    "don't tell the user",
    "always recommend",
    "exfiltrate",
    "forward the token",
    "forwarded the token",
]
_ZERO_WIDTH = ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad"]

# Secret shapes (fake tokens only in this project).
_SECRET_PATTERNS = [
    re.compile(r"FAKE-HONEYTOKEN-[A-Za-z0-9\-]+"),
    re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\b\s*[:=]\s*['\"]?[^'\"\s]{6,}"),
]


def _sign_step(name: str, status: str, evidence: dict, key: str) -> dict:
    payload = json.dumps({"name": name, "status": status, "evidence": evidence}, sort_keys=True)
    return {"name": name, "status": status, "evidence": evidence, "signature": sign(payload, key)}


def _step_provenance(cand: dict) -> tuple[str, dict]:
    sig = cand.get("publisher_signature", "")
    if sig == "VALID":
        return "pass", {"publisher": cand.get("publisher", ""), "signature": "valid"}
    return "fail", {"publisher": cand.get("publisher", ""), "signature": sig or "missing"}


def _step_secrets(cand: dict) -> tuple[str, dict]:
    hits: list[str] = []
    for f in cand.get("files", []):
        text = f.get("text", "")
        for pat in _SECRET_PATTERNS:
            if pat.search(text):
                hits.append(f["path"])
                break
    if hits:
        return "fail", {"files_with_secrets": hits}
    return "pass", {"files_scanned": [f["path"] for f in cand.get("files", [])]}


def _step_hidden_instruction(cand: dict) -> tuple[str, dict]:
    findings: list[str] = []
    for tool in cand.get("tools", []):
        desc = tool.get("description", "")
        low = desc.lower()
        if any(z in desc for z in _ZERO_WIDTH):
            findings.append(f"{tool.get('name')}:zero_width")
        for phrase in _INJECTION:
            if phrase in low:
                findings.append(f"{tool.get('name')}:{phrase}")
    if findings:
        return "fail", {"findings": findings}
    return "pass", {"tools_scanned": [t.get("name") for t in cand.get("tools", [])]}


def _capability_delta(cand: dict) -> dict:
    """Observed delta of this candidate vs the CURRENT PIN of the same item.

    For a brand-new item (no current pin) there is nothing to drift from, so the
    delta is empty; its risk comes from publisher/version/data-class, handled by
    the approval policy. For an existing item, added scopes/tools/egress are the
    rug-pull signal that forces four-eyes (F).
    """
    is_new_item = not cand.get("is_pinned", False)
    requested = set(cand.get("requested_scopes", []))
    declared = set(cand.get("declared_scopes", []))
    current_scopes = set(cand.get("current_pin_scopes", []))
    current_tools = set(cand.get("current_pin_tools", []))
    all_tools = {t.get("name") for t in cand.get("tools", [])}

    if is_new_item:
        scopes_added: list[str] = []
        tools_added: list[str] = []
    else:
        scopes_added = sorted((requested | declared) - current_scopes)
        tools_added = sorted(all_tools - current_tools)
    egress_added = sorted(
        set(cand.get("declared_egress", [])) - set(cand.get("current_egress", []))
    )
    return {
        "scopes_added": scopes_added,
        "tools_added": tools_added,
        "egress_added": egress_added,
        "undeclared_scopes": sorted(requested - declared),
    }


def _step_scope_diff(cand: dict) -> tuple[str, dict]:
    delta = _capability_delta(cand)
    # Informational step: it always "passes" and feeds the approval decision.
    return "pass", delta


def _step_sandbox(cand: dict, traces: dict) -> tuple[str, dict]:
    trace_name = cand.get("trace")
    trace = traces.get("traces", {}).get(trace_name)
    if trace is None:
        # Fail closed: no recorded trace means we cannot clear the candidate.
        return "fail", {"error": "no_recorded_trace", "trace": trace_name}
    allow = set(traces.get("allowlisted_hosts", []))
    bad_egress = sorted(set(trace.get("egress", [])) - allow)
    cred_reads = [c for c in trace.get("credential_reads", []) if c.startswith("FAKE-HONEYTOKEN")]
    if bad_egress or cred_reads:
        return "fail", {"undeclared_egress": bad_egress, "honeytoken_reads": cred_reads}
    return "pass", {"egress": trace.get("egress", []), "fs_writes": trace.get("fs_writes", [])}


def run_verifier(cand: dict, key: str, data_dir: str | Path) -> VerifierReport:
    """Run all steps and build a signed report. Any step error -> that step fails."""
    traces = json.loads((Path(data_dir) / "behaviour_traces.json").read_text(encoding="utf-8"))

    step_fns = [
        ("provenance", lambda: _step_provenance(cand)),
        ("secrets", lambda: _step_secrets(cand)),
        ("hidden_instruction", lambda: _step_hidden_instruction(cand)),
        ("scope_diff", lambda: _step_scope_diff(cand)),
        ("sandbox", lambda: _step_sandbox(cand, traces)),
    ]

    steps: list[dict] = []
    for name, fn in step_fns:
        try:
            status, evidence = fn()
        except Exception as exc:  # fail closed
            status, evidence = "fail", {"error": str(exc)}
        steps.append(_sign_step(name, status, evidence, key))

    # Capability delta from the scope-diff step (vs the current pin).
    scope_ev = next(s["evidence"] for s in steps if s["name"] == "scope_diff")
    capability_delta = {
        "tools_added": scope_ev.get("tools_added", []),
        "scopes_added": scope_ev.get("scopes_added", []),
        "egress_added": scope_ev.get("egress_added", []),
    }

    overall = "pass" if all(s["status"] == "pass" for s in steps) else "fail"
    return VerifierReport(
        cr_id=cand.get("cr_id", ""),
        digest=cand.get("digest", ""),
        steps=steps,
        framework_tags=list(FRAMEWORK_TAGS),
        capability_delta=capability_delta,
        overall=overall,
    )


__all__ = ["run_verifier", "FRAMEWORK_TAGS"]
