"""Simulated PR + publish.

simulate_pr_and_publish(): copy catalog/ into a temp/demo working copy, add the
approved item to allowlist.yaml + pins.lock.json, and make a LOCAL git commit in
that copy (never the developer's branch, never GitHub, never a push). Then write
a signed OPA bundle + pins to publish/gateway/ and publish/clients/. A ledger
write failure aborts the merge/publish (fail closed, NFR-12).
"""

from .merge import PublishError, simulate_pr_and_publish

__all__ = ["simulate_pr_and_publish", "PublishError"]
