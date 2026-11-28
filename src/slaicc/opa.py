"""Thin OPA adapter for slaicc (design section 4).

Treats policy evaluation as one decision service. Three run modes:
- "binary": shell out to the `opa` binary (`opa eval`) if present,
- "server": POST to a running OPA server (localhost / Compose network only),
- Python fallback: when neither is available, use policy_mirror (same contract).

The fallback keeps the demo runnable offline (INTEGRATIONS_ONLY sandbox) and in
CI without Docker. The `.rego` files remain the source of truth for `opa test`.
Any evaluation error fails closed (NFR-12): callers must treat a raised
OpaError or a missing decision as the policy's safe default.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any

from . import policy_mirror
from .config import Config


class OpaError(Exception):
    """Raised when policy evaluation cannot complete. Callers fail closed."""


# Map policy package -> the Rego rule document we read back.
_RULE_DOC = {
    "slaicc.gateway": "result",
    "slaicc.tiers": "result",
    "slaicc.approval": "result",
}


def _opa_available() -> bool:
    return shutil.which("opa") is not None


def evaluate(package: str, inp: dict[str, Any], cfg: Config | None = None) -> dict[str, Any]:
    """Evaluate a policy package against `inp`; return its decision document."""
    mode = cfg.opa_mode if cfg else "binary"

    if mode == "binary" and _opa_available():
        try:
            return _evaluate_binary(package, inp, cfg)
        except Exception as exc:  # fall back, but never fail open
            raise OpaError(f"opa binary evaluation failed: {exc}") from exc

    if mode == "server" and cfg is not None:
        try:
            return _evaluate_server(package, inp, cfg)
        except Exception as exc:
            raise OpaError(f"opa server evaluation failed: {exc}") from exc

    # Python fallback (opa binary absent / no server). Same contract.
    fn = policy_mirror.POLICIES.get(package)
    if fn is None:
        raise OpaError(f"unknown policy package: {package}")
    return fn(inp)


def _evaluate_binary(package: str, inp: dict[str, Any], cfg: Config | None) -> dict[str, Any]:
    policies_dir = str(cfg.catalog_dir / "policies") if cfg else "catalog/policies"
    rule = _RULE_DOC.get(package, "result")
    query = f"data.{package}.{rule}"
    proc = subprocess.run(
        ["opa", "eval", "--format=json", "--stdin-input", "--data", policies_dir, query],
        # `--stdin-input` reads the bare input document (it becomes `input`), so
        # send the document itself, not a {"input": ...} wrapper.
        input=json.dumps(inp),
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise OpaError(proc.stderr.strip() or "opa eval non-zero exit")
    out = json.loads(proc.stdout)
    try:
        return out["result"][0]["expressions"][0]["value"]
    except (KeyError, IndexError) as exc:
        raise OpaError(f"unexpected opa output: {exc}") from exc


def _evaluate_server(package: str, inp: dict[str, Any], cfg: Config) -> dict[str, Any]:
    import urllib.request

    rule = _RULE_DOC.get(package, "result")
    url = f"{cfg.opa_url}/v1/data/{package.replace('.', '/')}/{rule}"
    req = urllib.request.Request(
        url,
        data=json.dumps({"input": inp}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 (localhost only)
        body = json.loads(resp.read().decode("utf-8"))
    if "result" not in body:
        raise OpaError("opa server returned no result")
    return body["result"]


def using_opa_binary() -> bool:
    """Whether a real opa binary is available (for reporting/tests)."""
    return _opa_available()


__all__ = ["evaluate", "OpaError", "using_opa_binary"]
