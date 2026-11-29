"""Tests for the slaicc CLI: ledger verify (task 0.4 demo step)."""

from slaicc.cli import main
from slaicc.ledger import Ledger


def test_ledger_verify_ok_on_fresh_ledger(tmp_path, capsys):
    path = tmp_path / "fresh.ledger.db"
    Ledger(path).close()  # create an empty, valid ledger
    rc = main(["ledger", "verify", "--path", str(path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "OK" in out


def test_ledger_verify_fails_after_manual_edit(tmp_path, capsys):
    path = tmp_path / "tampered.ledger.db"
    with Ledger(path) as led:
        led.append("svc:gateway", "block", "d0")
        led.append("svc:gateway", "block", "d1")
        led._raw_execute("UPDATE ledger SET actor='attacker' WHERE seq=1")
    rc = main(["ledger", "verify", "--path", str(path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "FAILED" in out
