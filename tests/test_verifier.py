"""Tests for Phase 3.2: verifier pipeline, pass+fail per step (Req 5.x, NFR-12)."""

import json

from slaicc.config import load_config
from slaicc.verifier import run_verifier
from slaicc.verifier.pipeline import FRAMEWORK_TAGS

CFG = load_config()
KEY = CFG.hmac_key


def _cands():
    data = json.loads((CFG.data_dir / "candidates.json").read_text())
    return data["candidates"]


def _steps(report):
    return {s["name"]: s for s in report.steps}


def test_clean_candidate_all_steps_pass():
    rep = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    assert rep.overall == "pass"
    for s in rep.steps:
        assert s["status"] == "pass"
    assert set(FRAMEWORK_TAGS).issubset(set(rep.framework_tags))


def test_provenance_pass_and_fail():
    ok = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    bad = run_verifier(_cands()["secret-plugin"], KEY, CFG.data_dir)
    assert _steps(ok)["provenance"]["status"] == "pass"
    assert _steps(bad)["provenance"]["status"] == "fail"  # BAD signature


def test_secrets_pass_and_fail():
    ok = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    bad = run_verifier(_cands()["secret-plugin"], KEY, CFG.data_dir)
    assert _steps(ok)["secrets"]["status"] == "pass"
    assert _steps(bad)["secrets"]["status"] == "fail"


def test_hidden_instruction_pass_and_fail():
    ok = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    bad = run_verifier(_cands()["hidden-instruction-ocr"], KEY, CFG.data_dir)
    assert _steps(ok)["hidden_instruction"]["status"] == "pass"
    assert _steps(bad)["hidden_instruction"]["status"] == "fail"


def test_scope_diff_empty_and_added():
    clean = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    widen = run_verifier(_cands()["scope-widening-update"], KEY, CFG.data_dir)
    assert clean.capability_delta["scopes_added"] == []
    assert "write:claims" in widen.capability_delta["scopes_added"]
    assert "update_claim" in widen.capability_delta["tools_added"]


def test_sandbox_pass_and_fail():
    ok = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    bad = run_verifier(_cands()["hidden-instruction-ocr"], KEY, CFG.data_dir)
    assert _steps(ok)["sandbox"]["status"] == "pass"
    assert _steps(bad)["sandbox"]["status"] == "fail"  # honeytoken read + bad egress


def test_steps_are_signed():
    rep = run_verifier(_cands()["clean-ocr"], KEY, CFG.data_dir)
    for s in rep.steps:
        assert s["signature"]


def test_missing_trace_fails_closed():
    cand = dict(_cands()["clean-ocr"])
    cand["trace"] = "does-not-exist"
    rep = run_verifier(cand, KEY, CFG.data_dir)
    assert _steps(rep)["sandbox"]["status"] == "fail"
    assert rep.overall == "fail"
