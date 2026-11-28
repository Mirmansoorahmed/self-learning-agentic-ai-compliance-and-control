"""Tests for Phase 4: governed audit (Req 7.x, NFR-12)."""

import pytest

from slaicc.audit import AuditError, run_audit, tuning_only_gate
from slaicc.audit.engine import GovernedAudit, draw_audit_set
from slaicc.audit.plan_io import load_plan
from slaicc.audit.stats import clopper_pearson_lower
from slaicc.audit.world import CANDIDATES, generate_claims
from slaicc.config import load_config
from slaicc.ledger import Ledger

CFG = load_config()
PLAN = load_config().catalog_dir / "plans" / "water-fasttrack.yaml"
UNDER = load_config().catalog_dir / "plans" / "underpowered.yaml"


# -- world ---------------------------------------------------------------------
def test_world_is_reproducible():
    a = generate_claims(50, seed=7)
    b = generate_claims(50, seed=7)
    assert [c.claim_id for c in a] == [c.claim_id for c in b]
    assert [c.amount for c in a] == [c.amount for c in b]


def test_stats_matches_known_values():
    assert abs(clopper_pearson_lower(8, 10, 0.05) - 0.4931) < 0.01
    assert clopper_pearson_lower(0, 10, 0.05) == 0.0


# -- three outcomes ------------------------------------------------------------
def test_good_accepted():
    plan = load_plan(PLAN)
    aset = draw_audit_set(plan.n, plan.n)
    assert run_audit("good", plan, audit_set=aset).outcome == "accept"


def test_bad_candidates_rejected():
    plan = load_plan(PLAN)
    for cand in ("overfit", "overbroad", "subtle_harm"):
        aset = draw_audit_set(plan.n, plan.n)
        assert run_audit(cand, plan, audit_set=aset).outcome == "reject", cand


def test_underpowered_is_inconclusive():
    plan = load_plan(UNDER)
    aset = draw_audit_set(plan.n, plan.n)
    assert run_audit("good", plan, audit_set=aset).outcome == "inconclusive"


def test_tuning_only_gate_passes_the_bad_ones():
    for cand in CANDIDATES:
        assert tuning_only_gate(cand) == "accept"


# -- plan integrity ------------------------------------------------------------
def test_plan_hash_written_before_draw(tmp_path):
    plan = load_plan(PLAN)
    with Ledger(tmp_path / "l.db", hmac_key=CFG.hmac_key) as led:
        gov = GovernedAudit(plan, led)
        gov.register_plan()
        recs = led.records()
    assert recs[0].record_type == "audit_plan_registered"


def test_plan_edited_after_read_invalidates(tmp_path):
    plan = load_plan(PLAN)
    with Ledger(tmp_path / "l.db", hmac_key=CFG.hmac_key) as led:
        gov = GovernedAudit(plan, led)
        gov.register_plan()
        assert gov.plan_unchanged()
        plan.delta = 0.99  # tamper after registration
        assert not gov.plan_unchanged()


# -- single-use audit set ------------------------------------------------------
def test_second_use_refused():
    aset = draw_audit_set(10, 10)
    aset.read("svc:audit")
    with pytest.raises(AuditError):
        aset.read("svc:audit")


def test_non_audit_identity_refused():
    aset = draw_audit_set(10, 10)
    with pytest.raises(AuditError):
        aset.read("agent:vela")


def test_break_glass_marks_exposed():
    aset = draw_audit_set(10, 10)
    aset.read("human:risk", purpose="break_glass")
    assert aset.exposed is True


def test_reads_are_logged(tmp_path):
    aset = draw_audit_set(10, 10)
    with Ledger(tmp_path / "l.db", hmac_key=CFG.hmac_key) as led:
        aset.read("svc:audit", ledger=led)
        types = [r.record_type for r in led.records()]
    assert "audit_set_read" in types
    assert aset.reads


def test_lost_set_is_inconclusive_not_accept():
    plan = load_plan(PLAN)
    aset = draw_audit_set(plan.n, plan.n)
    aset.burned = True  # simulate an already-used / lost set
    r = run_audit("good", plan, audit_set=aset, reader="svc:audit")
    assert r.outcome == "inconclusive"  # fail closed, never accept
