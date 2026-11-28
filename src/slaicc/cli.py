"""slaicc command-line interface (PROPOSED demo).

Phase 0 wires only `slaicc ledger verify`. Other commands (demo, report,
gateway, audit, release) are added in their own phases.
"""

from __future__ import annotations

import argparse
import json
import sys

from . import gateway
from .approval import decide
from .changes import build_event, classify, sign_event
from .config import load_config
from .crstore import CrStore
from .ledger import Ledger
from .memcheck import check_write
from .models import sha256_hex
from .verifier import run_verifier


def _cmd_ledger_verify(args: argparse.Namespace) -> int:
    cfg = load_config()
    path = args.path or str(cfg.ledger_path)
    with Ledger(path, hmac_key=cfg.hmac_key) as ledger:
        result = ledger.verify()
    if result.ok:
        print(f"ledger verify: OK ({result.count} record(s)) [{path}]")
        return 0
    print(
        f"ledger verify: FAILED at seq {result.broken_seq}: {result.reason} "
        f"({result.count} record(s)) [{path}]"
    )
    return 1


def _cmd_gateway_check(args: argparse.Namespace) -> int:
    cfg = load_config()
    request = {
        "identity": args.identity,
        "kind": args.kind,
        "name": args.name,
        "version": args.version,
        "digest": args.digest,
    }
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led, CrStore(
        str(cfg.repo_root / "demo.crstore.db")
    ) as crs:
        res = gateway.check(request, cfg=cfg, ledger=led, crstore=crs)
    line = f"gateway check: {res.decision.upper()} ({res.reason})"
    if res.cr_id:
        line += f" -> Change Request {res.cr_id} [{res.cr_kind}]"
    print(line)
    for n in res.notes:
        print(f"  note: {n}")
    return 0 if res.decision == "allow" else 2


def _cmd_memcheck(args: argparse.Namespace) -> int:
    cfg = load_config()
    res = check_write(args.identity, args.text, blast_radius=args.blast_radius)
    status = "SAFE -> auto-applied (T0/T1)" if res.applied else "RISKY -> staged for review"
    print(f"memcheck: {status}")
    if res.reasons:
        print(f"  reasons: {', '.join(res.reasons)}")
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led:
        led.append_payload(
            args.identity, "memory_write",
            {"outcome": res.outcome, "applied": res.applied, "reasons": res.reasons},
        )
    return 0


def _cmd_classify(args: argparse.Namespace) -> int:
    cfg = load_config()
    ev = build_event(
        event_id=args.event_id,
        agent_id=args.identity,
        kind=args.kind,
        change_type=args.change_type,
        target=args.target,
        content_digest=sha256_hex(args.target),
        blast_radius=args.blast_radius,
        permissions=args.permission or [],
    )
    ev = sign_event(ev, cfg.hmac_key)
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led:
        res = classify(
            ev, cfg.hmac_key, cfg=cfg, ledger=led, topic=args.topic,
            touches_policy=args.touches_policy,
        )
    print(f"classify: {ev.event_id} ({args.kind}) -> {res.tier} [{', '.join(res.rule_ids)}]")
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    from .audit import run_audit, tuning_only_gate
    from .audit.engine import draw_audit_set
    from .audit.plan_io import load_plan
    from .audit.world import CANDIDATES

    cfg = load_config()
    plan = load_plan(cfg.catalog_dir / "plans" / "water-fasttrack.yaml")
    under = load_plan(cfg.catalog_dir / "plans" / "underpowered.yaml")
    print("governed audit (T2/T3) — PROPOSED statistics:")
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led:
        for cand in CANDIDATES:
            aset = draw_audit_set(plan.n, plan.n)
            r = run_audit(cand, plan, audit_set=aset, ledger=led)
            led.append_payload("svc:audit", "audit_result", r.to_dict())
            print(f"  {cand:12s} -> {r.outcome.upper():12s} "
                  f"(lower={r.primary_lower_bound}, protected_hits="
                  f"{sum(1 for p in r.protected_table if p.get('result') == 'fail')})")
        aset = draw_audit_set(under.n, under.n)
        r = run_audit("good", under, audit_set=aset, ledger=led)
        led.append_payload("svc:audit", "audit_result", r.to_dict())
        print(f"  {'good (n=' + str(under.n) + ')':12s} -> {r.outcome.upper()} "
              f"(under-powered: lower={r.primary_lower_bound} < delta={under.delta})")
    print("  contrast — tuning-set-only gate (WRONGLY passes the bad ones):")
    for cand in CANDIDATES:
        print(f"    {cand:12s} -> {tuning_only_gate(cand).upper()}")
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    from .demo import run_demo
    out = run_demo()
    for line in out.lines:
        print(line)
    # Non-zero exit if any acceptance check failed.
    bad = [k for k, v in out.checks.items()
           if isinstance(v, bool) and not v]
    if bad:
        print(f"demo acceptance FAILED: {bad}")
        return 1
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    from .report import write_report
    md, html_path = write_report()
    print(f"report written: {md}")
    print(f"report written: {html_path}")
    return 0


