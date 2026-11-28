# slaicc — Makefile (PROPOSED demo). Standard-library runtime; dev tools only for lint/test.
# No network beyond localhost / the Compose network. Nothing is pushed.

PYTHON ?= python3
PKG := src

.PHONY: test lint opa-test compliance demo demo-local report clean install-dev

## Run the full test suite: steering check + lint + opa tests (skipped if absent) + pytest.
test: compliance lint opa-test
	PYTHONPATH=$(PKG) $(PYTHON) -m pytest

## Steering-compliance check: no secrets, no co-author/generated-by trailers, no real PII.
compliance:
	$(PYTHON) tools/compliance_check.py

## Lint with ruff if available (non-fatal if ruff is not installed).
lint:
	@if command -v ruff >/dev/null 2>&1; then \
		ruff check $(PKG) tests ; \
	else \
		echo "ruff not installed; skipping lint" ; \
	fi

## Run Rego policy unit tests if the opa binary is present; skip cleanly otherwise.
opa-test:
	@if command -v opa >/dev/null 2>&1; then \
		if [ -d catalog/policies ] && ls catalog/policies/*.rego >/dev/null 2>&1 ; then \
			opa test catalog/policies -v ; \
		else \
			echo "no Rego policies yet; skipping opa test" ; \
		fi ; \
	else \
		echo "opa binary not installed; skipping opa test (see docs/LIMITS.md)" ; \
	fi

## End-to-end demo via Docker Compose (OPA server + app). Added in a later phase.
demo:
	@echo "demo is implemented in a later phase (Phase 6)."

## End-to-end demo without Docker, using the opa binary or a documented fallback. Later phase.
demo-local:
	@echo "demo-local is implemented in a later phase (Phase 6)."

## Generate the report from the ledger. Added in a later phase.
report:
	@echo "report is implemented in a later phase (Phase 6)."

## Install dev tooling (pytest, ruff). Runtime needs nothing.
install-dev:
	$(PYTHON) -m pip install -e ".[dev]"

## Remove build/test artefacts and local ledgers.
clean:
	rm -rf .pytest_cache **/__pycache__ build dist *.egg-info
	find . -name "*.pyc" -delete
	rm -f demo.ledger.db report.md report.html
