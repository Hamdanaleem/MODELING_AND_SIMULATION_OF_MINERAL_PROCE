"""Continuous Jig stratification model (R.P. King, 2nd ed., Sec. 7.3.1-7.3.4, PDF pp. 240-255)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import build_warning, check_range_warning, normalize_weights, validate_finite_positive

DENSITY_PRESETS: dict[str, dict[str, Any]] = {
    "coal_9": {
        "label": "Coal 9-class washability (Fig. 7.9, 1360-3100 kg/m3)",
        "densities_kg_m3": [1360.0, 1450.0, 1575.0, 1750.0, 1925.0, 2100.0, 2300.0, 2600.0, 3100.0],
        "feed_vol_fracs": [0.24, 0.14, 0.10, 0.08, 0.06, 0.05, 0.08, 0.13, 0.12],
        "ash_pct": [5.5, 11.0, 18.5, 29.0, 41.0, 52.0, 64.0, 78.0, 89.0],
    },
    "four_comp": {
        "label": "4-component test bed (Fig. 7.8, 1350-2100 kg/m3)",
        "densities_kg_m3": [1350.0, 1500.0, 1700.0, 2100.0],
        "feed_vol_fracs": [0.25, 0.25, 0.25, 0.25],
        "ash_pct": [5.0, 14.0, 30.0, 62.0],
    },
    "binary_2670_3300": {
        "label": "Binary mixture (Fig. 7.7, 2670 & 3300 kg/m3)",
        "densities_kg_m3": [2670.0, 3300.0],
        "feed_vol_fracs": [0.20, 0.80],
        "ash_pct": [0.0, 100.0],
    },
}


def velocity_profile(h: np.ndarray, kappa: float, mode: str = "continuous") -> np.ndarray:
    """Dimensionless longitudinal velocity profile v(h) = kappa*h + (1-kappa)*h^2 (Eq. 7.48)."""
    if mode == "uniform":
        return np.ones_like(h)
    v = kappa * h + (1.0 - kappa) * (h**2)
    return np.maximum(v, 0.0)


def _initial_mayer_density_profile(h: np.ndarray, densities: np.ndarray, feed_vol_fracs: np.ndarray) -> np.ndarray:
    """Compute ideal Mayer stratified density profile (heaviest at h=0, lightest at h=1)."""
    order = np.argsort(densities)[::-1]  # descending density from bottom to top
    rho_sorted = densities[order]
    cum_h = np.cumsum(feed_vol_fracs[order])
    rho_bar = np.empty_like(h)
    for idx, hv in enumerate(h):
        pos = int(np.searchsorted(cum_h, hv, side="right"))
        pos = min(pos, len(rho_sorted) - 1)
        rho_bar[idx] = rho_sorted[pos]
    return rho_bar


def solve_stratification_stage(
    densities_kg_m3: np.ndarray,
    feed_vol_fracs: np.ndarray,
    alpha: float,
    kappa: float,
    h_s: float,
    delta: float,
    velocity_mode: str = "continuous",
    n_grid: int = 201,
    max_iter: int = 250,
    tol: float = 1e-4,
) -> dict[str, Any]:
    """Solve King's multicomponent continuous jig stratification equations (Eq. 7.24-7.51)."""
    c_f = normalize_weights(feed_vol_fracs)
    rho = np.asarray(densities_kg_m3, dtype=float)
    n_comp = len(rho)
    h = np.linspace(0.0, 1.0, n_grid)
    dh = h[1] - h[0]
    v = velocity_profile(h, kappa, mode=velocity_mode)
    # Guard against zero integral if v is identically zero (not possible for kappa in [0,2], but safe)
    if float(np.trapezoid(v, h)) <= 1e-12:
        v = np.ones_like(h)

    rho_ref = float(np.sum(c_f * rho))
    rho_rel = rho - rho_ref
    rho_bar = _initial_mayer_density_profile(h, rho, c_f)

    c_profiles = np.zeros((n_comp, n_grid), dtype=float)
    converged = False
    iters = 0

    for it in range(1, max_iter + 1):
        iters = it
        rho_bar_rel = rho_bar - rho_ref
        # Cumulative integral int_0^h (rho_bar(u) - rho_ref) du
        integ = np.zeros(n_grid, dtype=float)
        integ[1:] = np.cumsum(0.5 * (rho_bar_rel[:-1] + rho_bar_rel[1:]) * dh)

        # Eq. (7.38) kernel E_i(h) and Eq. (7.46)-(7.47)
        beta_c0 = np.zeros(n_comp, dtype=float)
        e_mat = np.zeros((n_comp, n_grid), dtype=float)
        for i in range(n_comp):
            exponent = np.clip(-alpha * rho_rel[i] * h + alpha * integ, -300.0, 300.0)
            e_i = np.exp(exponent)
            e_mat[i] = e_i
            denom = float(np.trapezoid(e_i * v, h))
            beta_c0[i] = c_f[i] / max(denom, 1e-30)

        c0 = beta_c0 / max(float(np.sum(beta_c0)), 1e-30)
        c_raw = c0[:, None] * e_mat
        col_sums = np.maximum(np.sum(c_raw, axis=0), 1e-30)
        c_profiles = c_raw / col_sums[None, :]  # Eq. (7.42)

        rho_new = np.sum(c_profiles * rho[:, None], axis=0)  # Eq. (7.25)
        diff = float(np.max(np.abs(rho_new - rho_bar)))
        rho_bar = 0.65 * rho_new + 0.35 * rho_bar
        if diff < tol:
            converged = True
            break

    # Final density profile aligned with normalized c_profiles
    rho_bar = np.sum(c_profiles * rho[:, None], axis=0)

    # Cut height + turbulent disturbance band [h_low, h_high]
    h_low = max(0.0, h_s - delta)
    h_high = min(1.0, h_s + delta)

    def _integrate_split(func_h: np.ndarray) -> tuple[float, float]:
        """Compute numerator of Eq. (7.49)/(7.50) and full integral."""
        fv = func_h * v
        total = float(np.trapezoid(fv, h))
        if total <= 1e-30:
            return 0.0, 0.0
        # Piecewise linear interpolation on fine subgrid for accurate partial integrals
        mask_above = h >= h_high
        # Use np.interp at boundaries
        h_band = np.linspace(h_low, h_high, 41) if h_high > h_low else np.array([h_s])
        fv_band = np.interp(h_band, h, fv)
        int_band = float(np.trapezoid(fv_band, h_band)) if len(h_band) > 1 else 0.0

        h_top = np.linspace(h_high, 1.0, 61) if h_high < 1.0 else np.array([1.0])
        fv_top = np.interp(h_top, h, fv)
        int_top = float(np.trapezoid(fv_top, h_top)) if len(h_top) > 1 else 0.0
        return 0.5 * int_band + int_top, total

    num_y, den_y = _integrate_split(rho_bar)
    mass_yield_light = num_y / max(den_y, 1e-30)

    rec_light = np.zeros(n_comp, dtype=float)
    for i in range(n_comp):
        num_i, den_i = _integrate_split(c_profiles[i])
        rec_light[i] = np.clip(num_i / max(den_i, 1e-30), 0.0, 1.0)

    # Eq. (7.51): Volume fraction distribution in lighter product
    prod_num = c_f * rec_light
    prod_vol_fracs = prod_num / max(float(np.sum(prod_num)), 1e-30)

    # Refuse (heavy product) volume fractions
    refuse_num = c_f * (1.0 - rec_light)
    refuse_sum = float(np.sum(refuse_num))
    refuse_vol_fracs = refuse_num / refuse_sum if refuse_sum > 1e-12 else np.zeros_like(c_f)

    # Bed density at cutter position rho_bar(h_s)
    cut_bed_density = float(np.interp(h_s, h, rho_bar))

    return {
        "h": h,
        "v": v,
        "rho_bar": rho_bar,
        "c_profiles": c_profiles,
        "mass_yield_light": float(np.clip(mass_yield_light, 0.0, 1.0)),
        "rec_light": rec_light,
        "prod_vol_fracs": prod_vol_fracs,
        "refuse_vol_fracs": refuse_vol_fracs,
        "cut_bed_density": cut_bed_density,
        "converged": converged,
        "iterations": iters,
    }


