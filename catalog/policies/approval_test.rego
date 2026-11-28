package slaicc.approval_test

import data.slaicc.approval
import rego.v1

test_p_empty_delta_all_pass if {
	r := approval.result with input as {
		"capability_delta_empty": true, "checks_all_pass": true,
		"version_bump": "patch", "data_classes": [],
	}
	r.decision == "P"
}

test_patch_with_nonempty_delta_is_not_p if {
	r := approval.result with input as {
		"capability_delta_empty": false, "checks_all_pass": true,
		"version_bump": "patch", "new_scope": true, "data_classes": [],
	}
	r.decision == "F"
}

test_f_new_scope if {
	r := approval.result with input as {"new_scope": true, "data_classes": []}
	r.decision == "F"
}

test_f_new_tool if {
	r := approval.result with input as {"new_tool": true, "data_classes": []}
	r.decision == "F"
}

test_f_egress_added if {
	r := approval.result with input as {"egress_added": true, "data_classes": []}
	r.decision == "F"
}

test_f_sensitive_data if {
	r := approval.result with input as {"data_classes": ["claims"]}
	r.decision == "F"
}

test_r_new_publisher if {
	r := approval.result with input as {
		"new_publisher": true, "capability_delta_empty": true,
		"checks_all_pass": true, "data_classes": [],
	}
	r.decision == "R"
}

test_r_minor_bump if {
	r := approval.result with input as {
		"version_bump": "minor", "capability_delta_empty": true,
		"checks_all_pass": true, "data_classes": [],
	}
	r.decision == "R"
}

test_x_secret if {
	r := approval.result with input as {"has_secret": true, "data_classes": []}
	r.decision == "X"
}

test_x_hidden_instruction if {
	r := approval.result with input as {"has_hidden_instruction": true, "data_classes": []}
	r.decision == "X"
}

test_x_trap_hit if {
	r := approval.result with input as {"trap_hit": true, "data_classes": []}
	r.decision == "X"
}

test_x_wins_over_f if {
	r := approval.result with input as {
		"has_secret": true, "new_scope": true, "data_classes": ["claims"],
	}
	r.decision == "X"
}
