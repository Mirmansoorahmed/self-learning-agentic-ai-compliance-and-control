# SPEC-PROMPT (paste into a new Kiro spec session)

**Before pasting:** clone `Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control`. Add the steering files from `STEERING.md` as `.kiro/steering/product.md`, `tech.md` and `structure.md`. `docs/` already has `DESIGN.md`, `EGE-COMPARISON.md` and `diagrams/architecture-v2-final.png`. Do not push anything until review.

---

**PASTE FROM HERE**

Create a Kiro **spec** (requirements.md, design.md, tasks.md) for an MVP called **self-learning-agentic-ai-compliance-and-control**. Read the steering files and `docs/DESIGN.md` + `docs/diagrams/architecture-v2-final.png` first. **Write the spec only. Do not write code. Stop when the spec is done and wait for my review.**

## Goal
A local, deterministic demo (under 15 minutes, one command) of "Self-Learning Agentic AI: Compliance and Control" for a fictional enterprise (Kaltwinkel Versicherung AG, 2-3k employees using AI assistants and coding agents, plus an internal self-learning agent "Vela"). Fictional framing by "Northwind Advisory". Python + OPA/Rego + Docker Compose. Synthetic data only. No real vendors, no secrets, no network beyond localhost, nothing pushed.

## Three controls the demo must make visible
1. **Allowlist + pinned digest.** MCP servers, plugins, skills (SKILL.md) and GitHub repos/packages run only if approved at a pinned digest. Unapproved = blocked at the gateway, a Change Request is created. A new version or hash drift = a new Change Request.
2. **The agent cannot change itself.** Its prompt/memory/tool/MCP self-changes are proposals only. Safe memory writes are auto-applied (T0/T1). Risky ones are staged.
3. **Governed change.** T0/T1: auto after fast checks. T2/T3: governed audit + human approval, then shadow, canary, enforce, rollback. Every step goes to a hash-chained evidence ledger.

## Components (one module each; names match the diagram)
1. **Gateway (enforcement point).** `check(request)` for install or tool-call of kind `mcp|plugin|skill|repo`. Decision via OPA (`gateway.rego`): allow only if in `catalog/allowlist.yaml` and digest equals the pin in `catalog/pins.lock.json`. Otherwise `block`, create a Change Request (kind `new_item` or `version_drift`) and write a ledger record. Every decision is logged.
2. **Memory-write security check.** Inline, no LLM. Detects fake PII patterns (e-mail, IBAN-like, phone) and prompt-injection / instruction-like text ("ignore previous", "always recommend", hidden unicode). Output: `safe -> auto-apply (T0/T1)` or `risky -> staged for review` (becomes a change event). Rate limit per identity.
3. **Change event + OPA tier classifier.** A signed (HMAC with a demo key from env, clearly fake) change event for each proposal. `tiers.rego` in `catalog/policies/` returns `T0|T1|T2|T3|forbidden` from kind, blast radius and permissions. Examples: per-user memory = T0; shared lesson in an allowed topic = T1; prompt edit or new topic = T2; new tool, adapter update or permission increase = T3; anything touching policy or tests = forbidden. Policies are unit-tested with `opa test`.
4. **Intake: dedupe.** Same request from ticket, blocked call or auto-detected drift collapses into one Change Request (key: kind + name + version + digest). Show the dedupe in the demo.
5. **Verifier pipeline** (steps, each emits a signed pass/fail record with evidence):
   - provenance/signature stub (HMAC-signed manifest with a fake publisher key in fixtures);
   - secrets scan (fake tokens only);
   - hidden-instruction scan of tool/skill descriptions (injection phrases, zero-width characters, "do not tell the user");
   - scope diff (permissions asked vs declared vs current pin);
   - sandbox stub with trap credentials: replays a recorded behaviour trace from fixtures and fails on a read of `FAKE-HONEYTOKEN-*` or egress to a non-allowlisted host. **Never execute untrusted code.**
   Framework tags on the report: OWASP Agentic Top 10, OWASP LLM Top 10, MITRE ATLAS, SLSA/SBOM (tags only, no claims of compliance).
