"""Configuration for slaicc (PROPOSED demo).

Seeds, paths, OPA run mode and clearly-fake demo HMAC keys. All keys are
obviously fake (NFR-3); they are read from the environment with fake defaults
and only used for demo signing, never for real security.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Clearly-fake demo keys. These are NOT secrets (NFR-3). The "FAKE-" prefix is
# deliberate so the repo-rules compliance check can tell them apart from real ones.
_FAKE_HMAC_KEY = "FAKE-DEMO-HMAC-KEY-do-not-use"
_FAKE_PUBLISHER_KEY = "FAKE-DEMO-PUBLISHER-KEY-do-not-use"

# Repository root = three levels up from this file (src/slaicc/config.py -> repo root).
REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    seed: int
    hmac_key: str
    publisher_key: str
    opa_mode: str  # "server" | "binary"
    opa_url: str
    repo_root: Path
    ledger_path: Path
    catalog_dir: Path
    publish_dir: Path
    data_dir: Path

    def is_fake_key(self, key: str) -> bool:
        return key.startswith("FAKE-")


def load_config() -> Config:
    """Load config from the environment with safe, fake, deterministic defaults."""
    root = Path(os.environ.get("SLAICC_ROOT", str(REPO_ROOT))).resolve()
    return Config(
        seed=int(os.environ.get("SLAICC_SEED", "20261128")),
        hmac_key=os.environ.get("SLAICC_HMAC_KEY", _FAKE_HMAC_KEY),
        publisher_key=os.environ.get("SLAICC_PUBLISHER_KEY", _FAKE_PUBLISHER_KEY),
        opa_mode=os.environ.get("SLAICC_OPA_MODE", "binary"),
        opa_url=os.environ.get("SLAICC_OPA_URL", "http://localhost:8181"),
        repo_root=root,
        ledger_path=Path(os.environ.get("SLAICC_LEDGER", str(root / "demo.ledger.db"))),
        catalog_dir=root / "catalog",
        publish_dir=root / "publish",
        data_dir=root / "data" / "synthetic",
    )


__all__ = ["Config", "load_config", "REPO_ROOT"]
