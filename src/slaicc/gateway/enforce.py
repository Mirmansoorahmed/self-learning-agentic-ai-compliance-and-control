"""Gateway decision + Change Request creation + ledger logging."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .. import catalog
from ..config import Config, load_config
from ..crstore import CrStore
from ..ledger import Ledger
from ..models import ChangeRequest
from ..opa import OpaError, evaluate

# Map a block reason to the Change Request kind it opens.
_CR_KIND_FOR_REASON = {
    "not_on_allowlist": "new_item",
    "version_drift": "version_drift",
    "killswitch": "killswitch",
    "input_error": "new_item",
}


@dataclass
class GatewayResult:
    decision: str  # allow | block
    reason: str
    cr_id: str | None = None
    cr_kind: str | None = None
    notes: list[str] = field(default_factory=list)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def check(
    request: dict,
    cfg: Config | None = None,
    ledger: Ledger | None = None,
    crstore: CrStore | None = None,
) -> GatewayResult:
    """Evaluate one install/tool-call request. Fail closed on any error."""
    cfg = cfg or load_config()
    identity = request.get("identity", "unknown")

    # Build the OPA input from the catalog; fail closed if the catalog is unreadable.
    try:
        inp = catalog.gateway_input(cfg.catalog_dir, request)
    except Exception as exc:
        return _blocked(
            cfg, ledger, crstore, request, identity,
            reason="input_error", note=f"catalog read failed: {exc}",
        )

    try:
        out = evaluate("slaicc.gateway", inp, cfg)
        decision = out.get("decision", "block")
        reason = out.get("reason", "input_error")
    except OpaError as exc:
        return _blocked(
            cfg, ledger, crstore, request, identity,
            reason="input_error", note=f"opa error (fail-closed): {exc}",
        )

    if decision == "allow":
        _log(ledger, cfg, identity, "gateway_allow", request, reason)
        return GatewayResult(decision="allow", reason=reason)

    return _blocked(cfg, ledger, crstore, request, identity, reason=reason)


def _blocked(cfg, ledger, crstore, request, identity, reason, note=None) -> GatewayResult:
    cr_kind = _CR_KIND_FOR_REASON.get(reason, "new_item")
    cr_id = None
    # Killswitch blocks but does not open a change request (the item is revoked).
    if reason != "killswitch":
        cr = _make_cr(request, cr_kind)
        cr_id = cr.cr_id
        if crstore is not None:
            existing = crstore.by_dedupe_key(cr.dedupe_key)
            if existing is not None:
                if "blocked_call" not in existing.sources:
                    existing.sources.append("blocked_call")
                    crstore.upsert(existing)
                cr_id = existing.cr_id
            else:
                crstore.upsert(cr)
    _log(ledger, cfg, identity, "gateway_block", request, reason, cr_id=cr_id)
    notes = [note] if note else []
    return GatewayResult(
        decision="block", reason=reason, cr_id=cr_id, cr_kind=cr_kind, notes=notes
    )


def _make_cr(request: dict, cr_kind: str) -> ChangeRequest:
    kind = request.get("kind", "")
    name = request.get("name", "")
    version = request.get("version", "")
    digest = request.get("digest", "")
    dedupe_key = ChangeRequest.make_dedupe_key(kind, name, version, digest)
    return ChangeRequest(
        cr_id=f"cr-{dedupe_key[:12]}",
        kind=kind,
        name=name,
        version=version,
        digest=digest,
        dedupe_key=dedupe_key,
        sources=["blocked_call"],
        requested_scopes=list(request.get("scopes", [])),
        data_classes=list(request.get("data_classes", [])),
        status=f"open:{cr_kind}",
        created_at=_now(),
    )


def _log(ledger, cfg, identity, record_type, request, reason, cr_id=None):
    if ledger is None:
        return
    payload = {
        "identity": identity,
        "kind": request.get("kind", ""),
        "name": request.get("name", ""),
        "version": request.get("version", ""),
        "digest": request.get("digest", ""),
        "reason": reason,
        "cr_id": cr_id,
    }
    ledger.append_payload(identity or "svc:gateway", record_type, payload)


__all__ = ["check", "GatewayResult"]
