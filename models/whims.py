"""Wet High-Intensity Magnetic Separator (WHIMS) Dobby & Finch Model (R.P. King, 2nd ed., Sec. 8.6, PDF pp. 288-290)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import build_warning, check_range_warning, normalize_weights, validate_finite_positive

DOBBY_REGIMES: dict[str, dict[str, Any]] = {
    "high_kappa": {
        "label": "Recommended paramagnetic regime (beta=3.9, B=0.413, M50=1.062e-4)",
        "beta": 3.9,
        "b_slope": 0.413,
        "m50": 1.062e-4,
        "u_scale": 1.0,  # u in m/s
    },
    "machine_fit": {
        "label": "Original Dobby-Finch machine fit (beta=1.8, B=0.383, M50=2.63e-2)",
        "beta": 1.8,
        "b_slope": 0.383,
        "m50": 2.63e-2,
        "u_scale": 100.0,  # u in cm/s
    },
}


def capture_recovery_dobby(
    ml: np.ndarray | float,
    b_slope: float,
    m50: float,
) -> np.ndarray:
    """Evaluate Eq. (8.53) piecewise log-linear magnetic capture recovery R_M in [0.05, 0.95]."""
    ml_arr = np.maximum(np.asarray(ml, dtype=float), 1e-30)
    span_factor = 10.0 ** (0.45 / b_slope)
    ml_low = m50 / span_factor
    ml_high = m50 * span_factor

    rm = 0.5 + b_slope * np.log10(ml_arr / m50)
    rm = np.where(ml_arr < ml_low, 0.05, rm)
    rm = np.where(ml_arr > ml_high, 0.95, rm)
    return np.clip(rm, 0.05, 0.95)


def simulate_whims(
    field_h_t: float = 1.10,
    saturation_hs_t: float = 1.80,
    slurry_velocity_m_s: float = 0.12,
    matrix_loading: float = 0.05,
    param_regime: str = "high_kappa",
    vol_susceptibility: float = 0.0082,
    gangue_susceptibility: float = 1.64e-5,
    entrapment_frac: float = 0.02,
    feed_tph: float = 40.0,
    head_grade_pct: float = 25.0,
) -> dict[str, Any]:
    """Simulate a WHIMS unit using Dobby & Finch (1977) Eq. (8.52)-(8.54)."""
    field_h_t = validate_finite_positive("field_h_t", field_h_t)
    saturation_hs_t = validate_finite_positive("saturation_hs_t", saturation_hs_t)
    slurry_velocity_m_s = validate_finite_positive("slurry_velocity_m_s", slurry_velocity_m_s)
    matrix_loading = validate_finite_positive("matrix_loading", matrix_loading)
    vol_susceptibility = validate_finite_positive("vol_susceptibility", vol_susceptibility)
    gangue_susceptibility = validate_finite_positive("gangue_susceptibility", gangue_susceptibility, allow_zero=True)
    entrapment_frac = validate_finite_positive("entrapment_frac", entrapment_frac, allow_zero=True)
    feed_tph = validate_finite_positive("feed_tph", feed_tph)

    if param_regime not in DOBBY_REGIMES:
        raise ValueError(f"Unknown param_regime '{param_regime}'.")
    if entrapment_frac > 0.40:
        raise ValueError("entrapment_frac must be <= 0.40.")
    if not (1.0 <= head_grade_pct <= 95.0):
        raise ValueError("head_grade_pct must be in [1, 95]%.")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "field_h_t", field_h_t, 0.1, 2.5, "T")
    check_range_warning(warnings, "slurry_velocity_m_s", slurry_velocity_m_s, 0.02, 0.60, "m/s")
    check_range_warning(warnings, "matrix_loading", matrix_loading, 0.005, 0.30, "")
    if param_regime == "high_kappa":
        check_range_warning(
            warnings,
            "vol_susceptibility",
            vol_susceptibility,
            6.3e-3,
            1.0e-2,
            "",
            "King p. 289 calibration bounds for beta=3.9",
        )
    if entrapment_frac > 0.05:
        warnings.append(
            build_warning(
                "entrapment_frac",
                "Physical entrapment > 5% exceeds (1 - 0.95) headroom in Eq. (8.54); total class recovery clamped at 100%.",
            )
        )

    reg = DOBBY_REGIMES[param_regime]
    beta = float(reg["beta"])
    b_slope = float(reg["b_slope"])
    m50 = float(reg["m50"])
    u_eff = slurry_velocity_m_s * float(reg["u_scale"])

    # Field gradient factor G (Sec. 8.6)
    g_field = field_h_t if field_h_t < saturation_hs_t else saturation_hs_t

    # Size classes (um) and feed size distribution
    sizes_um = np.array([10.0, 18.0, 32.0, 53.0, 85.0, 130.0, 200.0], dtype=float)
    w_size = normalize_weights([0.08, 0.14, 0.20, 0.24, 0.18, 0.10, 0.06])

    # Grade classes (0 = liberated gangue, intermediate middlings, 1 = liberated paramagnetic)
    grades = np.array([0.0, 0.25, 0.60, 1.0], dtype=float)
    # Match target head_grade_pct while retaining realistic middlings
    hg = head_grade_pct / 100.0
    w_mid1, w_mid2 = 0.08, 0.08
    w_pure = max(0.01, min(0.95, hg - 0.25 * w_mid1 - 0.60 * w_mid2))
    w_gangue = max(0.01, 1.0 - w_pure - w_mid1 - w_mid2)
    w_grade = normalize_weights([w_gangue, w_mid1, w_mid2, w_pure])
    actual_head_grade = float(np.sum(w_grade * grades))

    kappa_by_grade = gangue_susceptibility + grades * (vol_susceptibility - gangue_susceptibility)

    # Eq. (8.52) & (8.53) across size x grade matrix
    ml_mat = np.zeros((len(sizes_um), len(grades)), dtype=float)
    rm_mat = np.zeros_like(ml_mat)
    rtot_mat = np.zeros_like(ml_mat)

    denom = (u_eff**1.3) * (matrix_loading**1.1)
    for j, dp in enumerate(sizes_um):
        for i, kap in enumerate(kappa_by_grade):
            ml_val = (field_h_t * g_field * (kap**beta) * (dp**1.1)) / denom
            ml_mat[j, i] = ml_val
            rm_val = float(capture_recovery_dobby(ml_val, b_slope, m50))
            rm_mat[j, i] = rm_val
            rtot_mat[j, i] = min(1.0, rm_val + entrapment_frac)

    feed_mat = np.outer(w_size, w_grade)
    mag_mat = feed_mat * rtot_mat
    nonmag_mat = feed_mat * (1.0 - rtot_mat)

    yield_mag = float(np.sum(mag_mat))
    yield_nonmag = float(np.sum(nonmag_mat))
    mag_tph = feed_tph * yield_mag
    nonmag_tph = feed_tph * yield_nonmag

    paramag_rec = float(np.sum(mag_mat * grades[None, :]) / max(actual_head_grade, 1e-12))
    gangue_rec = float(np.sum(mag_mat * (1.0 - grades[None, :])) / max(1.0 - actual_head_grade, 1e-12))
    conc_grade = float(np.sum(mag_mat * grades[None, :]) / max(yield_mag, 1e-12))
    tail_grade = float(np.sum(nonmag_mat * grades[None, :]) / max(yield_nonmag, 1e-12)) if yield_nonmag > 1e-9 else 0.0

    # Representative M_L at 53 um liberated paramagnetic particle
    ml_53_lib = float(ml_mat[3, -1])

    # Curve 1: Pure paramagnetic recovery vs particle size at H = 0.5, current, 1.5, 2.0 T
    dp_curve = np.geomspace(5.0, 250.0, 32)
    field_levels = sorted(list({0.5, round(field_h_t, 2), 1.5, 2.0}))
    recovery_by_size_curves = []
    for h_lvl in field_levels:
        g_lvl = min(h_lvl, saturation_hs_t)
        ml_c = (h_lvl * g_lvl * (vol_susceptibility**beta) * (dp_curve**1.1)) / denom
        rm_c = capture_recovery_dobby(ml_c, b_slope, m50)
        rtot_c = np.minimum(1.0, rm_c + entrapment_frac)
        recovery_by_size_curves.append(
            {
                "field_t": h_lvl,
                "label": f"H = {h_lvl:.2f} T" + (" (current)" if abs(h_lvl - field_h_t) < 1e-6 else ""),
                "recovery_pct": [round(float(x) * 100.0, 2) for x in rtot_c],
            }
        )

    # Curve 2: Capture probability R_M vs loading group M_L (Eq. 8.53)
    ml_grid = np.geomspace(m50 / 100.0, m50 * 100.0, 40)
    rm_curve = capture_recovery_dobby(ml_grid, b_slope, m50)

    mass_err = abs((mag_tph + nonmag_tph) - feed_tph) / feed_tph * 100.0

    table_rows = []
    for j, dp in enumerate(sizes_um):
        size_mag_rec = float(np.sum(mag_mat[j, :] * grades) / max(w_size[j] * actual_head_grade, 1e-12))
        size_tot_yield = float(np.sum(mag_mat[j, :]) / max(w_size[j], 1e-12))
        table_rows.append(
            {
                "size_um": float(dp),
                "feed_mass_pct": round(float(w_size[j]) * 100.0, 2),
                "ml_liberated": float(f"{ml_mat[j, -1]:.3e}"),
                "rm_liberated_pct": round(float(rm_mat[j, -1]) * 100.0, 2),
                "size_yield_to_mag_pct": round(size_tot_yield * 100.0, 2),
                "paramag_recovery_pct": round(size_mag_rec * 100.0, 2),
            }
        )

    return {
        "machine": "whims",
        "metrics": {
            "magnetics_yield_pct": round(yield_mag * 100.0, 2),
            "nonmag_yield_pct": round(yield_nonmag * 100.0, 2),
            "magnetics_tph": round(mag_tph, 2),
            "nonmag_tph": round(nonmag_tph, 2),
            "paramag_recovery_pct": round(paramag_rec * 100.0, 2),
            "gangue_recovery_pct": round(gangue_rec * 100.0, 2),
            "concentrate_grade_pct": round(conc_grade * 100.0, 2),
            "tailings_grade_pct": round(tail_grade * 100.0, 2),
            "effective_gradient_g_t": round(g_field, 3),
            "ml_53um": float(f"{ml_53_lib:.4e}"),
            "m50_cutoff": m50,
            "mass_balance_error_pct": round(mass_err, 6),
        },
        "series": {
            "dp_curve_um": [round(float(x), 2) for x in dp_curve],
            "recovery_by_size_curves": recovery_by_size_curves,
            "ml_grid": [float(f"{x:.4e}") for x in ml_grid],
            "rm_curve_pct": [round(float(x) * 100.0, 2) for x in rm_curve],
        },
        "table": table_rows,
        "warnings": warnings,
    }
