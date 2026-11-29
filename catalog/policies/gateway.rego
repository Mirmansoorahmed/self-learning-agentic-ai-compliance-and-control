# Gateway enforcement policy (design section 4).
# Allow only allowlisted items pinned to the exact digest and not denylisted.
# Fails closed: any path that is not an explicit allow is a block.
package slaicc.gateway

import rego.v1

default result := {"decision": "block", "reason": "not_on_allowlist"}

# Kill switch wins over everything.
result := {"decision": "block", "reason": "killswitch"} if {
	input.digest == input.denylist[_]
}

# Drift: on the allowlist (by name+kind) but digest does not match the pin.
result := {"decision": "block", "reason": "version_drift"} if {
	not denylisted
	on_allowlist
	input.pins[input.name] != input.digest
}

# Allow: on the allowlist, digest equals the pin, not denylisted.
result := {"decision": "allow", "reason": "ok"} if {
	not denylisted
	on_allowlist
	input.pins[input.name] == input.digest
}

denylisted if input.digest == input.denylist[_]

on_allowlist if {
	some a in input.allowlist
	a.name == input.name
	a.kind == input.kind
}
