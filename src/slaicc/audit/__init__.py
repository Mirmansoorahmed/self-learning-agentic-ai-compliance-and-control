"""Governed audit for T2/T3 changes (design section 6, EGE-derived).

Pre-registered plan (hash to ledger before the draw), single-use sealed audit
set (svc:audit-only reads, logged, burned after use, break-glass marks exposed),
protected-capability check vs a fixed reference, and a three-outcome decision
(accept|reject|inconclusive) using exact Clopper-Pearson bounds (no Hoeffding).
Fails closed: any error / lost set -> inconclusive, never accept (NFR-12).
"""

from .engine import AuditError, AuditSet, GovernedAudit, run_audit, tuning_only_gate

__all__ = [
    "GovernedAudit",
    "AuditSet",
    "run_audit",
    "tuning_only_gate",
    "AuditError",
]
