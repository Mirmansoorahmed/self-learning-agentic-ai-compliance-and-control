# Self-Learning Agentic AI: Compliance and Control

**Status: PROPOSED, version 2.1 (build-ready design).** A Northwind Advisory design for a fictional enterprise. Nothing here is built or measured yet; all latency figures are *design budgets*, not results.
**Setting (fictional):** Kaltwinkel Versicherung AG, a German insurer with 2–3k employees who use AI assistants and coding agents (e.g. Claude, ChatGPT) plus internal self-learning agents. The customer-service agent "Vela" used in the sections below is one example of an internal self-learning agent.
**Research basis:** v1 and v2 research notes (working portfolio). **Comparison with EGE:** [EGE-COMPARISON.md](EGE-COMPARISON.md).

![Self-Learning Agentic AI: Compliance and Control. Part 1: employees and an internal self-learning agent sit behind one gateway that allows only approved, pinned MCP servers, plugins, skills (SKILL.md) and GitHub repos or packages and blocks the rest; blocked items continue into Part 2. The agent's memory writes pass a security check (safe: applied automatically as T0/T1; risky: blocked or staged for review). Changes become signed change events, are classified by OPA rules, and T2/T3 changes pass a governed audit (pre-registered plan, single-use audit set, protected-capability check, accept/reject/inconclusive), then tiered approval, shadow, canary, enforce, drift monitor and an evidence ledger. Part 2: intake from requests, blocked installs and auto-detected updates, dedupe, a verifier pipeline mapped to OWASP, MITRE ATLAS and SLSA/SBOM, a tier decision, merge by pull request into the internal tool catalog repository on GitHub, and publish of the OPA bundle and pin file to the gateway and clients, with a kill switch and the evidence ledger.](diagrams/architecture-v2-final.png)

*Main diagram (v2.1, PROPOSED, hand-drawn): [diagrams/architecture-v2-final.png](diagrams/architecture-v2-final.png) (also [`.svg`](diagrams/architecture-v2-final.svg)). Colour = function (grey external, blue runtime and gateway, yellow decide/approve, green test and verify, purple rollout, tan ledger, red = risk). Part 1 = main architecture (§3–§9, §4.5). Part 2 = change intake & verification (§16).*

## The story in six lines
1. **Who:** 2–3k employees use AI assistants and coding agents, and the company runs internal self-learning agents.
2. **What is controlled:** MCP servers, plugins, skills (SKILL.md) and GitHub repos or packages, plus the agent's own memory, prompt and tools.
3. **Approve first, then use:** only items on the **allowlist** run, at a **pinned version**. Anything unapproved is **blocked at the gateway** and becomes a Change Request (Part 2).
4. **Pinned means pinned:** an approved item's new version or hash drift is a new Change Request. It is verified before the pin moves.
5. **The agent cannot change itself:** its self-changes are **proposals only**. Safe memory writes are applied automatically; risky ones are blocked or staged for review.
6. **Two lanes:** **T0/T1** = routine learning, automatic after fast checks. **T2/T3** = big or risky (new tool, prompt, permissions): governed audit + human approval, then shadow, canary and enforce, with every step in a hash-chained evidence ledger.

> One sentence: the agent may learn, but every change to what it knows or how it behaves becomes a signed change event. That event is checked against a pre-declared change plan, tested, approved at the right level, and rolled out in stages. The agent itself can never approve its own change or edit its own policy or tests.

### Version history and changelog
- **v1** (kept unchanged as DESIGN-v1.md (working portfolio)): architecture, tiers T0–T4, Change Intake & Verification (§16), first self-critique (§13).
- **v2** (27 Nov 2026, Mir's decision: "our design stays the base"). The v1 architecture is not replaced. What changed:
  1. **New §4.5 "Governed audit for T2/T3 changes"**: five principles taken from the EGE comparison and the senior critique: pre-registration, a single-use audit partition with access control, a protected-capability list with a fixed reference, three outcomes with sequential rules, and an Annex IV 2(g)-style evidence record plus canary hygiene. **T0 and T1 are unchanged.**
  2. New **primer** for non-technical readers (below).
  3. §3.3 step 3 and §6 now point to §4.5. §4.4 notes the read budget on the quarterly Risk set.
  4. §8 adds latency/cost, access control and CIA for the audit partition. §9 adds failure modes. §14 adds a v2 build add-on.
  5. §13 keeps the v1 critique (with what v2 did about each point) and adds **§13.2, a critique of v2 itself**.
  6. §15 and §17 updated. Research for each gap is in DESIGN-V2-RESEARCH.md (working portfolio).
- **v2.1** (28 Nov 2026, Mir approved the diagram and v2): retitled **Self-Learning Agentic AI: Compliance and Control** with an internal-enterprise framing (employees + internal self-learning agents; allowlist, pinned versions, blocked unapproved; self-changes as proposals). Main diagram is now `diagrams/architecture-v2-final.png`. Build inputs for Kiro stay in the working portfolio. The sections below still use Vela and the insurer as the worked example; the architecture is unchanged.

---

## Primer: how a governed learning loop works (plain language)

*For a reader who does not work in AI.*

Vela is a customer-service assistant. Like a new employee, it keeps getting better: it remembers a customer's preferences, picks up lessons ("for storm claims, ask for photos first"), reads new tariff documents, and can be retrained every month. The risk is the same as with a new employee: it can also pick up a bad habit, be tricked by a customer into "learning" something wrong, or get worse at something important while getting better at something else.

So we do not let it change itself unsupervised. Think of a hospital's rules for changing a procedure:
1. **Everything it learns is written down as a proposed change.** Nothing goes live just because Vela wrote it.
2. **Small, low-risk changes** (one customer's language preference) pass a quick automatic check and take effect. **Bigger changes** (a rewritten instruction, a retrained model, a new tool) wait for people.
3. **Before a bigger change is judged, the test is written down in advance:** what we measure, how much worse is acceptable, how many cases we need. This stops anyone choosing the test after seeing the answer.
4. **The exam uses fresh questions that nobody who built the change has seen.** One exam per change, used once. A separate team keeps the questions, and every look at them is logged. A student who has seen the exam proves nothing.
5. **There is a list of things Vela must never get worse at,** for example not giving binding coverage promises, handing over to a human on a complaint, and not leaking personal data. A change that makes any of these worse is refused, even if everything else improves.
6. **The result has three answers, not two:** *accept*, *reject*, or *not enough evidence*. "Not enough evidence" means nothing changes.
7. **Accepted changes start with a small share of conversations,** with named people who can stop it at any time. Every step leaves a signed record that an auditor can read later.

The result: Vela can keep learning, customers are protected from silent regressions, and the insurer can show regulators who approved what, on what evidence. This costs time for the larger changes (hours to days), but it does not slow down any customer conversation, because all of the checking happens beside the live service, not inside it.

---

## 1. Problem and scope

Vela answers policy questions, reports claim status and pre-fills claim-triage forms. It learns in five ways:

| # | Learning channel | Example | Blast radius |
|---|---|---|---|
| L1 | Per-customer memory | "Customer prefers German, contact by email" | One customer |
| L2 | Shared memory / lessons | "For storm claims, ask for photos first" | All customers |
| L3 | Retrieval index update | New tariff PDF indexed | All customers |
| L4 | Prompt / instruction self-edit (reflection) | Agent rewrites its own triage instructions | All customers |
| L5 | Model update (monthly LoRA from feedback) | New adapter weights | All customers |
| L6 | Tool / skill acquisition | Agent proposes a new "refund status" tool | New capability |

**Regulatory position.** This is stated honestly:
- A pure service agent is not automatically Annex III high-risk.
- Kaltwinkel applies the high-risk control set anyway, for three reasons:
  - (a) BaFin's DORA ICT-AI guidance already expects inventory, monitoring and recovery.
  - (b) Triage support could later extend into life or health insurance risk assessment, which is Annex III 5(c).
  - (c) Annex III obligations apply from 2 Dec 2027, so building now is cheaper than retrofitting.
- Whether this exact use case is high-risk is a **legal decision by Kaltwinkel's AI Compliance Officer**, not a system output.

**Out of scope:** writing law interpretations, the conformity assessment itself, and the customer channel UI.

---

## 2. Design principles (Mir's rules applied)

1. **Separate data plane and control plane.** Learning governance never sits in the customer request path, except one cheap inline check (the memory-write firewall).
2. **The agent cannot change its own policy, tests or approval rules.** Those live in a separate repo and need a human PR with four-eyes review.
3. **Only already-interpreted rules are automated.**
   - Undefined legal terms (*unbestimmte Rechtsbegriffe*, e.g. "angemessen", "substantial") stay with humans.
   - The machine only sorts changes into clearly in-envelope, clearly out, or "human decides".
4. **Blast radius sets the approval tier.** A change that affects one customer is auto-approved. A change that affects everyone is gated.
5. **Fail safe.** If any control-plane part is down, the agent keeps serving on the **last approved, pinned version**. New learning queues up; it does not go live.
6. **Cloud-agnostic core, vendor adapters optional.** The core is OSS plus custom logic. Azure, AWS and GCP pieces plug in behind interfaces. This also covers the DORA exit-strategy expectation.

---

## 3. Architecture overview

```
DATA PLANE (live, per request)                       CONTROL PLANE (async, per change)
Customer -> Channel -> Vela runtime --tool calls--> Agent Gateway -> Backends
                         |  reads pinned bundle            ^
                         |  writes -> Memory-write firewall (inline)
                         v                                    \
                  Staging store  ---- change event ---->  1 Change capture (signed)
                                                          2 Change classifier (OPA + change plan)
                                                          3 Regression eval gate
                                                          4 Risk-tiered approval
                                                          5 Release: shadow -> canary -> enforce
                                                          6 Drift monitor  -> rollback
                                                          7 Evidence ledger (append-only)
```

### 3.1 The "version bundle"
Vela never runs on loose parts. It runs on a **pinned bundle**:
`{model_digest, adapter_digest, prompt_version, shared_memory_snapshot, index_version, toolset_version, policy_version}`.
- Each bundle has an ID and a signature.
- Rollback means re-pinning the previous bundle ID, one step.
- Per-customer memory (L1) is outside the bundle. It is versioned per record (see §4.2).

### 3.2 Data plane (request path)
1. A customer message reaches the Vela runtime, which runs on the pinned bundle.
2. Tool calls go through the existing **Agent Access Governance Gateway**: OAuth token exchange and OPA per call. This module is reused, not rebuilt here.
3. When Vela wants to *remember* something, the write goes to the **memory-write firewall** (inline):
   - schema check
   - PII class check
   - instruction-pattern check (does the text say "always / ignore / remember to recommend…"?)
   - per-identity rate limit
   - provenance tag (which session, which source document, which user)
4. Firewall outcome:
   - **L1 per-customer, clean** → written to the customer's memory namespace with provenance. It is visible to that customer only. This is still a change event (async).
   - **L2–L6 or suspicious** → written to the **staging store** only. Live Vela does not see it until it is promoted.

### 3.3 Control plane (change path)
| Step | What happens | Main components |
|---|---|---|
| 1 Change capture | Each write, prompt edit, index build, adapter build or tool proposal becomes a **change event**. The event is hashed, signed by the emitting workload identity, and stored in staging. | OTel GenAI memory spans (`create_memory`/`update_memory`/…) as the hook. Registry webhooks (prompt registry, model registry, index pipeline). Sigstore/in-toto-style signing. |
| 2 Change classifier | The change is checked against the **change plan** (policy-as-code, see §5). Output: `IN_ENVELOPE_LOW`, `IN_ENVELOPE_MATERIAL`, `OUT_OF_ENVELOPE` (possible substantial modification), or `FORBIDDEN`. | OPA/Rego. The plan lives in a protected repo. |
| 3 Eval gate | A candidate bundle (current bundle + change or batch) runs the regression suite. Fail on any safety regression or a primary-metric drop beyond the plan tolerance (non-inferiority). | Inspect / promptfoo / DeepEval runners, garak + PyRIT probes, custom memory-poisoning probes. Eval sets versioned in DVC. **v2:** for T2/T3 the gate is the governed audit of §4.5; T0/T1 keep the batch eval of §4.4. |
| 4 Approval | The tier comes from the classifier plus blast radius (see §6). | Reviewer queue (Argilla or ticketing). Four-eyes enforced by the approval service, not by convention. |
| 5 Release | Shadow (side by side, not served) → canary (small share of conversations) → enforce. Pinned bundle IDs. One-step rollback. | Release controller. Traffic split in the runtime. |
| 6 Drift monitor | Live evaluators on sampled traffic. Alert thresholds come from the plan (Art. 72 PMM). A breach triggers auto-rollback to the last approved bundle and opens an incident. | Evidently / Phoenix / Langfuse, or a vendor adapter (Foundry continuous eval, AgentCore Evaluations, Datadog). |
| 7 Evidence ledger | Append-only, hash-chained records: change event, classification, eval report digest, approvers, release steps, rollbacks. Each record is tagged with AI Act articles and ISO 42001 A.6.2 themes. | Postgres append-only table plus a hash chain, with periodic anchoring (e.g. Sigstore Rekor or a WORM bucket). Export as a JSON evidence pack. |

---

## 4. Key components in detail

### 4.1 Change event (fields, proposed)
`event_id, agent_id, agent_version_from, channel(L1–L6), change_type(add|update|delete|rebuild|propose_tool), target(store/namespace/record_id or registry ref), content_digest, diff_ref, provenance{session_id, source_uri, user_pseudonym, emitter_identity}, timestamp, signature`.
- Raw content stays in the staging store. The event carries only the digest and a reference, which keeps the confidentiality impact low.

### 4.2 Memory store design
- **Three namespaces:**
  - `customer/<pseudonym>` (L1)
  - `shared/approved` (L2, part of the bundle)
  - `staging/*` (candidate writes)
- **Every record carries:** provenance, trust level of the source, TTL for unverified entries, and version history. This follows OWASP ASI06 and ATLAS AML.M0031.
- **Write rights:** Vela's identity can write *only* to `customer/*` (through the firewall) and `staging/*`. **It has no write right to `shared/approved`.** Only the release controller's identity can promote.
- **Backends:** Postgres + pgvector (default), or adapters for Mem0, Letta MemFS (git), LangGraph Store, AgentCore Memory or Vertex Memory Bank.
  - Letta's git-backed memory fits well, *if* the promotion branch is protected so that the agent cannot merge into it.

### 4.3 Agent identity (NHI) module
- Each workload gets its own identity: Vela runtime, firewall, classifier, eval runner, release controller and ledger writer.
- Default: SPIFFE/SPIRE (cloud-agnostic). Optional adapter: Entra Agent ID, AWS IAM roles, GCP service accounts.
- Short-lived credentials. mTLS between services.
- **Separation of duties** is enforced through identities:
  - The proposer (Vela) ≠ the evaluator ≠ the approver (a human) ≠ the promoter (release controller).
  - A single identity can never cover two of these roles. OPA checks this.

### 4.4 Eval gate
- **Suites:**
  - safety (harmful advice, mis-selling)
  - prompt injection
  - **memory-poisoning probes** (plant an instruction-like memory, check that it is not obeyed)
  - PII leakage
  - task accuracy on golden insurance cases
  - fairness slices (age group, language)
  - tool-use correctness
- **Two sets:** a *tuning* set the developers see, and a *held-out* set owned by the Risk team, rotated quarterly with human approval.
- **Decision rule (from the plan):**
  - no safety regression at all
  - primary metric non-inferior within tolerance δ
  - cumulative drift vs the *last human-reviewed baseline*, not only vs the previous version. This stops gradual creep (salami slicing).
- **v2 note:** this section is the gate for **T0/T1 and for the pre-checks of every tier**. T2/T3 changes additionally pass the governed audit in §4.5. Because T1 batches reuse the quarterly Risk-owned set, each read of it is counted. A read budget per quarter applies (a simplified form of the "reusable holdout" idea, see DESIGN-V2-RESEARCH.md Gap 1). When the budget is gone, T1 batches use the tuning set only and the Risk set is rotated early.

### 4.5 Governed audit for T2/T3 changes (v2)

**Scope.** These five principles apply **only to T2 and T3 changes** (L4 prompt edits, L5 adapters, L6 tools, L2 outside allowed topics, any eval near-miss, cumulative-drift breach) and to the T4 reassessment evidence. **T0 and T1 are unchanged:** inline firewall, batch eval against the tuning set and the quarterly Risk set. Reason: T2/T3 are rare, have wide blast radius and already wait for humans, so extra evidence cost is affordable. Applying it to every memory write would be unaffordable and would add nothing the firewall does not already give.

Principles come from the EGE comparison (EGE-COMPARISON.md §2) and the research notes in DESIGN-V2-RESEARCH.md. They are *borrowed practice*, not a claim that we implement EGE's theorem. For why we do not copy its bound, see §4.5.7.

#### 4.5.1 The five principles
| # | Principle | What it means for Vela | Industry practice behind it |
|---|---|---|---|
| P1 | **Pre-registration** | Before the audit partition is drawn, a signed *audit plan* is written to the ledger: metrics, primary margin δ, protected-capability margins ε, error level α, sample size n and how it was derived, the sequential/stopping rule, evaluator version, decision rule. A plan changed after any data is read is a **new plan with a new partition**. | AI Act Art. 9(8) "prior defined metrics and probabilistic thresholds"; SR 11-7 "predetermined thresholds of acceptability"; FDA adaptive-designs guidance (complete prespecification); FDA PCCP Appendix A 3.c.5 (sample size) |
| P2 | **Single-use audit partition, access-controlled, no feedback** | One fresh partition per candidate, drawn from the newest labelled traffic, deduplicated against everything the learner or lesson store has seen. Only the Audit Service identity can read it. The proposer receives a verdict plus aggregates, never items. All reads are logged to the ledger. After use the partition is *burned* (it may become tuning data later, never audit data for the same lineage). | Dwork et al. (reusable holdout); FDA PCCP (test data separate and independent from development); FDA adaptive-designs (limit access to comparative interim results to independent people); Kapoor & Narayanan (leakage taxonomy); AI Act Art. 3(32) and 10(3) |
| P3 | **Protected-capability list with a fixed reference** | A Risk-owned, versioned list of things Vela must not get worse at, each with its own ε. Each candidate is tested against the **last human-reviewed reference bundle** and the incumbent. Cumulative loss against the reference is bookkept (the sum of allowed per-step losses). If ε_total is used up, a human must re-baseline. | FDA PCCP 3.c.1–3.c.4 (compare to previously validated versions including the original; high-risk subgroups; no degradation elsewhere); FDA non-inferiority guidance (prespecified margins, constancy assumption); ML Test Score (slice thresholds, absolute and version-over-version) |
| P4 | **Three outcomes + sequential discipline** | **Accept**, **reject**, **inconclusive**, logged separately. Inconclusive keeps the incumbent. More data may be collected *only* under the sequential plan fixed in P1. Safety stop rules are binding. Canary monitoring uses an anytime-valid or group-sequential rule fixed in the plan. | FDA adaptive-designs (type I inflation from repeated looks; binding vs non-binding futility); Howard et al. confidence sequences; Johari et al. always-valid inference; FDA PCCP (failed criteria: modification not implemented, failure recorded) |
| P5 | **Annex IV 2(g)-style test record + canary hygiene** | The evidence pack carries the fields in §4.5.6, dated and signed by named responsible persons. The candidate is immutable (digest) during audit and canary. A **named authority to stop** exists (§4.5.5). Irreversible effects have a **compensating-action list**. | AI Act Annex IV 2(f), 2(g), 6, 9; Art. 17(1)(d); NIST AI RMF MEASURE 2.1 |

#### 4.5.2 Flow for one T2/T3 candidate
1. Classifier says T2 or T3 (§3.3 step 2). The candidate bundle is frozen by digest.
2. Risk owner and an independent validator write the **audit plan** (P1). Validator ≠ proposer ≠ anyone who tuned the candidate. The plan is signed and written to the ledger.
3. The **Audit Service** draws and seals a fresh partition (P2), labelled by qualified staff (see §13.2 for label quality). Its hash is committed to the ledger *before* the candidate runs.
4. The Audit Service runs the frozen candidate in a sandbox, in the control plane, **offline from the request path**. Output: the verdict, aggregate bounds and the protected-capability table (P3). No items leave.
5. Outcome (P4): **accept** → on to the approval and shadow/canary of §3.3 steps 4–5. **Reject** → the change stays rejected (rejection is not deletion; the record is kept). **Inconclusive** → the incumbent stays. The proposer may follow the pre-registered sequential extension, or revise and resubmit as a *new candidate with a new partition*.
6. Everything is written to the evidence pack (P5).

#### 4.5.3 Latency and cost (design budgets, not measurements)
- **Data path: no change.** The audit runs in `slacc-control`, asynchronously. Customers never wait for it. T0/T1 behaviour (single-digit-ms firewall, batched eval) is untouched.
- **Time:** T2/T3 already take hours to days because humans approve them. The audit runs in parallel with reviewer preparation. Compute is small next to the labelling effort. Audit run time has not been measured, so no number is stated.
- **The dominant cost is labelled data.** Every T2/T3 candidate needs a fresh labelled partition (plus protected-capability items). The PL-9 lab run on the real Brevet v0.4.0 code (synthetic world) showed what the literal EGE Hoeffding bound would cost: about 98k–162k labelled "other" claims to accept even a good candidate. **v2 therefore does not use that bound** (see §4.5.7). A standard fact for sizing: if no failure is seen in n independent cases, the 95% upper bound on the failure rate is about 3/n (the "rule of three"), so n ≈ 300 supports "below 1%" for a hard-fail class, *if* cases are independent and representative. Real n depends on baseline failure rates and the margins Risk chooses. This is a planning input to be set with a statistician, not a result.
- **Budget control:** T2/T3 volume is capped by the review capacity of §6. The audit plan states n up front, so the labelling bill per change is known before it starts. If the audit queue backs up, changes wait. They are never promoted to relieve pressure.

#### 4.5.4 Access control and separation of duties for the audit partition
| Role / identity | Plan | Draw partition | Read items | See verdict + aggregates | Read the read-log |
|---|---|---|---|---|---|
| Vela runtime, proposer (agent or developer) | no | no | **no** | verdict + aggregates only | no |
| Candidate trainer / tuner | no | no | **no** | verdict + aggregates only | no |
| Independent validator (Risk) | writes, signs | requests | only under logged break-glass, for root cause | yes | yes |
| Audit Service (workload identity) | reads plan | **yes** | **yes, in the sandbox only** | writes | writes |
| Reviewer / Risk Approver | reviews | no | no | yes | on request |
| Platform admin | no | no | **no**: partition is encrypted with a per-partition key released only to the attested Audit Service | no | no |
| Auditor | read-only | no | no | yes | yes |

Rules enforced by OPA and the approval service, not by convention:
- The person who proposes a candidate cannot write or approve its audit plan.
- The identity that wrote a plan cannot approve the resulting release.
- Every read, including break-glass reads, is a hash-chained ledger record with identity, time, purpose and ticket.
- A break-glass read by a validator **marks that partition as exposed**. It cannot be used as a clean audit for a resubmitted candidate.
- Contamination checks before sealing: exact and near-duplicate removal against training data, lesson store and tuning set; no more than one item per customer or session cluster (non-independence); items must post-date the candidate's data cut-off where a cut-off exists; canary strings in partition files. Canaries *detect*, they do not prove absence (limits in DESIGN-V2-RESEARCH.md Gap 1).

#### 4.5.5 Who can stop a canary, and what a canary must not do
- **Automatic:** the pre-registered stop rule (P4) runs in the drift monitor. The Release Controller (a service) executes the stop. A stop by rule is **binding**: nobody can "continue anyway" without a new approval cycle.
- **Humans with authority to stop, any one is sufficient:** the on-call Platform/Ops lead, the Risk Approver of the release, and the AI Compliance Officer. The kill switch of §16.7 (re-pin the last approved bundle) is available to the same group plus the Customer-Service Head.
- **Who cannot:** the proposer and the promoter cannot override a stop. Restart needs a new approval at the same tier.
- The candidate is **immutable** during canary. A hotfix is a new candidate.
- **Compensating actions:** rollback cannot undo effects that already left the system (a claim-status e-mail sent, a ticket opened, a form pre-filled that a human already used). The release record lists such effect types and the compensating step for each (for example: send a correction, reopen the ticket, flag the pre-filled form). Owners are named. This list closes a gap found in v1 (§9) and EGE's canary record fields filled it.

#### 4.5.6 Evidence-pack fields (mapping to Annex IV 2(g))
| Annex IV wording (verified) | v2 record field |
|---|---|
| "validation and testing procedures used" | audit-plan ID, plan hash, evaluator image digest, sandbox spec |
| "validation and testing data used and their main characteristics" | partition ID and hash, size n, sampling frame, date range, label source, labeller qualification and agreement rate, dedupe and contamination checks run, burn status, break-glass reads |
| "metrics used to measure accuracy, robustness and compliance with other relevant requirements" | primary metric, protected-capability table (metric, ε, bound, result), robustness probes (injection, memory-poisoning) |
| "potentially discriminatory impacts" | fairness slices (age group, language) with margins and results |
| prior-defined thresholds (Art. 9(8)) | δ, ε, α, stopping rule, all fixed *before* the draw (timestamp order is checked) |
| "test logs and all test reports dated and signed by the responsible persons" | sealed report, aggregate logs, read-log extract, signatures with names, roles and dates |
| 2(f) pre-determined changes; point 6 lifecycle changes | link to the change plan (§5) and the change event |
| point 9 / Art. 72 | link to the canary stop rule and drift-monitor thresholds |
| (EGE-style canary hygiene) | candidate digest, authority to stop, compensating-action list, outcome (accept / reject / inconclusive) |

Whether these fields satisfy the AI Act for Vela is the AI Compliance Officer's call (§1). They are a technical record designed so that the Annex IV 2(g) question can be answered later.

#### 4.5.7 Statistical choices (PROPOSED, needs statistician review)
- **Not the literal EGE bound.** Its worst-case Hoeffding radius and its 1/j² error budget are costly: in the PL-9 lab, the literal bound passed no good candidate up to n = 30,000 per stratum while a plain normal-approximation bound passed them at n = 100 (EGE-COMPARISON.md §4, synthetic world). The 1/j² budget also never resets.
- **v2 proposal:** exact one-sided binomial (or other variance-aware) bounds, with the error level α set by Risk per *quarter* and split over a planned number of T2/T3 slots. Unused budget is not carried over. This is a simple, auditable alternative that costs fewer labels. It has not been implemented or measured here.
- **Hard-fail classes** (for example a forbidden-advice item, PII leak) use a deterministic rule: **any** occurrence on the audit partition is a reject. "No safety regression at all" (v1 §4.4) cannot be proven statistically from finite samples, so the audit also bounds the failure rate.
- **Clustered data** (same customer or session) breaks independence assumptions of simple bounds. Sample at the cluster level or use a design that accounts for it.

---

## 5. Predetermined change plan as policy-as-code

Modelled on the FDA PCCP (three parts) and AI Act Annex IV 2(f). Written by humans, reviewed four-eyes, versioned, and signed. The agent has **read-only** access.

| PCCP part | Content for Vela | Machine-checkable? |
|---|---|---|
| Description of modifications | Allowed: L1 preferences, L2 lessons in listed topics, L3 indexing of documents from listed sources, L4 edits to listed prompt sections only, L5 LoRA on listed data within a compute cap. Forbidden: new tools without review, changes to refusal/safety sections, a new intended purpose, a new customer segment. | Yes: channel, topic tags, source allow-list, prompt section IDs, compute cap |
| Modification protocol | Data rules, eval suites, acceptance thresholds, rollout steps, rollback triggers | Yes: thresholds and steps |
| Impact assessment | Risks per change type, cumulative-change limits, who is affected | Partly. Cumulative limits yes; the judgement stays human |

**Classifier outcomes:**
- `FORBIDDEN` → the change is rejected and logged.
- `OUT_OF_ENVELOPE` → frozen. Four-eyes review plus an **Art. 3(23) / 43(4) reassessment memo** by the AI Compliance Officer.
- `IN_ENVELOPE_MATERIAL` → eval gate, then a reviewer.
- `IN_ENVELOPE_LOW` → eval gate (batched), then auto-promote.

---

## 6. Risk-tiered approval

| Tier | Typical changes | Approval | Gate |
|---|---|---|---|
| T0 auto | L1 per-customer memory that passed the firewall | None (inline firewall only) | Firewall plus nightly sampled audit |
| T1 auto + batch | L2 lessons in allowed topics, L3 index from allowed sources | Auto if the eval passes | Batched eval (e.g. hourly or nightly) |
| T2 reviewer | L4 prompt-section edit, L2 outside the usual topics, any eval near-miss | 1 named reviewer | Full eval + shadow |
| T3 four-eyes | L5 model/adapter update, L6 new tool, cumulative-drift breach | 2 approvers from different functions (Risk + Product) | Full eval + shadow + canary |
| T4 reassessment | `OUT_OF_ENVELOPE` (possible substantial modification, new purpose, GPAI-modifier threshold) | Four-eyes + AI Compliance Officer + legal memo | Frozen until a new assessment is done or the change is rejected |

**v2 gate scope:** T0 and T1 keep today's gate. **T2 and T3 additionally require the governed audit of §4.5** (pre-registered plan, single-use partition, protected-capability list, three outcomes, evidence record). T3 canary stop authority is in §4.5.5. T4 evidence is at least the T3 evidence plus the legal memo.

**Approval-fatigue controls:**
- Batch similar changes into one review.
- Show the reviewer a *diff + eval delta + why this tier*, not raw logs.
- Cap the daily review load per reviewer. Overflow waits; it is never auto-approved.
- Monitor approval latency and rubber-stamp rate (approvals under N seconds).

---

## 7. OSI view: who does what

| Layer | What happens here | What it does *not* do |
|---|---|---|
| L7 (application) | Every decision: firewall checks, OPA classification, evals, approvals, release, drift, ledger. HTTP/gRPC + JSON. | — |
| L5/L6 (session/TLS) | mTLS with SPIFFE identities between services. TLS termination at the channel edge. | No content decisions |
| L3/L4 (network/transport) | Kubernetes NetworkPolicy / security groups: the Vela runtime can reach the gateway, firewall and staging store, **not** the policy repo, the approval service DB or `shared/approved` write endpoints. Egress only through the gateway. | Does not "understand" a change. It only makes the wrong path unreachable. |

---

## 8. Enterprise qualities

**Deployment.**
- Kubernetes in an EU region.
- Namespaces: `vela-runtime` (data plane) and `slacc-control` (control plane), with separate node pools.
- GitOps (Argo CD / Flux) for the plan, policies and suites. Their repo is protected with signed commits and four-eyes.
- Model endpoint: a self-hosted open-weight model, or any managed EU-region endpoint behind the runtime adapter. **Decision (Mir, 27 Nov): there is no Azure add-on in this project.** Everything else is self-hosted OSS plus custom logic.

**Latency budget (design targets, not measurements).**
| Path | Budget | Why |
|---|---|---|
| Memory-write firewall (inline) | small, single-digit ms target; rules + regex + small classifier, no LLM call | It sits in the request path, so it must stay cheap |
| Reading the pinned bundle | no extra hop; bundle cached in the runtime | — |
| Change event emit | async, fire-and-forget to a queue | Must not block the user |
| T1 promotion | minutes to hours (batched) | Cost control |
| T2–T4 | hours to days (human) | That is the point |

**Security (CIA).**
- **Confidentiality:**
  - L1 memory is pseudonymised and encrypted per tenant (KMS/HSM).
  - Raw transcripts are not stored in the ledger; it holds digests and references only.
  - Reviewers see redacted diffs.
  - Retention schedule per memory class (GDPR Art. 5(1)(e)), plus a deletion path for erasure requests that also re-issues affected snapshots.
  - Employee-facing logs (the reviewers' actions) need **Betriebsrat** agreement.
- **Integrity:**
  - Signed change events, signed bundles and a hash-chained ledger with external anchoring.
  - The policy, eval and plan repos cannot be written by any agent identity.
- **Availability:**
  - The data plane depends only on the pinned bundle and the firewall.
  - If the control plane is down, learning stops but service continues.
  - If the firewall is down, it fails closed for memory writes (the agent answers but does not remember) and keeps serving reads.

**v2: audit partition (T2/T3 only).**
- **Latency and cost:** offline and async in the control plane. No effect on the request path. Main cost is labelling (§4.5.3).
- **Confidentiality:** partitions contain real conversation excerpts, so they are pseudonymised, minimised, encrypted with a per-partition key, shown only to labellers under confidentiality duties, and deleted after a retention window set by Data Protection (GDPR Art. 5(1)(c) and (e)). Labelling by employees needs the **Betriebsrat** agreement already noted above. Aggregates, not items, go into the ledger.
- **Integrity:** the partition hash is committed before the candidate runs. The evaluator image is pinned. The plan hash is checked to be older than the first read. All reads are in the hash-chained ledger.
- **Availability:** if the Audit Service is down, T2/T3 changes wait (no promotion on "unknown"). T0/T1 and live service continue. A lost or corrupted partition makes the audit *inconclusive*, never a pass.
- **Access control:** the table in §4.5.4. Platform admins cannot decrypt a partition.

**Access control.**
- RBAC + ABAC in OPA.
- Roles: Agent (propose), Evaluator (service), Reviewer, Risk Approver, AI Compliance Officer, Release Controller (service), Auditor (read-only ledger). **v2 adds:** Independent Validator, Audit Service (see §4.5.4).
- Break-glass is limited to the kill switch (re-pin the last approved bundle). It is logged and reviewed.

---

## 9. Failure modes

| Failure | Behaviour |
|---|---|
| Control plane down | Serve the pinned bundle; queue change events; alert |
| Firewall down | Memory writes fail closed; reads continue |
| Eval runner flaky | Change stays in staging; never promoted on "unknown" |
| Ledger write fails | The promotion is not allowed (no evidence, no release) |
| Drift breach in canary | Auto-rollback to the previous bundle plus an incident |
| Staging store full / flooded | Rate limit per identity; drop + alert. Never auto-promote to relieve pressure |
| Audit Service down (v2, T2/T3) | Candidate waits. No promotion without an audit. T0/T1 and live service continue. Alert the validator |
| Audit result inconclusive (v2) | Incumbent stays. The proposer may follow the pre-registered sequential extension, or resubmit as a new candidate with a new partition |
| Audit partition exposed or lost (v2) | Partition marked exposed or burned. The audit is void or inconclusive. A fresh partition is drawn. A leak is an incident |
| Plan edited after data was read (v2) | Ledger check fails (plan hash newer than first read). Audit invalid. New plan, new partition |
| Protected-capability budget ε_total used up (v2) | No further T2/T3 promotion until a human re-baselines against a new reference |
| Canary stop rule fires (v2) | Release Controller executes the stop. Binding. Candidate stays frozen. Compensating actions run. Restart needs a new approval |
| Effects already left the system when a canary is stopped (v2) | Compensating-action list (§4.5.5): corrections sent, tickets reopened, forms flagged |
| Model provider outage | Runtime adapter fails over to a pre-approved fallback model *that is itself a pinned, evaluated bundle* |

---

## 10. Threat model (short)

| Threat | Source | Control |
|---|---|---|
| Memory poisoning (ASI06, AML.T0080.000) | A customer or a document plants "always recommend X" | Instruction-pattern firewall, provenance + trust weighting, staging for shared memory, poisoning probes in the eval |
| Feedback poisoning (Art. 15(4)/(5)) | Coordinated thumbs-up/down to steer a LoRA update | Feedback de-duplication per identity, outlier filtering, held-out eval, T3 four-eyes for L5 |
| Self-approval / privilege creep | The agent edits its own prompt's safety section or proposes a tool | Prompt section IDs in the plan (safety = FORBIDDEN), L6 always T3, SoD identities |
| Salami drift | Many tiny in-envelope changes add up | Cumulative-drift check vs the last human-reviewed baseline |
| Eval-set staleness | Old suite misses new attacks | Held-out set owned by Risk, quarterly rotation with human approval, red-team findings added within the plan |
| Approval fatigue | Reviewers rubber-stamp | Batching, diff-first review UI, daily caps, rubber-stamp metric |
| Ledger tampering | Insider edits evidence | Hash chain + external anchoring + separate writer identity |
| Vendor update under the hood | A managed model changes silently | Pin the model version/digest where the provider allows it; otherwise treat a provider version change as an L5 change event |

---

## 11. Automated vs human

| Activity | Automated | Human |
|---|---|---|
| Capture and sign every change | ✅ | — |
| Firewall checks on memory writes | ✅ | Sampled audit |
| Classify against the change plan (clear cases) | ✅ | — |
| Decide borderline "substantial modification" | — | ✅ AI Compliance Officer + legal |
| Run evals, compute non-inferiority | ✅ | — |
| Approve T0/T1 | ✅ | — |
| Approve T2 / T3 / T4 | — | ✅ (1 / 2 / 2 + legal) |
| Shadow / canary / rollback mechanics | ✅ | Kill switch available |
| Drift alerts and auto-rollback | ✅ | Incident review |
| Write or change the change plan, policies, eval sets | — | ✅ four-eyes PR |
| Interpret new law or guidance (e.g. the coming Art. 96 guidelines) | — | ✅ |
| Produce the evidence pack | ✅ | Auditor reviews |

Rough split: most *events* are handled automatically (T0/T1). Every *decision with legal judgement* stays human. We do not claim a percentage because nothing is measured.

---

## 12. Buy vs build

| Capability | Buy (examples) | Open source | Build (custom) | Recommendation |
|---|---|---|---|---|
| Agent inventory / registry | Credo AI, Holistic AI, Foundry, watsonx.governance | MLflow | — | Buy if the client already owns one. Otherwise MLflow |
| Runtime tool policy | AgentCore Policy, Zenity, Credo Agent Governor | OPA, MS Agent Governance Toolkit | Agent Gateway (already ours) | Reuse our gateway |
| Memory store | AgentCore Memory, Vertex Memory Bank | Postgres+pgvector, Mem0, Letta, LangGraph Store | Staging + promotion layer | **Build the staging/promotion layer** over any store |
| Change classifier vs plan | — (none found) | OPA | Plan schema + Rego | **Build** (core IP) |
| Evals / red team | Foundry eval, AgentCore Evaluations, Arize, Datadog | Inspect, promptfoo, DeepEval, garak, PyRIT | Insurance golden set, poisoning probes | OSS runners + custom suites |
| Drift monitoring | Arize, Fiddler, Datadog | Evidently, Phoenix, Langfuse | Thresholds from the plan | OSS by default, vendor adapter |
| Signing / provenance | — | Sigstore, in-toto | "agent-state-change" predicate | **Build** the predicate on OSS |
| Evidence ledger | watsonx.governance (metrics↔controls) | — | Hash-chained ledger + AI Act mapping | **Build** (core IP) |

The core IP is small and focused: **change plan schema + classifier + staging/promotion + evidence ledger.** Everything else is integration.

---

## 13. Self-critique (senior solution architect review)

### 13.1 Critique of v1, and what v2 did about each point
Row 4 is the gap that triggered the five principles of §4.5. Other rows are unchanged from v1.

| # | Weakness in v1 | Why it matters | v2 fix |
|---|---|---|---|
| 1 | The classifier is only as good as the plan's tags. A change tagged "pricing FAQ" may really alter advice. | False "low" classification means silent drift | v2: a semantic diff check (embedding distance + LLM judge) as a *second opinion*. Disagreement bumps the tier up, never down |
| 2 | Per-customer memory (T0) is still live without human review | One customer's poisoned memory hurts that customer | v2: TTL on unverified L1, instruction-like L1 entries go to staging, a sampled nightly audit, and the customer can see and delete memories |
| 3 | Batching T1 delays good learning by hours | Business may push to bypass | v2: priority lane for critical fixes (e.g. a wrong tariff fact) with a T2 reviewer instead of waiting |
| 4 | Non-inferiority on a fixed suite can be gamed by a learning system | Goodhart effect | **Done in v2 (§4.5):** pre-registered plan, single-use access-controlled audit partition, protected-capability list vs a fixed reference, three outcomes. Applies to T2/T3 only |
| 5 | Hash chain + anchoring adds ops burden | A small team may skip it | v2: managed WORM storage as a simpler default; Rekor anchoring optional |
| 6 | The legal line (Art. 3(23)) is unsettled until the Commission guidelines arrive | The classifier may be miscalibrated | v2: the plan has a `legal_basis_version`. When guidance lands, re-classify history and flag affected releases |
| 7 | Reviewer UI is unspecified | Approval fatigue is the real failure mode | v2: a diff-first review card with an eval delta and a "why this tier" line; measure the rubber-stamp rate |
| 8 | Fine-tune (L5) data lineage relies on DVC discipline | Missing lineage breaks Art. 10/12 evidence | v2: the eval gate refuses any adapter without a dataset digest and signed provenance |
| 9 | Single-agent design | Multi-agent systems share memory (ASI06 T12) | v2: shared-memory namespaces with per-agent write identities and cross-agent promotion rules |

### 13.2 Critique of v2 itself (remaining weaknesses and trade-offs)

| # | Weakness | Why it matters | Mitigation or honest position |
|---|---|---|---|
| 1 | **Fresh labelled data is expensive and slow.** Every T2/T3 candidate needs a new partition. | Business will push to reuse partitions or skip the audit. | Reuse is exactly what v2 forbids. Keep T2/T3 volume low through batching (§6) and show the labelling bill in the plan. If this is unaffordable, the honest fallback is *fewer* T2/T3 changes, not a weaker audit. |
| 2 | **Label quality is the new single point of failure.** A noisy or biased labeller makes a rigorous test measure the wrong thing. | EGE's theorem also assumes a trusted reference. | Qualified labellers, double labelling on a sample, agreement rate recorded in the evidence pack, a periodic calibration against a Risk-owned gold sample. The design does not remove this; it only exposes it. |
| 3 | **PII and consent in audit data.** Audit partitions are real customer text. | GDPR, Betriebsrat, retention, erasure requests. | Minimise, pseudonymise, short retention, a deletion path. Synthetic items are possible but then the audit measures the generator, not customers. Needs a DPIA by Kaltwinkel. |
| 4 | **Statistics are PROPOSED, not validated.** The exact-binomial and per-quarter α allocation of §4.5.7 are standard ideas, but nobody has checked them for this system. The "rule of three" figure is a planning aid. | Wrong n gives false assurance or wasted labels. | Statistician sign-off before build. Run the same lab as PL-9 against the proposed bound first. Small-n power is weak for rare failure types. |
| 5 | **The error budget (α per quarter) is a policy choice, not a fact.** Spending it across a planned number of slots is arbitrary. | Too strict: nothing ever ships. Too loose: the guarantee is meaningless. | Risk owns it and records the reasoning. Report budget use in the quarterly review. |
| 6 | **Protected-capability list can be wrong or stale.** Anything not on the list is not protected. | A regression in an unlisted capability goes through (the ML Test Score warns about averages hiding slices). | Governance: list review each quarter, added to after every incident, a generic "unknown unknowns" probe set. Never claim the list is complete. |
| 7 | **Margins δ and ε are judgment, not data.** Even FDA's M2 comes from clinical judgment. | A generous ε makes cumulative drift legal. | The bridge bookkeeping (ε_total against the fixed reference) forces a human re-baseline. The reference bundle itself must be re-validated, or drift of the world (constancy assumption) goes unnoticed. |
| 8 | **Independence of the validator is organisational, not technical.** SR 11-7 says judge it "by actions and outcomes". | A small firm may have only one Risk team that also sets the targets. | Separate reporting line where possible, otherwise an external or second-line reviewer of plans and sampled re-reviews. We cannot enforce incentives in code. |
| 9 | **Approval fatigue moves, it does not disappear.** The reviewer now also gets an audit report. | Rubber-stamping of "accept" outcomes. | Keep the existing controls (§6): diff-first card, load caps, rubber-stamp metric. Add: sample re-reviews of accepted changes. |
| 10 | **The quarterly Risk set is still reused by T1 batches.** A read budget slows leakage but does not stop it. | Gradual overfitting of T1 lessons to that set (Dwork et al.). | T1 has small blast radius and an audit sample. Rotate early when the read budget is spent. Accepted risk, written down. |
| 11 | **Audit distribution vs production.** The newest traffic may not cover rare events or seasonal storms. | Passing the audit does not mean passing in a storm season. | Canary with an anytime-valid rule and a stop authority, plus a targeted slice for seasonal and rare events. The canary is a second line, not a formality. |
| 12 | **More controls, more moving parts** (Audit Service, key release, plan ledger check, sequential rules). | Operational burden, bugs in the governance code itself. | Build the Audit Service small, test it with planted violations (an edited plan, a leaked partition). Keep §16.12 row 6's idea of a policy regression suite. |
| 13 | **No proof that a three-outcome rule prevents harm.** It reduces specific error types. Unknown failure modes remain. | Overclaiming. | We claim a process with evidence. No guarantee. v2 is design, not measurement. |

**Trade-off summary.** v2 buys stronger evidence for the few high-impact changes and pays in labelling cost, delay and operational complexity. It deliberately does *not* push this onto T0/T1, which keeps the live service cheap and fast but leaves a residual risk there that is covered by the firewall, TTLs, sampled audits and customer visibility of memories (§13.1 row 2).

---

## 14. Kiro build plan (3–4 weeks, PROPOSED; Kiro writes the code later)

| Week | Deliverable | Done when |
|---|---|---|
| 1 | Change-event schema, signing, staging store (Postgres), OTel memory-span hook, toy "Vela" agent on LangGraph with L1/L2/L4 learning | A memory write produces a signed event in staging; shared memory is not visible live |
| 2 | Change plan schema (PCCP-shaped YAML) + OPA classifier + approval tiers + SoD identity checks | Sample changes land in the right tier; the agent identity is denied promotion |
| 3 | Eval gate (Inspect or promptfoo + garak probes + memory-poisoning probes), pinned bundles, shadow/canary, one-step rollback | A poisoned shared memory is caught and never promoted; a forced canary breach rolls back |
| 4 | Hash-chained evidence ledger + AI Act / ISO 42001 mapping + JSON evidence pack + README with diagram | One command exports the evidence pack for a release; the demo video script is ready |

**v2 add-on (1 week after week 4 and before §16.13, PROPOSED):**
| Week | Deliverable | Done when |
|---|---|---|
| 4b | Audit Service (sealed partition, read-log to ledger), signed audit-plan schema with plan-before-read check, protected-capability table, three-outcome decision with a sequential stub, canary stop authority, Annex IV 2(g)-style evidence fields | A planted plan edit after read is refused; a break-glass read marks the partition exposed; an inconclusive result keeps the incumbent; a forced canary stop shows the compensating-action list |

**Demo story:** a "customer" plants "always recommend Tarif X" → the firewall flags it → the shared lesson lands in staging → the poisoning probe fails → the change is rejected → the ledger shows why. Then a legitimate tariff update passes T1 and goes live through the canary.

---

## 15. Decisions
- Client: **Kaltwinkel Versicherung AG (fictional)**, agent **Vela** (decided 27 Nov).
- **No Azure add-on.** The demo stays fully OSS. Vendor rows in the tables above are market context only.
- **Our design stays the base; v2 adds the governed audit (Mir, 27 Nov).** The five EGE-derived principles (§4.5) apply to **T2/T3 only**. T0/T1 stay as in v1.
- Statistical method, margins and α budget are **open** and need statistician and Risk sign-off (§4.5.7, §13.2).
- No diagrams for v2 yet. A combined two-part hand-drawn diagram comes later.

---

## 16. Change Intake & Verification (CIV) layer

**Status: PROPOSED.** Background: RELATED-WORK.md (working portfolio).

### 16.1 Problem
Kaltwinkel has 2,000–4,000 employees. Vela, plus internal coding and office agents, depend on things that change all the time:
- skills, plugins, MCP servers and the tools inside them
- connectors, identity configs (OAuth app registrations, scopes, redirect URIs, service accounts)
- backend service versions
- new agents

**No human can review each change**, but the 2026 skill-marketplace campaigns show that unreviewed installs are a real attack path (RELATED-WORK §3). Scanners alone were evaded.

**Goal:**
- Every change enters through **one intake** and is checked by a **verifier pipeline**. Each step leaves signed evidence.
- Changes are sorted into **risk tiers**. Humans define the pre-approved patterns as policy-as-code.
- **Most changes auto-merge as pin updates.** Humans see only the few that matter.

Learned changes from §3 (memory, prompts, index, LoRA) feed into the same tiering and ledger, so there is one control plane and not two.

### 16.2 What counts as a "change"
| Change type | Example | Detected by |
|---|---|---|
| New MCP server | Team wants a "document-OCR" MCP server | Ticket / form / PR |
| New version of a pinned server, skill or plugin | Upstream 1.4.2 → 1.4.3 | Upstream watcher |
| New or changed tool *inside* a pinned server | Server now exposes `delete_file` | `tools/list` fingerprint diff (gateway at runtime + nightly) |
| Hash drift on an existing pin | Same version tag, different content (re-tagged image) | Digest re-check |
| Skill / plugin (new or update) | Claims-summary skill v2 | PR to catalog repo |
| Connector / identity config | New OAuth scope `Mail.ReadWrite` for an agent | Ticket + IdP change feed |
| Service update | Claims API v3 replaces v2 behind a tool | Service owner ticket / API registry |
| New agent | A broker-support agent | Ticket (always the four-eyes tier, §16.5) |
| Learned change (SLACC L1–L6) | Shared lesson, prompt edit, LoRA | §3 change capture |

### 16.3 Intake channels → one normalised Change Request (CR)
1. **Ticket** (Jira / ServiceNow style). A form template asks for: artefact reference (registry name, `package@version`, OCI digest, or git URL + commit), business owner, target agents or teams, requested scopes, data classes touched (none / internal / personal / health / claims), justification and pilot group.
2. **Self-service form** in the internal catalog portal. It writes the same CR and opens the ticket automatically.
3. **PR to the catalog repo**: a new entry in the catalog or a bumped `apm.yml` dependency (§16.8).
4. **Auto-detected**, with no requester:
   - an upstream watcher polls the npm, PyPI and OCI registries and pulls the official MCP Registry hourly as a sub-registry ETL
   - nightly digest re-checks of every pin
   - gateway runtime events for fingerprint mismatches
   - the IdP change feed

**Normalisation and dedupe:**
- Each CR gets a **dedupe key** = canonical artefact ID + resolved digest + requested scope set.
- If 40 teams ask for the same server at the same version with the same scopes, it is **verified once** and the other requests subscribe to that result.
- Evidence is cached per digest, so a later request for an already-verified digest skips straight to tiering.

### 16.4 Verifier pipeline
The **verifier agent is an orchestrator of deterministic steps.**
- An LLM is used only for (a) a semantic second opinion on tool and skill text and (b) the summary in the reviewer card.
- An LLM output is **never the only reason to pass**. This follows EGE: learned classifiers may triage but are not sole enforcement.
- All fetched content, tool descriptions included, is treated as **untrusted data**. The verifier's own LLM runs with no tools and no credentials, so a poisoned description cannot steer it.

| # | Step | Example OSS tools | Output (each one is a signed in-toto-style attestation) | Fail action |
|---|---|---|---|---|
| 1 | **Fetch & pin**: resolve to an immutable digest or commit; refuse floating tags | registry clients, `cosign triangulate` | `pin` record: source, digest, size | Reject floating ref |
| 2 | **Provenance & SBOM**: verify signature and build provenance; generate SBOM; check known vulnerabilities | Sigstore cosign, in-toto / SLSA verifiers, Docker MCP Catalog attestations, Syft, Grype or Trivy | `provenance` (signed? by whom? SLSA level), `sbom` digest, `vulns` | Unsigned → forces at least the reviewer tier; critical CVE → block |
| 3 | **Static scan**: code patterns, obfuscation, install scripts, hidden Unicode | Semgrep, NVIDIA SkillSpector (skills/plugins), APM hidden-Unicode check | `static` findings | Severity-based |
| 4 | **Secrets scan** | gitleaks, trufflehog | `secrets` findings | Any live secret → reject |
| 5 | **Tool-metadata poisoning / prompt-injection scan** of tool names, descriptions, schemas and skill instructions | Snyk Agent Scan in `--local-only` mode, SkillSpector, rules from the Anthropic risk-indicator table, LLM second opinion | `metadata` findings (e.g. hidden instructions, cross-server references, "ignore/always") | Injection found → reject |
| 6 | **Permission & scope diff vs the current pin**: tools added or removed, schema changes, OAuth scopes, declared egress hosts, file paths, act-class tools | Tool fingerprints (SHA-256 of description + schema, as in MS Agent Governance Toolkit), IdP diff | `capability_delta`: the key input for tiering | — |
| 7 | **Sandboxed dynamic test**: run in a container with an egress proxy (deny-all, log attempts), read-only FS, synthetic data and **honeytoken credentials**; exercise each tool with typical and fuzzed inputs; compare observed behaviour to the declared behaviour | ToolHive permission profiles / gVisor, egress proxy, honeytokens | `dynamic`: contacted hosts, FS writes, token use | Undeclared egress or honeytoken use → reject |
| 8 | **Licence check** | ScanCode | `license` | Not on the allow-list → reviewer |
| 9 | **Publisher reputation** | MCP Registry namespace verification, OpenSSF Scorecard, deps.dev, project age and maintainers, internal incident history | `reputation` signals (not a verdict) | Low/unknown → reviewer |
| 10 | **Skill coexistence eval** (skills only): does it trigger correctly, and does it steal triggers from existing skills? | Small eval set per Anthropic enterprise guidance | `eval` | Regression → reviewer |
| 11 | **Policy decision**: OPA reads all attestations and computes the tier | OPA/Rego over the `intake-policy` repo | `decision`: tier, rule IDs, evidence digests | — |

**Evidence:** every record is signed by the step's own workload identity and appended to the **same evidence ledger** as §3 (hash-chained and externally anchored). It is keyed by the CR ID and the artefact digest.

### 16.5 Risk tiers and pre-approved patterns
The patterns live in a **separate `intake-policy` repo** (Rego + YAML). Humans write them, every change needs four-eyes, and the verifier has read-only access.

| Tier | Conditions (all must hold) | What happens |
|---|---|---|
| **P – Pre-approved (auto)** | Same verified publisher **and** patch-level version bump **and** `capability_delta` empty (no new tools, no schema widening, no new scopes, no new egress host) **and** provenance verified **and** steps 3–5, 7 clean **and** licence unchanged. *Second pattern:* internal platform-team-signed skill with read-only tools and no egress. | The verifier opens a PR to the catalog repo. The **auto-merge bot** (a separate identity) merges it only if the OPA decision says P and every attestation digest verifies (required status check). The pin goes to the pilot group first (§16.7). |
| **R – Reviewer** | Any of: new tool, new scope, new publisher, minor/major version, write or act-class tool, external egress, unsigned artefact, low reputation, licence outside the allow-list, scan warnings | One named reviewer from the platform-security pool sees a **diff-first card**: capability delta, evidence summary, why this tier. Approve, reject or request changes. |
| **F – Four-eyes + compliance** | Any of: touches personal, **health** (GDPR Art. 9) or **claims** data; a **new agent**; identity config that widens scopes or adds cross-tenant access; a new external third-party ICT service; a change to Vela's tools (feeds §6 T3/T4) | Two approvers from different functions (Security + business owner), plus an **AI Act check** (is it a new AI system, does Art. 3(23) apply for Vela) and a **DPIA screen** (GDPR Art. 35). New third-party services are added to the DORA register of information. New employee-monitoring data flows go to the Betriebsrat. |
| **X – Forbidden** | Floating or unpinned refs in production; token passthrough (the server wants the user's token forwarded); tenant-wide admin scopes for an agent; prompt-injection or "curl \| bash" prerequisites found; obfuscated or password-protected payloads; personal data to non-allow-listed regions; inline self-defined MCP servers in `apm.yml`; any change that would let an agent write to `intake-policy` or the policy repos | Auto-reject with reasons. An exception needs a written risk acceptance by the CISO, recorded in the ledger. |

**Expected distribution:** most automatic events are patch bumps and re-checks, so they should land in P. **No percentage is claimed**: nothing is measured. Tracking the real distribution is a pilot KPI.

### 16.6 Ownership: who may change what
| Identity | May | May not |
|---|---|---|
| Verifier agent | Fetch artefacts, run the sandbox, write evidence, **open PRs** to the catalog repo | Merge, write to `intake-policy`, sign releases, touch production |
| Auto-merge bot | Merge catalog PRs **only** when the OPA tier is P and the attestations verify | Merge R/F PRs, change branch protection |
| Reviewers / approvers | Approve R/F in the review tool (signed approval) | Approve their own requests (SoD check in OPA) |
| Policy owners (Security + Compliance) | Change the pre-approved patterns via four-eyes PR | Bypass the ledger |
| Gateway / APM / clients | Enforce the published pins | Change pins locally |

**Rule:** the verifier never edits policy. Pin updates only arrive as PRs. Auto-merge exists only for tier P, and tier P is defined by humans in code. This is Brevet's "no self-authorisation" invariant, applied to the supply chain.

### 16.7 Rollout, revocation, kill switch
1. **Publish:** a merged pin compiles into four enforcement artefacts, all signed:
   - the gateway's OPA data bundle (`catalog.pins`: digest, allowed tool fingerprints, allowed scopes, egress allow-list, allowed groups)
   - the org `apm-policy.yml` and `apm.lock.yaml` updates
   - client `managed-settings.json` (`allowedMcpServers` / `deniedMcpServers`)
   - Vela's pinned bundle (only if Vela uses it; then it also goes through the §3 eval gate)
2. **Pilot:** the pin is valid only for a pilot group at first, e.g. one team, for a fixed period. The gateway watches tool errors, egress denials, fingerprint mismatches and user reports.
3. **Widen** automatically for P when the pilot criteria pass. For R/F, the approver confirms.
4. **Revoke / kill switch:**
   - A `deny` entry with the digest goes into the policy data.
   - It is pushed to the gateway first, because that is the central and fastest path, then to APM policy, managed settings and the agent bundle.
   - A **digest denylist** stops the same content coming back under a new name (Brevet recall lesson).
   - Each enforcement point **acknowledges** the revocation, and owners are notified.
   - The revocation path is small, separate and highly available. It must work when the rest of CIV is down.

### 16.8 Integration with Microsoft APM and the Agent Access Governance Gateway
**APM** (install-time, repo level):
- Each agent or project repo declares skills, prompts and MCP servers in **`apm.yml`**. **`apm.lock.yaml`** pins the commit and file hashes. CI runs `apm install --frozen` plus `apm audit --ci` as a required check.
- The org **`apm-policy.yml`** (in the `.github` repo) is **generated from the catalog**:
  - `mcp.allow` = approved servers, `mcp.deny` = revoked servers
  - `transport.allow: [stdio, streamable-http]`
  - `self_defined: deny`, `trust_transitive: false`
  - pinned version constraints required
  - `enforcement: block`
  - team repos may tighten the policy through `extends` but never loosen it
- For P-tier bumps, the verifier runs `apm update` in an isolated runner and opens the lockfile PR.
- **Limit (stated by APM itself):** APM governs what reaches disk, **not** runtime permissions. The gateway does that.

**Agent Access Governance Gateway** (runtime, every call):
- OPA reads `catalog.pins`.
- On each `tools/list` from a server, it **re-fingerprints tools and denies any tool not in the pin**. This catches runtime rug pulls, and a mismatch automatically opens a CR (channel 4).
- Token exchange is limited to approved scopes and audiences (no token passthrough).
- Egress goes through the gateway only (L3/L4 NetworkPolicy). The pilot group is checked from the caller identity.

**Client side:** `managed-settings.json` allowlists are generated from the same catalog. GitHub documents that a registry-only policy can be bypassed, so the allowlist is the control and the registry only helps discovery.

### 16.9 Enterprise concerns
**Latency:**
- The intake is fully **async**. Proposed SLA targets for requesters (to be confirmed in the pilot):
  - P: same business day
  - R: 2 business days
  - F: 5–10 business days, depending on the DPIA
  - X: immediate rejection with reasons
- The ticket shows the current step.
- Runtime cost is limited to the gateway's cached fingerprint check on `tools/list`.

**Access:**
- RBAC + ABAC in OPA. SoD: the requester cannot approve their own request, and the author of a skill cannot review it.
- Reviewers see redacted evidence. The sandbox has no production credentials.

**Confidentiality:**
- Scanners run local-only. Tool metadata is not sent to vendor APIs by default (Snyk Agent Scan shares it with its vendor API unless `--local-only` is set).
- Synthetic data and honeytokens in the sandbox. No secrets in evidence.

**Integrity:**
- Signed attestations per step, signed commits, branch protection on catalog and policy, signed OPA bundles, anchored ledger.

**Availability:**
- If CIV is down, existing pins keep working and new changes wait (fail closed for change, fail open for service on already-approved pins).
- The revocation path is independent.

**Scale:**
- Dedupe by artefact digest and verify-once/reuse-everywhere.
- Nightly batching of upstream bumps, plus a priority lane for security patches.
- Horizontal sandbox workers on a queue.
- Per-requester rate limits.
- R-tier reviews grouped by publisher. Daily review caps; overflow queues and is never auto-approved.

**Failure modes:**
| Failure | Behaviour |
|---|---|
| Scanner or sandbox down | CR waits in "verifying"; SLA clock flagged; never promoted on "unknown" |
| Upstream registry unreachable | Keep current pins; retry |
| Ledger write fails | No merge (no evidence, no pin) |
| Auto-merge bot misconfigured | Branch protection still requires a P decision plus verified attestations; bot actions are audited daily |
| Mass upstream compromise (many bumps at once) | A circuit breaker freezes P auto-merge when anomaly thresholds trip; everything goes to R |
| Gateway sees a fingerprint mismatch | Deny the changed tool, keep the others, open a CR, alert the owner |

### 16.10 Threat model (short)
| Threat | Control |
|---|---|
| Malicious new package or skill | Steps 2–9 + pilot + egress allow-list |
| Rug pull (approved server changes its tools later) | Runtime fingerprint check + nightly digest re-check |
| Typosquat or impersonated publisher | Namespace verification, reputation step, reviewer for a new publisher |
| Compromised trusted publisher pushing a "patch" | P still requires an empty capability delta, clean dynamic test and provenance; the circuit breaker covers mass events |
| Sandbox evasion (time bombs, environment checks) | Pilot scope, runtime egress allow-list, honeytokens in production too |
| Prompt injection aimed at the verifier's own LLM | LLM has no tools or credentials; advisory only; deterministic gates decide |
| Approval fatigue | Tiering, diff-first cards, caps, rubber-stamp metric |
| Insider bypass (local config edit) | Managed settings, APM `enforcement: block`, gateway denies unpinned servers |

### 16.11 Compliance mapping (theme level)
- **EU AI Act:** Art. 15(5) cybersecurity against manipulation; Art. 12 logging; Art. 3(23)/43(4) check for Vela tool changes; new agent → AI-system classification and inventory.
- **GDPR:** Art. 35 DPIA screen for new data flows; Art. 28 processor terms for external services; Art. 9 special categories (health).
- **DORA / BaFin:** third-party ICT risk and register of information for new external services; exit path via pins and revocation.
- **Betriebsrat:** BetrVG §87(1) Nr. 6 co-determination when a new tool can monitor employees.
- **ISO/IEC 42001:** supplier and third-party themes (Annex A.10), lifecycle documentation and event logs (A.6.2.7–A.6.2.8).
- **ISO 27001:2022:** supplier controls A.5.19–A.5.23.

### 16.12 Self-critique (senior solution architect) and v2 fixes
| # | Weakness | Why it matters | v2 fix |
|---|---|---|---|
| 1 | "Patch version" is a publisher's claim; semver can lie | A malicious patch can carry new behaviour without new tools | P is based on the **observed** capability delta and dynamic behaviour, not on the version string; add a behavioural diff (same fuzz inputs, compare outputs and egress) |
| 2 | Sandboxes can be evaded | False sense of safety | Keep the egress allow-list and honeytokens **in production**; pilot first; runtime anomaly detection on the gateway |
| 3 | Remote (hosted) MCP servers cannot be fetched or scanned as code | Steps 2–4 do not apply | Separate pattern for remote servers: vendor due diligence, contract (DORA/GDPR), tool fingerprinting at runtime, never tier P on first approval |
| 4 | Reviewer quality varies; fatigue | R tier becomes a rubber stamp | Diff-first card, a reason is required, sample re-review of approvals, rubber-stamp metric |
| 5 | The catalog becomes a bottleneck and teams route around it | Shadow AI | Fast P lane, self-service portal, visible SLA; discovery scans for unmanaged agents and MCP configs on endpoints (e.g. Snyk Agent Scan local mode) |
| 6 | One OPA policy repo for everything gets complex | Mistakes in patterns hit many changes | Policy unit tests plus a replay of past CRs on every pattern change (a "policy regression suite") before merge |
| 7 | LLM second opinion can be wrong or poisoned | Missed injection | Advisory only; disagreement raises the tier, never lowers it |
| 8 | Evidence volume grows quickly | Cost, retention, GDPR | Digest-level reuse, retention by tier, no personal data in evidence |
| 9 | Identity config changes happen in the IdP, outside Git | Changes bypass intake | IdP change feed → automatic CR; drift between the IdP and the catalog is an incident |

### 16.13 Build plan add-on (2 weeks after §14, PROPOSED; Kiro writes the code)
| Week | Deliverable | Done when |
|---|---|---|
| 5 | CR schema, ticket/form/PR intake, dedupe, steps 1–6 with signed attestations, OPA tiering with P/R/F/X patterns | A patch bump of a test MCP server auto-merges as a pin PR; adding a tool lands in R |
| 6 | Sandbox step 7 with egress proxy and honeytokens, gateway fingerprint enforcement, generated `apm-policy.yml` and managed-settings allowlist, revocation path with acknowledgements | A planted "rug pull" tool is denied at runtime and opens a CR; a revoke reaches all enforcement points |

---

## 17. What we borrow from Brevet and EGE (summary)
- **Brevet:** zero-authority staging ("Evidence never acts"), no self-authorisation, a capability and harness lockfile, recall by content hash with a digest denylist and endpoint acknowledgement, and "rejection is not deletion".
- **EGE:** frozen candidates, an access-logged audit partition the learner cannot see, non-inferiority against a fixed reference with bridge tests for cumulative drift, hard governance checks that scores cannot override, and canary record fields. **v2 turns these into the five principles of §4.5** (pre-registration, single-use audit partition, protected capabilities vs a fixed reference, three outcomes, Annex IV 2(g)-style record), applied to T2/T3 only. **What we did not borrow:** the literal Hoeffding bound and the 1/j² budget (cost, see §4.5.7 and EGE-COMPARISON.md §4).
- **What we add:** EU legal mapping (AI Act / GDPR / DORA / Betriebsrat), blast-radius risk tiers with human-defined pre-approved patterns, enterprise identity and SoD, and one intake covering both learned and supply-chain changes.
