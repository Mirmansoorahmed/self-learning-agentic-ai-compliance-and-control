"""Change events and tier classification.

- build_event / sign_event / verify_event: construct and HMAC-sign a signed
  change event; verification refuses a tampered event.
- classify: call the tier policy (OPA or the Python mirror) and return
  T0|T1|T2|T3|forbidden, recording the classification in the ledger.
"""

from .classify import ClassifyResult, classify
from .events import build_event, sign_event, verify_event

__all__ = ["build_event", "sign_event", "verify_event", "classify", "ClassifyResult"]
