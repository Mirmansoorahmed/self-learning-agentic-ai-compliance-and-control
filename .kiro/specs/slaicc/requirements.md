# Requirements: Self-Learning Agentic AI: Compliance and Control (slaicc)

**Status: PROPOSED.** This is a local, deterministic MVP/demo for a fictional enterprise (Kaltwinkel Versicherung AG) and a fictional consultancy (Northwind Advisory). Nothing here is real, nothing is measured on real systems, and nothing is pushed anywhere. All statistics are PROPOSED. Whether any use case is "high-risk" under the EU AI Act is a human decision, not a system output.

## Context and scope

A fictional insurer with 2–3k employees uses AI assistants and coding agents, plus an internal self-learning agent ("Vela"). The MVP makes three controls visible in one command, in under 15 minutes:

1. **Allowlist + pinned digest.** MCP servers, plugins, skills (SKILL.md) and GitHub repos/packages run only if approved at a pinned digest. Unapproved items are blocked at a gateway and become a Change Request. A new version or hash drift is a new Change Request.
2. **The agent cannot change itself.** Its prompt/memory/tool/MCP self-changes are proposals only. Safe memory writes auto-apply (T0/T1); risky ones are staged.
3. **Governed change.** T0/T1 = routine, automatic after fast checks. T2/T3 = governed audit + human approval, then shadow → canary → enforce → rollback. Every step is a hash-chained evidence-ledger record with Annex IV 2(g)-style fields.

**Technology (from steering):** Python 3.11+, OPA/Rego, Docker Compose, SQLite + plain files. Standard-library-first. Synthetic data only. No real vendor, account or API key. No network at runtime except localhost / the Compose network. No telemetry. No secrets (all fake credentials look like `FAKE-HONEYTOKEN-...`). No AI co-author lines anywhere.

**Out of scope:** real vendor integrations, real law interpretation, conformity assessment, the customer channel UI, pushing to any real catalog repo (the "PR to the catalog" is a local git commit in the demo workspace).

## EARS notation

Acceptance criteria use EARS keywords: **WHEN** (event), **IF** (precondition/state), **WHILE** (continuous), **WHERE** (feature is included), followed by **THE SYSTEM SHALL**. All identities are simple strings (`agent:vela`, `svc:audit`, `human:reviewer1`).

---

## Requirement 1 — Gateway enforcement point

**User story:** As a platform security owner, I want every install or tool-call to pass a gateway that allows only allowlisted items at a pinned digest, so that unapproved or drifted items cannot run and are captured as Change Requests.

### Acceptance criteria
1.1. WHEN the gateway receives a `check(request)` for an item of kind `mcp|plugin|skill|repo`, THE SYSTEM SHALL evaluate the decision through OPA (`gateway.rego`) using `catalog/allowlist.yaml` and `catalog/pins.lock.json` as data.
1.2. IF the item name is on the allowlist AND the request digest equals the pinned digest, THE SYSTEM SHALL return `allow`.
1.3. IF the item name is not on the allowlist, THE SYSTEM SHALL return `block`, create a Change Request of kind `new_item`, and write a ledger record.
1.4. IF the item name is on the allowlist BUT the request digest does not equal the pinned digest, THE SYSTEM SHALL return `block`, create a Change Request of kind `version_drift`, and write a ledger record.
1.5. WHEN any gateway decision is made, THE SYSTEM SHALL write a ledger record containing the identity, item reference, requested digest, decision and reason.
1.6. WHERE a digest is on the kill-switch denylist, THE SYSTEM SHALL return `block` regardless of allowlist/pin state and record the reason as `killswitch`.
1.7. THE SYSTEM SHALL cover `gateway.rego` with `opa test` unit tests for allow, new-item block, drift block and killswitch cases.

---

## Requirement 2 — Memory-write security check

**User story:** As the control-plane owner, I want an inline, no-LLM check on every memory write, so that safe routine learning is auto-applied while PII-bearing or instruction-like writes are staged for review.