def simulate_jig(
    num_stages: int = 1,
    alpha_stage1: float = 0.03,
    cut_height_stage1: float = 0.56,
    kappa_stage1: float = 0.50,
    delta_stage1: float = 0.05,
    alpha_stage2: float = 0.091,
    cut_height_stage2: float = 0.39,
    kappa_stage2: float = 0.50,
    delta_stage2: float = 0.05,
    feed_tph: float = 250.0,
    density_preset: str = "coal_9",
    velocity_mode: str = "continuous",
) -> dict[str, Any]:
    """Simulate a single- or two-stage continuous jig using King's stratification model."""
    num_stages = int(num_stages)
    if num_stages not in (1, 2):
        raise ValueError("num_stages must be 1 or 2.")
    if density_preset not in DENSITY_PRESETS:
        raise ValueError(f"Unknown density_preset '{density_preset}'.")
    if velocity_mode not in ("continuous", "uniform"):
        raise ValueError("velocity_mode must be 'continuous' or 'uniform'.")

    alpha_stage1 = validate_finite_positive("alpha_stage1", alpha_stage1, allow_zero=True)
    cut_height_stage1 = validate_finite_positive("cut_height_stage1", cut_height_stage1)
    kappa_stage1 = validate_finite_positive("kappa_stage1", kappa_stage1, allow_zero=True)
    delta_stage1 = validate_finite_positive("delta_stage1", delta_stage1, allow_zero=True)
    alpha_stage2 = validate_finite_positive("alpha_stage2", alpha_stage2, allow_zero=True)
    cut_height_stage2 = validate_finite_positive("cut_height_stage2", cut_height_stage2)
    kappa_stage2 = validate_finite_positive("kappa_stage2", kappa_stage2, allow_zero=True)
    delta_stage2 = validate_finite_positive("delta_stage2", delta_stage2, allow_zero=True)
    feed_tph = validate_finite_positive("feed_tph", feed_tph)

    if not (0.02 <= cut_height_stage1 <= 0.98):
        raise ValueError("cut_height_stage1 must be in [0.02, 0.98].")
    if not (0.02 <= cut_height_stage2 <= 0.98):
        raise ValueError("cut_height_stage2 must be in [0.02, 0.98].")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "alpha_stage1", alpha_stage1, 0.001, 0.50, "m3/kg", "Sec. 7.3.3 practical range 0.001-0.5")
    check_range_warning(warnings, "kappa_stage1", kappa_stage1, 0.0, 2.0, "", "keeps v(h) >= 0 on [0, 1]")
    check_range_warning(warnings, "delta_stage1", delta_stage1, 0.0, 0.20, "")
    if num_stages == 2:
        check_range_warning(warnings, "alpha_stage2", alpha_stage2, 0.001, 0.50, "m3/kg")

    preset = DENSITY_PRESETS[density_preset]
    densities = np.asarray(preset["densities_kg_m3"], dtype=float)
    feed_vol = normalize_weights(preset["feed_vol_fracs"])
    ash_pct = np.asarray(preset["ash_pct"], dtype=float)

    # Convert feed volume fractions to mass fractions for tonnage accounting
    feed_mass_fracs = normalize_weights(feed_vol * densities)

    s1 = solve_stratification_stage(
        densities, feed_vol, alpha_stage1, kappa_stage1, cut_height_stage1, delta_stage1, velocity_mode
    )
    if not s1["converged"]:
        warnings.append(build_warning("alpha_stage1", "Stage 1 stratification solver reached max iterations."))

    # Mass recovery of component i in stage 1 equals volume recovery R_i (constant density per class)
    s1_light_mass_fracs = normalize_weights(s1["prod_vol_fracs"] * densities) if np.sum(s1["prod_vol_fracs"]) > 0 else feed_mass_fracs
    s1_mass_yield = float(np.sum(feed_mass_fracs * s1["rec_light"]))

    if num_stages == 1:
        clean_yield = s1_mass_yield
        middlings_yield = 0.0
        refuse_yield = 1.0 - clean_yield
        overall_rec_clean = s1["rec_light"]
        overall_rec_refuse = 1.0 - s1["rec_light"]
        clean_mass_fracs = s1_light_mass_fracs
        stage_display = s1
        stage2_cut_density = None
    else:
        # Eq. (7.52): Stage 2 feed = Stage 1 lighter product volume distribution C_i^p
        s2 = solve_stratification_stage(
            densities, s1["prod_vol_fracs"], alpha_stage2, kappa_stage2, cut_height_stage2, delta_stage2, velocity_mode
        )
        if not s2["converged"]:
            warnings.append(build_warning("alpha_stage2", "Stage 2 stratification solver reached max iterations."))
        overall_rec_clean = s1["rec_light"] * s2["rec_light"]
        overall_rec_middlings = s1["rec_light"] * (1.0 - s2["rec_light"])
        overall_rec_refuse = 1.0 - s1["rec_light"]

        clean_yield = float(np.sum(feed_mass_fracs * overall_rec_clean))
        middlings_yield = float(np.sum(feed_mass_fracs * overall_rec_middlings))
        refuse_yield = float(np.sum(feed_mass_fracs * overall_rec_refuse))
        clean_mass_fracs = normalize_weights(s2["prod_vol_fracs"] * densities) if np.sum(s2["prod_vol_fracs"]) > 0 else s1_light_mass_fracs
        stage_display = s2
        stage2_cut_density = s2["cut_bed_density"]

    clean_tph = feed_tph * clean_yield
    middlings_tph = feed_tph * middlings_yield
    refuse_tph = feed_tph * refuse_yield
    mass_balance_err = abs((clean_tph + middlings_tph + refuse_tph) - feed_tph) / feed_tph * 100.0

    feed_ash = float(np.sum(feed_mass_fracs * ash_pct))
    clean_ash = float(np.sum(clean_mass_fracs * ash_pct))

    # Downsample height grid to 51 points for responsive plotting
    step = 4
    h_sub = s1["h"][::step]
    profiles_by_class = [
        {
            "density_kg_m3": float(densities[i]),
            "c_h": [round(float(x), 4) for x in s1["c_profiles"][i][::step]],
        }
        for i in range(len(densities))
    ]

    table_rows = [
        {
            "density_kg_m3": float(densities[i]),
            "feed_vol_pct": round(float(feed_vol[i]) * 100.0, 2),
            "feed_mass_pct": round(float(feed_mass_fracs[i]) * 100.0, 2),
            "stage1_rec_light_pct": round(float(s1["rec_light"][i]) * 100.0, 2),
            "overall_rec_clean_pct": round(float(overall_rec_clean[i]) * 100.0, 2),
            "overall_rec_refuse_pct": round(float(overall_rec_refuse[i]) * 100.0, 2),
            "clean_mass_pct": round(float(clean_mass_fracs[i]) * 100.0, 2),
        }
        for i in range(len(densities))
    ]

    return {
        "machine": "jig",
        "metrics": {
            "clean_yield_pct": round(clean_yield * 100.0, 2),
            "middlings_yield_pct": round(middlings_yield * 100.0, 2),
            "refuse_yield_pct": round(refuse_yield * 100.0, 2),
            "clean_tph": round(clean_tph, 2),
            "middlings_tph": round(middlings_tph, 2),
            "refuse_tph": round(refuse_tph, 2),
            "cut_bed_density_kg_m3": round(s1["cut_bed_density"], 1),
            "stage2_cut_density_kg_m3": round(stage2_cut_density, 1) if stage2_cut_density is not None else None,
            "feed_ash_pct": round(feed_ash, 2),
            "clean_ash_pct": round(clean_ash, 2),
            "stage1_iterations": s1["iterations"],
            "mass_balance_error_pct": round(mass_balance_err, 6),
        },
        "series": {
            "h_grid": [round(float(x), 4) for x in h_sub],
            "rho_bar_kg_m3": [round(float(x), 2) for x in s1["rho_bar"][::step]],
            "velocity_profile": [round(float(x), 4) for x in s1["v"][::step]],
            "profiles_by_class": profiles_by_class,
            "densities_kg_m3": [float(d) for d in densities],
            "partition_to_clean_pct": [round(float(r) * 100.0, 2) for r in overall_rec_clean],
            "partition_to_refuse_pct": [round(float(r) * 100.0, 2) for r in overall_rec_refuse],
            "stage_display_h": [round(float(x), 4) for x in stage_display["h"][::step]],
        },
        "table": table_rows,
        "warnings": warnings,
    }
