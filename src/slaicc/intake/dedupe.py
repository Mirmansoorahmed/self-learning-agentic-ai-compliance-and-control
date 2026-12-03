"""Intake normalisation + dedupe + evidence reuse."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ..crstore import CrStore
from ..models import ChangeRequest

_EVIDENCE_SCHEMA = """
CREATE TABLE IF NOT EXISTS verifier_evidence (
    digest TEXT PRIMARY KEY,
    report TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Intake:
    """Collapses requests into Change Requests and caches verifier evidence."""

    def __init__(self, crstore: CrStore, evidence_path: str | Path) -> None:
        self.crstore = crstore
        self._conn = sqlite3.connect(str(evidence_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_EVIDENCE_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def submit(self, request: dict, source: str) -> ChangeRequest:
        """Normalise a request from `source` into a Change Request, deduping."""
        kind = request.get("kind", "")
        name = request.get("name", "")
        version = request.get("version", "")
        digest = request.get("digest", "")
        dedupe_key = ChangeRequest.make_dedupe_key(kind, name, version, digest)

        existing = self.crstore.by_dedupe_key(dedupe_key)
        if existing is not None:
            if source not in existing.sources:
                existing.sources.append(source)
                self.crstore.upsert(existing)
            return existing

        cr = ChangeRequest(
            cr_id=f"cr-{dedupe_key[:12]}",
            kind=kind,
            name=name,
            version=version,
            digest=digest,
            dedupe_key=dedupe_key,
            sources=[source],
            requested_scopes=list(request.get("scopes", [])),
            data_classes=list(request.get("data_classes", [])),
            status="open",
            created_at=_now(),
        )
        self.crstore.upsert(cr)
        return cr

    # -- evidence cache (reuse by digest) ---------------------------------
    def cached_evidence(self, digest: str) -> dict | None:
        row = self._conn.execute(
            "SELECT report FROM verifier_evidence WHERE digest=?", (digest,)
        ).fetchone()
        return json.loads(row["report"]) if row else None

    def store_evidence(self, digest: str, report: dict) -> None:
        self._conn.execute(
            "INSERT INTO verifier_evidence (digest, report) VALUES (?,?) "
            "ON CONFLICT(digest) DO UPDATE SET report=excluded.report",
            (digest, json.dumps(report)),
        )
        self._conn.commit()


__all__ = ["Intake"]