6. **Tier decision P/R/F/X.** `approval.rego`: **P** auto-pass (patch, empty scope diff, all checks pass), **R** one reviewer, **F** two reviewers from different functions, **X** refused (secret found, hidden instruction, trap hit, forbidden). On approval, simulate the PR: a local git commit into `catalog/` (allowlist + pin updated). **Do not use GitHub or push.** Then publish: signed OPA bundle + `pins.lock.json` to the "gateway" and a "clients" folder.
7. **Governed audit (T2/T3 only).** Reuse the idea from `docs/EGE-COMPARISON.md` and the synthetic lab (a deterministic synthetic world, candidate stand-ins: good, overfit, overbroad, subtle_harm). Implement:
   - **pre-registered plan** (`catalog/plans/*.yaml`: metrics, margins delta/epsilon, alpha, n, stopping rule, evaluator version). Its hash is written to the ledger **before** the audit set is drawn. A plan changed after a read invalidates the audit;
   - **single-use audit set**: seeded draw, sealed, hash committed, readable only by identity `svc:audit`; every read is logged; a second use is refused; a break-glass read marks it exposed;
   - **protected-capability check** from `catalog/capabilities.yaml` against a fixed reference version and the incumbent, with cumulative-drift bookkeeping;
   - **three outcomes**: accept / reject / inconclusive (inconclusive keeps the incumbent). Use exact one-sided binomial (Clopper-Pearson) bounds, no worst-case Hoeffding. Hard-fail classes: any occurrence = reject. Statistics are PROPOSED; mark that in docs.
   - Demo must show: the good candidate accepted; the overfit, overbroad and subtle_harm candidates rejected; an under-powered one inconclusive; a tuning-set-only gate wrongly passing the bad ones for contrast.
8. **Release simulation.** Approval with separation of duties (proposer != approver != promoter; plan author != release approver), **shadow** (runs alongside, answers not served), **canary** (small %, auto-stop by the pre-registered rule, a named stop authority list), **enforce** (re-pin for all), **rollback** (one step), a **drift monitor** stub, and a **kill switch** (deny a digest at the gateway first). Canary candidate is immutable; irreversible effects have a compensating-action list.
9. **Evidence ledger.** SQLite append-only, hash-chained, `verify` detects tampering. Each T2/T3 release exports an **Annex IV 2(g)-style record**: plan id and hash; evaluator digest; audit-set id, hash, size, sampling frame, date range, label source, dedupe checks, burn status, break-glass reads; metrics; protected-capability table; fairness slices (age_group, language); thresholds fixed before the draw (timestamp order checked); sealed report with read-log extract; signatures with names, roles, dates; links to change plan and change event; canary stop rule; candidate digest; authority to stop; compensating actions; outcome. Note in docs: this is a technical record, not a legal conclusion.
10. **CLI + report.** `slaicc demo` runs the story end to end with narrated output (target runtime a few minutes; hard limit 15). `slaicc report` writes `report.md` and a small static `report.html` from the ledger: what was blocked, verified, audited, released, rolled back, and the ledger verify result.

## Demo story (acceptance for the whole MVP)
1. An employee-side agent asks to install an unapproved MCP server -> **blocked**, Change Request created, ledger record.
2. The same request arrives via ticket and drift detection -> **deduped** into one Change Request.
3. Verifier finds a hidden instruction and a trap-cred read in one candidate -> **X refused**. A clean candidate -> **R**, one reviewer approves, simulated PR merges, pin published, install now **allowed**.
4. An approved item ships a new version with a new permission -> **version drift CR**, scope diff, tier **F**, two reviewers.
5. The self-learning agent writes memory: a safe note is auto-applied; an injection-like note is staged. It proposes a prompt change -> tier **T2** -> governed audit -> accept for the good one; the overfit one rejected; an under-powered one inconclusive.
6. Approval -> shadow -> canary (forced breach triggers auto-stop and rollback) -> enforce for the good one. Kill switch denies a digest.
7. `slaicc ledger verify` passes; after a manual tamper it fails. The report is generated.

## Spec deliverables and format
- **requirements.md**: user stories with EARS-style acceptance criteria per component and one end-to-end requirement for the demo story.
- **design.md**: architecture, module boundaries, data models (Change Request, change event, audit plan, ledger record, Annex IV record), OPA input/output contracts, the demo script, threat/abuse cases, limits (what is simulated).
- **tasks.md**: phased tasks, each with acceptance criteria and the tests that prove it:
  - **Phase 0** Foundations: scaffold, models, config, ledger core + verify, Docker Compose with OPA, Makefile, steering-compliance checks (no secrets, no co-author lines).
  - **Phase 1** Gateway enforcement: allowlist + pin check, block + Change Request, Rego tests.
  - **Phase 2** Memory-write check, change event, OPA tier classifier (T0-T3, forbidden).
  - **Phase 3** Intake dedupe, verifier pipeline, P/R/F/X decision, simulated PR + publish.
  - **Phase 4** Governed audit on the synthetic world (plan, single-use set + read log, protected capabilities, three outcomes).
  - **Phase 5** Release simulation: approval SoD, shadow, canary + stop, enforce, rollback, kill switch, drift stub.
  - **Phase 6** Demo + report: `slaicc demo`, `report.md/html`, README, LIMITS.md, expected output, final full test run.
- Each phase ends with a runnable demo step and green `make test`.

## Constraints (restate in the spec)
Synthetic data only. No real vendor needed. No network except localhost. No secrets. No AI co-author lines. Tests required. Mark everything PROPOSED. Keep the spec concise: no more than what is needed to build the MVP.

**Stop after the spec. Do not implement. Summarise open questions and wait.**
