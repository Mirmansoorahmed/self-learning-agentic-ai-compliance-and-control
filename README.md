# Self-Learning Agentic AI: Compliance and Control (slaicc)

**Status: PROPOSED / demo.** A local, deterministic demonstration of governing a
self-learning agent and its supply chain for a **fictional** enterprise
(Kaltwinkel Versicherung AG), by a **fictional** consultancy (Northwind Advisory).
Everything is synthetic. Nothing is measured on real systems, nothing is pushed,
and no statement here is a legal conclusion. Whether any use case is "high-risk"
under the EU AI Act is a human decision, never a system output.

![Architecture: a gateway allows only approved, pinned MCP servers, plugins, skills and GitHub repos or packages, and routes unapproved items into verification; the self-learning agent's own changes are proposals that go through a governed audit and approval.](docs/diagrams/architecture-v2-final.png)

See [`docs/DESIGN.md`](docs/DESIGN.md), [`docs/EGE-COMPARISON.md`](docs/EGE-COMPARISON.md),
the architecture diagram above, and the spec under `.kiro/specs/slaicc/`.

## What it shows (three controls)

1. **Allowlist + pinned digest.** MCP servers, plugins, skills and repos run only
   if allowlisted at a pinned digest. Unapproved or drifted items are blocked at
   the gateway and become a Change Request.
2. **The agent cannot change itself.** Memory/prompt/tool self-changes are
   proposals. Safe memory writes auto-apply (T0/T1); risky ones are staged.
3. **Governed change.** T0/T1 auto after fast checks; T2/T3 get a governed audit
   (pre-registered plan, single-use audit set, protected-capability check,
   accept/reject/inconclusive) + human approval, then shadow → canary → enforce →
   rollback. Every step is a hash-chained evidence-ledger record with an
   Annex IV 2(g)-style export.

## Quickstart (about 5 minutes)

Requires Python 3.11+. No third-party runtime packages, no network.

```bash
# run the whole story (deterministic, a few seconds)
make demo

# render the evidence report from the ledger
make report            # writes report.md and report.html

# verify the hash-chained ledger
PYTHONPATH=src python3 -m slaicc.cli ledger verify

# run the test suite (pytest + opa tests; opa tests skip if `opa` is absent)
make test
```

`make demo-local` runs the same demo without Docker. `demo/run_demo.sh` runs the
demo then the report. The expected demo output is pinned in
`demo/expected_output.md` and checked by a golden test.

## Demo story

A blocked unapproved MCP install → the same request deduped from three channels →
a verifier that refuses a candidate with a hidden instruction and a trap-credential
read while passing a clean one (one reviewer, simulated PR, publish) → a version
drift that adds a permission routed to four-eyes (F) → a self-learning agent whose
safe memory auto-applies, injection-like memory is staged, and prompt change goes
through a governed audit (good accepted; overfit/overbroad/subtle-harm rejected;
an under-powered plan inconclusive; a tuning-set-only gate shown wrongly passing
the bad ones) → shadow → canary (forced breach → auto-stop + rollback) → enforce →
kill switch → `ledger verify`.

## Policies (OPA/Rego) and the Python mirror

Decisions live as policy-as-code in `catalog/policies/` (`gateway.rego`,
`tiers.rego`, `approval.rego`, each with `*_test.rego`). When the `opa` binary is
present, `make test` runs `opa test` and the app evaluates through OPA. When it is
absent (e.g. an offline sandbox), the app uses an equivalent Python mirror
(`src/slaicc/policy_mirror.py`) that honours the same input/output contracts, so
the demo is fully runnable offline. The Rego files remain the source of truth.

## Layout

```
src/slaicc/       gateway, memcheck, changes, intake, verifier, audit, release,
                  ledger, report + models/config/signing/opa/catalog/yamlmini
catalog/          allowlist.yaml, pins.lock.json, capabilities.yaml, plans/, policies/
data/synthetic/   candidates + behaviour traces + the synthetic claims world
publish/          published enforcement artefacts (git-ignored): gateway/, clients/
demo/             run_demo.sh, expected_output.md
tests/            pytest mirrors src/
```

## Limits

See [`docs/LIMITS.md`](docs/LIMITS.md). In short: fake HMAC signing (no real PKI),
a sandbox that replays recorded traces (never executes untrusted code), a local
git commit in a temp copy instead of a real PR, and PROPOSED statistics (exact
Clopper–Pearson bounds) that need a statistician's sign-off.
