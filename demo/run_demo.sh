#!/usr/bin/env bash
# Run the slaicc end-to-end demo and then render the report.
# Offline, deterministic, nothing pushed (PROPOSED / synthetic demo).
set -euo pipefail

cd "$(dirname "$0")/.."

echo ">> slaicc demo"
PYTHONPATH=src python3 -m slaicc.cli demo

echo ""
echo ">> slaicc report"
PYTHONPATH=src python3 -m slaicc.cli report

echo ""
echo ">> ledger verify"
PYTHONPATH=src python3 -m slaicc.cli ledger verify
