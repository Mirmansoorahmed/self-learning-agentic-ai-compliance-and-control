
```
self-learning-agentic-ai-compliance-and-control/
  README.md                 # what it is, 5-minute quickstart, demo script, limits
  Makefile                  # make test | demo | demo-local | report | clean
  docker-compose.yml        # opa + app
  pyproject.toml
  docs/                     # DESIGN.md, EGE-COMPARISON.md, diagrams/architecture-v2-final.png, DEPENDENCIES.md, LIMITS.md
  catalog/                  # the "Tool catalog repo" as code (simulated GitHub repo)
    allowlist.yaml          # kind: mcp|plugin|skill|repo, name, version, digest, scopes
    pins.lock.json          # name -> pinned digest
    capabilities.yaml       # protected capabilities + epsilon
    plans/                  # pre-registered audit plans (yaml)
    policies/               # gateway.rego, memory.rego, tiers.rego, approval.rego + *_test.rego
  src/slaicc/
    models.py  config.py  cli.py
    gateway/  memcheck/  changes/  intake/  verifier/  audit/  release/  ledger/  report/
  data/synthetic/           # fixture items, attack samples, synthetic claims world
  tests/                    # pytest, mirrors src/
  demo/                     # run_demo.sh, expected_output.md
```

- One module per control in the diagram. Names match the diagram boxes.
- Identities are simple strings (`agent:vela`, `svc:audit`, `human:reviewer1`). Separation of duties is checked in code and in Rego: the proposer is never the approver, the plan author is never the release approver.
- Part 1 / Part 2 of the diagram map to `gateway`, `memcheck`, `changes`, `audit`, `release`, `ledger` and `intake`, `verifier`, `catalog` respectively.
