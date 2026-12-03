# Operations: failure modes, single points of failure, runbooks

This page is the review agenda for the design. It says what the demo does when a part fails (checked by tests unless marked *design only*), which parts are single points of failure, and what a human does about each. Everything runs on synthetic data for a fictional client; this is the shape of the operating model, not a claim about a production system.

## Where it sits in the existing architecture

The controls are placed on the paths a company already runs. They replace none of them.

| Already running | Fit |
|---|---|
| Developer tooling and package or repo governance (for example APM-style lockfiles and org policy) | The catalog is the single source for the allowlist; a client-side policy file can be generated from it. The gateway covers what such tools cannot see: calls at run time. |
| Source control and CI (a "tool catalog" repo) | Approving an item is a pull request to the catalog repo: allowlist, pinned digest, scopes. Branch protection and four-eyes stay as they are. In the demo this is a local commit in a temp copy, never a push. |
| Policy engine (OPA) | Gateway, tier and approval decisions are Rego with unit tests. Without the binary the Python mirror answers the same contract. |
| Ticketing and change board | Every blocked or changed item becomes one Change Request that the existing process can own. |
| Identity and access | Identities are plain role names in the demo; separation of duties is enforced in code and in Rego. In production they come from the company's IdP. *Design only.* |
| ISMS and internal audit | The hash-chained ledger and the Annex IV 2(g)-style export are evidence for change management and AI governance. Mappings are illustrative, not a conformity claim. |
| DPO, works council, risk | Reviewers see redacted evidence, the ledger stores digests not transcripts, and reviewer logs need works-council agreement before any live use. *Design only.* |

## Failure modes

| Failure | Behaviour | Covered by |
|---|---|---|
| Policy engine error or unreadable catalog | The gateway blocks with reason `input_error`. It never allows on an error. | tests for the gateway and the OPA adapter |
| OPA binary missing | The Python mirror answers with the same input and output contract. | `test_opa.py` (binary tests skip without it) |
| Ledger write fails | Publish and release are refused. No evidence, no change. | tests for publish and release |
| Audit set already used, or unreadable | A second read is refused and the audit returns `inconclusive`; the incumbent stays. | audit tests |
| Plan edited after the audit data was read | The audit returns `inconclusive` (reason: plan changed after read) and needs a new plan. | audit tests |
| Under-powered audit | Outcome is `inconclusive` and the incumbent stays. | golden demo |
| Canary breach | Automatic stop and rollback to the previous version, restart needs a new approval. | release tests |
| Approver is also the requester, or the same person twice | Refused. Decision F needs two approvers from different functions. | approval tests |
| Ledger tampered with | `ledger verify` reports the first broken record. | ledger tests |
| Control plane down | The data plane keeps serving the pinned bundle; new changes wait. *Design only.* | `docs/DESIGN.md` section 9 |
| Mass upstream compromise (many bumps at once) | A circuit breaker would freeze auto-merge and send everything to review. *Design only.* | `docs/DESIGN.md` section 16.9 |

## Single points of failure

These are marked on the architecture diagram and are the agenda for the design review.

1. **One evidence ledger.** One SQLite file with one chain. Losing it loses the history; corrupting it stops releases by design. Production needs replication and external anchoring of the head hash.
2. **One signing key.** The demo signs everything with one clearly fake HMAC key. A real deployment needs per-role keys in an HSM or a keyless scheme, with rotation.
3. **One catalog and policy repo.** Whoever can merge there decides what runs. Four-eyes, signed commits and no write access for any agent identity are the controls.
4. **One audit set and one audit service.** The set can be used once; if it is lost or exposed, the audit is void and a fresh set must be drawn. The service is also the only reader of its items.
5. **One pool of approvers.** If the reviewers are absent, changes queue and nothing is auto-approved. Plan deputies and daily review caps before go-live.
6. **One policy engine.** A down engine blocks changes and gateway decisions (fail closed). That is safe, but it is an availability risk for the approved path unless the pinned bundle is cached at the gateway.

## Runbooks (what a human does)

The kill switch and the canary stop are implemented and demonstrated. The others describe the intended operating model and are *design only*.

**Kill switch (implemented).** To pull an approved item, deny its digest. The release controller writes the denylist to the gateway first and then to the clients, and records the action in the ledger. The gateway policy checks the denylist first, so the item is blocked on the next call with reason `killswitch`. Bringing it back is a new Change Request.

**Canary stopped (implemented).** The candidate stays frozen. The proposer and the promoter cannot override a stop. Restart needs a fresh approval.

**Ledger verify fails.** `ledger verify` names the first record that is broken and why (sequence gap, broken link, altered content or bad signature). Releases and publishing already refuse when a ledger write fails. Treat a failed verify as a security incident until the cause is known, restore from an anchored copy, and never repair records by hand.

**Exposed audit set.** A set that is used twice, or whose plan changed after reading, returns `inconclusive`. Draw a fresh set with a new plan and re-run; do not reuse results from the exposed set.

**Rotating the signing key.** Publish a new bundle signed with the new key, keep the old key only to verify old records, and record the rotation in the ledger. The demo uses one fake key from the environment and does not implement rotation.