def _cmd_release(args: argparse.Namespace) -> int:
    from .release import ReleaseController
    from .release.controller import ReleaseState

    cfg = load_config()
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led:
        ctrl = ReleaseController(cfg=cfg, ledger=led)
        ctrl.check_sod("agent:vela", "human:risk", "svc:release", "human:validator")
        st = ReleaseState(candidate_digest="sha256:goodcandidate", served_digest="sha256:incumbent")
        print("release: SoD ok (proposer != approver != promoter; plan author != approver)")
        st = ctrl.shadow(st)
        print("  shadow: running alongside, answers NOT served")
        st = ctrl.canary(st, breach=args.breach)
        if args.breach:
            print("  canary: forced breach -> auto-stop + rollback to "
                  f"{st.served_digest}")
            for a in st.notes:
                print(f"    {a}")
        else:
            st = ctrl.enforce(st)
            print(f"  canary clean -> enforce: now serving {st.served_digest}")
        order = ctrl.kill_switch("sha256:revokethis")
        print(f"  kill switch: denied a digest at {order[0]} first, then {order[1:]}")
    return 0


def _load_candidate(cfg, key):
    data = json.loads((cfg.data_dir / "candidates.json").read_text())
    return data["candidates"].get(key)


def _cmd_verify(args: argparse.Namespace) -> int:
    cfg = load_config()
    cand = _load_candidate(cfg, args.candidate)
    if cand is None:
        print(f"unknown candidate: {args.candidate}")
        return 2
    with Ledger(str(cfg.ledger_path), hmac_key=cfg.hmac_key) as led:
        report = run_verifier({**cand, "cr_id": f"cr-{args.candidate}"}, cfg.hmac_key, cfg.data_dir)
        led.append_payload("svc:verifier", "verifier_report", report.to_dict())
        d = decide(report, cand, cfg=cfg)
        led.append_payload("svc:approval", "decision", d.to_dict())
    steps_str = ", ".join(f"{s['name']}:{s['status']}" for s in report.steps)
    print(f"verify {args.candidate}: steps={steps_str}")
    print(f"  decision: {d.decision} ({', '.join(d.reasons)})")
    print(f"  tags: {','.join(report.framework_tags)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="slaicc",
        description="Self-Learning Agentic AI: Compliance and Control (PROPOSED demo).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ledger_p = sub.add_parser("ledger", help="evidence-ledger commands")
    ledger_sub = ledger_p.add_subparsers(dest="ledger_command", required=True)
    verify_p = ledger_sub.add_parser("verify", help="verify the hash-chained ledger")
    verify_p.add_argument(
        "--path", default=None, help="path to the ledger SQLite file (default: config)"
    )
    verify_p.set_defaults(func=_cmd_ledger_verify)

    gw_p = sub.add_parser("gateway", help="gateway enforcement commands")
    gw_sub = gw_p.add_subparsers(dest="gateway_command", required=True)
    check_p = gw_sub.add_parser("check", help="check an install/tool-call request")
    check_p.add_argument("--identity", default="agent:vela")
    check_p.add_argument("--kind", required=True, choices=["mcp", "plugin", "skill", "repo"])
    check_p.add_argument("--name", required=True)
    check_p.add_argument("--version", default="")
    check_p.add_argument("--digest", default="")
    check_p.set_defaults(func=_cmd_gateway_check)

    mc_p = sub.add_parser("memcheck", help="inline memory-write security check")
    mc_p.add_argument("--identity", default="agent:vela")
    mc_p.add_argument("--text", required=True)
    mc_p.add_argument("--blast-radius", dest="blast_radius", default="user",
                      choices=["user", "shared", "all", "capability"])
    mc_p.set_defaults(func=_cmd_memcheck)

    cl_p = sub.add_parser("classify", help="classify a change event into a tier")
    cl_p.add_argument("--identity", default="agent:vela")
    cl_p.add_argument("--event-id", dest="event_id", default="ev-1")
    cl_p.add_argument("--kind", required=True,
                      choices=["L1", "L2", "L3", "L4", "L5", "L6",
                               "memory", "prompt", "adapter", "tool"])
    cl_p.add_argument("--change-type", dest="change_type", default="update")
    cl_p.add_argument("--target", default="shared/lesson")
    cl_p.add_argument("--blast-radius", dest="blast_radius", default="user",
                      choices=["user", "shared", "all", "capability"])
    cl_p.add_argument("--permission", action="append", default=[])
    cl_p.add_argument("--topic", default=None)
    cl_p.add_argument("--touches-policy", dest="touches_policy", action="store_true")
    cl_p.set_defaults(func=_cmd_classify)

    v_p = sub.add_parser("verify", help="run the verifier pipeline + decision for a candidate")
    v_p.add_argument("--candidate", required=True)
    v_p.set_defaults(func=_cmd_verify)

    a_p = sub.add_parser("audit", help="run the governed audit over all stand-ins")
    a_p.set_defaults(func=_cmd_audit)

    r_p = sub.add_parser("release", help="shadow -> canary -> enforce (demo)")
    r_p.add_argument("--breach", action="store_true", help="force a canary breach")
    r_p.set_defaults(func=_cmd_release)

    d_p = sub.add_parser("demo", help="run the full end-to-end demo story")
    d_p.set_defaults(func=_cmd_demo)

    rep_p = sub.add_parser("report", help="render report.md and report.html from the ledger")
    rep_p.set_defaults(func=_cmd_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
