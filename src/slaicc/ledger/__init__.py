"""Evidence ledger for slaicc (PROPOSED demo).

Append-only, hash-chained records on SQLite. Each record stores digests and
references only, never raw transcripts (Requirement 9.5). `verify` walks the
chain and reports the first break position. A write failure raises so callers
can fail closed (NFR-12: no merge, no release on a failed write).
"""

from .annex import build_annex_iv
from .store import Ledger, LedgerError, VerifyResult

__all__ = ["Ledger", "LedgerError", "VerifyResult", "build_annex_iv"]
