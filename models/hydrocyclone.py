"""Hydrocyclone Plitt Model (R.P. King, 2nd ed., Sec. 4.6.2-4.6.3, PDF pp. 143-156)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import (
    build_warning,
    check_range_warning,
    interpolate_px,
    rosin_rammler_passing,
    validate_finite_positive,
)

PARTITION_TYPES: dict[str, str] = {
    "rosin_rammler": "Rosin-Rammler (Eq. 4.149)",
    "exponential_sum": "Exponential Sum (Eq. 4.150)",
    "logistic": "Logistic (Eq. 4.151)",
}


def corrected_classification(
    sizes_um: np.ndarray,
    d50c_um: float,
    lam_rr: float,
    partition_type: str = "rosin_rammler",
) -> tuple[np.ndarray, float, float]:
    """Evaluate corrected partition curve e(d_p), effective lambda, and Sharpness Index SI.

    Uses Eq. (4.149)-(4.160). `lam_rr` is the Rosin-Rammler sharpness parameter from Eq. (4.169);
    for exponential_sum and logistic forms, SI = exp(-1.572 / lam_rr) is preserved via Eq. (4.157)/(4.160).
    """
    x = np.maximum(sizes_um / d50c_um, 1e-9)
    si = math.exp(-1.572 / max(lam_rr, 1e-6))
    si = min(max(si, 1e-4), 0.999)

    if partition_type == "rosin_rammler":
        lam_eff = lam_rr
        e = 1.0 - np.exp(-0.6931471805599453 * np.power(x, lam_eff))
    elif partition_type == "exponential_sum":
        lam_eff = 1.099 * (1.0 + si) / max(1.0 - si, 1e-6)
        # Stabilized form: (exp(lam*x) - 1) / (exp(lam*x) + exp(lam) - 2)
        lx = np.clip(lam_eff * x, -50.0, 50.0)
        l1 = min(lam_eff, 50.0)
        num = np.expm1(lx)
        den = np.exp(lx) + math.exp(l1) - 2.0
        e = np.where(lam_eff * x > 40.0, 1.0, np.clip(num / np.maximum(den, 1e-12), 0.0, 1.0))
    elif partition_type == "logistic":
        lam_eff = -2.1972245773362196 / math.log(si)
        e = 1.0 / (1.0 + np.power(x, -lam_eff))
    else:
        raise ValueError(f"Unknown partition_type '{partition_type}'.")

    return np.clip(e, 0.0, 1.0), lam_eff, si


def simulate_hydrocyclone(
    cyclone_diameter_m: float = 0.38,
    inlet_diameter_m: float = 0.10,
    vortex_finder_m: float = 0.152,
    spigot_diameter_m: float = 0.076,
    vortex_spigot_dist_m: float = 1.281,
    feed_head_m: float = 3.81,
    n_cyclones: int = 3,
    solids_feed_tph: float = 418.0,
    feed_solids_wt_pct: float = 66.9,
    solids_density_kg_m3: float = 2700.0,
    fluid_density_kg_m3: float = 1000.0,
    feed_d50_um: float = 220.0,
    feed_slope: float = 1.25,
    partition_type: str = "rosin_rammler",
    cal_flow_split: float = 1.0,
    cal_d50: float = 1.0,
    cal_sharpness: float = 1.0,
) -> dict[str, Any]:
    """Simulate a hydrocyclone bank using Plitt's model (King Sec. 4.6.3)."""
    cyclone_diameter_m = validate_finite_positive("cyclone_diameter_m", cyclone_diameter_m)
    inlet_diameter_m = validate_finite_positive("inlet_diameter_m", inlet_diameter_m)
    vortex_finder_m = validate_finite_positive("vortex_finder_m", vortex_finder_m)
    spigot_diameter_m = validate_finite_positive("spigot_diameter_m", spigot_diameter_m)
    vortex_spigot_dist_m = validate_finite_positive("vortex_spigot_dist_m", vortex_spigot_dist_m)
    feed_head_m = validate_finite_positive("feed_head_m", feed_head_m)
    solids_feed_tph = validate_finite_positive("solids_feed_tph", solids_feed_tph)
    solids_density_kg_m3 = validate_finite_positive("solids_density_kg_m3", solids_density_kg_m3)
    fluid_density_kg_m3 = validate_finite_positive("fluid_density_kg_m3", fluid_density_kg_m3)
    feed_d50_um = validate_finite_positive("feed_d50_um", feed_d50_um)
    feed_slope = validate_finite_positive("feed_slope", feed_slope)
    cal_flow_split = validate_finite_positive("cal_flow_split", cal_flow_split)
    cal_d50 = validate_finite_positive("cal_d50", cal_d50)
    cal_sharpness = validate_finite_positive("cal_sharpness", cal_sharpness)
    n_cyclones = int(n_cyclones)
    if n_cyclones < 1:
        raise ValueError("n_cyclones must be >= 1.")
    if not (1.0 <= feed_solids_wt_pct <= 82.0):
        raise ValueError("feed_solids_wt_pct must be in [1, 82]%.")
    if solids_density_kg_m3 <= fluid_density_kg_m3:
        raise ValueError("solids_density_kg_m3 must exceed fluid_density_kg_m3.")
    if spigot_diameter_m >= vortex_finder_m:
        raise ValueError("spigot_diameter_m (D_u) should be smaller than vortex_finder_m (D_o).")
    if vortex_finder_m >= cyclone_diameter_m:
        raise ValueError("vortex_finder_m (D_o) must be smaller than cyclone_diameter_m (D_c).")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "cyclone_diameter_m", cyclone_diameter_m, 0.05, 1.50, "m")
    check_range_warning(warnings, "feed_head_m", feed_head_m, 1.0, 40.0, "m")
    check_range_warning(warnings, "feed_solids_wt_pct", feed_solids_wt_pct, 10.0, 75.0, "%")

    # Feed slurry properties & flowrate per cyclone
    w_s = feed_solids_wt_pct / 100.0
    vol_s_per_kg_feed = w_s / solids_density_kg_m3
    vol_f_per_kg_feed = (1.0 - w_s) / fluid_density_kg_m3
    phi = vol_s_per_kg_feed / (vol_s_per_kg_feed + vol_f_per_kg_feed)

    water_feed_tph = solids_feed_tph * (1.0 - w_s) / w_s
    q_total_m3_s = (solids_feed_tph / (3.6 * solids_density_kg_m3)) + (water_feed_tph / (3.6 * fluid_density_kg_m3))
    q_unit_m3_s = q_total_m3_s / n_cyclones

    # Eq. (4.161): Volumetric flow split S
    s_split = cal_flow_split * (
        3.79
        * ((spigot_diameter_m / vortex_finder_m) ** 3.31)
        * ((spigot_diameter_m**2 + vortex_finder_m**2) ** 0.36)
        * (vortex_spigot_dist_m**0.54)
        * math.exp(0.54 * phi)
        / ((cyclone_diameter_m**1.11) * (feed_head_m**0.24))
    )
    # Eq. (4.162): Volumetric recovery to underflow Rv
    r_v = s_split / (s_split + 1.0)

    # Eq. (4.168): Corrected cut size d50c (in micrometers)
    d50c_um = cal_d50 * (
        2690.0
        * (cyclone_diameter_m**0.46)
        * (inlet_diameter_m**0.60)
        * (vortex_finder_m**1.21)
        * math.exp(6.3 * phi)
        / (
            (spigot_diameter_m**0.71)
            * (vortex_spigot_dist_m**0.38)
            * (q_unit_m3_s**0.45)
            * ((solids_density_kg_m3 - fluid_density_kg_m3) ** 0.50)
        )
    )

    # Eq. (4.169): Rosin-Rammler sharpness lambda
    lam_rr = cal_sharpness * 2.96 * (((cyclone_diameter_m**2) * vortex_spigot_dist_m / q_unit_m3_s) ** 0.15) * math.exp(-1.58 * r_v)

    # Discrete particle size bins (log-spaced from 3 um to max(6000, 8*feed_d50, 8*d50c))
    d_max = max(6000.0, 8.0 * feed_d50_um, 6.0 * d50c_um)
    edges_um = np.geomspace(2.0, d_max, 37)
    rep_sizes_um = np.sqrt(edges_um[:-1] * edges_um[1:])

    # Normalized feed size class mass fractions p_i^F (ensure exact sum to 1)
    cum_edges = rosin_rammler_passing(edges_um, feed_d50_um, feed_slope)
    p_feed = np.empty(len(rep_sizes_um), dtype=float)
    p_feed[0] = cum_edges[1]
    p_feed[1:-1] = np.maximum(0.0, cum_edges[2:-1] - cum_edges[1:-2])
    p_feed[-1] = max(0.0, 1.0 - np.sum(p_feed[:-1]))
    p_feed = p_feed / np.sum(p_feed)
    feed_cum_passing = np.cumsum(p_feed)

    # Corrected classification e(d_p)
    e_vec, lam_eff, si = corrected_classification(rep_sizes_um, d50c_um, lam_rr, partition_type)
    e_bar = float(np.sum(e_vec * p_feed))

    # Eq. (4.167): Water recovery / bypass fraction Rf = alpha
    denom = max(1.0 - phi * e_bar, 1e-9)
    r_f_raw = (r_v - phi * e_bar) / denom
    if r_f_raw < 0.0:
        warnings.append(
            build_warning(
                "spigot_diameter_m",
                f"Computed water split R_f = {r_f_raw:.3f} < 0 (underflow choked by solids; increase spigot D_u or reduce feed solids). Clamped to 0.",
            )
        )
    r_f = float(np.clip(r_f_raw, 0.0, 0.999))
    alpha = r_f

    # Eq. (4.146): Actual classification function c(d_p)
    c_vec = alpha + (1.0 - alpha) * e_vec

    # Eq. (4.165): Total solids recovery to underflow Rs
    r_s = float(np.sum(c_vec * p_feed))

    # Eq. (4.171)-(4.172): Overflow & underflow size distributions
    if r_s < 1.0 - 1e-9:
        p_overflow = (1.0 - c_vec) * p_feed / (1.0 - r_s)
    else:
        p_overflow = p_feed.copy()
    if r_s > 1e-9:
        p_underflow = c_vec * p_feed / r_s
    else:
        p_underflow = p_feed.copy()

    of_cum = np.cumsum(p_overflow)
    uf_cum = np.cumsum(p_underflow)

    # Actual cut size d50 where c(d50) = 0.5
    if alpha >= 0.5:
        d50_actual_um = float(rep_sizes_um[0])
        warnings.append(
            build_warning(
                "spigot_diameter_m",
                f"Water bypass alpha = {alpha*100:.1f}% >= 50%; actual d50 is below finest modeled size.",
            )
        )
    else:
        d50_actual_um = interpolate_px(rep_sizes_um, c_vec, 50.0) or d50c_um

    # Stream flowrates & % solids
    uf_solids_tph = solids_feed_tph * r_s
    of_solids_tph = solids_feed_tph * (1.0 - r_s)
    uf_water_tph = water_feed_tph * r_f
    of_water_tph = water_feed_tph * (1.0 - r_f)

    uf_solids_pct = (uf_solids_tph / max(uf_solids_tph + uf_water_tph, 1e-9)) * 100.0
    of_solids_pct = (of_solids_tph / max(of_solids_tph + of_water_tph, 1e-9)) * 100.0

    # Sec. 4.7 capacity/roping warning
    if uf_solids_pct > 76.0:
        warnings.append(
            build_warning(
                "uf_solids_pct",
                f"Underflow % solids ({uf_solids_pct:.1f}%) exceeds 76%; risk of spigot roping (Sec. 4.7).",
            )
        )

    of_p80_um = interpolate_px(rep_sizes_um, of_cum, 80.0) or d50c_um
    uf_p80_um = interpolate_px(rep_sizes_um, uf_cum, 80.0) or d50c_um
    feed_p80_um = interpolate_px(rep_sizes_um, feed_cum_passing, 80.0) or feed_d50_um

    solids_balance_err = abs((uf_solids_tph + of_solids_tph) - solids_feed_tph) / solids_feed_tph * 100.0
    water_balance_err = abs((uf_water_tph + of_water_tph) - water_feed_tph) / max(water_feed_tph, 1e-9) * 100.0

    table_rows = [
        {
            "size_um": round(float(rep_sizes_um[i]), 2),
            "feed_mass_pct": round(float(p_feed[i]) * 100.0, 2),
            "feed_cum_passing_pct": round(float(feed_cum_passing[i]) * 100.0, 2),
            "corrected_e_pct": round(float(e_vec[i]) * 100.0, 2),
            "actual_c_pct": round(float(c_vec[i]) * 100.0, 2),
            "overflow_cum_passing_pct": round(float(of_cum[i]) * 100.0, 2),
            "underflow_cum_passing_pct": round(float(uf_cum[i]) * 100.0, 2),
        }
        for i in range(len(rep_sizes_um))
    ]

    return {
        "machine": "hydrocyclone",
        "metrics": {
            "d50c_um": round(d50c_um, 2),
            "d50_actual_um": round(d50_actual_um, 2),
            "sharpness_index": round(si, 4),
            "lambda_param": round(lam_eff, 3),
            "flow_split_s": round(s_split, 4),
            "vol_recovery_rv_pct": round(r_v * 100.0, 2),
            "water_recovery_rf_pct": round(r_f * 100.0, 2),
            "solids_recovery_rs_pct": round(r_s * 100.0, 2),
            "uf_solids_tph": round(uf_solids_tph, 2),
            "of_solids_tph": round(of_solids_tph, 2),
            "uf_solids_pct": round(uf_solids_pct, 2),
            "of_solids_pct": round(of_solids_pct, 2),
            "uf_p80_um": round(uf_p80_um, 1),
            "of_p80_um": round(of_p80_um, 1),
            "feed_p80_um": round(feed_p80_um, 1),
            "unit_flow_m3_h": round(q_unit_m3_s * 3600.0, 2),
            "mass_balance_error_pct": round(max(solids_balance_err, water_balance_err), 6),
        },
        "series": {
            "sizes_um": [round(float(x), 3) for x in rep_sizes_um],
            "corrected_e_pct": [round(float(x) * 100.0, 3) for x in e_vec],
            "actual_c_pct": [round(float(x) * 100.0, 3) for x in c_vec],
            "feed_passing_pct": [round(float(x) * 100.0, 3) for x in feed_cum_passing],
            "overflow_passing_pct": [round(float(x) * 100.0, 3) for x in of_cum],
            "underflow_passing_pct": [round(float(x) * 100.0, 3) for x in uf_cum],
        },
        "table": table_rows,
        "warnings": warnings,
    }
