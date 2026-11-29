"""Approval decisions (P/R/F/X) and separation-of-duties checks.

decide(): map a verifier report + candidate metadata to a decision via the
approval policy (OPA or Python mirror). record_approval(): enforce SoD (approver
!= requester; F needs two approvers from different functions). A missing or
ambiguous decision is treated as not-approved (fail closed, NFR-12).
"""

from .decide import ApprovalError, approve, decide

__all__ = ["decide", "approve", "ApprovalError"]
