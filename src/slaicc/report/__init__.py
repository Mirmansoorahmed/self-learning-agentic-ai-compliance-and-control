"""Report rendering from the evidence ledger.

write_report(): render report.md and a small static report.html summarising what
was blocked, verified, audited, released and rolled back, plus the ledger verify
result.
"""

from .render import write_report

__all__ = ["write_report"]
