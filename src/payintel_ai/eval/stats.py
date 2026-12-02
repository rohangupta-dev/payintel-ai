"""Small statistics helpers shared by the eval and benchmark runners."""

import math
import statistics


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile: p50 = median, p95 = the value 95% of runs are at or below.
    With few samples p95 is close to the maximum, so always report n alongside it."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct / 100 * len(ordered)) - 1)]


def describe(values: list[float]) -> dict:
    return {
        "n": len(values),
        "mean": statistics.mean(values),
        "p50": percentile(values, 50),
        "p95": percentile(values, 95),
        "max": max(values),
    }
