# EGE vs our architecture, and a synthetic lab test (PL-9)

Status: **PROPOSED design** for our side. The only measured numbers are in §4 and are from a **synthetic lab experiment** (fake claims, hand-built candidates). Nothing here is a result on a real agent, a real insurer or real claims.
Client in all examples: fictional **Kaltwinkel Versicherung AG**, agent **"Vela"**. No Azure add-on.
Date: 27 Nov 2026.

**What was done:** (1) re-read the EGE paper (arXiv 2611.16378v1, 12 Nov 2026) end to end, including tables, assumptions and its limits section, and re-checked its main algebra; (2) compared it with `DESIGN.md` (§3–§11, §16); (3) wrote and ran a small experiment on top of the real Brevet v0.4.0 code (see §4).
**What was not done:** no real-agent test, no calibration test, no contact with anyone, no issue or PR. The paper has no public code that I could find, so I did **not** run the authors' simulation; I re-implemented only the gate formulas.

Paper: https://arxiv.org/abs/2611.16378 · Brevet: https://github.com/BrightbeamAI/brevet

---

## 1. EGE, read closely

**Name and title.** *Evidence-Governed Evolution* (EGE), in "Evidence-Governed Adoption of Self-Generated Updates in Autonomous AI Agents", Subodh Lonkar, independent researcher. (An earlier line in BREVET-CONTRIBUTION.md said "Evaluation-Gated". That was wrong and is now fixed.)

### 1.1 What it claims, in simple words
The paper asks one question: *an agent has written a change to its own prompt, memory, tools or workflow; when is it allowed to become permanent?* Its answer is a five-part adoption rule:

1. **Freeze first.** The candidate is fixed and hashed before it is tested. It may not be tuned on the audit results.
2. **Fresh audit.** It is tested on new paired samples (old and new behaviour on the same instances) that were not used to build or tune it.
3. **Meaningful gain.** At least one prespecified primary objective must improve by at least a margin δ. A positive average is not enough: the *lower confidence bound* must clear δ.
4. **Protected skills.** Every declared protected capability must stay within a tolerance ε of a **fixed, versioned reference** (not just the previous version).
5. **Hard checks, then canary.** Mandatory governance checks (tool permissions, data access, human approvals...) pass or fail on their own and no score can outvote them. Then a bounded canary, then commit or restore.

Two statistical results sit on top:
- **Theorem 1:** with a Hoeffding bound per candidate, a *candidate-specific* calibration sample that compares the cheap evaluator with a trusted reference procedure, and an error budget `e = c = 3α/(π² j² R)` spent over a global audit index j, the chance that *any* candidate in the whole campaign gets a lower bound above its true effect is at most α. In plain words: if the assumptions hold, the chance of ever accepting a truly bad change is at most α (here 5%).
- **Theorem 2:** when the reference is replaced, a **bridge test** against the old reference is required, and the total possible degradation versus the original reference is bounded by the declared ε of the current epoch plus the sum of the bridge tolerances ρ.

Plus: an audit-planning inequality (how many samples you need), three outcomes (accept / reject / **inconclusive**, both of the last two keep the incumbent), risk-tiered deployment (illustrative: low/medium/high), and a rollback section.

### 1.2 Assumptions it needs (all explicit in the paper)
- Candidate and comparator are frozen before either sample is drawn; samples are independent, bounded (scores in [0,1], paired differences in [−1,1]) and drawn from the **declared** distribution for each metric (Assumption 1).
- A **finite, prespecified** set of primary and protected metrics, with margins fixed before the audit (Assumption 2).
- The **reference evaluator is valid** for what you care about. The theorem only controls the gap *to that reference*, not to "true capability" (Assumption 3, Remark 1).
- No reuse of the audit sample after it influenced a candidate. No optional peeking; repeated monitoring needs sequentially valid methods.
- Observations are independent. Clustered data (same user or session) needs a different design; Hoeffding is "not automatically valid" for correlated traces.
- The comparator can be run on the same instances (pairing). If a change alters task eligibility the paired formula should not be used mechanically.
- Calibration and audit samples come from the same discrepancy distribution (the paper deliberately breaks this in Table 3).

