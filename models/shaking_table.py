"""Shaking Table Generalized Partition Function Model for Coal (R.P. King, 2nd ed., Sec. 7.2 & 7.4, PDF pp. 235-237, 262-265)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import build_warning, check_range_warning, normalize_weights, validate_finite_positive

TABLE_7_1_MODELS: dict[str, str] = {
    "type_1": "Type 1 - Normal / Gaussian (Table 7.1)",
    "type_2": "Type 2 - Log-Normal (Table 7.1)",
    "type_3": "Type 3 - Logistic (Table 7.1)",
    "type_4": "Type 4 - Power-Logistic (Table 7.1)",
    "type_7": "Type 7 - Exponential Sum (Table 7.1)",
    "type_8": "Type 8 - Arctangent (Table 7.1)",
}

# Fine coal washability datasets (size x density) for shaking table (0.15 - 4.75 mm)
COAL_PRESETS: dict[str, dict[str, Any]] = {
    "standard_coal": {
        "label": "Standard Bituminous Fine Coal (14.8% feed ash)",
        "sizes_mm": [0.21, 0.42, 0.85, 1.70, 3.35],
        "size_labels": ["0.15-0.30 mm", "0.30-0.60 mm", "0.60-1.18 mm", "1.18-2.36 mm", "2.36-4.75 mm"],
        "size_weights": [0.16, 0.24, 0.26, 0.20, 0.14],
        "sg_classes": [1.30, 1.40, 1.50, 1.60, 1.75, 1.95, 2.25, 2.55],
        "sg_weights": [0.34, 0.22, 0.14, 0.08, 0.06, 0.05, 0.05, 0.06],
        "ash_pct": [4.2, 8.5, 14.5, 22.0, 33.0, 47.0, 65.0, 82.0],
    },
    "easy_wash_coal": {
        "label": "Low-Middlings / Easy-Washing Coal (11.5% feed ash)",
        "sizes_mm": [0.21, 0.42, 0.85, 1.70, 3.35],
        "size_labels": ["0.15-0.30 mm", "0.30-0.60 mm", "0.60-1.18 mm", "1.18-2.36 mm", "2.36-4.75 mm"],
        "size_weights": [0.14, 0.22, 0.28, 0.22, 0.14],
        "sg_classes": [1.30, 1.40, 1.50, 1.60, 1.75, 1.95, 2.25, 2.55],
        "sg_weights": [0.44, 0.23, 0.10, 0.05, 0.04, 0.04, 0.04, 0.06],
        "ash_pct": [3.8, 7.8, 13.5, 21.0, 32.0, 46.0, 64.0, 81.0],
    },
    "difficult_coal": {
        "label": "High-Ash / High-Middlings Coal (23.7% feed ash)",
        "sizes_mm": [0.21, 0.42, 0.85, 1.70, 3.35],
        "size_labels": ["0.15-0.30 mm", "0.30-0.60 mm", "0.60-1.18 mm", "1.18-2.36 mm", "2.36-4.75 mm"],
        "size_weights": [0.20, 0.26, 0.24, 0.18, 0.12],
        "sg_classes": [1.30, 1.40, 1.50, 1.60, 1.75, 1.95, 2.25, 2.55],
        "sg_weights": [0.22, 0.18, 0.15, 0.12, 0.10, 0.08, 0.07, 0.08],
        "ash_pct": [5.0, 9.5, 16.0, 24.0, 35.0, 49.0, 66.0, 83.0],
    },
}


def _normal_cdf(z: np.ndarray | float) -> np.ndarray | float:
    if isinstance(z, np.ndarray):
        return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def solve_lambda_from_ic(ic: float, model_type: str) -> float:
    """Convert corrected imperfection I_c to Table 7.1 sharpness parameter lambda."""
    ic = max(float(ic), 1e-4)
    if model_type == "type_1":
        return 0.67448975 / ic
    if model_type == "type_2":
        return 0.67448975 / max(math.asinh(ic), 1e-6)
    if model_type == "type_3":
        return 1.09861229 / ic
    if model_type == "type_4":
        return 1.09861229 / max(math.asinh(ic), 1e-6)
    if model_type == "type_7":
        # 2 * lam * Ic = ln((9*e^lam - 6)/(e^lam + 2)) -> solve via fixed-point/bisection
        lo, hi = 0.2, 500.0
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if mid > 50.0:
                rhs = math.log(9.0)
            else:
                em = math.exp(mid)
                rhs = math.log((9.0 * em - 6.0) / (em + 2.0))
            lhs = 2.0 * mid * ic
            if lhs < rhs:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)
    if model_type == "type_8":
        return 1.0 / ic
    raise ValueError(f"Unknown partition_model '{model_type}'.")


def evaluate_table_7_1(x: np.ndarray, ic: float, model_type: str) -> np.ndarray:
    """Evaluate Table 7.1 corrected partition function R_c(x) at normalized density x = rho / rho_50."""
    x = np.maximum(np.asarray(x, dtype=float), 1e-9)
    lam = solve_lambda_from_ic(ic, model_type)

    if model_type == "type_1":
        rc = _normal_cdf(lam * (1.0 - x))
    elif model_type == "type_2":
        rc = 1.0 - _normal_cdf(lam * np.log(x))
    elif model_type == "type_3":
        z = np.clip(lam * (x - 1.0), -60.0, 60.0)
        rc = 1.0 / (1.0 + np.exp(z))
    elif model_type == "type_4":
        rc = 1.0 / (1.0 + np.power(x, lam))
    elif model_type == "type_7":
        # (exp(lam) - 1) / (exp(lam) + exp(lam*x) - 2)
        # Stabilized by dividing numerator & denominator by exp(lam)
        if lam > 40.0:
            z = np.clip(lam * (x - 1.0), -60.0, 60.0)
            rc = 1.0 / (1.0 + np.exp(z))
        else:
            el = math.exp(lam)
            elx = np.exp(np.clip(lam * x, -60.0, 60.0))
            rc = (el - 1.0) / np.maximum(el + elx - 2.0, 1e-12)
    elif model_type == "type_8":
        rc = 0.5 - (1.0 / math.pi) * np.arctan(lam * (x - 1.0))
    else:
        raise ValueError(f"Unknown partition_model '{model_type}'.")

    return np.clip(rc, 0.0, 1.0)


def simulate_shaking_table(
    target_sg: float = 1.60,
    a_param: float = 0.97,
    b_param: float = 0.30,
    c_param: float = 7.70,
    partition_model: str = "type_3",
    f1_size_factor: float = 1.00,
    f2_equip_factor: float = 1.00,
    f3_guarantee: float = 1.15,
    alpha_short_sinks: float = 0.02,
    beta_short_floats: float = 0.02,
    feed_tph: float = 12.0,
    coal_preset: str = "standard_coal",
) -> dict[str, Any]:
    """Simulate a coal-cleaning shaking table using Gottfried-Jacobsen & Table 7.1 partition model."""
    target_sg = validate_finite_positive("target_sg", target_sg)
    a_param = validate_finite_positive("a_param", a_param)
    b_param = validate_finite_positive("b_param", b_param, allow_zero=True)
    c_param = validate_finite_positive("c_param", c_param, allow_zero=True)
    f1_size_factor = validate_finite_positive("f1_size_factor", f1_size_factor)
    f2_equip_factor = validate_finite_positive("f2_equip_factor", f2_equip_factor)
    f3_guarantee = validate_finite_positive("f3_guarantee", f3_guarantee)
    alpha_short_sinks = validate_finite_positive("alpha_short_sinks", alpha_short_sinks, allow_zero=True)
    beta_short_floats = validate_finite_positive("beta_short_floats", beta_short_floats, allow_zero=True)
    feed_tph = validate_finite_positive("feed_tph", feed_tph)

    if partition_model not in TABLE_7_1_MODELS:
        raise ValueError(f"Unknown partition_model '{partition_model}'.")
    if coal_preset not in COAL_PRESETS:
        raise ValueError(f"Unknown coal_preset '{coal_preset}'.")
    if alpha_short_sinks + beta_short_floats >= 0.95:
        raise ValueError("Sum of short-circuit fractions (alpha + beta) must be < 0.95.")
    if target_sg <= 1.05:
        raise ValueError("target_sg must be > 1.05 (water SG = 1.0; Osborne Es = rho_50 - 1).")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "target_sg", target_sg, 1.25, 2.20, "", "typical coal washing range")
    check_range_warning(warnings, "f3_guarantee", f3_guarantee, 1.10, 1.20, "", "Osborne p. 312 range 1.1-1.2")
    check_range_warning(warnings, "alpha_short_sinks", alpha_short_sinks, 0.0, 0.20, "")
    check_range_warning(warnings, "beta_short_floats", beta_short_floats, 0.0, 0.20, "")
    check_range_warning(warnings, "feed_tph", feed_tph, 1.0, 50.0, "t/h")

    preset = COAL_PRESETS[coal_preset]
    sizes_mm = np.asarray(preset["sizes_mm"], dtype=float)
    size_labels = preset["size_labels"]
    w_size = normalize_weights(preset["size_weights"])
    sg_vals = np.asarray(preset["sg_classes"], dtype=float)
    w_sg = normalize_weights(preset["sg_weights"])
    ash_pct = np.asarray(preset["ash_pct"], dtype=float)

    # Mean feed particle size d_p_bar (Eq. 7.53)
    d_bar_mm = float(np.sum(w_size * sizes_mm))

    # Size-dependent cut point SG_s(d_pi) via Eq. (7.53)-(7.54)
    ratio_cut = a_param + b_param * np.exp(-c_param * (sizes_mm / d_bar_mm))
    sg_cut_by_size = target_sg * ratio_cut

    # Size-dependent EPM & corrected imperfection via Osborne Eq. (7.55) & Eq. (7.8)
    # E_s = rho_50 - 1 for shaking table (PDF p. 265 / printed p. 312)
    epm_by_size = f1_size_factor * f2_equip_factor * f3_guarantee * np.maximum(sg_cut_by_size - 1.0, 0.05)
    ic_by_size = epm_by_size / sg_cut_by_size

    # Feed mass matrix M_{i,j} = w_size[i] * w_sg[j]
    feed_mat = np.outer(w_size, w_sg)  # (n_sizes, n_sg)
    part_mat = np.zeros_like(feed_mat)
    for i in range(len(sizes_mm)):
        x_row = sg_vals / sg_cut_by_size[i]
        rc_row = evaluate_table_7_1(x_row, float(ic_by_size[i]), partition_model)
        # Eq. (7.6): actual partition factor R(x) = beta + (1 - alpha - beta) * Rc(x)
        part_mat[i, :] = beta_short_floats + (1.0 - alpha_short_sinks - beta_short_floats) * rc_row

    floats_mat = feed_mat * part_mat
    sinks_mat = feed_mat * (1.0 - part_mat)

    clean_yield = float(np.sum(floats_mat))
    refuse_yield = float(np.sum(sinks_mat))
    clean_tph = feed_tph * clean_yield
    refuse_tph = feed_tph * refuse_yield

    feed_ash = float(np.sum(w_sg * ash_pct))
    clean_ash = float(np.sum(np.sum(floats_mat, axis=0) * ash_pct) / max(clean_yield, 1e-12))
    refuse_ash = float(np.sum(np.sum(sinks_mat, axis=0) * ash_pct) / max(refuse_yield, 1e-12))
    feed_comb = 100.0 - feed_ash
    clean_comb = 100.0 - clean_ash
    combustible_rec_pct = (clean_yield * clean_comb / max(feed_comb, 1e-9)) * 100.0

    # Composite partition curve vs SG across all sizes
    sg_curve = np.linspace(1.20, 2.65, 45)
    comp_curve = np.zeros_like(sg_curve)
    size_curves = []
    for i in range(len(sizes_mm)):
        rc_c = evaluate_table_7_1(sg_curve / sg_cut_by_size[i], float(ic_by_size[i]), partition_model)
        r_c = beta_short_floats + (1.0 - alpha_short_sinks - beta_short_floats) * rc_c
        comp_curve += w_size[i] * r_c
        size_curves.append(
            {
                "label": size_labels[i],
                "d_mm": round(float(sizes_mm[i]), 3),
                "sg_cut": round(float(sg_cut_by_size[i]), 3),
                "epm": round(float(epm_by_size[i]), 4),
                "partition_pct": [round(float(val) * 100.0, 2) for val in r_c],
            }
        )

    # Composite actual rho_50, rho_25, rho_75, EPM by interpolation on comp_curve (decreasing in SG)
    comp_rev = comp_curve[::-1]
    sg_rev = sg_curve[::-1]
    comp_rho50 = float(np.interp(0.50, comp_rev, sg_rev))
    comp_rho25 = float(np.interp(0.25, comp_rev, sg_rev))
    comp_rho75 = float(np.interp(0.75, comp_rev, sg_rev))
    comp_epm = abs(comp_rho25 - comp_rho75) / 2.0
    comp_ic = comp_epm / max(comp_rho50, 1e-9)

    mass_err = abs((clean_tph + refuse_tph) - feed_tph) / feed_tph * 100.0

    # Table rows by SG class
    floats_by_sg = np.sum(floats_mat, axis=0)
    sinks_by_sg = np.sum(sinks_mat, axis=0)
    table_rows = []
    for j in range(len(sg_vals)):
        r_comp_j = floats_by_sg[j] / max(w_sg[j], 1e-12)
        table_rows.append(
            {
                "sg_class": float(sg_vals[j]),
                "feed_mass_pct": round(float(w_sg[j]) * 100.0, 2),
                "ash_pct": float(ash_pct[j]),
                "composite_partition_pct": round(float(r_comp_j) * 100.0, 2),
                "clean_coal_tph": round(float(floats_by_sg[j]) * feed_tph, 3),
                "refuse_tph": round(float(sinks_by_sg[j]) * feed_tph, 3),
            }
        )

    return {
        "machine": "shaking_table",
        "metrics": {
            "clean_yield_pct": round(clean_yield * 100.0, 2),
            "refuse_yield_pct": round(refuse_yield * 100.0, 2),
            "clean_tph": round(clean_tph, 2),
            "refuse_tph": round(refuse_tph, 2),
            "feed_ash_pct": round(feed_ash, 2),
            "clean_ash_pct": round(clean_ash, 2),
            "refuse_ash_pct": round(refuse_ash, 2),
            "combustible_recovery_pct": round(combustible_rec_pct, 2),
            "composite_rho50": round(comp_rho50, 3),
            "composite_epm": round(comp_epm, 3),
            "composite_ic": round(comp_ic, 3),
            "mean_size_mm": round(d_bar_mm, 3),
            "mass_balance_error_pct": round(mass_err, 6),
        },
        "series": {
            "sg_curve": [round(float(x), 3) for x in sg_curve],
            "composite_partition_pct": [round(float(x) * 100.0, 2) for x in comp_curve],
            "size_curves": size_curves,
            "size_mm": [round(float(d), 3) for d in sizes_mm],
            "size_cut_sg": [round(float(s), 3) for s in sg_cut_by_size],
            "size_epm": [round(float(e), 4) for e in epm_by_size],
        },
        "table": table_rows,
        "warnings": warnings,
    }
