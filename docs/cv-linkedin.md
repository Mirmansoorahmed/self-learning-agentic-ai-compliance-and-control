# Self-Learning Agentic AI: Compliance and Control: CV bullets and LinkedIn drafts

Drafts only. Nothing has been posted.
Repo: https://github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control
Source of every figure: the pinned demo output and the test run in the repository, plus the lab experiment write-up in its docs.
Framing: personal portfolio project on synthetic data. Do not describe it as client or production work.

**CV heading (EN):** Self-Learning Agentic AI: Compliance and Control: governance gateway, audit gate and evidence ledger for AI agents and their tools (personal portfolio project, 2026), github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control
**CV heading (DE):** Self-Learning Agentic AI: Compliance and Control: Governance-Gateway, Audit-Gate und Nachweisprotokoll für KI-Agenten und ihre Tools (persönliches Portfolio-Projekt, 2026), github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control

## CV bullets (English)

- Designed and built a reference implementation in Python for governing AI agents that install tools (MCP servers, plugins, skills, repositories) and, in the case of self-learning agents, change their own memory, prompt and tools: a gateway runs only approved items at a pinned digest, and everything else becomes one change request.
- Implemented risk-tiered decisions as OPA/Rego policy-as-code with unit tests (with an offline Python fallback), a verifier for hidden instructions, planted secrets and permission changes, and separation of duties (requester never approves; two reviewers from different functions for new permissions).
- Built a governed audit for risky agent changes (pre-registered plan, single-use fresh audit data, protected-capability check, exact binomial bound, accept / reject / inconclusive) followed by shadow, canary, rollback and a kill switch; in a synthetic test it rejected all three harmful candidates that a quick check on the tuning data had passed.
- Recorded every step in a signed, hash-chained evidence ledger with EU AI Act Annex IV-style fields, and made every failure fail closed (policy error, ledger write failure, reused audit data); a pytest suite and a repo scan for secrets and attribution lines run offline.

## CV bullets (Deutsch)

- Konzeption und Umsetzung einer Referenzimplementierung in Python zur Steuerung von KI-Agenten, die Tools installieren (MCP-Server, Plugins, Skills, Repositories) und als selbstlernende Agenten ihren eigenen Speicher, Prompt und ihre Tools ändern: Ein Gateway lässt nur freigegebene Einträge mit festgelegtem Digest laufen, alles andere wird zu genau einem Change Request.
- Risikostufen-Entscheidungen als OPA/Rego-Policy-as-Code mit Unit-Tests (mit Offline-Fallback in Python), ein Verifier für versteckte Anweisungen, eingeschleuste Secrets und Berechtigungsänderungen sowie Funktionstrennung (Antragsteller genehmigt nie selbst; zwei Prüfer aus verschiedenen Funktionen bei neuen Berechtigungen).
- Governed Audit für riskante Agentenänderungen (vorab registrierter Plan, einmalig nutzbare frische Prüfdaten, Prüfung geschützter Fähigkeiten, exakte Binomialgrenze, Annahme / Ablehnung / nicht belastbar) mit anschließendem Shadow-, Canary-Betrieb, Rollback und Kill-Switch; im synthetischen Test wurden alle drei schädlichen Kandidaten abgelehnt, die eine schnelle Prüfung auf den Tuning-Daten durchgelassen hatte.
- Jeden Schritt in einem signierten, hash-verketteten Nachweisprotokoll mit Feldern im Stil des EU-AI-Act-Anhangs IV festgehalten und alle Fehlerpfade „fail closed“ umgesetzt (Policy-Fehler, Schreibfehler im Protokoll, wiederverwendete Prüfdaten); pytest-Suite und Repo-Scan auf Secrets und Attribution laufen offline.

## ATS keywords
AI governance · agentic AI security · MCP security · AI supply chain security · EU AI Act · Annex IV · policy as code · Open Policy Agent (OPA) · Rego · allowlisting · version pinning · separation of duties · change management · audit evidence · tamper-evident logging · hash chain · canary release · rollback · kill switch · least privilege · prompt injection · memory poisoning · Python · pytest

## Notes for use
- Everything runs on synthetic data. Signing uses a fake demo key, the sandbox replays recorded behaviour, and the pull request is simulated. If asked, say so.
- The audit results come from candidate changes I wrote myself; they show the mechanism works, not how often real agents produce such changes.
- The statistics are a proposal that needs a statistician's review.

---

## LinkedIn post (English)

AI agents don't need a hacker to go wrong. They need an install button.

An employee's agent adds a tool server nobody reviewed. A trusted tool ships a new version that quietly asks for one more permission. A self-learning agent rewrites its own memory. Each step looks small. Together, nobody can say who approved what.

So I built a reference implementation that puts three gates on those paths:
• a gateway that runs only approved tools at a pinned version, and turns everything else into one change request
• an agent that can only propose: safe memory notes apply, suspicious ones are staged for review
• a governed audit for big changes: a plan fixed in advance, fresh single-use data, a check that protected skills didn't get worse, then canary, rollback and a kill switch

The part I learned the most from: a quick check on the data a change was tuned on happily passes a change that just memorises it, or one that helps one skill and harms another. A fresh audit rejects them, and says "inconclusive" when the evidence is too thin instead of guessing.

Every step lands in a signed, hash-chained ledger, and every failure fails closed. It plugs into what a company already runs: a catalog repo with pull requests, policy-as-code, the change board, the ISMS.

Code, design and the failure-mode review are on GitHub:
https://github.com/Mirmansoorahmed/self-learning-agentic-ai-compliance-and-control

#AIGovernance #AgenticAI #AISecurity #PolicyAsCode #EUAIAct

## Featured / project blurb

Self-Learning Agentic AI: Compliance and Control: a reference implementation that governs AI agents and their tools. A gateway runs only approved, pinned items; the learning agent can only propose changes; risky changes pass a governed audit on fresh data, then canary and rollback. Every step is recorded in a signed, hash-chained ledger and every failure fails closed.