### 1.3 What its evidence actually is
- **One synthetic Monte Carlo study, no real agent.** The abstract says so ("not an evaluation of a deployed agent"; "does not claim empirical validation on a real autonomous-agent system"), §8 repeats it, and §8.4 says "No real-agent code or dataset is claimed to accompany this version."
- **Setting (§8.1):** 3,000 campaigns per condition, 10 candidates per campaign, half beneficial (reference effect +0.25) and half harmful (−0.10), protected effect 0, δ = 0.05, ε = 0.20, α = 0.05, seed 20261112, evaluator optimism b ∈ {0, 0.10, 0.25}, n = m ∈ {5,000, 20,000, 80,000}. Paired differences are simply ±1 draws with the stated mean.
- **Reported result (Table 2):** calibrated EGE accepted no harmful campaign in any of the nine conditions (0/3,000 each). An evaluator-naive bound accepted at least one harmful candidate in 2,997/3,000 campaigns when b = 0.25, and 0/3,000 when b = 0 or 0.10. At n = m = 5,000 EGE accepted only 52.6–76.2% of beneficial candidates (100% at 20,000 and 80,000). The paper itself says the 100% comes from deliberately well-separated effects.
- **Table 3 (assumption violated on purpose):** if the calibration sample is *less* optimistic (+0.05) than the real audit (+0.25), the calibrated gate accepted a harmful candidate in 3,000/3,000 campaigns. The paper says plainly this is a diagnostic, not a counterexample.
- **Table 4 (sample sizes, α = 0.05, R = 3, g = 0.10, λ = 0.5):** global event index j = 1: n ≥ 16,913, m ≥ 67,651 (total 84,564); j = 10: 31,650 + 126,597 (158,247); j = 100: 46,386 + 185,543 (231,929). Per test, per candidate.
- **No evaluator-gaming experiment, no LLM-judge experiment, no canary experiment.** §8.3 only *describes* the real-agent study that is still needed.
- **Author's own statements of limits (§9–10):** cost of calibration, conservatism (later candidates get smaller error budgets and need more data), shift, clustering, severity lost in bounded averages ("a rare catastrophic event may be poorly represented"), and "EGE is a governance framework, not a complete agent security architecture": it does not prevent prompt injection, exfiltration or supply-chain compromise.
- **Disclosure:** the author used ChatGPT for planning, literature discovery, drafting and language. Not a flaw; context.

### 1.4 Is it right?
- **The algebra checks out.** I re-derived the main steps: `L^R = L^E − Û^b ≤ μ^E − b = Δ^R`; the two allocations each sum to α/2 because Σ j⁻² = π²/6; the Hoeffding radii for widths 2 and 4 (`√(2 ln(1/e)/n)` and `√(8 ln(1/c)/m)`); the power condition `2h^E + 2ĥ ≤ g`; and the telescoping sum in Theorem 2. This is my own check, **not** independent peer review.
- **It is not a new method** and says so: Hoeffding, union bound, non-inferiority testing, bridge/telescoping are standard. The contribution is the composition for agent-update adoption.
- **Its honest weak point is cost.** Hoeffding is a worst-case bound. §4 measures what that means on a toy world.
- **Treat it as a design discipline plus a formula set, not as a proven product.**

---

## 2. EGE vs our architecture, side by side

"Ours" = `DESIGN.md` (SLACC + Change Intake & Verification). Everything on our side is a **design target**, not measured. "Gap" means a gap in the written design, which is what we can fix.

