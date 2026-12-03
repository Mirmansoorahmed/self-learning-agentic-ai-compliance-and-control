# Design: Self-Learning Agentic AI: Compliance and Control (slaicc)

**Status: PROPOSED.** Local, deterministic MVP. Fictional client (Kaltwinkel Versicherung AG) and consultancy (Northwind Advisory). Synthetic data only, no real vendor, no network beyond localhost, nothing pushed. All statistics are PROPOSED; "high-risk under the EU AI Act" is a human decision, never a system output. Source of truth for behaviour: `docs/DESIGN.md` and `docs/diagrams/architecture-v2-final.png`; comparison basis: `docs/EGE-COMPARISON.md`.

## 1. Overview

The MVP is a single Python package (`slaicc`) with one module per diagram box, a set of OPA/Rego policies under `catalog/policies/`, synthetic fixtures under `data/synthetic/`, and a CLI that drives the whole demo. OPA runs either as a server (Docker Compose) or via the `opa` binary (`demo-local`); the Python code treats OPA as a decision service behind one thin adapter so the two run modes share code.

The system has a **data plane** (live, per request: gateway, memory-write firewall) and a **control plane** (async, per change: change event, classifier, intake/dedupe, verifier, governed audit, approval, release, drift, ledger). The agent can propose but never approve its own change and never writes policy or tests.

```
DATA PLANE (live)                         CONTROL PLANE (async, per change)
employee/agent --install/tool-call--> gateway ---block--> intake (dedupe) --> verifier --> approval(P/R/F/X)
                                         |  allow                                   |            |
agent --memory write--> memcheck --safe--> auto-apply (T0/T1)                       |         simulated PR
                          |  risky                                                  |            |  commit+publish
                          v                                                     change event --> tiers(T0..forbidden)
                       staging ---------------------------------------------------->  T2/T3 --> governed audit
                                                                                                    |
                                                                             accept --> release: shadow->canary->enforce
                                                                                                    |  rollback / killswitch
                                                                                            evidence ledger (hash-chained)
```

## 2. Module boundaries

Package layout (mirrors `structure.md`). One module per control; names match the diagram boxes.

```
src/slaicc/
  models.py        # dataclasses: ChangeRequest, ChangeEvent, AuditPlan, LedgerRecord, AnnexIVRecord, VerifierReport, Decision
  config.py        # seeds, paths, demo HMAC keys (fake), OPA mode (server|binary)
  opa.py           # thin OPA adapter: evaluate(policy, input) -> decision, for server and binary modes
  signing.py       # HMAC sign/verify with clearly-fake demo keys
  cli.py           # slaicc demo | report | ledger verify | (sub-commands per phase)
  gateway/         # enforcement MODULE (code): check(request) -> allow | block + CR; reads allowlist + pins via gateway.rego
  memcheck/        # inline PII + instruction-pattern + rate-limit check; safe->apply, risky->staging
  changes/         # change-event build/sign/verify; tier classify via tiers.rego
  intake/          # normalise + dedupe to one ChangeRequest; evidence reuse by digest
  verifier/        # ordered deterministic steps; each emits a signed pass/fail record
  audit/           # pre-registered plan, single-use set + read log, protected caps, 3 outcomes, Clopper-Pearson
  release/         # approval SoD, shadow, canary + stop, enforce, rollback, killswitch, drift stub
  ledger/          # SQLite append-only hash chain + verify + Annex IV export
  report/          # report.md + report.html from the ledger
catalog/
  allowlist.yaml   # kind|name|version|digest|scopes
  pins.lock.json   # name -> pinned digest
  capabilities.yaml# protected capabilities + epsilon
  plans/           # pre-registered audit plans (yaml)
  policies/        # gateway.rego memory.rego tiers.rego approval.rego + *_test.rego
data/synthetic/    # fixture items, attack samples, behaviour traces, synthetic claims world
publish/           # published enforcement artefacts (NOT source): gateway/ and clients/ (signed OPA bundle + pins)
demo/              # run_demo.sh, expected_output.md
tests/             # pytest mirrors src/
```

> Note: `src/slaicc/gateway/` is the enforcement **module** (Python). Published artefacts go to the top-level `publish/gateway/` and `publish/clients/` folders. The two are distinct; publishing never writes into `src/`.

