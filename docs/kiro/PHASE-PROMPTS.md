# PHASE-PROMPTS (paste one per phase, after the spec is approved)

Use in order. Paste the **common footer** after each prompt. One phase per Kiro session or task run. Review with `REVIEW-CHECKLIST.md` before starting the next phase.

**Common footer (add to every phase prompt):**
> Follow the steering files. Synthetic data only, no secrets, no network beyond localhost, nothing pushed, no AI co-author lines. Only touch what this phase needs. Run `make test` and the phase demo step. Then stop and report: files changed, tests run with results, demo output, anything you simulated, open questions.

---

## Phase 0: Foundations
> Implement Phase 0 from `tasks.md`: scaffold (Makefile, pyproject, Compose with OPA), shared models, config, the hash-chained ledger with `append`, `verify` and a tamper test, and checks that fail the build on secrets-like strings or co-author trailers. Done when `make test` is green and `slaicc ledger verify` passes on a fresh ledger and fails after a manual edit.

## Phase 1: Gateway enforcement
> Implement Phase 1: gateway `check()` for kinds mcp, plugin, skill, repo; `gateway.rego` with `opa test`; allowlist + pinned digest check; block creates a Change Request (new_item or version_drift) and a ledger record. Done when approved+pinned is allowed, unapproved and wrong-digest are blocked, and the demo step 1 output matches `demo/expected_output.md`.

## Phase 2: Memory check, change event, tier classifier
> Implement Phase 2: memory-write security check (fake PII, injection patterns, rate limit; safe -> auto-apply, risky -> staged), signed change events, `tiers.rego` returning T0-T3 or forbidden with tests. Done when a safe note is auto-applied, an injection-like note is staged, and the classifier table in the spec passes as Rego tests.

## Phase 3: Intake, verifier, P/R/F/X, simulated PR
> Implement Phase 3: dedupe into one Change Request; verifier steps (signature stub, secrets scan, hidden-instruction scan, scope diff, sandbox trace replay with trap creds; never run untrusted code); `approval.rego` for P/R/F/X; simulated PR as a local git commit into `catalog/`; publish bundle + pin file. Done when demo steps 2-4 behave as specified and each verifier step has a pass and a fail fixture.

## Phase 4: Governed audit
> Implement Phase 4: pre-registered plan (hash in ledger before the draw), single-use sealed audit set with read log and break-glass exposure, protected-capability check with drift bookkeeping, outcomes accept/reject/inconclusive with exact binomial bounds, synthetic world with good, overfit, overbroad, subtle_harm and under-powered candidates. Done when each candidate gets the expected outcome with a fixed seed, a second audit-set use is refused, and a plan edited after a read invalidates the audit.

## Phase 5: Release simulation
> Implement Phase 5: approval with separation-of-duties checks, shadow, canary with pre-registered auto-stop and a named stop-authority list, enforce, one-step rollback, drift stub, kill switch, compensating-action list. Done when a forced canary breach stops and rolls back, a proposer cannot approve its own change, and the kill switch blocks a digest at the gateway.

## Phase 6: Demo and report
> Implement Phase 6: `slaicc demo` (end-to-end story, narrated), `slaicc report` (`report.md` + static `report.html`), Annex IV 2(g)-style record export per T2/T3 release, README quickstart, `docs/LIMITS.md`, `demo/expected_output.md`. Done when a fresh clone runs `make demo` in under 15 minutes, `slaicc ledger verify` passes, the report lists blocked/verified/audited/released/rolled-back items, and `make test` is green.