| Criterion | EGE (as written) | Ours (DESIGN.md) | Who is stronger / what to do |
|---|---|---|---|
| **Latency and speed: where gates sit** | Only an **offline adoption gate** (audit, then canary). Nothing in the request path. Decision delay = time to collect fresh audit + calibration samples, then canary time. No per-request check is described. | Three speeds: **inline** memory-write firewall (rules, no LLM; "single-digit ms" target, §8), **async** change events and classifier, **batched** T1 evals (minutes–hours), human tiers T2–T4 (hours–days) (§3, §6, §8). | Ours covers the live path; EGE covers only adoption. EGE's gate fits **T2+** (slow lane); keep the cheap inline checks. |
| **Throughput and cost** | The main cost: **fresh labelled audit data plus a separate calibration sample per candidate and per metric** (Table 4: 84,564 to 231,929 samples per test at j = 1…100). Error budget shrinks as 1/j², so each later change costs more. The paper says a deployment needs "empirical cost reporting" and gives none. | Reuses versioned suites (DVC) and a Risk-owned held-out set rotated quarterly (§4.4). T0/T1 cost almost nothing (firewall, batch eval). No per-candidate labelling, **but also no stated statistical test**: "non-inferior within tolerance δ" is not defined. | Ours is cheaper and weaker. Borrow EGE's *sample-size planning* so δ/ε and n are stated, and use fresh labelled audits only for the few T2/T3 changes. |
| **Access control and separation of duties** | Says the audit partition is "an operational resource": access logs for which candidate, which instances, evaluator version, rubric, and whether any result was **exposed to the generator**. Separates generator / evaluation service / governance authority "by services or teams", "distinguishable in logs". **No identity or IAM mechanism** specified. | **Enforced:** per-workload SPIFFE identities; proposer ≠ evaluator ≠ approver ≠ promoter, checked by OPA; RBAC+ABAC roles; agent has read-only access to plan and suites (§4.3, §8). **Gap:** held-out set is "owned by Risk", but the design does not say who may *read* it or require **logged reads**. | Ours is stronger on enforcement; EGE is stronger on **audit-partition discipline**. Borrow: single-use per candidate, read logging, "no audit result flows back to the generator". |
| **Confidentiality (audit data with PII)** | Audit data are real task instances. Paper only says privacy-sensitive content "may be withheld" and explains the reproducibility cost. Calibration by human adjudication adds more people who see the data. No PII handling. | L1 memory pseudonymised and encrypted per tenant; ledger holds digests only; reviewers see redacted diffs; retention and erasure path; Betriebsrat agreement for reviewer logs (§8). **Gap:** we do not say what the *eval sets* are made of. | Neither solves it. Add: audit set built from **pseudonymised closed claims in a separate enclave**, purpose-limited (GDPR Art. 5(1)(b)), covered by the DPIA, with adjudicators under confidentiality. |
| **Integrity** | **Freeze and content-hash the candidate** before the audit. Margins, metrics and analysis fixed before results are seen. Candidate may not change itself during canary. Reproduction record lists candidate hash, reference version, evaluator prompts, calibration records. No signing or tamper-evident ledger. | Signed change events, signed bundles, hash-chained ledger with external anchoring; plan, policy and eval repos not writable by agent identities (§3, §8). **Gap:** no explicit rule that margins and metrics are **committed before the audit is run**. | Ours is stronger on evidence integrity; EGE on **statistical integrity**. Borrow: pre-registration record in the ledger, and "candidate immutable during canary". |
| **Availability and fail-safe** | Canary with explicit stop condition and **named authority to stop**; restore incumbent on failure; rollback as a tested recovery package; **inconclusive keeps the incumbent**. Notes that rollback cannot undo external side effects and asks for compensating actions. Says nothing about what happens when the audit or evaluation service is down. | Failure-mode table (§9): control plane down → serve pinned bundle; eval runner flaky → stay in staging, never promote on "unknown"; ledger write fails → no promotion; firewall down → fail closed for writes; one-step re-pin rollback; kill switch; pinned fallback model. **Gap:** nothing on irreversible actions or compensating actions (grep: none). | Ours is stronger on infrastructure failure; EGE adds the **compensating-action list**, the **three-way outcome** and the "authority to stop" field. |
| **Security threats: gaming the audit set** | **Strongest idea:** fresh audit per candidate, controlled information flow from audit back to generator, evaluator calibration against a blinded reference. Admits a model judge "may favour a candidate's style" and that calibration "may itself be vulnerable". | A Risk-owned held-out set **reused all quarter** (§4.4, §10: "rotation with human approval"). Repeated pass/fail feedback on one reused set is the adaptive-reuse problem the paper cites (Dwork et al. 2015). Salami drift is covered by cumulative-drift check. | EGE is stronger here. Borrow fresh-per-candidate audits for T2/T3 and a leakage rule; keep the quarterly set only for T1 batch checks. |
| **Security threats: poisoning and supply chain** | **Out of scope by its own words:** "does not by itself prevent prompt injection, data exfiltration, supply-chain compromise, malicious tool responses." Assumes the audit and reference are trustworthy. | Memory-write firewall (instruction-pattern, PII, provenance, rate limit), staging store, poisoning probes, feedback de-duplication, and a **11-step verifier pipeline** for new MCP servers, skills and logins (§3, §10, §16.4). | Ours is much stronger. This is where we go beyond EGE. |
| **Security threats: leakage of the audit partition** | Handled by access logging and the rule that audit results touching a candidate make it non-fresh. No technical mechanism (no enclave, no query budget). | Not addressed (see gaps above). | Gap on our side. Add read logs, query budget per candidate, and rotation after any suspected exposure. |
| **Scale: many changes per day** | **Poor fit.** Per-test error `3α/(π² j² R)` falls with the global index j, never reset ("cannot be reset after rejection, rollback"), so sample needs grow with every candidate or bridge test. Needs fresh labelled samples *per candidate*. The paper concedes "audit cost, decision delay, and missed improvements" must be balanced and suggests a finite horizon or confidence sequences as alternatives. | Designed for volume: T0/T1 auto with batching; humans only on T2–T4; approval-fatigue controls (§6, §11). **Gap:** batching many in-envelope changes has **no family-wise error control**. | Ours scales; EGE does not. Borrow an **error budget per period for T2+** only, not for every event. |
| **Regulatory fit (EU AI Act Art. 9/15/72, Annex IV)** | **No regulatory content at all** (no mention of the AI Act, GDPR or any regulator in the text). But its mechanics line up with the law, see the next rows. | Explicit mapping: Art. 3(23)/43(4) substantial modification, Art. 9 risk management, 12 logs, 14 oversight, 15 accuracy/robustness/feedback loops, 72 post-market monitoring, Annex IV 2(f) predetermined changes (RESEARCH.md, DESIGN §5, §8, §16.11). | Ours is stronger on mapping; EGE supplies **testing evidence** that our mapping lacks (next rows). |
| ↳ Art. 9(6)/(8) | "Testing shall be carried out against **prior defined metrics and probabilistic thresholds**" (Art. 9(8), text checked at https://artificialintelligenceact.eu/article/9/). | Our rule says "non-inferior within tolerance δ" with no stated probability. | **EGE matches this almost word for word.** Borrow: prespecified metrics and a stated error level α. |
| ↳ Annex IV 2(g) and Art. 3(32) | Audit partition ≈ "testing data" used "for providing an independent evaluation". Its record lists candidate hash, reference version, calibration records, raw aggregate scores. | Evidence pack lists eval report digests (§3 step 7), but not the **test-data description and signed test reports** that Annex IV 2(g) asks for ("validation and testing data used and their main characteristics; metrics...; test logs and all test reports dated and signed", https://artificialintelligenceact.eu/annex/4/). | Gap on our side. Borrow EGE's record fields into the evidence pack. |
| ↳ Art. 15(4), Art. 72 | Information flow audit → generator controlled (feedback-loop idea); canary and shift-triggered re-audit. | Feedback-loop controls and drift monitor with auto-rollback. | Complementary. |

**Two cautions on the legal column.** (a) Art. 9, 15 and Annex IV bind **high-risk** systems; whether Vela's claims triage is high-risk depends on its use, and that needs a legal check, otherwise these articles are good practice, not obligations. (b) The article page I read states the high-risk application dates as 2 Dec 2027 / 2 Aug 2028 (Art. 113(c) as shown there). I did not verify the legislative status of that change; check before quoting dates.

---

## 3. Verdict

### 3.1 What EGE does that we lack, and should borrow
1. **Pre-registration.** Metrics, margins (δ, ε), α and the analysis are written to the ledger **before** the audit is run. (Matches Art. 9(8).)
2. **A fresh, single-use audit partition per candidate** for T2/T3 changes, with **read logs** and a hard rule: no audit result goes back to the proposer. (Lab evidence for why in §4.)
3. **Protected-capability list with ε against a fixed, versioned reference**, plus **bridge tests** when the reference is replaced. We have "cumulative drift vs the last human-reviewed baseline"; EGE gives the exact bookkeeping (ε of the epoch + sum of bridge tolerances).
4. **Three outcomes: accept / reject / inconclusive**, logged separately; inconclusive keeps the incumbent.
5. **Sample-size planning** stated up front (how many labelled claims a decision needs), so the cost is visible to the Risk owner.
6. **Evaluator calibration for any LLM judge**, against a deterministic check or adjudicated sample. Do it **periodically per judge version and per candidate *class***, not for every candidate (see 3.3).
7. **Canary hygiene:** candidate immutable during canary, named authority to stop, deterministic stop thresholds or sequentially valid monitoring (no repeated peeking at a fixed-sample interval).
8. **Irreversible-action list and compensating actions** for any candidate that gains write tools. We currently have none.
9. **Clustered sampling**: claims from one policyholder are not independent. Sample by policyholder.
10. **Audit-record fields** for the Annex IV 2(g) pack: test-data description, evaluator version, rubric, raw aggregates.

### 3.2 What we do that EGE lacks
- Inline **memory-write firewall** and staging store (EGE has nothing in the live path).
- **Enterprise identity and enforced separation of duties** (SPIFFE, OPA), RBAC/ABAC and an auditor role.
- **Signed, hash-chained, externally anchored evidence**, signed bundles, one-step re-pin rollback and a kill switch.
- **Supply-chain intake** for MCP servers, skills, connectors and logins (11-step verifier pipeline).
- **Policy-as-code change plan and risk tiers with pre-approved patterns.** (EGE has *illustrative* tiers and says the organisation must define its own; it has no mechanism.)
- **EU legal mapping** (AI Act, GDPR, DORA/BaFin, Betriebsrat).
- **Failure-mode table** for infrastructure faults and **approval-fatigue controls**.

### 3.3 What in EGE is impractical for an enterprise as written
- **Sample cost.** Table 4 needs tens of thousands of labelled samples per metric test *per candidate*. My lab (§4) shows the same: with ε = 1% on the protected slice, the literal bound needed roughly 98,000 to 162,000 fresh labelled *non-target* claims before even a perfect candidate was accepted.
- **Per-candidate calibration** means a trusted reference (adjusters or a deterministic verifier) must label a **second** large sample for every candidate. For claims, adjudicated labels are slow and expensive.
- **The 1/j² budget never resets**, so a firm shipping many changes a day exhausts it, or pays more each time. Unusable as a gate on every event.
- **Worst-case Hoeffding** is loose. In my lab a plain normal-approximation bound passed good candidates at n = 100 per stratum while the literal bound passed none up to n = 30,000. A real deployment would use exact or variance-aware bounds, which the paper itself lists as future work.
- **Needs same-instance pairing and a stable declared distribution.** If a change alters eligibility or tools, or traffic drifts, the guarantee does not carry over.
- **Averages hide rare disasters** (the paper admits this); those need hard constraints, which we already have.
- **No real-agent validation and no code** exist for this version. Nobody has shown the overhead on a real system.
- **Practical rule for us:** use **EGE-lite** (fresh audit, prespecified δ/ε, a variance-aware or exact lower bound) for **T2/T3 only**; keep point-estimate gates plus guard sets for T1; never use EGE as the gate for T0.

---

## 4. Experiment: does EGE's core idea beat Brevet's shipped gate on our setup?

**Label: synthetic lab experiment, fake claims, hand-built candidates, measured on this box.** It tests *freshness and coverage*, **not** EGE's calibration step and **not** the theorem. A gate that never accepts a bad candidate is not evidence that Theorem 1 holds (it is conservative by construction).

### 4.1 Question and hypotheses (written before the run)
Brevet's gate (`brevet/runner.py` L69, `brevet/evals.py` L36–74, `brevet/delta.py` L186): eval cases are compiled **only from substituting overrides** (claims the agent got wrong), then dealt `i % 2` into "held-in" and "held-out". The release gate is `held_in Δ ≥ 0 ∧ held_out Δ ≥ 0 ∧ max Δ > 0`.

- **H1 (overlap):** an **overfit** candidate that only memorises the claims behind the overrides passes Brevet's shipped gate (≥ 90% of campaigns), because the "held-out" half comes from the same overrides.
- **H2 (coverage):** a candidate that fixes the override cases but **harms claims no case covers** (over-broad rule, small harm just beyond ε) also passes the shipped gate.
- **H3 (guard cases help only partly):** adding "regression guard" cases from claims the agent already got right reduces but does not remove H2.
- **H4 (freshness works):** an EGE-style **source-disjoint fresh audit** rejects the overfit and over-broad candidates and accepts the good one; the small-harm candidate is the hard case and needs more audit data.
- **H5 (cost):** the literal EGE Hoeffding bound with ε = 1% needs on the order of 10⁵ fresh labelled claims. (Predicted from the formula `n ≥ 2 ln(1/e_j)/ε²`: j = 1: 97,595 … j = 5: 161,973.)

### 4.2 Setup (all synthetic; code in `experiment/ege_vs_brevet.py`)
- **World:** claims with peril (water, fire, theft, glass, storm), amount (lognormal), prior claims, region. True routing: fire → specialist, theft with ≥ 2 priors → SIU review, glass < EUR 800 → fast-track, **water < EUR 2,000 with no prior claim → fast-track (the "target slice", about 13.6% of claims)**, else standard. **3% label noise** (adjuster inconsistency).
- **Baseline Vela:** knows everything except the water fast-track rule. Its errors on the target slice are what the adjuster overrides.
- **Learning stream:** K claims run through the **real Brevet** loop: `brevet.wrap` → `agent.run` → `record_final` (override on every wrong draft) → `dream()` (mines the rule, compiles eval cases) → `evaluate(baseline=True)` → `evaluate()` per candidate → `EvalRunner.compare` (the same function and `conservative_gate` that `release` uses). I did **not** run signing, `dawn` or `release` (they are not part of the gate decision).
- **Five candidates** (stand-ins, like Brevet's own demo): `good` (water small, no prior → fast-track); `noop`; `overfit` (fast-track exactly the claim IDs behind the overrides, nothing else); `overbroad` (all water claims → fast-track); `subtle_harm` (good rule plus glass < EUR 1,000 → fast-track; the true cut-off is 800).
- **Truth:** each candidate's effect on a fresh population of 100,000 claims. "Truly good" = primary effect ≥ δ = 0.10 on the target slice **and** protected effect ≥ −ε = −0.01 on all other claims. Measured: `good` +0.960 / 0.000 (truly good in all campaigns); `noop` 0 / 0; `overfit` 0 / 0; `overbroad` +0.960 / −0.187; `subtle_harm` +0.960 / −0.029. So four of five are truly not acceptable.
- **Gates compared:**
  - **G0** Brevet as shipped (cases from overrides only, `i % 2` split).
  - **G0b** Brevet plus 16 (K = 100) or 48 (K = 400) "regression guard" cases from claims the adjuster accepted unchanged. Still the same stream and the same `i % 2` split.
  - **G1** fresh audit, point rule: mean paired difference ≥ δ on target and ≥ −ε on others. No confidence bound.
  - **G2** fresh audit, **EGE Hoeffding lower bound** (the formula from the paper, `e = 3α/(π² j² R)`, R = 2, j = the candidate's position in a random order within the campaign, α = 0.05). **Calibration omitted** (the evaluator is the deterministic label itself, so the calibration term is zero by construction).
  - **G3** fresh audit with a **normal-approximation (CLT) lower bound** at the same e. This is **my variant, not in the paper**; it is not worst-case valid.
- **Fresh audit** = new claims never used by the learner: n target-slice claims and n other claims, n from 100 to 200,000 (the largest runs cap the target sample at 3,000 to save compute).
- **Runs:** 1,000 campaigns at K = 100; 300 campaigns at K = 400; 200 campaigns for the big-n sweep. Each campaign has a fresh stream, fresh IDs and fresh audit samples; fixed seeds.

### 4.3 Measured results (pass rate per candidate; **a pass on a truly-not-good candidate is a false accept**)

**Main run, K = 100 (about 15.5 override cases per campaign: mean; min 5, max 28; 8.0 held-in, 7.5 held-out):**

| Gate | good (should pass) | noop | overfit | overbroad | subtle_harm |
|---|---|---|---|---|---|
| **G0 Brevet as shipped** | 100.0% (1000/1000) | 0.0% (0/1000) | **100.0% (1000/1000)** | **100.0% (1000/1000)** | **100.0% (1000/1000)** |
| **G0b Brevet + 16 guard cases** | 100.0% | 0.0% | **100.0%** | **96.6% (966/1000)** | **99.9% (999/1000)** |
| G1 fresh, point rule, n=100 | 100.0% | 0.0% | 0.0% | 0.0% | **21.4% (214/1000)** |
| G1 fresh, point rule, n=300 | 100.0% | 0.0% | 0.0% | 0.0% | 3.4% (34/1000) |
| G1 fresh, point rule, n=1000 and up to 30,000 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% (0/1000) |
| G2 EGE Hoeffding, n = 100 … 30,000 (every size) | **0.0% (0/1000)** | 0.0% | 0.0% | 0.0% | 0.0% |
| G3 CLT bound, n=100 | 100.0% | 0.0% | 0.0% | 0.0% | 4.3% (43/1000) |
| G3 CLT bound, n = 300 … 30,000 | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% |

**K = 400 (300 campaigns; about 62.4 override cases and 110.4 with guard cases):** G0 passes `overfit`, `overbroad`, `subtle_harm` in 300/300 each; **G0b with 48 guard cases still passes all three in 300/300**. G1 at n = 300: `subtle_harm` 3.7% (11/300), every other bad candidate 0%; G2 passes nothing at n = 300 or 3,000; G3 at n = 300 and 3,000 passes `good` only.

**Big-n sweep (200 campaigns; target sample capped at 3,000):** the literal EGE bound's pass rate for the **good** candidate, by number of fresh labelled "other" claims:

| fresh labelled "other" claims | G2 (EGE Hoeffding) accepts `good` | G3 (CLT) accepts `good` |
|---|---|---|
| ≤ 50,000 | 0.0% (0/200) | 100.0% (200/200) |
| 100,000 | 22.5% (45/200) | 100.0% |
| 150,000 | 63.0% (126/200) | 100.0% |
| 200,000 | 100.0% (200/200) | 100.0% |

No bad candidate was accepted by G2 or G3 at any size in this sweep (0/200 each).

**Evidence overlap inside Brevet (measured):** on average **82.8%** of the eval cases (min 47%) at K = 100, and 86.4% at K = 400, come from the very overrides that produced the mined rule. The rest come from one-off label-noise overrides that did not form part of any mined rule.
**Brevet G0b mechanism (measured):** for `overbroad`, mean held-in Δ was +0.301 and a half was negative in only 34/1,000 campaigns, so the gate is passed because gains outweigh losses, consistent with the warning in `brevet/evals.py` ("gains and losses can still cancel out inside one half").
**Cost (measured counts, no new labels needed for G0).** G0 needs **0** new labelled claims. G1/G3 separated the candidates from n = 300 per stratum (600 labelled claims). G2 needed **98,000 to 162,000+** other claims for `good` to pass at all; the exact analytic thresholds for ε = 1%, α = 0.05, R = 2 are 97,595 (j=1), 125,321 (j=2), 141,540 (j=3), 153,047 (j=4), 161,973 (j=5), which is why the pass rate steps up with n.
**Compute (measured wall-clock):** 116 s + 188 s + 27 s on 4 workers, about 5.5 minutes for the final three runs.

### 4.4 What the results mean, in simple words
- **H1 supported.** Brevet's shipped gate passed the memorising candidate in 1,000/1,000 campaigns, and 100% again at K = 400. The "held-out" half is not independent of what built the rule.
- **H2 supported.** With the default gate, the over-broad and the slightly harmful candidates also passed 100%. Reason: eval cases come only from claims the agent got **wrong**, so there is no case that notices harm to claims that were right. Brevet's docs say the deployer must supply independent tests; this shows what happens if only the override cases exist.
- **H3 supported in this setup.** Guard cases made almost no difference (96.6% and 99.9% at 16 guards; 100% at 48 guards).
- **H4 supported with a caveat.** Fresh-audit gates rejected `overfit` and `overbroad` in every campaign at every size and accepted `good` in every campaign. The slightly harmful candidate (−2.9 points) was accepted 21.4% of the time with only 100 audit claims per stratum and 0% from n = 1,000. **The point rule needs enough data to see small harm.**
- **H5 supported.** Literal EGE accepted nothing up to 50,000 and needed about 10⁵–2×10⁵ fresh labelled claims. That is the cost that makes it impractical as a gate on every change, though it is safe.
- **Biggest practical lesson:** most of the benefit came from two cheap things, **a fresh audit sample** and **protected-slice coverage**, not from the heavy statistics.

### 4.5 Threats to validity (read before quoting any number)
- **Hand-built candidates.** I made the bad candidates on purpose. The results show **mechanisms**, not how often real self-learning agents produce such candidates.
- **Large effects.** The good rule improves the target slice by +0.96; real effects are usually small. The harm cases (−0.187 and −0.029) are deliberately visible to a big audit. With small true effects, G1 and G3 would also need much more data.
- **Calibration not tested.** The evaluator is the label itself, so EGE's calibration step (its main statistical novelty) is zero here. Evaluator gaming, LLM-judge optimism and Table 3 style mismatch are **not** tested.
- **One protected slice and one primary slice,** stratified sampling. Real claims are clustered by policyholder; I used independent claims.
- **Brevet side:** I ran its real `wrap`, `record_final`, `dream`, `evaluate`, `compare`, but **not** `release`, `dawn` or signing. A stub agent stands in for a model. Brevet's authors say the deployer must supply independent tests; G0 deliberately shows the override-only default. Brevet is alpha.
- **Run-to-run variation:** Brevet's case order depends on random IDs, so its numbers vary a little between repeats with the same seed (for example `overbroad` under G0b was 96.1% in an earlier run and 96.6% in the final run). The fresh-audit gates use seeded numpy and repeated exactly.
- **G3 is my variant** and is not worst-case valid; G2 is the paper's formula minus the calibration share.
- A 0% false-accept count has a 95% upper limit of about 0.4% at 1,000 campaigns and 1.3% at 300 (Wilson).

### 4.6 Reproduce
```
cd /workspace/portfolio/self-learning-agent-compliance/experiment
# needs: pip install -e /tmp/brevet-full numpy scipy   (Brevet v0.4.0, Python 3.x, numpy 2.5.5, scipy 1.18.1 here)
python ege_vs_brevet.py --campaigns 1000 --workers 4 --audit 100 300 1000 3000 10000 30000 --out results_K100.json
python ege_vs_brevet.py --campaigns 300 --K 400 --guard 48 --workers 4 --audit 300 3000 --seed0 20271127 --out results_K400.json
python ege_vs_brevet.py --campaigns 200 --workers 4 --audit 50000 100000 150000 200000 --np-cap 3000 --seed0 20281127 --out results_bign.json
python summarise.py results_K100.json "Main run" 100 300 1000 3000 10000 30000
```
Files: `ege_vs_brevet.py` (experiment), `summarise.py`, `results_*.json` (raw per-campaign output), `summary_*.txt`.

### 4.7 What I did NOT run: plan for follow-up work (all PROPOSED; hours are my estimates, not measurements)
| # | Test | What it checks | Metrics | Effort |
|---|---|---|---|---|
| T2 | **Evaluator calibration and style gaming** | A noisy "LLM-judge" stub that rewards output style; candidates that change style but not accuracy. Compare naive vs calibrated bound (EGE Table 2/3 in our setting). | harmful-accept rate; extra labels spent on calibration | 4–6 h |
| T3 | **Adaptive reuse of a held-out set** | A search loop queries one reused held-out set Q times (our quarterly Risk set) vs fresh confirmation for the winner. | true effect of the accepted winner; harmful-accept rate vs Q and set size | 3–4 h |
| T4 | **Clustered claims** | Several claims per policyholder; independent vs cluster-level bounds. | coverage of the bound; wasted data | 3 h |
| T5 | **Small true effects** | Replace +0.96 by +0.02…0.10; power vs n for G1/G3/G2. | power curve; labels needed | 2–3 h |
| T6 | **Real model candidates** | Replace stubs with an LLM prompt-editing loop over synthetic claims, still no PII. | all of the above on real candidates | 1–2 days |
| T7 | **Canary and restore drill** | Simulate drift in a canary; check stop rule and restore time. | time to stop; share of bad traffic served | 4 h |
| T8 | **Upstream value for Brevet** | Turn the source-disjoint split (C3 in BREVET-CONTRIBUTION.md) into a tested patch. | tests pass; benchmark unchanged for good candidates | 1–2 weeks (only after talking to maintainers) |

---

## 5. Recommended next steps
1. **Keep EGE as a design discipline, not as a gate on everything.** Add to DESIGN.md: pre-registration, fresh single-use audit for T2/T3, read logs on the audit set, protected list with ε and bridge bookkeeping, three outcomes, compensating-action list, and the Annex IV 2(g) record fields (§3.1).
2. **Use the experiment as portfolio evidence, honestly labelled.** The headline that can be defended: *"On a synthetic lab world, Brevet's shipped override-only gate passed a memorising candidate and two harmful candidates in 100% of campaigns; a fresh source-disjoint audit rejected them, at a cost of a few hundred labelled claims in that toy setting. The literal EGE bound needed about 10⁵."*
3. **Offer the finding to Brevet's maintainers only with Mir's explicit approval.** It would support contribution C3 (source-disjoint audit split). I have not opened an issue or contacted anyone.
4. If Mir wants more evidence, run T2 and T3 first (about one working day), because they test what this run could not: evaluator gaming and reuse of a held-out set.
