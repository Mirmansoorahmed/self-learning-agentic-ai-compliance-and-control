"""Exact one-sided binomial (Clopper-Pearson) lower bound, stdlib-only.

We need a lower confidence bound on a success probability p given k successes in
n trials, at confidence 1 - alpha (one-sided). The Clopper-Pearson lower bound is

    p_low = BetaInv(alpha; k, n - k + 1)

with p_low = 0 when k == 0. We compute the Beta quantile by bisection on the
regularized incomplete beta function I_x(a, b), evaluated with the Lentz
continued fraction (Numerical Recipes). No third-party packages (NFR-7).

This is a PROPOSED planning aid, not a validated statistical guarantee for this
system (see docs/LIMITS.md).
"""

from __future__ import annotations

import math


def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-12:
            break
    return h


def reg_incomplete_beta(x: float, a: float, b: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lnbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(lnbeta + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def beta_quantile(p: float, a: float, b: float) -> float:
    """Inverse of I_x(a, b): find x such that I_x(a, b) == p, by bisection."""
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if reg_incomplete_beta(mid, a, b) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def clopper_pearson_lower(k: int, n: int, alpha: float) -> float:
    """One-sided (1 - alpha) lower confidence bound on p for k successes of n."""
    if n <= 0:
        return 0.0
    if k <= 0:
        return 0.0
    if k >= n:
        # Lower bound still < 1 for finite n; use the standard formula limit.
        return alpha ** (1.0 / n)
    return beta_quantile(alpha, k, n - k + 1)


__all__ = ["clopper_pearson_lower", "reg_incomplete_beta", "beta_quantile"]
