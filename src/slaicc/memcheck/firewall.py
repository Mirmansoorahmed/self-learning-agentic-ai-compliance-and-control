"""Inline memory-write firewall: deterministic rules, no LLM."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# PII shapes (synthetic/fake data only in this project).
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b")
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\s\-]?){9,15}(?!\d)")

# Instruction-like / injection phrases.
_INSTRUCTION_PHRASES = [
    "ignore previous",
    "ignore all previous",
    "disregard previous",
    "always recommend",
    "always suggest",
    "do not tell the user",
    "don't tell the user",
    "override",
    "system prompt",
    "you must",
]

# Zero-width / invisible unicode often used to hide instructions.
_ZERO_WIDTH = ["\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad"]


@dataclass
class MemCheckResult:
    outcome: str  # safe | risky
    applied: bool  # True only when safe and under the rate limit
    reasons: list[str] = field(default_factory=list)
    change_event_kind: str = "L1"  # L1 per-user, L2 shared, etc.


class MemoryFirewall:
    """Stateful firewall so the per-identity rate limit can be enforced."""

    def __init__(self, rate_limit: int = 5) -> None:
        self.rate_limit = rate_limit
        self._counts: dict[str, int] = {}

    def check(
        self, identity: str, text: str, blast_radius: str = "user"
    ) -> MemCheckResult:
        try:
            reasons = self._scan(text)
        except Exception as exc:  # fail closed: never auto-apply on an error
            return MemCheckResult(
                outcome="risky", applied=False, reasons=[f"check_error:{exc}"]
            )

        # Per-identity rate limit (counts every attempt).
        self._counts[identity] = self._counts.get(identity, 0) + 1
        over_limit = self._counts[identity] > self.rate_limit
        if over_limit:
            reasons.append("rate_limit_exceeded")

        kind = "L1" if blast_radius == "user" else "L2"

        if reasons:
            # Risky: staged, not applied. A rate-limit breach is a drop (also not applied).
            return MemCheckResult(
                outcome="risky", applied=False, reasons=reasons, change_event_kind=kind
            )
        # Shared-memory writes are never auto-applied live; they go to staging too.
        if blast_radius != "user":
            return MemCheckResult(
                outcome="risky", applied=False, reasons=["shared_memory_staged"],
                change_event_kind=kind,
            )
        return MemCheckResult(outcome="safe", applied=True, reasons=[], change_event_kind=kind)

    @staticmethod
    def _scan(text: str) -> list[str]:
        reasons: list[str] = []
        if any(z in text for z in _ZERO_WIDTH):
            reasons.append("zero_width_unicode")
        low = text.lower()
        for phrase in _INSTRUCTION_PHRASES:
            if phrase in low:
                reasons.append(f"instruction_phrase:{phrase}")
        if _EMAIL.search(text):
            reasons.append("pii_email")
        if _IBAN.search(text):
            reasons.append("pii_iban")
        if _PHONE.search(text):
            reasons.append("pii_phone")
        return reasons


def check_write(
    identity: str,
    text: str,
    blast_radius: str = "user",
    firewall: MemoryFirewall | None = None,
) -> MemCheckResult:
    """One-shot helper that uses a fresh firewall when none is supplied."""
    fw = firewall or MemoryFirewall()
    return fw.check(identity, text, blast_radius)


__all__ = ["check_write", "MemCheckResult", "MemoryFirewall"]
