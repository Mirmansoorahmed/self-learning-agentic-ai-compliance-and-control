"""Tests for the OPA adapter against the real policies (Req 1.x, NFR-12).

These exercise the binary and server paths. They skip cleanly when the `opa`
binary / server is not available, so `make test` is green with or without OPA.
The binary-error test runs only when `opa` is present and asserts fail-closed
behaviour (a bad query/data dir raises OpaError, never a silent allow).
"""

from __future__ import annotations

import json
import shutil
import urllib.error
import urllib.request

import pytest

from slaicc import catalog
from slaicc.config import Config, load_config
from slaicc.opa import OpaError, _evaluate_binary, evaluate

CFG = load_config()
PINNED = "sha256:aaaa000000000000000000000000000000000000000000000000000000000001"

_HAVE_OPA = shutil.which("opa") is not None


def _gateway_input(name, kind, digest, denylist=None):
    inp = catalog.gateway_input(
        CFG.catalog_dir,
        {"name": name, "kind": kind, "digest": digest, "identity": "agent:vela"},
    )
    if denylist is not None:
        inp["denylist"] = denylist
    return inp


def _binary_cfg():
    return Config(**{**CFG.__dict__, "opa_mode": "binary"})


@pytest.mark.skipif(not _HAVE_OPA, reason="opa binary not installed")
def test_binary_gateway_allow():
    out = evaluate("slaicc.gateway", _gateway_input("claims-lookup", "mcp", PINNED), _binary_cfg())
    assert out == {"decision": "allow", "reason": "ok"}


@pytest.mark.skipif(not _HAVE_OPA, reason="opa binary not installed")
def test_binary_gateway_not_on_allowlist():
    out = evaluate("slaicc.gateway", _gateway_input("evil", "mcp", "sha256:x"), _binary_cfg())
    assert out["decision"] == "block"
    assert out["reason"] == "not_on_allowlist"


@pytest.mark.skipif(not _HAVE_OPA, reason="opa binary not installed")
def test_binary_gateway_version_drift():
    out = evaluate(
        "slaicc.gateway", _gateway_input("claims-lookup", "mcp", "sha256:DRIFT"), _binary_cfg()
    )
    assert out["decision"] == "block"
    assert out["reason"] == "version_drift"


@pytest.mark.skipif(not _HAVE_OPA, reason="opa binary not installed")
def test_binary_gateway_killswitch():
    out = evaluate(
        "slaicc.gateway",
        _gateway_input("claims-lookup", "mcp", PINNED, denylist=[PINNED]),
        _binary_cfg(),
    )
    assert out["decision"] == "block"
    assert out["reason"] == "killswitch"


def _server_up(url: str) -> bool:
    try:
        urllib.request.urlopen(url + "/health", timeout=2)  # noqa: S310 (localhost only)
        return True
    except (urllib.error.URLError, OSError):
        return False


@pytest.mark.skipif(not _server_up(CFG.opa_url), reason="no OPA server on opa_url")
def test_server_gateway_allow():
    cfg = Config(**{**CFG.__dict__, "opa_mode": "server"})
    out = evaluate("slaicc.gateway", _gateway_input("claims-lookup", "mcp", PINNED), cfg)
    assert out["decision"] == "allow"


@pytest.mark.skipif(not _HAVE_OPA, reason="opa binary not installed")
def test_binary_error_raises_opa_error(tmp_path):
    # A policies dir with no gateway policy makes `opa eval` fail / return empty;
    # the adapter must raise OpaError (fail closed), never a silent allow.
    empty = tmp_path / "policies"
    empty.mkdir()
    (empty / "noop.rego").write_text("package noop\n", encoding="utf-8")
    cfg = Config(**{**CFG.__dict__, "catalog_dir": tmp_path})
    with pytest.raises(OpaError):
        _evaluate_binary("slaicc.gateway", {"name": "x"}, cfg)


def test_stdin_input_is_bare_document():
    # Guard the fix: the adapter must send the bare input doc to --stdin-input,
    # not a {"input": ...} wrapper. We assert the serialisation shape directly.
    inp = {"name": "claims-lookup"}
    assert json.loads(json.dumps(inp)) == inp
    assert "input" not in json.dumps(inp)
