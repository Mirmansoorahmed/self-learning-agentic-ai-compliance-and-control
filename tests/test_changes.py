"""Tests for Phase 2.2/2.4: change events + tier classifier (Req 3.x)."""

from slaicc import policy_mirror
from slaicc.changes import build_event, classify, sign_event, verify_event
from slaicc.config import load_config
from slaicc.ledger import Ledger

CFG = load_config()
KEY = CFG.hmac_key


def _event(kind, blast="user", perms=None):
    return build_event(
        event_id="ev-1", agent_id="agent:vela", kind=kind, change_type="update",
        target="shared/lesson", content_digest="abc", blast_radius=blast,
        permissions=perms or [],
    )


# -- signing -------------------------------------------------------------------
def test_sign_then_verify():
    ev = sign_event(_event("L1"), KEY)
    assert verify_event(ev, KEY)


def test_tampered_event_fails_verify():
    ev = sign_event(_event("L1"), KEY)
    ev.target = "shared/other"  # tamper after signing
    assert not verify_event(ev, KEY)


def test_unsigned_event_fails_verify():
    assert not verify_event(_event("L1"), KEY)


# -- classifier (policy mirror) ------------------------------------------------
def test_classify_refuses_bad_signature(tmp_path):
    ev = _event("L4")  # unsigned
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led)
    assert res.verified is False
    assert res.tier == "forbidden"


def test_classify_per_user_memory_t0(tmp_path):
    ev = sign_event(_event("L1", blast="user"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led, topic="water_claims")
    assert res.tier == "T0"


def test_classify_shared_allowed_topic_t1(tmp_path):
    ev = sign_event(_event("L2", blast="shared"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led, topic="storm_claims")
    assert res.tier == "T1"


def test_classify_new_topic_t2(tmp_path):
    ev = sign_event(_event("L2", blast="shared"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led, topic="crypto_advice")
    assert res.tier == "T2"


def test_classify_prompt_edit_t2(tmp_path):
    ev = sign_event(_event("L4", blast="all"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led)
    assert res.tier == "T2"


def test_classify_new_tool_t3(tmp_path):
    ev = sign_event(_event("L6", blast="capability"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led)
    assert res.tier == "T3"


def test_classify_adapter_t3(tmp_path):
    ev = sign_event(_event("L5", blast="all"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led)
    assert res.tier == "T3"


def test_classify_policy_touch_forbidden(tmp_path):
    ev = sign_event(_event("L4", blast="all"), KEY)
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = classify(ev, KEY, cfg=CFG, ledger=led, touches_policy=True)
    assert res.tier == "forbidden"


def test_mirror_tiers_fail_closed_on_bad_input():
    assert policy_mirror.tiers({}).get("tier") == "forbidden"