**Dependency rule:** `gateway`, `memcheck`, `changes`, `intake`, `verifier`, `audit`, `release`, `report` depend on `models`, `config`, `signing`, `ledger` and `opa`; they do not depend on each other except through the CLI orchestration and the ledger. This keeps modules testable in isolation.

## 3. Data models

All models are plain dataclasses, JSON-serialisable, with a stable field order for deterministic hashing. Digests are SHA-256 over canonical JSON. Signatures are HMAC-SHA256 with a fake demo key.

**ChangeRequest**
`cr_id, kind(mcp|plugin|skill|repo|memory|prompt|tool|adapter), name, version, digest, dedupe_key, sources[](ticket|blocked_call|drift|pr|form), requested_scopes[], data_classes[](none|internal|personal|health|claims), status, created_at`.
`dedupe_key = sha256(kind + "|" + name + "|" + version + "|" + digest)`.

**ChangeEvent**
`event_id, agent_id, kind(L1..L6 or supply-chain kind), change_type(add|update|delete|rebuild|propose_tool), target, content_digest, diff_ref, blast_radius(user|shared|all|capability), permissions[], provenance{session_id, source_uri, identity}, timestamp, signature`.

**AuditPlan** (`catalog/plans/*.yaml`)
`plan_id, candidate_class, metrics[], primary_metric, delta, epsilon, epsilon_total, alpha, n, stopping_rule, evaluator_version, hard_fail_classes[], fairness_slices[], reference_version, created_at`. Plan hash = SHA-256 of canonical YAML/JSON.

**AuditResult**
`plan_id, plan_hash, set_id, set_hash, n_used, outcome(accept|reject|inconclusive), primary_lower_bound, protected_table[{capability, epsilon, bound, result}], hard_fail_hits, reads[], exposed(bool), burned(bool)`.

**VerifierReport**
`cr_id, digest, steps[{name, status(pass|fail), evidence, signature}], framework_tags[], capability_delta{tools_added[], scopes_added[], egress_added[]}, overall(pass|fail)`.

**Decision**
`cr_id, decision(P|R|F|X), rule_ids[], reasons[], required_approvers, evidence_digests[]`. The field is named `decision` to avoid clashing with the `tier` field (`T0..T3|forbidden`) on ChangeEvent classification.

**LedgerRecord**
`seq, prev_hash, record_hash, ts, actor, record_type, payload_digest, payload_ref, signature`. The chain invariant: `record_hash = sha256(seq + prev_hash + ts + actor + record_type + payload_digest)`.

**AnnexIVRecord** — the export of Requirement 9.4; fields listed there. Stored as a ledger payload reference plus a JSON file in the evidence pack.

## 4. OPA input/output contracts

The `opa.py` adapter sends `{"input": <dict>}` to a policy package and reads a single document back. Contracts:

**gateway.rego** (`package slaicc.gateway`)
- input: `{identity, kind, name, version, digest, allowlist[], pins{}, denylist[]}`
- output: `{decision: "allow"|"block", reason: "ok"|"not_on_allowlist"|"version_drift"|"killswitch"}`

**tiers.rego** (`package slaicc.tiers`)
- input: `{kind, blast_radius, permissions[], touches_policy_or_tests(bool), topic_allowed(bool)}`
- output: `{tier: "T0"|"T1"|"T2"|"T3"|"forbidden", rule_ids[]}`

**approval.rego** (`package slaicc.approval`)
- input: `{version_bump: "patch"|"minor"|"major", capability_delta_empty(bool), checks_all_pass(bool), has_secret(bool), has_hidden_instruction(bool), trap_hit(bool), forbidden(bool), data_classes[], new_agent(bool), new_scope(bool), new_tool(bool), egress_added(bool), identity_widens_scope(bool), new_publisher(bool)}`
- output: `{decision: "P"|"R"|"F"|"X", reasons[]}`
- rules: `X` if `has_secret` or `has_hidden_instruction` or `trap_hit` or `forbidden`; else `F` if `new_scope` or `new_tool` or `egress_added` or `new_agent` or `identity_widens_scope` or a touched personal/health/claims data class; else `R` if `new_publisher` or `version_bump` is minor/major or a scan warning; else `P` **only when** `capability_delta_empty` and `checks_all_pass`. A patch version string alone never grants `P`.

**memory.rego** (`package slaicc.memory`) — optional policy mirror of the inline firewall for auditability; the enforcing path is the inline Python check (no LLM), and the Rego version documents the same rules for `opa test`.

