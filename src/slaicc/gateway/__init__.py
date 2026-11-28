"""Gateway enforcement module (data-plane hot path).

check(request): allow an install/tool-call only if the item is allowlisted and
pinned to the exact digest and not denylisted; otherwise block and create the
right Change Request kind, writing a ledger record for every decision.

Fails closed (NFR-12): any OPA error, timeout or missing data yields `block`,
never `allow`.
"""

from .enforce import GatewayResult, check

__all__ = ["check", "GatewayResult"]
