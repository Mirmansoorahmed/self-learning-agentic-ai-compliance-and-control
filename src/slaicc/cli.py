"""slaicc command-line interface (PROPOSED demo).

Phase 0 wires only `slaicc ledger verify`. Other commands (demo, report,
gateway, audit, release) are added in their own phases.
"""

from __future__ import annotations

import argparse
import sys

from .config import load_config
from .ledger import Ledger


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

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
