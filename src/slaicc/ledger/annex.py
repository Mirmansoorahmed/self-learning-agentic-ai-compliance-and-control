"""Annex IV 2(g)-style evidence export (Requirement 9.4).

Builds the technical record for a T2/T3 release from the plan, audit result and
release metadata. This is a TECHNICAL record designed so the Annex IV question
can be answered later; it is NOT a legal conclusion (Requirement 9.6). Only
digests and references are stored, never raw transcripts (9.5).
"""

from __future__ import annotations

from ..models import AnnexIVRecord, AuditPlan, AuditResult


def build_annex_iv(
    release_id: str,
    plan: AuditPlan,
    result: AuditResult,
    candidate_digest: str,
    evaluator_digest: str,
    signatures: list[dict] | None = None,
    canary_stop_rule: str = "fixed_n_no_peeking",
    authority_to_stop: list[str] | None = None,
    compensating_actions: list[str] | None = None,
    change_plan_ref: str = "",
    change_event_ref: str = "",
) -> AnnexIVRecord:
    return AnnexIVRecord(
        release_id=release_id,
        plan_id=plan.plan_id,
        plan_hash=plan.content_hash(),
        evaluator_digest=evaluator_digest,
        audit_set={
            "set_id": result.set_id,
            "set_hash": result.set_hash,
            "size": result.n_used,
            "sampling_frame": "newest synthetic claims, deduped vs training",
            "date_range": "synthetic",
            "label_source": "deterministic synthetic ground truth",
            "dedupe_checks": ["id-disjoint from training seed"],
            "burn_status": "burned" if result.burned else "unused",
            "break_glass_reads": [r for r in result.reads if r.get("kind") == "break_glass_read"],
        },
        metrics={
            "primary_metric": plan.primary_metric,
            "primary_lower_bound": result.primary_lower_bound,
            "delta": plan.delta,
            "alpha": plan.alpha,
            "hard_fail_hits": result.hard_fail_hits,
        },
        protected_table=list(result.protected_table),
        fairness_slices=[{"slice": s, "result": "synthetic-n/a"} for s in plan.fairness_slices],
        thresholds={
            "delta": plan.delta,
            "epsilon": plan.epsilon,
            "alpha": plan.alpha,
            "fixed_before_draw": True,
        },
        sealed_report_ref=f"ledger:{result.set_id}",
        read_log=list(result.reads),
        signatures=signatures or [{"name": "Risk Validator", "role": "svc:audit",
                                   "date": plan.created_at}],
        change_plan_ref=change_plan_ref or plan.plan_id,
        change_event_ref=change_event_ref,
        canary_stop_rule=canary_stop_rule,
        candidate_digest=candidate_digest,
        authority_to_stop=authority_to_stop or ["human:ops-lead", "human:risk", "human:aco"],
        compensating_actions=compensating_actions or [],
        outcome=result.outcome,
    )


__all__ = ["build_annex_iv"]
