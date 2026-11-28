"""Verifier pipeline: ordered deterministic steps, each a signed pass/fail record.

Steps: provenance/signature stub, secrets scan, hidden-instruction scan, scope
diff, sandbox stub (replays a recorded trace; NEVER executes untrusted code).
The report carries framework tags (OWASP/MITRE/SLSA) as labels only. All fetched
content is treated as untrusted data. A step error fails closed (step -> fail).
"""

from .pipeline import run_verifier

__all__ = ["run_verifier"]
