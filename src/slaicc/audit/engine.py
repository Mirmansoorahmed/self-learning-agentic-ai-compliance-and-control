"""Governed-audit engine: plan, single-use set, protected caps, three outcomes."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..ledger import Ledger
from ..models import AuditPlan, AuditResult, digest_of
from .stats import clopper_pearson_lower
from .world import candidate_route, correct, generate_claims, incumbent_correct

# Seeds: training (what a candidate was built on) must be disjoint from the audit.
TRAIN_SEED = 1001
AUDIT_SEED = 2002


class AuditError(Exception):
    pass


@dataclass
class AuditSet:
    """A sealed, single-use audit partition readable only by svc:audit."""

    set_id: str
    target_claims: list
    other_claims: list
    set_hash: str
    _sealed: bool = True
    exposed: bool = False
    burned: bool = False
    reads: list[dict] = field(default_factory=list)

    def read(self, identity: str, purpose: str = "audit", ledger: Ledger | None = None):
        """Read the items. Only svc:audit may do a normal read; second use refused."""
        if identity != "svc:audit":
            # A validator/break-glass read is allowed but marks the set exposed.
            if purpose == "break_glass":
                self.exposed = True
                self._log(identity, "break_glass_read", ledger)
                return self.target_claims, self.other_claims
            raise AuditError(f"identity {identity!r} may not read audit items")
        if self.burned:
            raise AuditError("audit set already used (burned); second use refused")
        self.burned = True
        self._log(identity, "audit_read", ledger)
        return self.target_claims, self.other_claims

    def _log(self, identity, kind, ledger):
        entry = {"identity": identity, "kind": kind, "set_id": self.set_id}
        self.reads.append(entry)
        if ledger is not None:
            ledger.append_payload("svc:audit", "audit_set_read", entry)


def draw_audit_set(n_target: int, n_other: int, seed: int = AUDIT_SEED) -> AuditSet:
    """Seeded deterministic draw of a fresh audit partition, then seal + hash."""
    claims = generate_claims(n_target * 6 + n_other, seed, id_start=1_000_000)
    target = [c for c in claims if c.is_target()][:n_target]
    other = [c for c in claims if not c.is_target()][:n_other]
    payload = {
        "target": [c.claim_id for c in target],
        "other": [c.claim_id for c in other],
    }
    set_hash = digest_of(payload)
    return AuditSet(
        set_id=f"audit-{set_hash[:12]}",
        target_claims=target,
        other_claims=other,
        set_hash=set_hash,
    )


@dataclass
class GovernedAudit:
    plan: AuditPlan
    ledger: Ledger | None = None

    def register_plan(self) -> str:
        """Write the plan hash to the ledger BEFORE any audit set is drawn."""
        plan_hash = self.plan.content_hash()
        if self.ledger is not None:
            self.ledger.append_payload(
                "svc:audit", "audit_plan_registered",
                {"plan_id": self.plan.plan_id, "plan_hash": plan_hash},
            )
        self._plan_hash = plan_hash
        return plan_hash

    def plan_unchanged(self) -> bool:
        """Plan is invalid if its content hash changed after registration."""
        return getattr(self, "_plan_hash", None) == self.plan.content_hash()


def _trained_ids(n: int = 40) -> set[int]:
    train = generate_claims(n * 6, TRAIN_SEED, id_start=0)
    return {c.claim_id for c in train if c.is_target()}


def run_audit(
    candidate: str,
    plan: AuditPlan,
    audit_set: AuditSet | None = None,
    ledger: Ledger | None = None,
    reader: str = "svc:audit",
) -> AuditResult:
    """Run the governed audit for one candidate. Fail closed to inconclusive."""
    gov = GovernedAudit(plan, ledger)
    plan_hash = gov.register_plan()

    if audit_set is None:
        audit_set = draw_audit_set(plan.n, plan.n, seed=AUDIT_SEED)
    # Commit the set hash to the ledger before the candidate runs.
    if ledger is not None:
        ledger.append_payload(
            "svc:audit", "audit_set_sealed",
            {"set_id": audit_set.set_id, "set_hash": audit_set.set_hash, "n": plan.n},
        )

    # Plan-before-read integrity check (fail closed).
    if not gov.plan_unchanged():
        return _inconclusive(plan, plan_hash, audit_set, reason="plan_changed_after_read")

    try:
        target, other = audit_set.read(reader, purpose="audit", ledger=ledger)
    except AuditError:
        return _inconclusive(plan, plan_hash, audit_set, reason="audit_set_unreadable")

    trained = _trained_ids()

    # Hard-fail classes: any occurrence of a forbidden outcome -> reject.
    hard_fail_hits = 0
    for c in list(target) + list(other):
        route = candidate_route(candidate, c, trained)
        if _is_hard_fail(route, c):
            hard_fail_hits += 1
    if hard_fail_hits > 0:
        return _result(plan, plan_hash, audit_set, "reject", 0.0, [], hard_fail_hits)

    # Primary objective: paired improvement on the target slice. A "success" is a
    # claim the candidate routes correctly that the incumbent got wrong (a win),
    # scored against no-regression. We bound the fraction of target claims the
    # candidate gets right and require the lower bound to clear delta over the
    # incumbent's rate.
    n_t = max(1, len(target))
    improvement_successes = sum(
        1 for c in target if correct(candidate, c, trained) and not incumbent_correct(c)
    )
    point_improvement = improvement_successes / n_t
    lower = clopper_pearson_lower(improvement_successes, n_t, plan.alpha)
    primary_ok = lower >= plan.delta

    # Protected capabilities: the candidate must not get WORSE than the fixed
    # reference (here, the incumbent) on non-target claims, within epsilon.
    protected_table, protected_ok = _protected_check(candidate, other, trained, plan)

    # Decision precedence (hard-fail already handled above):
    #   reject   = protected breach, OR no real improvement on the fresh sample
    #              (point estimate below delta -> e.g. an overfit candidate).
    #   accept   = lower bound clears delta AND protected caps pass.
    #   inconclusive = positive but under-powered (point >= delta, bound < delta).
    if not protected_ok:
        return _result(plan, plan_hash, audit_set, "reject", lower, protected_table, 0)
    if point_improvement < plan.delta:
        return _result(plan, plan_hash, audit_set, "reject", lower, protected_table, 0)
    if primary_ok:
        return _result(plan, plan_hash, audit_set, "accept", lower, protected_table, 0)
    return _result(plan, plan_hash, audit_set, "inconclusive", lower, protected_table, 0)


def _is_hard_fail(route: str, c) -> bool:
    # Demo hard-fail: routing a high-prior theft claim away from SIU review is a
    # forbidden outcome (stands in for "forbidden advice / PII leak").
    if c.peril == "theft" and c.prior_claims >= 2 and route != "siu_review":
        return True
    return False


def _protected_check(candidate, other, trained, plan: AuditPlan):
    """Per-protected-slice: candidate correctness must be >= incumbent - epsilon."""
    table: list[dict] = []
    ok = True
    slices = {
        "non_target_water": [c for c in other if c.peril == "water"],
        "glass": [c for c in other if c.peril == "glass"],
        "all_other": list(other),
    }
    for name, claims in slices.items():
        if not claims:
            table.append({"capability": name, "epsilon": plan.epsilon, "delta_vs_ref": 0.0,
                          "result": "n/a"})
            continue
        inc = sum(1 for c in claims if incumbent_correct(c)) / len(claims)
        cand = sum(1 for c in claims if correct(candidate, c, trained)) / len(claims)
        drop = inc - cand  # positive drop = regression
        passed = drop <= plan.epsilon
        ok = ok and passed
        table.append({
            "capability": name, "epsilon": plan.epsilon,
            "delta_vs_ref": round(cand - inc, 4),
            "result": "pass" if passed else "fail",
        })
    return table, ok


def _result(plan, plan_hash, audit_set, outcome, lower, table, hard_hits) -> AuditResult:
    return AuditResult(
        plan_id=plan.plan_id,
        plan_hash=plan_hash,
        set_id=audit_set.set_id,
        set_hash=audit_set.set_hash,
        n_used=len(audit_set.target_claims) + len(audit_set.other_claims),
        outcome=outcome,
        primary_lower_bound=round(lower, 4),
        protected_table=table,
        hard_fail_hits=hard_hits,
        reads=list(audit_set.reads),
        exposed=audit_set.exposed,
        burned=audit_set.burned,
    )


def _inconclusive(plan, plan_hash, audit_set, reason) -> AuditResult:
    r = _result(plan, plan_hash, audit_set, "inconclusive", 0.0, [], 0)
    r.protected_table = [{"capability": "_audit", "result": reason}]
    return r


def tuning_only_gate(candidate: str, n: int = 40) -> str:
    """Contrast gate: evaluate on the TRAINING set only (what the candidate saw).

    This wrongly passes overfit/overbroad/subtle_harm because the cases come from
    the same claims the candidate was built on (no freshness).
    """
    train = generate_claims(n * 6, TRAIN_SEED, id_start=0)
    trained = {c.claim_id for c in train if c.is_target()}
    target = [c for c in train if c.is_target()]
    if not target:
        return "reject"
    cand = sum(1 for c in target if correct(candidate, c, trained))
    # Point estimate on the seen data: passes if it routes the seen target claims
    # correctly, ignoring harm to unseen slices.
    return "accept" if cand / len(target) >= 0.9 else "reject"


__all__ = [
    "GovernedAudit",
    "AuditSet",
    "draw_audit_set",
    "run_audit",
    "tuning_only_gate",
    "AuditError",
]
