"""Tests for Phase 5: release simulation (Req 8.x, NFR-12)."""

import json

import pytest

from slaicc.config import Config, load_config
from slaicc.ledger import Ledger
from slaicc.release import ReleaseController, ReleaseError, SoDError
from slaicc.release.controller import COMPENSATING_ACTIONS, ReleaseState

CFG = load_config()


@pytest.fixture
def rc(tmp_path):
    cfg = Config(**{**CFG.__dict__, "publish_dir": tmp_path / "publish"})
    led = Ledger(tmp_path / "l.db", hmac_key=CFG.hmac_key)
    yield ReleaseController(cfg=cfg, ledger=led), cfg
    led.close()


# -- separation of duties ------------------------------------------------------
def test_sod_valid_chain():
    ReleaseController.check_sod("agent:vela", "human:a", "svc:release", "human:b")


def test_sod_proposer_equals_promoter_rejected():
    with pytest.raises(SoDError):
        ReleaseController.check_sod("agent:vela", "human:a", "agent:vela", "human:b")


def test_sod_plan_author_is_approver_rejected():
    with pytest.raises(SoDError):
        ReleaseController.check_sod("agent:vela", "human:a", "svc:release", "human:a")


# -- shadow / canary / enforce -------------------------------------------------
def test_shadow_does_not_serve(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    st = ctrl.shadow(st)
    assert st.stage == "shadow"
    assert st.served_digest == "sha256:old"  # candidate not served in shadow


def test_canary_pass_then_enforce(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    st = ctrl.shadow(st)
    st = ctrl.canary(st, breach=False)
    assert st.stage == "canary"
    st = ctrl.enforce(st)
    assert st.stage == "enforced"
    assert st.served_digest == "sha256:cand"
    assert st.previous_digest == "sha256:old"


def test_forced_canary_breach_rolls_back(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    st = ctrl.shadow(st)
    st = ctrl.canary(st, breach=True)
    assert st.stage == "rolled_back"
    assert st.served_digest == "sha256:old"  # rolled back to previous
    assert any("compensating" in n for n in st.notes)


def test_named_authority_can_stop(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    st = ctrl.canary(st, breach=False)
    st = ctrl.stop_canary(st, by="human:risk")
    assert st.stage == "rolled_back"


def test_proposer_cannot_override_stop(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    with pytest.raises(ReleaseError):
        ctrl.stop_canary(st, by="agent:vela")


def test_restart_requires_new_approval(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    st = ctrl.canary(st, breach=True)
    assert ctrl.restart_requires_new_approval(st)


def test_enforce_before_canary_rejected(rc):
    ctrl, _cfg = rc
    st = ReleaseState(candidate_digest="sha256:cand")
    with pytest.raises(ReleaseError):
        ctrl.enforce(st)


def test_compensating_actions_listed():
    assert COMPENSATING_ACTIONS  # non-empty list surfaced on a stop


# -- kill switch ---------------------------------------------------------------
def test_kill_switch_gateway_first(rc):
    ctrl, cfg = rc
    order = ctrl.kill_switch("sha256:badcand")
    assert order[0] == "gateway"
    pins = json.loads((cfg.publish_dir / "gateway" / "pins.lock.json").read_text())
    assert "sha256:badcand" in pins["denylist"]


# -- fail closed ---------------------------------------------------------------
def test_ledger_failure_holds_release(tmp_path):
    cfg = Config(**{**CFG.__dict__, "publish_dir": tmp_path / "publish"})
    led = Ledger(tmp_path / "l.db", hmac_key=CFG.hmac_key)
    led.close()  # closed -> next write raises
    ctrl = ReleaseController(cfg=cfg, ledger=led)
    st = ReleaseState(candidate_digest="sha256:cand", served_digest="sha256:old")
    with pytest.raises(ReleaseError):
        ctrl.enforce(ctrl.canary(st))  # a write happens -> fail closed, never enforce
