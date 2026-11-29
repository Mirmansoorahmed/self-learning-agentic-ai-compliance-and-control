"""Tests for the hash-chained evidence ledger (task 0.4, Requirements 9.1-9.3, 9.5, NFR-12)."""

import pytest

from slaicc.ledger import Ledger, LedgerError
from slaicc.ledger.store import GENESIS_HASH


def _ledger(tmp_path):
    return Ledger(tmp_path / "test.ledger.db", hmac_key="FAKE-DEMO-HMAC-KEY-do-not-use")


def test_empty_ledger_verifies(tmp_path):
    with _ledger(tmp_path) as led:
        result = led.verify()
        assert result.ok
        assert result.count == 0


def test_append_and_chain_links(tmp_path):
    with _ledger(tmp_path) as led:
        r1 = led.append("svc:gateway", "block", "digest-1")
        r2 = led.append("svc:gateway", "block", "digest-2")
        r3 = led.append_payload("svc:audit", "plan", {"plan_id": "p1"})
        assert r1.seq == 1 and r1.prev_hash == GENESIS_HASH
        assert r2.prev_hash == r1.record_hash
        assert r3.prev_hash == r2.record_hash
        assert led.count() == 3


def test_verify_passes_on_untampered_chain(tmp_path):
    with _ledger(tmp_path) as led:
        for i in range(5):
            led.append("svc:gateway", "block", f"digest-{i}")
        assert led.verify().ok


def test_verify_detects_tamper_at_right_seq(tmp_path):
    path = tmp_path / "test.ledger.db"
    with Ledger(path, hmac_key="FAKE-DEMO-HMAC-KEY-do-not-use") as led:
        for i in range(5):
            led.append("svc:gateway", "block", f"digest-{i}")
        # Manually edit the payload_digest of record 3 (tamper).
        led._raw_execute("UPDATE ledger SET payload_digest='HACKED' WHERE seq=3")
        result = led.verify()
        assert not result.ok
        assert result.broken_seq == 3
        assert "record_hash mismatch" in result.reason


def test_verify_detects_deleted_record(tmp_path):
    path = tmp_path / "test.ledger.db"
    with Ledger(path, hmac_key="FAKE-DEMO-HMAC-KEY-do-not-use") as led:
        for i in range(4):
            led.append("svc:gateway", "block", f"digest-{i}")
        led._raw_execute("DELETE FROM ledger WHERE seq=2")
        result = led.verify()
        assert not result.ok
        assert result.broken_seq == 3  # seq gap detected at the next record


def test_write_failure_raises_for_fail_closed(tmp_path):
    # NFR-12: a write failure must raise LedgerError so callers can fail closed.
    # Simulate a backend failure by closing the connection underneath append().
    led = _ledger(tmp_path)
    led.append("svc:gateway", "block", "digest-0")
    led._conn.close()  # any subsequent write raises sqlite3.ProgrammingError
    with pytest.raises(LedgerError):
        led.append("svc:gateway", "block", "digest-1")


def test_ledger_stores_digests_not_raw_payload(tmp_path):
    # Requirement 9.5: only digests/references are stored.
    with _ledger(tmp_path) as led:
        rec = led.append_payload("svc:audit", "plan", {"secret_note": "should-not-persist"})
        rows = led.records()
        assert rec.payload_digest == rows[0].payload_digest
        # The raw payload text must not appear anywhere in the stored row.
        for value in rows[0].to_dict().values():
            assert "should-not-persist" not in str(value)
