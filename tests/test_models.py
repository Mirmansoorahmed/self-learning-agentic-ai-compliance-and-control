"""Tests for slaicc.models: canonical JSON, digests, round-trip (task 0.2)."""

from slaicc.models import (
    AuditPlan,
    ChangeEvent,
    ChangeRequest,
    Decision,
    LedgerRecord,
    canonical_json,
    digest_of,
    sha256_hex,
)


def test_canonical_json_is_order_stable():
    a = {"b": 1, "a": 2, "c": [3, 2, 1]}
    b = {"c": [3, 2, 1], "a": 2, "b": 1}
    assert canonical_json(a) == canonical_json(b)


def test_digest_stable_for_stable_input():
    cr = ChangeRequest(cr_id="cr1", kind="mcp", name="doc-ocr", version="1.0.0", digest="abc")
    assert cr.content_hash() == cr.content_hash()
    assert cr.content_hash() == digest_of(cr)
    assert len(cr.content_hash()) == 64


def test_digest_changes_with_content():
    cr1 = ChangeRequest(cr_id="cr1", kind="mcp", name="a", version="1.0.0", digest="x")
    cr2 = ChangeRequest(cr_id="cr1", kind="mcp", name="b", version="1.0.0", digest="x")
    assert cr1.content_hash() != cr2.content_hash()


def test_round_trip_serialise_deserialise():
    ev = ChangeEvent(
        event_id="e1",
        agent_id="agent:vela",
        kind="L4",
        change_type="update",
        target="prompt/triage",
        content_digest="deadbeef",
        permissions=["read:claims"],
        provenance={"session_id": "s1", "identity": "agent:vela"},
        timestamp="2026-11-28T00:00:00Z",
    )
    restored = ChangeEvent.from_dict(ev.to_dict())
    assert restored == ev


def test_from_dict_ignores_unknown_fields():
    data = {"cr_id": "c", "kind": "repo", "name": "n", "version": "1", "digest": "d", "extra": "x"}
    cr = ChangeRequest.from_dict(data)
    assert cr.cr_id == "c"
    assert not hasattr(cr, "extra")


def test_dedupe_key_helper():
    k1 = ChangeRequest.make_dedupe_key("mcp", "doc-ocr", "1.0.0", "sha256:abc")
    k2 = ChangeRequest.make_dedupe_key("mcp", "doc-ocr", "1.0.0", "sha256:abc")
    k3 = ChangeRequest.make_dedupe_key("mcp", "doc-ocr", "1.0.1", "sha256:abc")
    assert k1 == k2 != k3


def test_ledger_record_hash_is_deterministic():
    h1 = LedgerRecord.compute_hash(1, "0" * 64, "t", "svc:a", "block", "pd")
    h2 = LedgerRecord.compute_hash(1, "0" * 64, "t", "svc:a", "block", "pd")
    assert h1 == h2 == sha256_hex(f"1{'0' * 64}tsvc:ablockpd")


def test_fail_closed_defaults():
    # NFR-12: defaults must not be permissive.
    assert Decision(cr_id="c").decision == "X"
    assert AuditPlan(plan_id="p", candidate_class="good").alpha == 0.05
