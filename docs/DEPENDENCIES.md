# Dependencies

**Status: PROPOSED.** The runtime is standard-library-only (NFR-7). No third-party
package is imported at runtime. Any future runtime dependency must be listed here
with a one-line reason before it is added.

## Runtime
- (none) — Python 3.10+ standard library only.

## Dev-only (not shipped, not imported at runtime)
- `pytest` — test runner (`make test`).
- `ruff` — linter/formatter (`make lint`).

## External binaries (optional, for later phases)
- `opa` — Open Policy Agent, used for Rego policy tests (`opa test`) and the
  gateway/tier/approval decisions. `make test` skips `opa test` cleanly when the
  binary is absent (see Makefile and docs/LIMITS.md).
- `docker` / `docker compose` — runs the demo stack (OPA server + app). The
  non-Docker path is `make demo-local`.
