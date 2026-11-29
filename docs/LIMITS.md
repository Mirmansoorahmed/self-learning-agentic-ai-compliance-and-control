# Limits (what is simulated)

**Status: PROPOSED / demo.** This project is a local, deterministic demonstration.
Nothing here is measured on real systems and nothing is a legal conclusion.

## Phase 0 (foundations) limits
- **Signing** uses clearly-fake HMAC demo keys (`FAKE-...`), not a real PKI or
  Sigstore. It demonstrates tamper-evidence, not production cryptography.
- **The ledger** is a single local SQLite file with an application-level hash
  chain. It is append-only by convention and by the `append()` API; a database
  administrator with direct file access can still edit rows — which is exactly
  what `verify` is designed to detect (and what the tamper test exercises).
- **`opa test`** is skipped cleanly when the `opa` binary is not installed. In
  that case `make test` runs the Python suite only. Rego policies and their
  tests arrive in later phases.
- **No network** is used at runtime beyond localhost / the Compose network.
- **Nothing is pushed.** The simulated "PR to the catalog" (later phases) is a
  local git commit in a temp/demo copy of `catalog/`.
- **Synthetic data only.** No real names, e-mails, IBANs or claims. Fake
  credentials look like `FAKE-HONEYTOKEN-...`.

## Steering-compliance check limits
- The check in `tools/compliance_check.py` is a small, explainable, stdlib-only
  scanner for secret-looking strings, co-author/generated-by trailers and
  real-looking PII. It is a guardrail, not a secrets vault or a DLP product, and
  can produce false negatives on well-obfuscated content.

## Full-system limits (what is simulated)

- **OPA vs the Python mirror.** The `.rego` policies in `catalog/policies/` are
  the source of truth and run under `opa test` / the OPA server. When the `opa`
  binary is absent, the app evaluates an equivalent Python mirror
  (`src/slaicc/policy_mirror.py`) with the same input/output contracts. Both are
  kept in step by shared tests; the mirror exists so the demo runs offline.
- **Verifier sandbox.** The sandbox step replays recorded behaviour traces from
  `data/synthetic/behaviour_traces.json`. It NEVER executes untrusted code and
  detects only what a trace encodes (honeytoken reads, non-allowlisted egress).
- **Simulated PR.** Approval "merges" by committing to a temp copy of `catalog/`
  with local git. It never touches the developer's branch, GitHub, or a remote.
  Published artefacts go to `publish/gateway/` and `publish/clients/`.
- **Governed-audit statistics are PROPOSED.** Acceptance uses an exact one-sided
  binomial (Clopper–Pearson) lower bound, computed with a stdlib continued
  fraction — no third-party stats library and no worst-case Hoeffding. The
  synthetic world, margins (delta/epsilon), alpha and sample sizes are planning
  aids chosen for the demo, not validated for any real system. They need a
  statistician's sign-off (see `docs/DESIGN.md` §13.2).
- **Protected-capability list** is only as complete as its entries; anything
  unlisted is not protected.
- **Annex IV 2(g)-style record** is a technical record designed so the question
  can be answered later; it is NOT a legal conclusion.
- **Determinism.** Every random draw is seeded; `make demo` output is reproducible
  and pinned in `demo/expected_output.md`.

Further design-level limits are in `.kiro/specs/slaicc/design.md` (section 11).
