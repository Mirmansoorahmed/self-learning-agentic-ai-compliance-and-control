"""Memory-write security check (inline, data-plane hot path).

No LLM. Detects fake PII (e-mail, IBAN-like, phone) and instruction-like text
(injection phrases, zero-width unicode), and rate-limits per identity. A clean
write is `safe` (auto-apply as T0/T1); anything else is `risky` (staged). A
check error fails closed: never auto-apply (NFR-12).
"""

from .firewall import MemCheckResult, MemoryFirewall, check_write

__all__ = ["check_write", "MemCheckResult", "MemoryFirewall"]
