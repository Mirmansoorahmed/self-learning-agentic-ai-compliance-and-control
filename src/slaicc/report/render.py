"""Render report.md and report.html from the ledger."""

from __future__ import annotations

import html
from collections import Counter

from ..config import Config, load_config
from ..ledger import Ledger


def _summarise(ledger: Ledger) -> dict:
    recs = ledger.records()
    types = Counter(r.record_type for r in recs)
    verify = ledger.verify()
    return {
        "count": len(recs),
        "blocked": types.get("gateway_block", 0),
        "allowed": types.get("gateway_allow", 0),
        "verifier_reports": types.get("verifier_report", 0),
        "decisions": types.get("decision", 0),
        "audits": types.get("audit_result", 0),
        "merges": types.get("catalog_merge", 0),
        "publishes": types.get("publish", 0),
        "enforces": types.get("enforce", 0),
        "rollbacks": types.get("rollback", 0),
        "kill_switches": types.get("kill_switch", 0),
        "annex_records": types.get("annex_iv_record", 0),
        "verify_ok": verify.ok,
        "verify_reason": verify.reason,
        "broken_seq": verify.broken_seq,
    }


def write_report(cfg: Config | None = None) -> tuple[str, str]:
    cfg = cfg or load_config()
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led:
        s = _summarise(led)

    md = f"""# slaicc evidence report (PROPOSED / demo)

Fictional client **Kaltwinkel Versicherung AG**; consultancy **Northwind Advisory**.
Synthetic data only. This is a technical record, not a legal conclusion.

## Summary
- Ledger records: **{s['count']}**
- Gateway: **{s['blocked']}** blocked, **{s['allowed']}** allowed
- Verifier reports: **{s['verifier_reports']}**; approval decisions: **{s['decisions']}**
- Governed audits recorded: **{s['audits']}**
- Catalog merges: **{s['merges']}**; publishes: **{s['publishes']}**
- Enforces: **{s['enforces']}**; rollbacks: **{s['rollbacks']}**
- Kill switches: **{s['kill_switches']}**
- Annex IV 2(g)-style records: **{s['annex_records']}**

## Ledger integrity
- `ledger verify`: **{'OK' if s['verify_ok'] else 'FAILED'}**""" + (
        f" at seq {s['broken_seq']}: {s['verify_reason']}" if not s["verify_ok"] else ""
    ) + """

## Notes
- All statistics in the governed audit are PROPOSED planning aids, not validated.
- Whether any use case is "high-risk" under the EU AI Act is a human decision.
"""

    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in s.items()
    )
    html_doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>slaicc evidence report (PROPOSED)</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;max-width:48rem}}
table{{border-collapse:collapse}}td{{border:1px solid #ccc;padding:.3rem .6rem}}
.ok{{color:#176117}}.bad{{color:#a11}}</style></head>
<body>
<h1>slaicc evidence report <small>(PROPOSED / demo)</small></h1>
<p>Fictional client Kaltwinkel Versicherung AG; consultancy Northwind Advisory.
Synthetic data only. Technical record, not a legal conclusion.</p>
<p>Ledger integrity:
<strong class="{'ok' if s['verify_ok'] else 'bad'}">
{'OK' if s['verify_ok'] else 'FAILED'}</strong></p>
<table><tbody>{rows}</tbody></table>
</body></html>
"""

    md_path = cfg.repo_root / "report.md"
    html_path = cfg.repo_root / "report.html"
    md_path.write_text(md, encoding="utf-8")
    html_path.write_text(html_doc, encoding="utf-8")
    return str(md_path), str(html_path)


__all__ = ["write_report"]
