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

Further limits for later phases are listed in `.kiro/specs/slaicc/design.md` (section 11).
