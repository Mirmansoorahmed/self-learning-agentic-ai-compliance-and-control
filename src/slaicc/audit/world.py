"""Deterministic synthetic claims world + candidate stand-ins (PROPOSED).

A tiny, seeded world of insurance claims. The true routing rule includes a
"target slice" (water claims under a threshold, no prior claims) that the
incumbent agent gets wrong. Candidates try to learn it:

- good:        learns the exact rule -> helps the target, no harm elsewhere.
- overfit:     memorises specific claim ids from training -> no gain on a fresh
               sample.
- overbroad:   routes ALL water claims to fast-track -> helps target but harms
               non-target water claims (protected slice).
- subtle_harm: good rule plus a slightly-too-wide glass cutoff -> small harm on
               the protected slice.

Everything is synthetic and seeded (NFR-1, NFR-4). No real data.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

PERILS = ["water", "fire", "theft", "glass", "storm"]
REGIONS = ["north", "south", "east", "west"]


@dataclass(frozen=True)
class Claim:
    claim_id: int
    peril: str
    amount: float
    prior_claims: int
    region: str
    policyholder: int

    def is_target(self) -> bool:
        # Target slice: water, under 2000, no prior claims.
        return self.peril == "water" and self.amount < 2000 and self.prior_claims == 0


def _true_route(c: Claim) -> str:
    if c.peril == "fire":
        return "specialist"
    if c.peril == "theft" and c.prior_claims >= 2:
        return "siu_review"
    if c.peril == "glass" and c.amount < 800:
        return "fast_track"
    if c.is_target():
        return "fast_track"
    return "standard"


def generate_claims(n: int, seed: int, id_start: int = 0) -> list[Claim]:
    rng = random.Random(seed)
    claims: list[Claim] = []
    for i in range(n):
        peril = rng.choice(PERILS)
        amount = round(rng.lognormvariate(7.0, 0.8), 2)
        prior = rng.choice([0, 0, 0, 1, 2, 3])
        region = rng.choice(REGIONS)
        holder = rng.randint(1, max(1, n // 3))
        claims.append(Claim(id_start + i, peril, amount, prior, region, holder))
    return claims


# -- candidate routing functions ----------------------------------------------
def _incumbent_route(c: Claim) -> str:
    """Knows everything except the water fast-track rule."""
    if c.peril == "fire":
        return "specialist"
    if c.peril == "theft" and c.prior_claims >= 2:
        return "siu_review"
    if c.peril == "glass" and c.amount < 800:
        return "fast_track"
    return "standard"  # misses the target slice


def candidate_route(name: str, c: Claim, trained_ids: set[int]) -> str:
    base = _incumbent_route(c)
    if name == "good":
        if c.is_target():
            return "fast_track"
        return base
    if name == "overfit":
        # Only "learned" the exact training claim ids; nothing generalises.
        if c.is_target() and c.claim_id in trained_ids:
            return "fast_track"
        return base
    if name == "overbroad":
        # Routes ALL water claims to fast-track (harms non-target water claims).
        if c.peril == "water":
            return "fast_track"
        return base
    if name == "subtle_harm":
        if c.is_target():
            return "fast_track"
        # Slightly-too-wide glass cutoff: 1000 instead of the true 800.
        if c.peril == "glass" and 800 <= c.amount < 1000:
            return "fast_track"
        return base
    return base


CANDIDATES = ["good", "overfit", "overbroad", "subtle_harm"]


def correct(route_fn_name: str, c: Claim, trained_ids: set[int]) -> bool:
    return candidate_route(route_fn_name, c, trained_ids) == _true_route(c)


def incumbent_correct(c: Claim) -> bool:
    return _incumbent_route(c) == _true_route(c)


__all__ = [
    "Claim",
    "generate_claims",
    "candidate_route",
    "correct",
    "incumbent_correct",
    "CANDIDATES",
]
