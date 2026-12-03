# Self-Learning Agentic AI: Compliance and Control

[![ci](https://github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control/actions/workflows/ci.yml/badge.svg)](https://github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control/actions/workflows/ci.yml)

**Problem.** Employees and internal self-learning agents install MCP servers, plugins, skills and packages, and a self-learning agent can rewrite its own prompt, memory and tools. Without a gate, a poisoned tool, a quietly added permission or a change that "improves" one skill while harming another reaches production, and nobody can show afterwards who approved what and on which evidence.

**What it does.** A local, deterministic reference implementation of three controls. (1) A gateway runs only allowlisted items at a pinned digest; anything else is blocked and becomes one Change Request. (2) The agent cannot change itself: memory writes, prompt changes and tool changes are proposals, classified into risk tiers by policy-as-code. (3) Risky changes get a governed audit on fresh, single-use data, human approval by named roles, then shadow, canary, enforce and rollback, and every step is a record in a hash-chained evidence ledger. It adds to the repo, tool catalog and CI the company already runs; it replaces none of them.

**Run it in 3 steps** (Python 3.10+, no third-party runtime packages, no network, no account):

```bash
git clone https://github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control && cd self-learning-agentic-ai-compliance-and-control
python3 -m pip install -e ".[dev]"
make demo        # or: slaicc demo   (a few seconds, deterministic)
```

**Result** (the demo output is pinned in [`demo/expected_output.md`](demo/expected_output.md) and checked by a golden test; fictional client Kaltwinkel Versicherung AG, consultancy Northwind Advisory, synthetic data):

| | |
|---|---|
| Gateway | an unapproved MCP server is blocked and opens one Change Request; the same item arriving by ticket and by drift detection is deduplicated into that one request |
| Verifier | a candidate with a hidden instruction and a trap-credential read is refused (decision X); a clean one passes with one reviewer (decision R) and is published |
| New permission | an approved item that ships a new version with a new permission is held as drift, with a scope diff and two reviewers from different functions (decision F) |
| Governed audit | `good` accepted; `overfit`, `overbroad` and `subtle_harm` rejected on fresh evidence; an under-powered plan is `inconclusive`. A tuning-set-only gate passes all four, which is the point of the contrast |
| Release | forced canary breach stops and rolls back automatically; a clean canary reaches enforce; the kill switch denies a digest at the gateway first |
| Ledger | 42 records, hash chain verifies |
| Tests | 131 pytest tests pass offline on Python 3.10 and 3.13 with the OPA binary and an OPA server present; 125 pass and 6 skip (they need `opa`) without it. `opa test` on the Rego policies: 24 of 24 |

![Architecture: a gateway allows only approved, pinned MCP servers, plugins, skills and GitHub repos or packages, and routes unapproved items into verification; the self-learning agent's own changes are proposals that go through a governed audit and approval.](docs/diagrams/architecture-v2-final.png)

Part 1 is the run-time path: employees and agents behind one gateway, the memory-write check, and the change path (classifier, governed audit, tiered approval, shadow, canary, enforce, drift monitor) writing to the evidence ledger. Part 2 is intake and verification: a blocked or changed item is deduplicated, verified, tiered, merged to the tool catalog repo and published as a signed policy bundle. Red marks the key risks; the single points of failure are listed in [`docs/operations.md`](docs/operations.md).

**Synthetic demo, no legal conclusion.** Everything here is synthetic and nothing is measured on real systems. The signing keys are clearly fake, the sandbox replays recorded traces and never runs untrusted code, and the "pull request" is a local commit in a temporary copy. Whether any use case is high-risk under the EU AI Act is a human decision, never a system output.

---

## How it works

| Control | What happens | Code |
|---|---|---|
| Gateway | Allow only if the item is on the allowlist at its pinned digest and not denylisted. Any policy or catalog error blocks. | `gateway/`, `catalog/policies/gateway.rego` |
| Memory-write check | Inline rules and a rate limit: safe notes apply automatically (T0/T1), injection-like notes are staged for review. | `memcheck/` |
| Change classification | Rego rules put a change in a tier. Prompt, tool and permission changes are T2/T3. | `changes/`, `catalog/policies/tiers.rego` |
| Intake and verifier | One Change Request per artefact digest; provenance, secrets, hidden instructions, scope diff and a replayed sandbox. | `intake/`, `verifier/` |
| Approval | R needs one reviewer, F needs two from different functions, X is refused. The proposer is never the approver; the plan author is never the release approver. | `approval/`, `catalog/policies/approval.rego` |
| Governed audit | Pre-registered plan, single-use audit set read only by the audit service, protected-capability check, exact binomial lower bound; outcome accept, reject or inconclusive. | `audit/` |
| Release | Shadow, canary, enforce, rollback; named people can stop a canary; kill switch. | `release/` |
| Evidence ledger | Append-only, hash-chained, signed records with Annex IV 2(g)-style fields; `ledger verify` finds tampering. | `ledger/`, `report/` |

Policies are OPA/Rego with unit tests. With the `opa` binary on `PATH` the app evaluates through OPA; without it, a Python mirror answers the same contract so the demo runs offline. Other commands:

```bash
make test                                        # compliance scan, lint, opa test (if installed), pytest
slaicc ledger verify                             # check the hash chain
make report                                      # render report.md and report.html from the ledger
```

## Fail closed, and the single points of failure

| Failure | Behaviour |
|---|---|
| Policy engine error or unreadable catalog | Gateway blocks (`input_error`), never allows |
| Ledger write fails | Publish and release are refused: no evidence, no change |
| Audit set reused or unreadable, plan edited after reading | Audit is `inconclusive`; the incumbent stays |
| Canary breach | Automatic stop and rollback; restart needs a new approval |
| Approver is the requester | Refused |

Single points of failure, named on purpose (details and runbooks in [`docs/operations.md`](docs/operations.md)): **one evidence ledger**, **one signing key**, **one catalog and policy repo**, **one audit set and service**, **one pool of approvers**, **one policy engine**.

## How it fits the enterprise

| Already running | How this fits |
|---|---|
| Tool and package governance (lockfiles, org policy files) | The catalog is the single source; a client-side policy can be generated from it. The gateway covers run time, which install-time tools cannot see. |
| Source control and CI | Approving an item is a pull request to the catalog repo with the existing branch protection and four-eyes. |
| Policy engine (OPA) | Gateway, tier and approval decisions are Rego with tests. |
| Ticketing and change board | One Change Request per blocked or changed item, owned by the existing process. |
| Identity and access | Roles are plain names in the demo; separation of duties is enforced in code and Rego. Production identities come from the IdP (design only). |
| ISMS and internal audit | The ledger and the Annex IV 2(g)-style export are evidence for change management and AI governance. Mappings are illustrative, not a conformity claim. |
| DPO and works council | The ledger holds digests, not transcripts; reviewer logs need works-council agreement before any live use (design only). |

## Repository map

```
src/slaicc/   gateway/ memcheck/ changes/ intake/ verifier/ audit/ release/ ledger/ report/ publish/ + models, config, signing, opa, catalog
catalog/      allowlist, pinned digests, protected capabilities, audit plans, Rego policies and their tests
data/         synthetic candidates, behaviour traces and a synthetic claims world
demo/         run_demo.sh and the pinned expected output
tests/        pytest, mirrors src/
docs/         DESIGN.md, EGE-COMPARISON.md, LIMITS.md, operations.md, report.pdf (case study), cv-linkedin.md, spec/ (requirements, design, tasks), diagrams/
```

## Limits

See [`docs/LIMITS.md`](docs/LIMITS.md). In short:

- Signing is a fake HMAC key, not a PKI. The sandbox replays recorded traces; it only detects what a trace encodes.
- The statistics (exact Clopper–Pearson bounds, margins, alpha) are proposed planning aids that need a statistician's sign-off.
- The protected-capability list is only as complete as its entries; anything unlisted is not protected.
- The synthetic candidates were written by the same person as the checks. The audit results show the mechanism works on those stand-ins, not how often real agents produce such changes.
- Docker Compose is wired but was not run here; `make demo` runs the identical story without it.

## How I built this

**What I owned.** The problem framing and the enterprise design: the two-part architecture diagram, the risk tiers, the separation-of-duties rules, the fail-closed defaults and the failure-mode table. I wrote the requirements and task plan, and chose the governed audit (pre-registered plan, single-use fresh data, protected capabilities, three outcomes) after reading the research on evidence-gated self-updates. I also designed the synthetic claims world and the four candidate stand-ins (good, overfit, over-broad, subtly harmful) and the lab experiment in [`docs/EGE-COMPARISON.md`](docs/EGE-COMPARISON.md), and

**What didn't work.**

1. **A package that Git silently ignored.** `.gitignore` listed `publish/` to keep the demo's output folder out of Git. That pattern also matched the source package `src/slaicc/publish/`. The phase 1–6 commit imported that package, but it contained no files from it, so a clean clone of that commit could not run the demo. The fix was to anchor the rule as `/publish/` and add the package.
2. **A policy input wrapped one level too deep.** The OPA adapter sent `{"input": {...}}` to `opa eval --stdin-input`, which already treats the document as `input`. Every lookup therefore failed and an approved item came out blocked as "not on the allowlist". It failed closed, so it looked like a strict policy rather than a bug. The fix was to send the bare document, and `tests/test_opa.py` now runs the real policies through the binary.
3. **The literal worst-case statistical bound was unusable.** In my synthetic lab experiment, the bound from the paper I started from accepted nothing below roughly 98,000 fresh labelled claims, even for a perfect candidate. Fresh data and protected-slice coverage gave most of the benefit, so the design uses an exact binomial lower bound instead. That bound is still a proposal, not validated.

## License

Apache-2.0. Fictional client and synthetic data only; no real company, system or person is represented.
