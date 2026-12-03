"""SQLite-backed append-only, hash-chained evidence ledger.

Design notes:
- Each record carries seq, prev_hash, record_hash, ts, actor, record_type,
  payload_digest, payload_ref, signature (design section 3).
- record_hash = sha256(seq + prev_hash + ts + actor + record_type + payload_digest).
- The chain starts from the genesis prev_hash GENESIS_HASH.
- Only digests and references are stored, not raw payloads (Requirement 9.5).
- append() signs each record and writes it; a write failure raises LedgerError
  so callers fail closed (NFR-12).
- verify() recomputes every hash and checks the chain links, returning the
  first broken seq if any.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ..models import LedgerRecord, sha256_hex
from ..signing import sign

GENESIS_HASH = "0" * 64

_SCHEMA = """
CREATE TABLE IF NOT EXISTS ledger (
    seq           INTEGER PRIMARY KEY,
    prev_hash     TEXT NOT NULL,
    record_hash   TEXT NOT NULL,
    ts            TEXT NOT NULL,
    actor         TEXT NOT NULL,
    record_type   TEXT NOT NULL,
    payload_digest TEXT NOT NULL,
    payload_ref   TEXT NOT NULL DEFAULT '',
    signature     TEXT NOT NULL DEFAULT ''
);
"""


class LedgerError(Exception):
    """Raised when a ledger write cannot complete. Callers must fail closed."""


@dataclass
class VerifyResult:
    ok: bool
    count: int
    broken_seq: int | None = None
    reason: str = ""

    def __bool__(self) -> bool:  # allow `if verify_result:`
        return self.ok


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Ledger:
    """Append-only, hash-chained ledger on SQLite."""

    def __init__(self, path: str | Path, hmac_key: str = "FAKE-DEMO-HMAC-KEY-do-not-use") -> None:
        self.path = str(path)
        self.hmac_key = hmac_key
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> Ledger:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- reads -------------------------------------------------------------
    def count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS c FROM ledger").fetchone()
        return int(row["c"])

    def last(self) -> LedgerRecord | None:
        row = self._conn.execute(
            "SELECT * FROM ledger ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        return self._row_to_record(row) if row else None

    def records(self) -> list[LedgerRecord]:
        rows = self._conn.execute("SELECT * FROM ledger ORDER BY seq ASC").fetchall()
        return [self._row_to_record(r) for r in rows]

    # -- writes ------------------------------------------------------------
    def append(
        self,
        actor: str,
        record_type: str,
        payload_digest: str,
        payload_ref: str = "",
        ts: str | None = None,
    ) -> LedgerRecord:
        """Append one record to the chain and return it.

        Raises LedgerError on any write failure so callers can fail closed.
        """
        try:
            last = self.last()
            seq = (last.seq + 1) if last else 1
            prev_hash = last.record_hash if last else GENESIS_HASH
            ts = ts or _utc_now_iso()
            record_hash = LedgerRecord.compute_hash(
                seq, prev_hash, ts, actor, record_type, payload_digest
            )
            signature = sign(record_hash, self.hmac_key)
            rec = LedgerRecord(
                seq=seq,
                prev_hash=prev_hash,
                record_hash=record_hash,
                ts=ts,
                actor=actor,
                record_type=record_type,
                payload_digest=payload_digest,
                payload_ref=payload_ref,
                signature=signature,
            )
            self._conn.execute(
                "INSERT INTO ledger (seq, prev_hash, record_hash, ts, actor, record_type, "
                "payload_digest, payload_ref, signature) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    rec.seq,
                    rec.prev_hash,
                    rec.record_hash,
                    rec.ts,
                    rec.actor,
                    rec.record_type,
                    rec.payload_digest,
                    rec.payload_ref,
                    rec.signature,
                ),
            )
            self._conn.commit()
            return rec
        except sqlite3.Error as exc:  # pragma: no cover - exercised via a stub in tests
            raise LedgerError(f"ledger write failed: {exc}") from exc

    def append_payload(
        self, actor: str, record_type: str, payload: object, payload_ref: str = ""
    ) -> LedgerRecord:
        """Convenience: hash a payload object and append only its digest (9.5)."""
        from ..models import digest_of

        return self.append(actor, record_type, digest_of(payload), payload_ref)

    # -- integrity ---------------------------------------------------------
    def verify(self) -> VerifyResult:
        """Walk the chain; return the first broken seq if the chain is invalid."""
        recs = self.records()
        if not recs:
            return VerifyResult(ok=True, count=0)

        prev_hash = GENESIS_HASH
        expected_seq = 1
        for rec in recs:
            if rec.seq != expected_seq:
                return VerifyResult(
                    ok=False, count=len(recs), broken_seq=rec.seq,
                    reason=f"seq gap: expected {expected_seq}, found {rec.seq}",
                )
            if rec.prev_hash != prev_hash:
                return VerifyResult(
                    ok=False, count=len(recs), broken_seq=rec.seq,
                    reason="prev_hash mismatch (chain link broken)",
                )
            recomputed = LedgerRecord.compute_hash(
                rec.seq, rec.prev_hash, rec.ts, rec.actor, rec.record_type, rec.payload_digest
            )
            if recomputed != rec.record_hash:
                return VerifyResult(
                    ok=False, count=len(recs), broken_seq=rec.seq,
                    reason="record_hash mismatch (record content altered)",
                )
            if sign(rec.record_hash, self.hmac_key) != rec.signature:
                return VerifyResult(
                    ok=False, count=len(recs), broken_seq=rec.seq,
                    reason="signature mismatch",
                )
            prev_hash = rec.record_hash
            expected_seq += 1

        return VerifyResult(ok=True, count=len(recs))

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> LedgerRecord:
        return LedgerRecord(
            seq=row["seq"],
            prev_hash=row["prev_hash"],
            record_hash=row["record_hash"],
            ts=row["ts"],
            actor=row["actor"],
            record_type=row["record_type"],
            payload_digest=row["payload_digest"],
            payload_ref=row["payload_ref"],
            signature=row["signature"],
        )

    # Exposed so tests can simulate tampering by editing a stored row directly.
    def _raw_execute(self, sql: str, params: tuple = ()) -> None:
        self._conn.execute(sql, params)
        self._conn.commit()


def payload_digest(data: str | bytes) -> str:
    """SHA-256 of raw content, for callers who already hold bytes/str."""
    return sha256_hex(data)
