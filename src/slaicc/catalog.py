"""Catalog loading helpers (allowlist, pins, denylist, capabilities).

Reads the simulated catalog repo files. Synthetic data only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import yamlmini


def load_allowlist(catalog_dir: Path) -> list[dict[str, Any]]:
    path = Path(catalog_dir) / "allowlist.yaml"
    data = yamlmini.loads(path.read_text(encoding="utf-8"))
    return list(data.get("items", []))


def load_pins(catalog_dir: Path) -> dict[str, Any]:
    path = Path(catalog_dir) / "pins.lock.json"
    return json.loads(path.read_text(encoding="utf-8"))


def allowlist_names(catalog_dir: Path) -> list[str]:
    return [item["name"] for item in load_allowlist(catalog_dir)]


def gateway_input(catalog_dir: Path, request: dict[str, Any]) -> dict[str, Any]:
    """Build the gateway.rego input document from the catalog + a request."""
    items = load_allowlist(catalog_dir)
    pins = load_pins(catalog_dir)
    return {
        "identity": request.get("identity", ""),
        "kind": request.get("kind", ""),
        "name": request.get("name", ""),
        "version": request.get("version", ""),
        "digest": request.get("digest", ""),
        "allowlist": [{"kind": i["kind"], "name": i["name"]} for i in items],
        "pins": pins.get("pins", {}),
        "denylist": pins.get("denylist", []),
    }


def load_capabilities(catalog_dir: Path) -> dict[str, Any]:
    path = Path(catalog_dir) / "capabilities.yaml"
    if not path.exists():
        return {"capabilities": []}
    return yamlmini.loads(path.read_text(encoding="utf-8"))


__all__ = [
    "load_allowlist",
    "load_pins",
    "allowlist_names",
    "gateway_input",
    "load_capabilities",
]
