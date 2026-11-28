"""Tests for Phase 6: Annex IV export, demo orchestrator, report (Req 9.4, 10, 11)."""

from slaicc.audit import run_audit
from slaicc.audit.engine import draw_audit_set
from slaicc.audit.plan_io import load_plan
from slaicc.config import Config, load_config
from slaicc.demo import run_demo
from slaicc.ledger import build_annex_iv
from slaicc.report import write_report

CFG = load_config()


def _demo_cfg(tmp_path):
    return Config(**{
        **CFG.__dict__,
        "repo_root": CFG.repo_root,  # code/catalog live in the real repo
        "ledger_path": tmp_path / "demo.ledger.db",
        "publish_dir": tmp_path / "publish",
    })


# -- Annex IV export -----------------------------------------------------------
def test_annex_iv_has_all_required_fields():
    plan = load_plan(CFG.catalog_dir / "plans" / "water-fasttrack.yaml")
    aset = draw_audit_set(plan.n, plan.n)
    result = run_audit("good", plan, audit_set=aset)
    rec = build_annex_iv(
        release_id="rel-1", plan=plan, result=result,
        candidate_digest="sha256:cand", evaluator_digest="sha256:eval",
    )
    d = rec.to_dict()
    for field_name in (
        "plan_id", "plan_hash", "evaluator_digest", "audit_set", "metrics",
        "protected_table", "fairness_slices", "thresholds", "sealed_report_ref",
        "read_log", "signatures", "change_plan_ref", "canary_stop_rule",
        "candidate_digest", "authority_to_stop", "compensating_actions", "outcome",
    ):
        assert field_name in d, field_name
    assert d["thresholds"]["fixed_before_draw"] is True
    assert d["audit_set"]["set_hash"]


def test_annex_iv_stores_no_raw_transcripts():
    plan = load_plan(CFG.catalog_dir / "plans" / "water-fasttrack.yaml")
    aset = draw_audit_set(plan.n, plan.n)
    result = run_audit("good", plan, audit_set=aset)
    rec = build_annex_iv("rel-1", plan, result, "sha256:cand", "sha256:eval")
    blob = rec.to_json()
    assert "policyholder" not in blob  # only ids/digests, not claim content


# -- demo orchestrator ---------------------------------------------------------
def test_demo_runs_and_all_checks_pass(tmp_path):
    out = run_demo(cfg=_demo_cfg(tmp_path))
    bad = [k for k, v in out.checks.items() if isinstance(v, bool) and not v]
    assert bad == [], f"failed checks: {bad}"
    assert out.checks["step5_audit_outcomes"] == {
        "good": "accept", "overfit": "reject", "overbroad": "reject",
        "subtle_harm": "reject", "underpowered": "inconclusive",
    }


def test_demo_is_reproducible(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    a = run_demo(cfg=_demo_cfg(tmp_path / "a"))
    b = run_demo(cfg=_demo_cfg(tmp_path / "b"))
    # Narrative lines are identical run-to-run except volatile ids/commit hashes.
    assert a.checks["step5_audit_outcomes"] == b.checks["step5_audit_outcomes"]
    assert a.checks["step7_verify_ok"] and b.checks["step7_verify_ok"]


# -- report --------------------------------------------------------------------
def test_report_generated_from_demo_ledger(tmp_path):
    cfg = _demo_cfg(tmp_path)
    run_demo(cfg=cfg)
    cfg2 = Config(**{**cfg.__dict__, "repo_root": tmp_path})
    md, html_path = write_report(cfg=cfg2)
    md_text = (tmp_path / "report.md").read_text()
    assert "evidence report" in md_text
    assert "ledger verify" in md_text.lower()
    assert (tmp_path / "report.html").exists()
