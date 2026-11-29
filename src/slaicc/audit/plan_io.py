"""Load a pre-registered AuditPlan from catalog/plans/*.yaml."""

from __future__ import annotations

from pathlib import Path

from .. import yamlmini
from ..models import AuditPlan


def load_plan(path: str | Path) -> AuditPlan:
    data = yamlmini.loads(Path(path).read_text(encoding="utf-8"))
    return AuditPlan.from_dict(data)


__all__ = ["load_plan"]