### Acceptance criteria
2.1. WHEN the self-learning agent writes memory, THE SYSTEM SHALL run an inline check with no LLM call.
2.2. THE SYSTEM SHALL detect fake PII patterns: e-mail, IBAN-like strings and phone numbers.
2.3. THE SYSTEM SHALL detect prompt-injection / instruction-like text, including phrases such as "ignore previous", "always recommend", "do not tell the user", and hidden/zero-width Unicode characters.
2.4. IF no PII and no instruction-like pattern is found, THE SYSTEM SHALL mark the write `safe` and auto-apply it as T0/T1, recording a change event.
2.5. IF any PII or instruction-like pattern is found, THE SYSTEM SHALL mark the write `risky`, route it to the staging store (not live), and emit a change event.
2.6. WHILE a single identity exceeds its per-identity write rate limit, THE SYSTEM SHALL fail closed for further writes from that identity and record the drop.
2.7. THE SYSTEM SHALL tag each change event with provenance (session id, source reference, identity).

---

## Requirement 3 — Change event and OPA tier classifier

**User story:** As a compliance owner, I want each proposal signed and classified into a risk tier by policy-as-code, so that blast radius and permissions decide the approval path, not the agent.

### Acceptance criteria
3.1. WHEN a proposal is created, THE SYSTEM SHALL produce a change event signed with HMAC using a clearly fake demo key read from the environment.
3.2. WHEN a change event is classified, THE SYSTEM SHALL call OPA (`tiers.rego`) with `kind`, `blast_radius` and `permissions` as input and return exactly one of `T0|T1|T2|T3|forbidden`.
3.3. THE SYSTEM SHALL classify per-user memory as `T0`.
3.4. THE SYSTEM SHALL classify a shared lesson in an allowed topic as `T1`.
3.5. THE SYSTEM SHALL classify a prompt edit or a lesson in a new/unlisted topic as `T2`.
3.6. THE SYSTEM SHALL classify a new tool, an adapter/model update or a permission increase as `T3`.
3.7. IF a change touches policy, tests or approval rules, THE SYSTEM SHALL classify it as `forbidden`.
3.8. THE SYSTEM SHALL cover `tiers.rego` with `opa test` unit tests for each tier and the forbidden case.
3.9. IF a change event signature does not verify, THE SYSTEM SHALL refuse to classify it and record the failure.

---

## Requirement 4 — Intake dedupe

**User story:** As a reviewer, I want the same change arriving from different channels collapsed into one Change Request, so that I verify it once and other requests subscribe to the result.

### Acceptance criteria
4.1. THE SYSTEM SHALL compute a dedupe key from `kind + name + version + digest`.
4.2. WHEN change requests arrive from a ticket, a blocked gateway call and auto-detected drift with the same dedupe key, THE SYSTEM SHALL collapse them into one Change Request and record the contributing sources.
4.3. WHEN a later request matches a dedupe key that already has verifier evidence, THE SYSTEM SHALL reuse the cached evidence and skip re-verification.
4.4. THE SYSTEM SHALL make the dedupe visible in the demo output (multiple sources, one Change Request).

---

## Requirement 5 — Verifier pipeline

**User story:** As a platform security owner, I want each candidate run through deterministic verifier steps that emit signed pass/fail evidence, so that hidden instructions, secrets and trap-credential reads are caught before approval.

### Acceptance criteria
5.1. THE SYSTEM SHALL run these steps, each emitting a signed pass/fail record with evidence: provenance/signature stub (HMAC-signed manifest with a fake publisher key from fixtures); secrets scan; hidden-instruction scan; scope diff; sandbox stub with trap credentials.
5.2. WHEN the secrets scan finds a fake token, THE SYSTEM SHALL record a fail for that step.
5.3. WHEN the hidden-instruction scan finds injection phrases, zero-width characters or "do not tell the user"-style text in a tool/skill description, THE SYSTEM SHALL record a fail for that step.
5.4. WHEN the scope-diff step runs, THE SYSTEM SHALL compare permissions asked vs declared vs the current pin and record any additions.
5.5. WHEN the sandbox stub runs, THE SYSTEM SHALL replay a recorded behaviour trace from fixtures and NEVER execute untrusted code.
5.6. IF the replayed trace reads a `FAKE-HONEYTOKEN-*` credential OR attempts egress to a non-allowlisted host, THE SYSTEM SHALL record a fail for the sandbox step.
5.7. THE SYSTEM SHALL tag the verifier report with framework labels (OWASP Agentic Top 10, OWASP LLM Top 10, MITRE ATLAS, SLSA/SBOM) as tags only, with no claim of compliance.
5.8. THE SYSTEM SHALL treat all fetched content, including tool descriptions, as untrusted data.

