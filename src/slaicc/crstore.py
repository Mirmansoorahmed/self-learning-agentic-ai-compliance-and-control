"""Change Request store (SQLite) shared by the gateway and intake.

Stores normalised Change Requests keyed by `cr_id`, with a `dedupe_key` index so
intake can collapse the same change arriving from several channels.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import ChangeRequest

_SCHEMA = """
CREATE TABLE IF NOT EXISTS change_requests (
    cr_id       TEXT PRIMARY KEY,
    dedupe_key  TEXT NOT NULL,
    kind        TEXT NOT NULL,
    name        TEXT NOT NULL,
    version     TEXT NOT NULL,
    digest      TEXT NOT NULL,
    data        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cr_dedupe ON change_requests(dedupe_key);
"""


class CrStore:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> CrStore:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def by_dedupe_key(self, dedupe_key: str) -> ChangeRequest | None:
        row = self._conn.execute(
            "SELECT data FROM change_requests WHERE dedupe_key=? LIMIT 1", (dedupe_key,)
        ).fetchone()
        return ChangeRequest.from_dict(json.loads(row["data"])) if row else None

    def get(self, cr_id: str) -> ChangeRequest | None:
        row = self._conn.execute(
            "SELECT data FROM change_requests WHERE cr_id=?", (cr_id,)
        ).fetchone()
        return ChangeRequest.from_dict(json.loads(row["data"])) if row else None

    def upsert(self, cr: ChangeRequest) -> None:
        self._conn.execute(
            "INSERT INTO change_requests (cr_id, dedupe_key, kind, name, version, digest, data) "
            "VALUES (?,?,?,?,?,?,?) "
            "ON CONFLICT(cr_id) DO UPDATE SET dedupe_key=excluded.dedupe_key, data=excluded.data",
            (cr.cr_id, cr.dedupe_key, cr.kind, cr.name, cr.version, cr.digest, cr.to_json()),
        )
        self._conn.commit()

    def all(self) -> list[ChangeRequest]:
        rows = self._conn.execute("SELECT data FROM change_requests ORDER BY cr_id").fetchall()
        return [ChangeRequest.from_dict(json.loads(r["data"])) for r in rows]


__all__ = ["CrStore"]
