"""Tests for Phase 1: gateway policy mirror + gateway module (Req 1.x, NFR-12)."""

import json
import shutil

import pytest

from slaicc import catalog, policy_mirror
from slaicc.config import Config, load_config
from slaicc.crstore import CrStore
from slaicc.gateway import check
from slaicc.ledger import Ledger

CFG = load_config()
PINNED = "sha256:aaaa000000000000000000000000000000000000000000000000000000000001"


# -- policy mirror -------------------------------------------------------------
def _inp(name, kind, digest, denylist=None):
    return catalog.gateway_input(
        CFG.catalog_dir,
        {"name": name, "kind": kind, "digest": digest, "identity": "agent:vela"},
    ) | ({"denylist": denylist} if denylist is not None else {})


def test_mirror_allow_pinned():
    r = policy_mirror.gateway(_inp("claims-lookup", "mcp", PINNED))
    assert r == {"decision": "allow", "reason": "ok"}


def test_mirror_block_not_on_allowlist():
    r = policy_mirror.gateway(_inp("evil-server", "mcp", "sha256:x"))
    assert r["decision"] == "block"
    assert r["reason"] == "not_on_allowlist"


def test_mirror_block_version_drift():
    r = policy_mirror.gateway(_inp("claims-lookup", "mcp", "sha256:DRIFT"))
    assert r["decision"] == "block"
    assert r["reason"] == "version_drift"


def test_mirror_block_killswitch():
    r = policy_mirror.gateway(_inp("claims-lookup", "mcp", PINNED, denylist=[PINNED]))
    assert r["decision"] == "block"
    assert r["reason"] == "killswitch"


def test_mirror_fail_closed_on_bad_input():
    r = policy_mirror.gateway({})  # missing keys
    assert r["decision"] == "block"


# -- gateway module ------------------------------------------------------------
@pytest.fixture
def ctx(tmp_path):
    led = Ledger(tmp_path / "l.db", hmac_key=CFG.hmac_key)
    crs = CrStore(tmp_path / "cr.db")
    yield led, crs
    led.close()
    crs.close()


def test_module_allow(ctx):
    led, crs = ctx
    res = check(
        {"identity": "agent:vela", "kind": "mcp", "name": "claims-lookup", "digest": PINNED},
        cfg=CFG, ledger=led, crstore=crs,
    )
    assert res.decision == "allow"
    assert led.count() == 1


def test_module_block_new_item_creates_cr(ctx):
    led, crs = ctx
    res = check(
        {"identity": "agent:vela", "kind": "mcp", "name": "doc-ocr", "version": "1.0.0",
         "digest": "sha256:zzz"},
        cfg=CFG, ledger=led, crstore=crs,
    )
    assert res.decision == "block"
    assert res.reason == "not_on_allowlist"
    assert res.cr_kind == "new_item"
    assert crs.get(res.cr_id) is not None
    assert led.count() == 1


def test_module_block_version_drift_cr(ctx):
    led, crs = ctx
    res = check(
        {"identity": "agent:vela", "kind": "mcp", "name": "claims-lookup", "version": "1.3.0",
         "digest": "sha256:DRIFT"},
        cfg=CFG, ledger=led, crstore=crs,
    )
    assert res.decision == "block"
    assert res.cr_kind == "version_drift"


def test_module_killswitch_blocks_without_cr(tmp_path, ctx):
    led, crs = ctx
    cat = tmp_path / "catalog"
    shutil.copytree(CFG.catalog_dir, cat)
    pins = json.loads((cat / "pins.lock.json").read_text())
    pins["denylist"] = [PINNED]
    (cat / "pins.lock.json").write_text(json.dumps(pins))
    cfg = Config(**{**CFG.__dict__, "catalog_dir": cat})
    res = check(
        {"identity": "agent:vela", "kind": "mcp", "name": "claims-lookup", "digest": PINNED},
        cfg=cfg, ledger=led, crstore=crs,
    )
    assert res.decision == "block"
    assert res.reason == "killswitch"
    assert res.cr_id is None


def test_module_fail_closed_on_catalog_error(tmp_path, ctx):
    led, crs = ctx
    cfg = Config(**{**CFG.__dict__, "catalog_dir": tmp_path / "nonexistent"})
    res = check(
        {"identity": "agent:vela", "kind": "mcp", "name": "claims-lookup", "digest": PINNED},
        cfg=cfg, ledger=led, crstore=crs,
    )
    assert res.decision == "block"  # fail closed, never allow
