# Approval decision policy (design section 4). Output field is `decision`.
# Precedence: X (refused) > F (four-eyes) > R (one reviewer) > P (auto-pass).
# P is granted ONLY when capability_delta is empty AND all checks pass. A patch
# version string alone never grants P. Fails closed: default is R (review).
package slaicc.approval

import rego.v1

default result := {"decision": "R", "reasons": ["default_review"]}

result := {"decision": "X", "reasons": x_reasons} if {
	count(x_reasons) > 0
}

result := {"decision": "F", "reasons": f_reasons} if {
	count(x_reasons) == 0
	count(f_reasons) > 0
}

result := {"decision": "R", "reasons": r_reasons} if {
	count(x_reasons) == 0
	count(f_reasons) == 0
	count(r_reasons) > 0
}

result := {"decision": "P", "reasons": ["empty_delta_all_checks_pass"]} if {
	count(x_reasons) == 0
	count(f_reasons) == 0
	count(r_reasons) == 0
	input.capability_delta_empty == true
	input.checks_all_pass == true
}

x_reasons contains "secret" if input.has_secret == true

x_reasons contains "hidden_instruction" if input.has_hidden_instruction == true

x_reasons contains "trap_hit" if input.trap_hit == true

x_reasons contains "forbidden" if input.forbidden == true

f_reasons contains "new_scope" if input.new_scope == true

f_reasons contains "new_tool" if input.new_tool == true

f_reasons contains "egress_added" if input.egress_added == true

f_reasons contains "new_agent" if input.new_agent == true

f_reasons contains "identity_widens_scope" if input.identity_widens_scope == true

f_reasons contains "sensitive_data" if {
	some d in input.data_classes
	d in {"personal", "health", "claims"}
}

r_reasons contains "new_publisher" if input.new_publisher == true

r_reasons contains sprintf("version_bump_%s", [input.version_bump]) if {
	input.version_bump in {"minor", "major"}
}

r_reasons contains "scan_warning" if input.scan_warning == true
