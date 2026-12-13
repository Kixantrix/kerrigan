"""Agent-benchmark statistics. Adapted from Michael Bench ``benchmarks/michael/curriculum/metrics.py`` (Kerrigan, MIT)."""

from __future__ import annotations

from math import comb, sqrt
from statistics import median as _median


def wilson(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    """Wilson 95% score interval; None when there are no trials."""
    if total == 0:
        return None
    p = successes / total
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return max(0.0, centre - half), min(1.0, centre + half)


def pass_at_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k exceeds trials")
    return 1.0 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k exceeds trials")
    return comb(c, k) / comb(n, k)


def median(values: list[float]) -> float | None:
    values = [v for v in values if v is not None]
    return _median(values) if values else None