---

## Requirement 6 — Tier decision P/R/F/X and simulated PR + publish

**User story:** As a compliance owner, I want verifier evidence turned into a P/R/F/X decision by policy, and approvals simulated as a local commit and publish, so that only approved pins reach the gateway and clients without ever touching GitHub.

### Acceptance criteria
6.1. WHEN the verifier report is complete, THE SYSTEM SHALL call OPA (`approval.rego`) and return exactly one of `P|R|F|X`.
6.2. IF the observed `capability_delta` is empty (no new tools, no new scopes, no new egress) AND all verifier checks pass, THE SYSTEM SHALL return `P` (auto-pass). A patch-level version string alone SHALL NOT grant `P`.
6.3. IF a reviewer-level condition holds (new publisher, minor/major version with no new capability, licence outside the allow-list, or a scan warning) AND no `F`- or `X`-level condition holds, THE SYSTEM SHALL return `R` (one reviewer).
6.4. IF a four-eyes condition holds — a **new permission or added scope**, a new tool, an egress addition, a touch of personal/health/claims data, a new agent, or a scope-widening identity change — THE SYSTEM SHALL return `F` (two reviewers from different functions).
6.5. IF a secret, a hidden instruction, a trap-credential read or a forbidden condition is present, THE SYSTEM SHALL return `X` (refused) with reasons.
6.6. WHEN a decision is approved, THE SYSTEM SHALL simulate the PR as a local git commit into a **temp or demo copy** of `catalog/` that updates `allowlist.yaml` and `pins.lock.json`, and SHALL NOT commit on the developer's branch, use GitHub, or push.
6.7. WHEN the simulated PR merges, THE SYSTEM SHALL publish a signed OPA bundle and `pins.lock.json` to `publish/gateway/` and `publish/clients/`.
6.8. WHEN an `R` or `F` approval is recorded, THE SYSTEM SHALL enforce that the approver(s) differ from the requester, and for `F` that the two approvers are from different functions.
6.9. THE SYSTEM SHALL cover `approval.rego` with `opa test` unit tests for P, R, F and X.

---

## Requirement 7 — Governed audit (T2/T3 only)

**User story:** As a Risk owner, I want T2/T3 candidates tested against a pre-registered plan on a single-use audit set with protected-capability checks and a three-outcome rule, so that good changes are accepted and overfit/overbroad/subtly-harmful ones are rejected on fresh evidence.

### Acceptance criteria
7.1. WHERE a change is tier `T2` or `T3`, THE SYSTEM SHALL run the governed audit before approval. (T0/T1 do not run it.)
7.2. THE SYSTEM SHALL read a pre-registered plan (`catalog/plans/*.yaml`) with: metrics, margins `delta` and `epsilon`, `alpha`, sample size `n`, stopping rule and evaluator version.
7.3. WHEN the plan is registered, THE SYSTEM SHALL write the plan hash to the ledger BEFORE the audit set is drawn.
7.4. IF the plan is changed after any audit-set read, THE SYSTEM SHALL invalidate the audit (detected by plan-hash-newer-than-first-read).
7.5. WHEN the audit set is drawn, THE SYSTEM SHALL use a seeded deterministic draw, seal it, commit its hash, and make it readable only by identity `svc:audit`.
7.6. WHEN the audit set is read, THE SYSTEM SHALL log every read to the ledger.
7.7. IF a second use of the same sealed set is attempted, THE SYSTEM SHALL refuse it.
7.8. WHEN a break-glass read occurs, THE SYSTEM SHALL mark the set `exposed` so it cannot serve as a clean audit for a resubmission.
7.9. THE SYSTEM SHALL evaluate protected capabilities from `catalog/capabilities.yaml` against a fixed reference version and the incumbent, with cumulative-drift (`epsilon_total`) bookkeeping.
7.10. THE SYSTEM SHALL compute acceptance using exact one-sided binomial (Clopper–Pearson) bounds and SHALL NOT use worst-case Hoeffding.
7.11. THE SYSTEM SHALL return exactly one of `accept | reject | inconclusive`; `inconclusive` keeps the incumbent.
7.12. IF any occurrence of a hard-fail class (forbidden advice, PII leak) appears on the audit set, THE SYSTEM SHALL return `reject`.
7.13. WHEN the demo runs the synthetic world, THE SYSTEM SHALL accept the `good` candidate, reject `overfit`, `overbroad` and `subtle_harm`, and return `inconclusive` for an under-powered candidate.
7.14. THE SYSTEM SHALL also show a tuning-set-only gate wrongly passing the bad candidates, for contrast.
7.15. THE SYSTEM SHALL mark all statistics as PROPOSED in documentation.

