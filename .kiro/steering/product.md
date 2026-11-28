
**Purpose.** A local, demoable MVP of "Self-Learning Agentic AI: Compliance and Control" (see `docs/DESIGN.md` and `docs/diagrams/architecture-v2-final.png`).
A fictional enterprise (Kaltwinkel Versicherung AG, 2-3k employees) uses AI assistants and coding agents, plus internal self-learning agents. The MVP shows three controls:
1. **Allowlist + pinned versions.** MCP servers, plugins, skills (SKILL.md) and GitHub repos/packages run only if approved, at a pinned digest. Unapproved items are blocked at a gateway and become a Change Request. A new version or hash drift is a new Change Request.
2. **Self-changes are proposals.** The self-learning agent cannot change its own prompt, memory, tools or MCP config. Safe memory writes apply automatically (T0/T1); risky ones are staged for review.
3. **Governed change.** T0/T1 = routine, automatic after fast checks. T2/T3 = big or risky: governed audit (pre-registered plan, single-use audit set, protected-capability check, accept/reject/inconclusive) + human approval, then shadow, canary, enforce, rollback. Every step is a record in a hash-chained evidence ledger with Annex IV 2(g)-style fields.

**Framing rules.**
- Fictional client and fictional consultancy ("Northwind Advisory"). Nothing is real, nothing is measured on real systems.
- Everything is marked PROPOSED / demo. No legal conclusions: whether a use case is high-risk under the EU AI Act is a human decision.
- Claude and ChatGPT may appear only as examples in docs. The MVP must not need any real vendor, account or API key.

**Done means:** a reviewer can run one command, watch the demo in under 15 minutes, and read a short report that shows what was blocked, verified, audited, released and recorded.

---

