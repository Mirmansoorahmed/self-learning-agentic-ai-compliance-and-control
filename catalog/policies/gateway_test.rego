package slaicc.gateway_test

import data.slaicc.gateway
import rego.v1

_allowlist := [{"kind": "mcp", "name": "claims-lookup"}]

_pins := {"claims-lookup": "sha256:pinnedAAA"}

test_allow_when_pinned if {
	r := gateway.result with input as {
		"kind": "mcp", "name": "claims-lookup", "digest": "sha256:pinnedAAA",
		"allowlist": _allowlist, "pins": _pins, "denylist": [],
	}
	r.decision == "allow"
	r.reason == "ok"
}

test_block_not_on_allowlist if {
	r := gateway.result with input as {
		"kind": "mcp", "name": "evil-server", "digest": "sha256:x",
		"allowlist": _allowlist, "pins": _pins, "denylist": [],
	}
	r.decision == "block"
	r.reason == "not_on_allowlist"
}

test_block_version_drift if {
	r := gateway.result with input as {
		"kind": "mcp", "name": "claims-lookup", "digest": "sha256:DRIFTED",
		"allowlist": _allowlist, "pins": _pins, "denylist": [],
	}
	r.decision == "block"
	r.reason == "version_drift"
}

test_block_killswitch if {
	r := gateway.result with input as {
		"kind": "mcp", "name": "claims-lookup", "digest": "sha256:pinnedAAA",
		"allowlist": _allowlist, "pins": _pins, "denylist": ["sha256:pinnedAAA"],
	}
	r.decision == "block"
	r.reason == "killswitch"
}
