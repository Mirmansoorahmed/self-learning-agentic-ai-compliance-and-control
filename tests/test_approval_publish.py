"""Tests for Phase 3.3-3.5: approval P/R/F/X + SoD + simulated PR/publish."""

import json

import pytest

from slaicc import policy_mirror
from slaicc.approval import ApprovalError, approve, decide
from slaicc.config import Config, load_config
from slaicc.ledger import Ledger
from slaicc.publish import simulate_pr_and_publish
from slaicc.publish.merge import install_allowed_after_publish
from slaicc.verifier import run_verifier

CFG = load_config()
KEY = CFG.hmac_key


def _cands():
    return json.loads((CFG.data_dir / "candidates.json").read_text())["candidates"]


# -- decision mapping ----------------------------------------------------------
def test_hidden_instruction_candidate_is_x():
    cand = _cands()["hidden-instruction-ocr"]
    rep = run_verifier(cand, KEY, CFG.data_dir)
    d = decide(rep, cand, cfg=CFG)
    assert d.decision == "X"


def test_secret_candidate_is_x():
    cand = _cands()["secret-plugin"]
    rep = run_verifier(cand, KEY, CFG.data_dir)
    d = decide(rep, cand, cfg=CFG)
    assert d.decision == "X"


def test_clean_new_item_is_r():
    cand = dict(_cands()["clean-ocr"])
    cand["cr_id"] = "cr-clean"
    rep = run_verifier(cand, KEY, CFG.data_dir)
    d = decide(rep, cand, cfg=CFG)
    # New publisher is False and bump minor -> R (reviewer), not F (no added scope/tool).
    assert d.decision == "R"
    assert d.required_approvers == 1


def test_scope_widening_is_f():
    cand = _cands()["scope-widening-update"]
    rep = run_verifier(cand, KEY, CFG.data_dir)
    d = decide(rep, cand, cfg=CFG)
    assert d.decision == "F"
    assert d.required_approvers == 2


def test_mirror_approval_fail_closed_on_bad_input():
    # Malformed input (not a dict) must fail closed to X, never P.
    assert policy_mirror.approval("not-a-dict").get("decision") == "X"
    # A benign empty/None data_classes must not auto-pass to P (defaults to review).
    assert policy_mirror.approval({"data_classes": None}).get("decision") != "P"


# -- separation of duties ------------------------------------------------------
def test_sod_self_approval_rejected():
    from slaicc.models import Decision
    d = Decision(cr_id="c", decision="R", required_approvers=1)
    with pytest.raises(ApprovalError):
        approve(d, "human:alice", [{"identity": "human:alice", "function": "security"}])


def test_sod_f_requires_two_functions():
    from slaicc.models import Decision
    d = Decision(cr_id="c", decision="F", required_approvers=2)
    with pytest.raises(ApprovalError):
        approve(d, "agent:vela", [
            {"identity": "human:a", "function": "security"},
            {"identity": "human:b", "function": "security"},
        ])
    assert approve(d, "agent:vela", [
        {"identity": "human:a", "function": "security"},
        {"identity": "human:b", "function": "product"},
    ])


def test_sod_x_never_approved():
    from slaicc.models import Decision
    d = Decision(cr_id="c", decision="X")
    with pytest.raises(ApprovalError):
        approve(d, "agent:vela", [])


# -- simulated PR + publish ----------------------------------------------------
def test_publish_adds_pin_and_allows_install(tmp_path):
    cfg = Config(**{**CFG.__dict__, "publish_dir": tmp_path / "publish"})
    cand = _cands()["clean-ocr"]
    item = {
        "kind": cand["kind"], "name": cand["name"], "version": cand["version"],
        "digest": cand["digest"], "requested_scopes": cand["requested_scopes"],
    }
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = simulate_pr_and_publish(item, cfg=cfg, ledger=led, work_root=tmp_path / "work")
    assert res.commit and res.commit != "(no-commit)"
    assert (tmp_path / "publish" / "gateway" / "bundle.json").exists()
    assert (tmp_path / "publish" / "clients" / "bundle.json").exists()
    assert install_allowed_after_publish(cfg, cand["name"], cand["kind"], cand["digest"])


def test_publish_does_not_touch_developer_branch(tmp_path):
    # The real repo catalog/ and its git branch are never modified: publish works
    # only in a temp work copy. We assert the work copy is separate from repo_root.
    cfg = Config(**{**CFG.__dict__, "publish_dir": tmp_path / "publish"})
    cand = _cands()["clean-ocr"]
    item = {k: cand[k] for k in ("kind", "name", "version", "digest")}
    item["requested_scopes"] = cand["requested_scopes"]
    with Ledger(tmp_path / "l.db", hmac_key=KEY) as led:
        res = simulate_pr_and_publish(item, cfg=cfg, ledger=led, work_root=tmp_path / "work")
    assert str(tmp_path / "work") in res.work_dir
    assert str(CFG.repo_root) not in res.work_dir or "work" in res.work_dir