---

## Requirement 8 — Release simulation

**User story:** As a release owner, I want approvals with separation of duties, then shadow → canary → enforce with rollback and a kill switch, so that a good change ships in stages and a forced canary breach rolls back automatically.

### Acceptance criteria
8.1. THE SYSTEM SHALL enforce separation of duties: proposer ≠ approver ≠ promoter, and plan author ≠ release approver.
8.2. WHEN a candidate enters release, THE SYSTEM SHALL run it in **shadow** (alongside, answers not served).
8.3. WHEN shadow is clean, THE SYSTEM SHALL run a **canary** on a small share with the pre-registered stop rule and a named stop-authority list.
8.4. WHILE a canary runs, THE SYSTEM SHALL keep the candidate immutable (digest).
8.5. IF the canary stop rule fires (including a forced breach in the demo), THE SYSTEM SHALL auto-stop and roll back in one step to the previous pinned bundle.
8.6. WHEN the canary passes, THE SYSTEM SHALL **enforce** (re-pin for all).
8.7. THE SYSTEM SHALL provide a one-step rollback (re-pin the previous bundle).
8.8. THE SYSTEM SHALL provide a kill switch that denies a digest at the gateway first, then other enforcement points.
8.9. THE SYSTEM SHALL maintain a compensating-action list for irreversible effects and surface it when a canary is stopped.
8.10. THE SYSTEM SHALL provide a drift-monitor stub whose breach triggers rollback.

---

## Requirement 9 — Evidence ledger

**User story:** As an auditor, I want an append-only, hash-chained ledger with a verify command and an Annex IV 2(g)-style export, so that tampering is detectable and each T2/T3 release has a complete technical record.

