"""Simulated catalog PR (local git in a temp copy) + publish of pins/bundle."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .. import yamlmini
from ..config import Config, load_config
from ..ledger import Ledger, LedgerError
from ..signing import sign


class PublishError(Exception):
    pass


@dataclass
class PublishResult:
    work_dir: str
    commit: str
    gateway_bundle: str
    clients_bundle: str
    pins: dict
    notes: list[str] = field(default_factory=list)


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    env = {
        "GIT_AUTHOR_NAME": "svc:release",
        "GIT_AUTHOR_EMAIL": "release@northwind.example",
        "GIT_COMMITTER_NAME": "svc:release",
        "GIT_COMMITTER_EMAIL": "release@northwind.example",
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(cwd),
        "PATH": "/usr/bin:/bin:/usr/local/bin",
    }
    return subprocess.run(
        ["git", *args], cwd=str(cwd), env=env, capture_output=True, text=True, timeout=30
    )


def simulate_pr_and_publish(
    item: dict,
    cfg: Config | None = None,
    ledger: Ledger | None = None,
    work_root: Path | None = None,
) -> PublishResult:
    """Merge an approved item into a temp copy of the catalog and publish pins."""
    cfg = cfg or load_config()
    work_root = Path(work_root) if work_root else (cfg.repo_root / ".demo-work")
    work_dir = work_root / "catalog-copy"

    # Fresh temp copy of the real catalog (never touch the source tree or git branch).
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(cfg.catalog_dir, work_dir)

    # Update allowlist.yaml and pins.lock.json in the COPY.
    allowlist_path = work_dir / "allowlist.yaml"
    pins_path = work_dir / "pins.lock.json"
    allow_doc = yamlmini.loads(allowlist_path.read_text(encoding="utf-8"))
    items = allow_doc.get("items", [])
    entry = {
        "kind": item["kind"],
        "name": item["name"],
        "version": item["version"],
        "digest": item["digest"],
        "scopes": list(item.get("requested_scopes", [])),
    }
    items = [i for i in items if not (i["name"] == entry["name"] and i["kind"] == entry["kind"])]
    items.append(entry)
    allow_doc["items"] = items
    allowlist_path.write_text(yamlmini.dumps(allow_doc) + "\n", encoding="utf-8")

    pins = json.loads(pins_path.read_text(encoding="utf-8"))
    pins.setdefault("pins", {})[item["name"]] = item["digest"]
    pins_path.write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")

    # Local git commit in the copy (init if needed).
    notes: list[str] = []
    if not (work_dir / ".git").exists():
        _git(["init", "-q"], work_dir)
    _git(["add", "allowlist.yaml", "pins.lock.json"], work_dir)
    commit = _git(["commit", "-q", "-m", f"Approve {item['name']}@{item['version']}"], work_dir)
    if commit.returncode != 0:
        notes.append(f"local commit note: {commit.stderr.strip() or commit.stdout.strip()}")
    rev = _git(["rev-parse", "HEAD"], work_dir)
    commit_sha = rev.stdout.strip() if rev.returncode == 0 else "(no-commit)"

    # Record the merge in the ledger BEFORE publishing (fail closed on write error).
    if ledger is not None:
        try:
            ledger.append_payload(
                "svc:release", "catalog_merge",
                {"name": item["name"], "version": item["version"], "digest": item["digest"],
                 "commit": commit_sha},
            )
        except LedgerError as exc:
            raise PublishError(f"ledger write failed; no publish: {exc}") from exc

    # Publish signed bundle + pins to publish/gateway/ and publish/clients/.
    gw_dir = cfg.publish_dir / "gateway"
    cl_dir = cfg.publish_dir / "clients"
    gw_dir.mkdir(parents=True, exist_ok=True)
    cl_dir.mkdir(parents=True, exist_ok=True)
    bundle = {
        "pins": pins.get("pins", {}),
        "denylist": pins.get("denylist", []),
        "allowlist": [{"kind": i["kind"], "name": i["name"]} for i in items],
    }
    bundle_json = json.dumps(bundle, indent=2, sort_keys=True)
    bundle_sig = sign(bundle_json, cfg.hmac_key)
    for d in (gw_dir, cl_dir):
        (d / "bundle.json").write_text(bundle_json + "\n", encoding="utf-8")
        (d / "bundle.sig").write_text(bundle_sig + "\n", encoding="utf-8")
        (d / "pins.lock.json").write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")

    if ledger is not None:
        ledger.append_payload(
            "svc:release", "publish",
            {"gateway": str(gw_dir), "clients": str(cl_dir), "bundle_sig": bundle_sig[:16]},
        )

    return PublishResult(
        work_dir=str(work_dir),
        commit=commit_sha,
        gateway_bundle=str(gw_dir / "bundle.json"),
        clients_bundle=str(cl_dir / "bundle.json"),
        pins=pins.get("pins", {}),
        notes=notes,
    )


def install_allowed_after_publish(cfg: Config, name: str, kind: str, digest: str) -> bool:
    """Check (against the PUBLISHED bundle) that a previously-blocked install is now allowed."""
    gw = cfg.publish_dir / "gateway" / "pins.lock.json"
    if not gw.exists():
        return False
    pins = json.loads(gw.read_text(encoding="utf-8"))
    return pins.get("pins", {}).get(name) == digest


__all__ = ["simulate_pr_and_publish", "PublishError", "PublishResult",
           "install_allowed_after_publish"]
