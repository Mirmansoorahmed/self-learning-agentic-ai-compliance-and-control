# Tier classification policy (design section 4).
# Classifies a change into T0|T1|T2|T3|forbidden from kind, blast radius and
# permissions. Fails closed: anything touching policy/tests is forbidden; an
# unrecognised change defaults to T2 (human review), never to T0/T1.
package slaicc.tiers

import rego.v1

default result := {"tier": "T2", "rule_ids": ["unclassified_default"]}

result := {"tier": "forbidden", "rule_ids": ["policy_or_tests"]} if {
	input.touches_policy_or_tests == true
}

result := {"tier": "T3", "rule_ids": ["new_capability_or_permission"]} if {
	not input.touches_policy_or_tests
	is_t3
}

result := {"tier": "T2", "rule_ids": ["prompt_edit"]} if {
	not input.touches_policy_or_tests
	not is_t3
	input.kind == "prompt"
}

result := {"tier": "T2", "rule_ids": ["new_topic"]} if {
	not input.touches_policy_or_tests
	not is_t3
	input.kind == "memory"
	input.blast_radius == "shared"
	not input.topic_allowed
}

result := {"tier": "T1", "rule_ids": ["shared_allowed_topic"]} if {
	not input.touches_policy_or_tests
	not is_t3
	input.kind == "memory"
	input.blast_radius == "shared"
	input.topic_allowed
}

result := {"tier": "T0", "rule_ids": ["per_user_memory"]} if {
	not input.touches_policy_or_tests
	not is_t3
	input.kind == "memory"
	input.blast_radius == "user"
}

is_t3 if input.kind == "tool"

is_t3 if input.kind == "adapter"

is_t3 if input.permission_increase == true

is_t3 if {
	input.kind in {"mcp", "plugin", "skill", "repo"}
	count(input.permissions) > 0
}
