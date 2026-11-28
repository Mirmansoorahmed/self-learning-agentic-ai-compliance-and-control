"""Shared data models for slaicc (PROPOSED demo).

Plain dataclasses, JSON-serialisable, with a stable field order for
deterministic hashing (NFR-1). Digests are SHA-256 over canonical JSON.

Field shapes follow .kiro/specs/slaicc/design.md section 3. Only the models
and helpers needed by later phases are defined here; behaviour (gateway,
memcheck, verifier, audit, release) lands in its own phase.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from typing import Any


def canonical_json(obj: Any) -> str:
    """Return canonical JSON for stable hashing/signing.

    Keys are sorted, separators are tight, and non-ASCII is preserved so the
    same logical value always serialises to the same bytes.
    """
    if is_dataclass(obj) and not isinstance(obj, type):
        obj = asdict(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(data: str | bytes) -> str:
    """SHA-256 hex digest of a string or bytes."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def digest_of(obj: Any) -> str:
    """SHA-256 over the canonical JSON of a dataclass or plain object."""
    return sha256_hex(canonical_json(obj))


@dataclass
class _Model:
    """Base with uniform (de)serialisation and a content digest."""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return canonical_json(self)

    def content_hash(self) -> str:
        """SHA-256 over the model's canonical JSON.

        Named `content_hash` (not `digest`) because some models carry their own
        `digest` *field* (e.g. ChangeRequest), which would shadow a method.
        """
        return digest_of(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]):
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class ChangeRequest(_Model):
    cr_id: str
    kind: str  # mcp|plugin|skill|repo|memory|prompt|tool|adapter
    name: str
    version: str
    digest: str
    dedupe_key: str = ""
    sources: list[str] = field(default_factory=list)  # ticket|blocked_call|drift|pr|form
    requested_scopes: list[str] = field(default_factory=list)
    data_classes: list[str] = field(default_factory=list)  # none|internal|personal|health|claims
    status: str = "open"
    created_at: str = ""

    @staticmethod
    def make_dedupe_key(kind: str, name: str, version: str, digest: str) -> str:
        return sha256_hex(f"{kind}|{name}|{version}|{digest}")


@dataclass
class ChangeEvent(_Model):
    event_id: str
    agent_id: str
    kind: str  # L1..L6 or a supply-chain kind
    change_type: str  # add|update|delete|rebuild|propose_tool
    target: str
    content_digest: str
    diff_ref: str = ""
    blast_radius: str = "user"  # user|shared|all|capability
    permissions: list[str] = field(default_factory=list)
    provenance: dict[str, Any] = field(default_factory=dict)  # session_id, source_uri, identity
    timestamp: str = ""
    signature: str = ""


@dataclass
class AuditPlan(_Model):
    plan_id: str
    candidate_class: str
    metrics: list[str] = field(default_factory=list)
    primary_metric: str = ""
    delta: float = 0.0
    epsilon: float = 0.0
    epsilon_total: float = 0.0
    alpha: float = 0.05
    n: int = 0
    stopping_rule: str = ""
    evaluator_version: str = ""
    hard_fail_classes: list[str] = field(default_factory=list)
    fairness_slices: list[str] = field(default_factory=list)
    reference_version: str = ""
    created_at: str = ""


@dataclass
class AuditResult(_Model):
    plan_id: str
    plan_hash: str
    set_id: str
    set_hash: str
    n_used: int = 0
    outcome: str = "inconclusive"  # accept|reject|inconclusive (fail-closed default)
    primary_lower_bound: float = 0.0
    protected_table: list[dict[str, Any]] = field(default_factory=list)
    hard_fail_hits: int = 0
    reads: list[dict[str, Any]] = field(default_factory=list)
    exposed: bool = False
    burned: bool = False


@dataclass
class VerifierReport(_Model):
    cr_id: str
    digest: str
    steps: list[dict[str, Any]] = field(default_factory=list)  # {name,status,evidence,signature}
    framework_tags: list[str] = field(default_factory=list)
    capability_delta: dict[str, Any] = field(default_factory=dict)  # tools/scopes/egress added
    overall: str = "fail"  # pass|fail (fail-closed default)


@dataclass
class Decision(_Model):
    cr_id: str
    decision: str = "X"  # P|R|F|X (named 'decision' to avoid clashing with tier T0..T3)
    rule_ids: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    required_approvers: int = 0
    evidence_digests: list[str] = field(default_factory=list)


@dataclass
class LedgerRecord(_Model):
    seq: int
    prev_hash: str
    record_hash: str
    ts: str
    actor: str
    record_type: str
    payload_digest: str
    payload_ref: str = ""
    signature: str = ""

    @staticmethod
    def compute_hash(
        seq: int, prev_hash: str, ts: str, actor: str, record_type: str, payload_digest: str
    ) -> str:
        """Chain invariant from design section 3."""
        return sha256_hex(f"{seq}{prev_hash}{ts}{actor}{record_type}{payload_digest}")


@dataclass
class AnnexIVRecord(_Model):
    """Annex IV 2(g)-style technical record (NOT a legal conclusion).

    Fields follow Requirement 9.4; populated during a T2/T3 release in a later phase.
    """

    release_id: str
    plan_id: str = ""
    plan_hash: str = ""
    evaluator_digest: str = ""
    audit_set: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, Any] = field(default_factory=dict)
    protected_table: list[dict[str, Any]] = field(default_factory=list)
    fairness_slices: list[dict[str, Any]] = field(default_factory=list)
    thresholds: dict[str, Any] = field(default_factory=dict)
    sealed_report_ref: str = ""
    read_log: list[dict[str, Any]] = field(default_factory=list)
    signatures: list[dict[str, Any]] = field(default_factory=list)
    change_plan_ref: str = ""
    change_event_ref: str = ""
    canary_stop_rule: str = ""
    candidate_digest: str = ""
    authority_to_stop: list[str] = field(default_factory=list)
    compensating_actions: list[str] = field(default_factory=list)
    outcome: str = "inconclusive"


__all__ = [
    "canonical_json",
    "sha256_hex",
    "digest_of",
    "ChangeRequest",
    "ChangeEvent",
    "AuditPlan",
    "AuditResult",
    "VerifierReport",
    "Decision",
    "LedgerRecord",
    "AnnexIVRecord",
]
