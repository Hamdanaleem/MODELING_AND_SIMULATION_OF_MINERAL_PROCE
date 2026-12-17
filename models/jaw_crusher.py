"""Jaw Crusher product size distribution model (R.P. King, 2nd ed., Sec. 5.6.1, PDF pp. 185-187)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import (
    build_warning,
    check_range_warning,
    geometric_sizes,
    interpolate_px,
    retained_from_cumulative,
    rosin_rammler_passing,
    validate_finite_positive,
)

# Table 5.3 (PDF p. 187 / printed p. 183): Characteristics that determine product type PT (%)
MATERIAL_TYPES: dict[str, dict[str, Any]] = {
    "soft": {"label": "Soft (CWI 5-10 kWh/t)", "cwi": "5-10", "p_t_pct": 90.0},
    "soft_spongy": {"label": "Soft spongy (CWI 5-10 kWh/t)", "cwi": "5-10", "p_t_pct": 85.0},
    "average": {"label": "Average (CWI 10-13 kWh/t)", "cwi": "10-13", "p_t_pct": 90.0},
    "average_spongy": {"label": "Average spongy (CWI 10-13 kWh/t)", "cwi": "10-13", "p_t_pct": 85.0},
    "hard_brittle": {"label": "Hard brittle (CWI >13 kWh/t)", "cwi": ">13", "p_t_pct": 90.0},
    "hard_tough": {"label": "Hard tough (CWI >13 kWh/t)", "cwi": ">13", "p_t_pct": 82.0},
    "hard_slabby": {"label": "Hard slabby (CWI >13 kWh/t)", "cwi": ">13", "p_t_pct": 75.0},
}


def compute_product_parameters(p_t: float) -> tuple[float, float, float]:
    """Compute K_U, P_b, and K_L from product type fraction P_T in (0, 1).

    Equations (5.36), (5.37), (5.38), PDF p. 186:
        K_U = [ln(1 / (1 - P_T))]^(-0.67)
        P_b = 1 - exp(-(0.5 / K_U)^1.5)
        K_L = 0.5 * [ln(1 / (1 - P_b))]^(-1.18)
    """
    if not (0.05 <= p_t <= 0.995):
        raise ValueError(f"Product type fraction P_T must be in [0.05, 0.995] (got {p_t}).")
    k_u = math.log(1.0 / (1.0 - p_t)) ** (-0.67)
    p_b = 1.0 - math.exp(-((0.5 / k_u) ** 1.5))
    k_l = 0.5 * (math.log(1.0 / (1.0 - p_b)) ** (-1.18))
    return k_u, p_b, k_l


def cumulative_passing_king(sizes_mm: np.ndarray, oss_mm: float, k_u: float, k_l: float) -> np.ndarray:
    """Evaluate Eq. (5.35) and Eq. (5.39) across particle sizes in mm."""
    r = sizes_mm / oss_mm
    upper = 1.0 - np.exp(-np.power(r / k_u, 1.5))
    lower = 1.0 - np.exp(-np.power(r / k_l, 0.85))
    return np.where(r > 0.5, upper, lower)


def cumulative_passing_log_alt(sizes_mm: np.ndarray, oss_mm: float) -> np.ndarray:
    """Evaluate alternative normalized logarithmic distribution Eq. (5.40): (r / 1.25)^0.843 for r <= 1.25."""
    r = sizes_mm / oss_mm
    return np.where(r <= 1.25, np.power(r / 1.25, 0.843), 1.0)


def simulate_jaw_crusher(
    gape_mm: float = 900.0,
    oss_mm: float = 120.0,
    css_mm: float = 95.0,
    feed_f80_mm: float = 550.0,
    feed_d50_mm: float = 320.0,
    material_type: str = "average",
    p_t_pct: float | None = None,
    throughput_tph: float = 450.0,
    n_sizes: int = 35,
) -> dict[str, Any]:
    """Simulate a primary jaw crusher using R.P. King Section 5.6.1."""
    gape_mm = validate_finite_positive("gape_mm", gape_mm)
    oss_mm = validate_finite_positive("oss_mm", oss_mm)
    css_mm = validate_finite_positive("css_mm", css_mm)
    feed_f80_mm = validate_finite_positive("feed_f80_mm", feed_f80_mm)
    feed_d50_mm = validate_finite_positive("feed_d50_mm", feed_d50_mm)
    throughput_tph = validate_finite_positive("throughput_tph", throughput_tph)

    if css_mm >= oss_mm:
        raise ValueError(f"Closed-side setting CSS ({css_mm} mm) must be smaller than OSS ({oss_mm} mm).")
    if feed_f80_mm < feed_d50_mm:
        raise ValueError(f"Feed F80 ({feed_f80_mm} mm) must be >= feed d50 ({feed_d50_mm} mm).")

    if p_t_pct is None:
        if material_type not in MATERIAL_TYPES:
            raise ValueError(f"Unknown material_type '{material_type}'.")
        p_t_pct = float(MATERIAL_TYPES[material_type]["p_t_pct"])
    else:
        p_t_pct = float(p_t_pct)

    p_t = p_t_pct / 100.0
    k_u, p_b, k_l = compute_product_parameters(p_t)
    throw_mm = oss_mm - css_mm
    max_feed_limit_mm = 0.8 * gape_mm

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "gape_mm", gape_mm, 200.0, 2000.0, "mm")
    check_range_warning(warnings, "oss_mm", oss_mm, 25.0, 400.0, "mm")
    check_range_warning(warnings, "p_t_pct", p_t_pct, 70.0, 95.0, "%", "Table 5.3 span is 75-90%")
    if oss_mm >= feed_d50_mm:
        warnings.append(
            build_warning(
                "oss_mm",
                f"OSS ({oss_mm:.1f} mm) >= feed d50 ({feed_d50_mm:.1f} mm). King (p. 187) notes the model should only be applied when OSS < feed d50.",
            )
        )
    if feed_f80_mm > max_feed_limit_mm:
        warnings.append(
            build_warning(
                "feed_f80_mm",
                f"Feed F80 ({feed_f80_mm:.1f} mm) exceeds 80% of gape ({max_feed_limit_mm:.1f} mm); oversized lumps risk bridging.",
            )
        )

    # Construct size grid covering fine dust up to max(gape, 2.5*OSS, 1.8*F80)
    d_min = max(0.5, min(1.0, oss_mm * 0.01))
    d_max = max(gape_mm * 1.1, oss_mm * 2.8, feed_f80_mm * 1.6)
    sizes_mm = geometric_sizes(d_min, d_max, n_points=n_sizes)

    # Product cumulative passing (Eq. 5.39) & alternative log curve (Eq. 5.40)
    prod_passing = cumulative_passing_king(sizes_mm, oss_mm, k_u, k_l)
    alt_log_passing = cumulative_passing_log_alt(sizes_mm, oss_mm)

    # Representative feed PSD (Rosin-Rammler anchored at feed_d50_mm & feed_f80_mm)
    ratio_80_50 = max(1.05, feed_f80_mm / feed_d50_mm)
    # ln(1 - 0.8)/ln(1 - 0.5) = 2.321928
    feed_slope = max(0.4, min(4.0, math.log(2.321928094887362) / math.log(ratio_80_50)))
    feed_passing = rosin_rammler_passing(sizes_mm, feed_d50_mm, feed_slope)

    # Retained fractions & mass flow per size class
    prod_ret = retained_from_cumulative(prod_passing)
    feed_ret = retained_from_cumulative(feed_passing)
    # Normalize retained intervals so mass balance across displayed bins + top oversize closes exactly
    oversize_prod = max(0.0, 1.0 - float(prod_passing[-1]))
    oversize_feed = max(0.0, 1.0 - float(feed_passing[-1]))

    p80_mm = interpolate_px(sizes_mm, prod_passing, 80.0) or oss_mm
    p50_mm = interpolate_px(sizes_mm, prod_passing, 50.0) or oss_mm
    p20_mm = interpolate_px(sizes_mm, prod_passing, 20.0) or oss_mm
    reduction_ratio = feed_f80_mm / p80_mm if p80_mm > 0 else 0.0

    if reduction_ratio < 4.0 or reduction_ratio > 9.0:
        warnings.append(
            build_warning(
                "reduction_ratio",
                f"Reduction ratio F80/P80 = {reduction_ratio:.2f}:1 is outside typical jaw crusher range (4:1 to 9:1, Sec. 5.6.1).",
            )
        )

    pct_passing_oss = float(cumulative_passing_king(np.array([oss_mm]), oss_mm, k_u, k_l)[0]) * 100.0

    size_table = []
    for i, d in enumerate(sizes_mm):
        size_table.append(
            {
                "size_mm": round(float(d), 3),
                "relative_size_r": round(float(d / oss_mm), 4),
                "feed_passing_pct": round(float(feed_passing[i]) * 100.0, 2),
                "product_passing_pct": round(float(prod_passing[i]) * 100.0, 2),
                "alt_log_passing_pct": round(float(alt_log_passing[i]) * 100.0, 2),
                "product_retained_pct": round(float(prod_ret[i]) * 100.0, 2),
                "product_tph": round(float(prod_ret[i]) * throughput_tph, 2),
            }
        )

    mass_in = throughput_tph
    mass_out = float(np.sum(prod_ret) + oversize_prod) * throughput_tph

    return {
        "machine": "jaw_crusher",
        "metrics": {
            "p80_mm": round(p80_mm, 2),
            "p50_mm": round(p50_mm, 2),
            "p20_mm": round(p20_mm, 2),
            "reduction_ratio": round(reduction_ratio, 2),
            "throw_mm": round(throw_mm, 2),
            "k_u": round(k_u, 4),
            "k_l": round(k_l, 4),
            "p_b_pct": round(p_b * 100.0, 2),
            "passing_oss_pct": round(pct_passing_oss, 2),
            "max_feed_limit_mm": round(max_feed_limit_mm, 1),
            "throughput_tph": round(throughput_tph, 2),
            "mass_balance_error_pct": round(abs(mass_out - mass_in) / mass_in * 100.0, 6),
        },
        "series": {
            "sizes_mm": [round(float(x), 4) for x in sizes_mm],
            "feed_passing_pct": [round(float(x) * 100.0, 3) for x in feed_passing],
            "product_passing_pct": [round(float(x) * 100.0, 3) for x in prod_passing],
            "alt_log_passing_pct": [round(float(x) * 100.0, 3) for x in alt_log_passing],
            "product_retained_pct": [round(float(x) * 100.0, 3) for x in prod_ret],
            "feed_retained_pct": [round(float(x) * 100.0, 3) for x in feed_ret],
            "oversize_product_pct": round(oversize_prod * 100.0, 3),
            "oversize_feed_pct": round(oversize_feed * 100.0, 3),
        },
        "table": size_table,
        "warnings": warnings,
    }