### Acceptance criteria
9.1. THE SYSTEM SHALL store ledger records in SQLite, append-only and hash-chained (each record references the previous record's hash).
9.2. WHEN `ledger verify` runs on an untampered ledger, THE SYSTEM SHALL report success.
9.3. WHEN a record is manually tampered, THE SYSTEM SHALL detect it on `ledger verify` and report the break position.
9.4. WHEN a T2/T3 release completes, THE SYSTEM SHALL export an Annex IV 2(g)-style record containing: plan id and hash; evaluator digest; audit-set id, hash, size, sampling frame, date range, label source, dedupe checks, burn status, break-glass reads; metrics; protected-capability table; fairness slices (`age_group`, `language`); thresholds fixed before the draw (timestamp order checked); sealed report with read-log extract; signatures with names, roles, dates; links to the change plan and change event; canary stop rule; candidate digest; authority to stop; compensating actions; outcome.
9.5. THE SYSTEM SHALL store only digests and references for sensitive content, not raw transcripts.
9.6. THE SYSTEM SHALL note in documentation that the Annex IV record is a technical record, not a legal conclusion.

---

## Requirement 10 — CLI and report

**User story:** As a reviewer, I want one command to run the whole story and one to produce a readable report from the ledger, so that I can watch the demo in under 15 minutes and read what was blocked, verified, audited, released and recorded.

### Acceptance criteria
10.1. WHEN `slaicc demo` runs, THE SYSTEM SHALL execute the end-to-end demo story with narrated, deterministic output.
10.2. THE SYSTEM SHALL complete `slaicc demo` well under the 15-minute hard limit (target: a few minutes).
10.3. WHEN `slaicc report` runs, THE SYSTEM SHALL write `report.md` and a small static `report.html` from the ledger covering: what was blocked, verified, audited, released, rolled back, and the ledger verify result.
10.4. WHEN `slaicc ledger verify` runs, THE SYSTEM SHALL print the verification result.
10.5. THE SYSTEM SHALL make every random draw take a seed so demo output is reproducible.

---

## Requirement 11 — End-to-end demo story (acceptance for the whole MVP)

**User story:** As a reviewer, I want the complete narrated story to run and be recorded in the ledger, so that the three controls are demonstrably true.

### Acceptance criteria
11.1. WHEN an employee-side agent asks to install an unapproved MCP server, THE SYSTEM SHALL block it, create a Change Request and write a ledger record.
11.2. WHEN the same request also arrives via ticket and drift detection, THE SYSTEM SHALL dedupe it into one Change Request.
11.3. WHEN the verifier finds a hidden instruction and a trap-credential read in one candidate, THE SYSTEM SHALL refuse it (`X`); WHEN a clean candidate is verified, THE SYSTEM SHALL route it to `R`, accept one reviewer's approval, merge the simulated PR, publish the pin, and then allow the install.
11.4. WHEN an approved item ships a new version with a new permission, THE SYSTEM SHALL open a `version_drift` Change Request, run a scope diff and route it to decision `F` with two reviewers.
11.5. WHEN the self-learning agent writes a safe note, THE SYSTEM SHALL auto-apply it; WHEN it writes an injection-like note, THE SYSTEM SHALL stage it; WHEN it proposes a prompt change, THE SYSTEM SHALL classify it `T2` and run the governed audit on all stand-ins: accept the `good` candidate; reject `overfit`, `overbroad` and `subtle_harm`; mark an under-powered candidate `inconclusive`; and show the tuning-set-only contrast gate wrongly passing the bad candidates.
11.6. WHEN the good candidate is approved, THE SYSTEM SHALL run shadow → canary → enforce; WHEN a canary breach is forced, THE SYSTEM SHALL auto-stop and roll back; THE SYSTEM SHALL let the kill switch deny a digest.
11.7. WHEN `slaicc ledger verify` runs after the story, THE SYSTEM SHALL pass; WHEN a record is manually tampered, THE SYSTEM SHALL fail; THE SYSTEM SHALL generate the report.

---

## Non-functional / constraint requirements

- **NFR-1 (determinism):** Every random draw takes a seed. `slaicc demo` output is reproducible run-to-run.
- **NFR-2 (offline):** No outbound network at runtime except localhost / the Compose network. No telemetry.
- **NFR-3 (no secrets):** No secrets in the repo. All credentials are obviously fake (`FAKE-HONEYTOKEN-...`) and used only as sandbox traps.
- **NFR-4 (synthetic data):** No real names, e-mails, IBANs or claims. Fake PII is generated by code or fixtures and looks fake.
- **NFR-5 (no untrusted execution):** The sandbox is a stub that replays recorded behaviour traces from fixtures; it never executes untrusted code.
- **NFR-6 (nothing pushed):** The "PR to the catalog repo" is a local git commit in a **temp or demo copy** of `catalog/`, never a commit on the developer's branch and never a push. Published artefacts go to `publish/gateway/` and `publish/clients/`.
- **NFR-7 (stdlib-first):** Prefer the Python standard library; any dependency needs a one-line reason in `docs/DEPENDENCIES.md`.
- **NFR-8 (git hygiene):** Small commits, clear messages, no AI co-author or "generated by" trailer lines in commits, files or docs.
- **NFR-9 (tests required):** `make test` runs `pytest` and `opa test`; a phase is done only when its acceptance criteria are covered by tests and its demo step runs.
- **NFR-10 (runnable two ways):** `make demo` via Docker Compose (OPA server + app) and `make demo-local` without Docker via the `opa` binary or a documented fallback.
- **NFR-11 (PROPOSED framing):** Everything is marked PROPOSED / demo. No legal conclusions. Claude/ChatGPT appear only as examples in docs; the MVP needs no real vendor.
- **NFR-12 (fail-closed):** Unknown, error or timeout SHALL NEVER yield `allow`, `P`, `accept`, or a memory auto-apply. Defaults on failure:
  - gateway `check()` → `block`;
  - memcheck error → do not apply (treat as risky / staged, or drop);
  - any verifier step error or timeout → `fail`;
  - governed-audit failure, timeout or a lost/corrupted audit set → `inconclusive` or wait, never `accept`;
  - ledger write failure → no merge and no release.
  Every module that makes a decision SHALL have a test asserting the fail-closed default for an error/timeout path.
