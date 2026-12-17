"""Shared numerical helpers for mineral processing unit models."""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np


def geometric_sizes(d_min: float, d_max: float, n_points: int = 32) -> np.ndarray:
    """Return strictly increasing logarithmically spaced particle sizes."""
    if d_min <= 0 or d_max <= d_min:
        raise ValueError("Size bounds must satisfy 0 < d_min < d_max.")
    return np.geomspace(float(d_min), float(d_max), int(n_points))


def interpolate_px(sizes: Sequence[float], cum_passing: Sequence[float], pct: float) -> float | None:
    """Compute particle size at `pct`% cumulative passing via log-linear interpolation.

    Args:
        sizes: Strictly increasing particle sizes.
        cum_passing: Cumulative passing fractions in [0, 1] or percentages in [0, 100].
        pct: Target passing percentage in (0, 100).

    Returns:
        Interpolated particle size, or None if target is outside the curve span.
    """
    s = np.asarray(sizes, dtype=float)
    p = np.asarray(cum_passing, dtype=float)
    if p.max() <= 1.05:
        p = p * 100.0
    if pct <= p[0]:
        return float(s[0])
    if pct >= p[-1]:
        return float(s[-1])
    idx = int(np.searchsorted(p, pct, side="right")) - 1
    idx = max(0, min(idx, len(p) - 2))
    p0, p1 = p[idx], p[idx + 1]
    if abs(p1 - p0) < 1e-12:
        return float(s[idx])
    frac = (pct - p0) / (p1 - p0)
    log_d = math.log(s[idx]) + frac * (math.log(s[idx + 1]) - math.log(s[idx]))
    return float(math.exp(log_d))


def rosin_rammler_passing(sizes: Sequence[float], d50: float, slope: float) -> np.ndarray:
    """Standard Rosin-Rammler cumulative passing fraction P(d) = 1 - exp(-0.693 * (d/d50)^slope)."""
    s = np.asarray(sizes, dtype=float)
    return 1.0 - np.exp(-0.6931471805599453 * np.power(s / d50, slope))


def retained_from_cumulative(cum_passing: Sequence[float]) -> np.ndarray:
    """Compute non-negative retained mass fractions for intervals bounded by `cum_passing`.

    Prepends 0 below the finest size and appends 1 above the coarsest if needed,
    returning an array of length `len(cum_passing)` representing mass in each bin
    associated with `sizes[i]` (where the last bin captures oversize if < 1, or normalized).
    Specifically, for size boundaries `sizes`:
    bin 0 = [0, sizes[0]] -> cum_passing[0],
    bin i = (sizes[i-1], sizes[i]] -> cum_passing[i] - cum_passing[i-1].
    """
    p = np.clip(np.asarray(cum_passing, dtype=float), 0.0, 1.0)
    p = np.maximum.accumulate(p)
    diffs = np.empty_like(p)
    diffs[0] = p[0]
    diffs[1:] = np.maximum(0.0, p[1:] - p[:-1])
    return diffs


def validate_finite_positive(name: str, val: float, allow_zero: bool = False) -> float:
    """Validate that a numeric parameter is finite and positive (or non-negative)."""
    v = float(val)
    if not math.isfinite(v):
        raise ValueError(f"{name} must be finite.")
    if allow_zero:
        if v < 0.0:
            raise ValueError(f"{name} must be >= 0 (got {v}).")
    else:
        if v <= 0.0:
            raise ValueError(f"{name} must be > 0 (got {v}).")
    return v


def build_warning(field: str, message: str, level: str = "warning") -> dict[str, str]:
    """Create a structured validation/advisory warning record."""
    return {"field": field, "message": message, "level": level}


def check_range_warning(
    warnings: list[dict[str, str]],
    field: str,
    value: float,
    low: float,
    high: float,
    unit: str = "",
    note: str = "",
) -> None:
    """Append an advisory warning if `value` falls outside [low, high]."""
    if value < low or value > high:
        u = f" {unit}" if unit else ""
        extra = f" ({note})" if note else ""
        warnings.append(
            build_warning(
                field,
                f"{field} = {value:g}{u} is outside recommended range [{low:g}, {high:g}]{u}{extra}.",
            )
        )


def normalize_weights(weights: Iterable[float]) -> np.ndarray:
    """Normalize non-negative weights to sum to 1.0."""
    arr = np.asarray(list(weights), dtype=float)
    if np.any(arr < 0):
        raise ValueError("Weights must be non-negative.")
    total = float(np.sum(arr))
    if total <= 0:
        raise ValueError("Sum of weights must be positive.")
    return arr / total
