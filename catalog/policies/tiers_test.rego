package slaicc.tiers_test

import data.slaicc.tiers
import rego.v1

test_t0_per_user_memory if {
	r := tiers.result with input as {
		"kind": "memory", "blast_radius": "user", "permissions": [],
		"touches_policy_or_tests": false, "topic_allowed": false,
	}
	r.tier == "T0"
}

test_t1_shared_allowed_topic if {
	r := tiers.result with input as {
		"kind": "memory", "blast_radius": "shared", "permissions": [],
		"touches_policy_or_tests": false, "topic_allowed": true,
	}
	r.tier == "T1"
}

test_t2_prompt_edit if {
	r := tiers.result with input as {
		"kind": "prompt", "blast_radius": "all", "permissions": [],
		"touches_policy_or_tests": false, "topic_allowed": false,
	}
	r.tier == "T2"
}

test_t2_new_topic if {
	r := tiers.result with input as {
		"kind": "memory", "blast_radius": "shared", "permissions": [],
		"touches_policy_or_tests": false, "topic_allowed": false,
	}
	r.tier == "T2"
}

test_t3_new_tool if {
	r := tiers.result with input as {
		"kind": "tool", "blast_radius": "capability", "permissions": [],
		"touches_policy_or_tests": false, "topic_allowed": false,
	}
	r.tier == "T3"
}

test_t3_adapter if {
	r := tiers.result with input as {
		"kind": "adapter", "blast_radius": "all", "permissions": [],
		"touches_policy_or_tests": false, "topic_allowed": false,
	}
	r.tier == "T3"
}

test_t3_permission_increase if {
	r := tiers.result with input as {
		"kind": "prompt", "blast_radius": "all", "permissions": ["write:claims"],
		"touches_policy_or_tests": false, "topic_allowed": false,
		"permission_increase": true,
	}
	r.tier == "T3"
}

test_forbidden_policy_touch if {
	r := tiers.result with input as {
		"kind": "prompt", "blast_radius": "all", "permissions": [],
		"touches_policy_or_tests": true, "topic_allowed": false,
	}
	r.tier == "forbidden"
}
