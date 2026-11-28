"""Release simulation: shadow -> canary -> enforce, rollback, kill switch.

Separation of duties across the release path (proposer != approver != promoter;
plan author != release approver). Canary has a pre-registered stop rule and a
named stop-authority list; the candidate is immutable during the canary; the
proposer/promoter cannot override a stop; a restart needs a new approval.
Kill switch denies a digest at the gateway first. Fails closed: a control-plane
error holds the release, never enforces (NFR-12).
"""

from .controller import ReleaseController, ReleaseError, SoDError

__all__ = ["ReleaseController", "ReleaseError", "SoDError"]
