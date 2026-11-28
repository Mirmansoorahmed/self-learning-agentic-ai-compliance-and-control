"""Intake: normalise change requests from several channels and dedupe.

A ticket, a blocked gateway call, auto-detected drift, a PR or a form all map to
one normalised Change Request. Requests with the same dedupe key collapse into
one CR (recording every contributing source). Cached verifier evidence is reused
by digest so an already-verified artefact is not re-verified.
"""

from .dedupe import Intake

__all__ = ["Intake"]