Each policy ships `*_test.rego` with cases for every branch.

## 5. Control flow (end to end)

1. **Gateway.** `gateway.check(request)` loads allowlist + pins, asks `gateway.rego`. `allow` returns; `block` creates a ChangeRequest (`new_item` or `version_drift`) and a ledger record.
2. **Memcheck.** On a memory write, the inline firewall runs PII + instruction-pattern + rate-limit checks. `safe` → auto-apply as a T0/T1 change event; `risky` → staging + change event. No LLM.
3. **Change event + classifier.** Build and HMAC-sign the event; verify signature; call `tiers.rego`. Policy/test touches → `forbidden`.
4. **Intake/dedupe.** Normalise all channels to a ChangeRequest; collapse by `dedupe_key`; reuse cached verifier evidence by digest.
5. **Verifier.** Run ordered steps (provenance → secrets → hidden-instruction → scope-diff → sandbox stub). Each step signs a pass/fail record. Sandbox replays a fixture trace; honeytoken read or non-allowlisted egress → fail. Report carries framework tags.
6. **Approval.** `approval.rego` maps evidence + capability delta to `P|R|F|X`. `P` (empty capability delta and all checks pass) auto-merges; a new scope/tool/egress is `F`; `R`/`F` wait for distinct human approvers (SoD, `F` from two different functions); `X` refused with reasons.
7. **Governed audit (T2/T3).** Register plan (hash to ledger first) → seeded single-use draw, seal, commit hash → `svc:audit` reads (logged) → protected-capability check vs fixed reference + incumbent → Clopper–Pearson lower bound vs `delta`, hard-fail classes → `accept|reject|inconclusive`.
8. **Simulated PR + publish.** On approval/accept, commit `allowlist.yaml` + `pins.lock.json` into a **temp or demo copy** of `catalog/` (local git only, never the developer's branch, never GitHub, never a push), then publish the signed OPA bundle + pins to `publish/gateway/` and `publish/clients/`.
9. **Release.** SoD-checked approval → shadow → canary (pre-registered stop rule, named authority) → enforce (re-pin). Forced breach → auto-stop + one-step rollback. Kill switch denies a digest at the gateway first. Compensating-action list surfaced on stop.
10. **Ledger + report.** Every step appends a hash-chained record. `ledger verify` walks the chain. `report` renders `report.md`/`report.html` and the Annex IV export.

## 6. Governed-audit statistics (PROPOSED)

- **Acceptance:** exact one-sided binomial (Clopper–Pearson) lower bound on the paired improvement rate must clear `delta` at level `alpha`. No worst-case Hoeffding, no 1/j² budget (see `docs/EGE-COMPARISON.md` §4 and `docs/DESIGN.md` §4.5.7 for why).
- **Protected capabilities:** each capability in `capabilities.yaml` must stay within `epsilon` of a **fixed reference version** (and the incumbent). Cumulative loss is bookkept against `epsilon_total`; when exhausted, the audit returns `inconclusive`/`reject` and flags a required human re-baseline.
- **Hard-fail classes:** any single occurrence (forbidden advice, PII leak) on the audit set → `reject`, overriding any score.
- **Three outcomes:** `accept` (bound clears `delta`, protected caps pass, no hard-fail), `reject` (bound below `delta`, protected-cap breach, or hard-fail), `inconclusive` (not enough evidence / under-powered). `inconclusive` keeps the incumbent.
- **Synthetic world:** a deterministic claims world (perils, amounts, priors, regions; a "target slice") with candidate stand-ins `good`, `overfit`, `overbroad`, `subtle_harm`, plus an under-powered plan to force `inconclusive`. A tuning-set-only gate is run alongside to show it wrongly passes the bad candidates.

## 7. Single-use audit set lifecycle

Drawn with a fixed seed from the synthetic world → sealed (serialised + hashed) → hash committed to the ledger **before** the candidate runs → readable only by `svc:audit` (enforced in code + recorded identity) → every read logged → second use refused (`burned`) → break-glass read marks `exposed`. Plan-hash timestamp is checked to be older than the first read (Requirement 7.4). Any violation makes the audit `inconclusive`, never a pass (matches `docs/DESIGN.md` §9).

## 8. Demo script (`slaicc demo`)

Deterministic, seeded, narrated. Steps map to Requirement 11:
1. Unapproved MCP install → blocked + CR + ledger record.
2. Same item via ticket + drift → deduped into one CR.
3. Candidate A (hidden instruction + trap-cred read) → `X`. Candidate B (clean) → `R` → one reviewer approves → simulated PR commit → publish → install now allowed.
4. Approved item bumps version + adds a permission → `version_drift` CR → scope diff → decision `F` → two reviewers.
5. Memory: safe note auto-applied; injection-like note staged; prompt change → `T2` → governed audit over all stand-ins: `good` accept; `overfit`, `overbroad`, `subtle_harm` reject; an under-powered candidate `inconclusive`; the tuning-set-only contrast gate shown wrongly passing the bad candidates.
6. Good candidate → shadow → canary (forced breach → auto-stop + rollback) → enforce; kill switch denies a digest.
7. `ledger verify` passes; manual tamper demo fails; `report` generated.

## 9. Threat / abuse cases (demo-visible)

| Threat | Where handled | Demo effect |
|---|---|---|
| Unapproved install | gateway allowlist + pin | blocked, CR created |
| Rug pull / hash drift | gateway digest check | `version_drift` CR |
| Memory poisoning (instruction-like write) | memcheck inline firewall | staged, not live |
| Hidden instruction in tool/skill text | verifier hidden-instruction step | `X` refused |
| Secret planted in artefact | verifier secrets scan | `X` refused |
| Trap-credential read / undeclared egress | verifier sandbox stub | `X` refused |
| Audit gaming (overfit/overbroad/subtle) | governed audit, single-use set | rejected on fresh evidence |
| Plan edited after draw | plan-hash-before-read check | audit invalid |
| Self-approval | SoD in approval + release | approver ≠ proposer enforced |
| Ledger tampering | hash chain + `verify` | tamper detected |
| Bad change in production | canary stop + rollback + kill switch | auto-stop, re-pin |

## 10. Enterprise qualities (MVP)

Scaled to the local 15-minute demo. No Kubernetes, no cloud, no real PKI, no real executing sandbox, no legal process — these map to design discipline, not infrastructure.

- **Hot path (data plane only).** `gateway.check()` and the memcheck firewall are the only components in the request path. They use local OPA (binary or the Compose OPA socket) plus files and inline rules — **no LLM, no verifier, no governed audit, no network beyond localhost / the Compose OPA socket.** Everything else (intake, verifier, audit, release, ledger write) is control-plane and async.
- **Audit access and separation of duties.** Only `svc:audit` may read audit-set **items**. The proposer, `agent:vela` and any tuner receive **verdict + aggregates only**, never items. The proposer cannot write or approve the audit plan. The plan author ≠ the release approver. Proposer ≠ approver ≠ promoter.
- **CIA / availability.** The ledger stores **digests and references, not raw transcripts**. If OPA, the Audit Service or the control plane is down, **new changes wait** (never promoted on "unknown"); the data plane keeps serving the pinned bundle. A lost or corrupted audit set is **`inconclusive`, never a pass** (see NFR-12 and §7).
- **Named canary stop authorities.** `human:ops-lead`, `human:risk` and `human:aco` may each stop a canary; any one is sufficient. The proposer and the promoter **cannot override a stop**. A stopped canary restart needs a **new approval** at the same tier. The candidate is immutable during the canary.

## 11. Limits (what is simulated)

- The **sandbox** never runs untrusted code; it replays recorded fixture traces. It detects only what the trace encodes.
- **Signing** uses fake HMAC demo keys, not a real PKI/Sigstore. It demonstrates the control, not production cryptography.
- The **"PR to the catalog"** is a local git commit in a temp or demo copy of `catalog/`, never a commit on the developer's branch and never a push. Published artefacts land in `publish/gateway/` and `publish/clients/`.
- **Statistics** (Clopper–Pearson, margins, alpha) are PROPOSED planning aids, not validated for this system; they need statistician sign-off (see `docs/DESIGN.md` §13.2).
- The **protected-capability list** is only as complete as its entries; anything unlisted is not protected.
- Fairness slices, PII and claims are **synthetic**; they measure the generator/fixtures, not real customers.
- The **Annex IV 2(g)-style record** is a technical record designed so the question can be answered later; it is not a legal conclusion. Whether Vela is high-risk is the AI Compliance Officer's call.
- Everything is **PROPOSED / demo**. No telemetry, no outbound network beyond localhost / the Compose network.
