"""Froth Flotation Simplified Kinetic Model (R.P. King, 2nd ed., Sec. 9.8, PDF pp. 349-359)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import build_warning, check_range_warning, normalize_weights, validate_finite_positive

WATER_DENSITY = 1000.0


def phi_size_factor(sizes_um: np.ndarray, d_pm_um: float, d_pmax_um: float) -> np.ndarray:
    """Evaluate particle-size kinetic factor Phi_j(d_pi) from Eq. (9.126) & (9.128)."""
    eps = 0.5 * (d_pm_um**2)
    d = np.maximum(np.asarray(sizes_um, dtype=float), 1e-6)
    ratio_eps = eps / (d**2)
    detachment = np.where(d < d_pmax_um, 1.0 - np.power(d / d_pmax_um, 1.5), 0.0)
    phi = 2.33 * np.sqrt(ratio_eps) * np.exp(-ratio_eps) * detachment
    return np.clip(phi, 0.0, 1.05)


def simulate_flotation(
    cell_volume_m3: float = 25.0,
    pulp_volume_frac: float = 0.85,
    air_flow_m3_min: float = 15.0,
    bubble_diameter_mm: float = 1.20,
    bubble_res_time_s: float = 4.0,
    froth_transmission: float = 0.65,
    conc_solids_pct: float = 30.0,
    feed_solids_tph: float = 100.0,
    feed_solids_pct: float = 32.0,
    k_valuable_mm_s: float = 0.08,
    k_gangue_mm_s: float = 0.004,
    d_pm_um: float = 45.0,
    d_pmax_um: float = 220.0,
    non_floatable_val_pct: float = 5.0,
    non_floatable_gangue_pct: float = 40.0,
    feed_valuable_grade_pct: float = 4.0,
    rho_valuable_kg_m3: float = 4200.0,
    rho_gangue_kg_m3: float = 2650.0,
) -> dict[str, Any]:
    """Simulate a continuous well-mixed flotation cell using King's Sec. 9.8 kinetic model."""
    cell_volume_m3 = validate_finite_positive("cell_volume_m3", cell_volume_m3)
    pulp_volume_frac = validate_finite_positive("pulp_volume_frac", pulp_volume_frac)
    air_flow_m3_min = validate_finite_positive("air_flow_m3_min", air_flow_m3_min)
    bubble_diameter_mm = validate_finite_positive("bubble_diameter_mm", bubble_diameter_mm)
    bubble_res_time_s = validate_finite_positive("bubble_res_time_s", bubble_res_time_s)
    froth_transmission = validate_finite_positive("froth_transmission", froth_transmission)
    feed_solids_tph = validate_finite_positive("feed_solids_tph", feed_solids_tph)
    k_valuable_mm_s = validate_finite_positive("k_valuable_mm_s", k_valuable_mm_s, allow_zero=True)
    k_gangue_mm_s = validate_finite_positive("k_gangue_mm_s", k_gangue_mm_s, allow_zero=True)
    d_pm_um = validate_finite_positive("d_pm_um", d_pm_um)
    d_pmax_um = validate_finite_positive("d_pmax_um", d_pmax_um)
    rho_valuable_kg_m3 = validate_finite_positive("rho_valuable_kg_m3", rho_valuable_kg_m3)
    rho_gangue_kg_m3 = validate_finite_positive("rho_gangue_kg_m3", rho_gangue_kg_m3)

    if not (0.20 <= pulp_volume_frac <= 0.98):
        raise ValueError("pulp_volume_frac must be in [0.20, 0.98].")
    if not (0.01 <= froth_transmission <= 1.0):
        raise ValueError("froth_transmission (gamma) must be in [0.01, 1.0].")
    if not (3.0 <= conc_solids_pct <= 70.0):
        raise ValueError("conc_solids_pct (s^C) must be in [3, 70]%.")
    if not (5.0 <= feed_solids_pct <= 65.0):
        raise ValueError("feed_solids_pct (s^F) must be in [5, 65]%.")
    if d_pmax_um <= d_pm_um:
        raise ValueError("d_pmax_um must exceed d_pm_um.")
    if not (0.0 <= non_floatable_val_pct < 100.0) or not (0.0 <= non_floatable_gangue_pct <= 100.0):
        raise ValueError("Non-floatable percentages must be in [0, 100)%.")
    if not (0.1 <= feed_valuable_grade_pct <= 90.0):
        raise ValueError("feed_valuable_grade_pct must be in [0.1, 90]%.")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "cell_volume_m3", cell_volume_m3, 0.5, 300.0, "m3")
    check_range_warning(warnings, "bubble_diameter_mm", bubble_diameter_mm, 0.4, 4.0, "mm")
    check_range_warning(warnings, "froth_transmission", froth_transmission, 0.1, 1.0, "")
    check_range_warning(warnings, "feed_solids_pct", feed_solids_pct, 15.0, 50.0, "%")

    # Size classes (um) matching typical milled flotation feed (5 to 300 um)
    sizes_um = np.array([6.0, 12.0, 22.0, 38.0, 60.0, 95.0, 145.0, 210.0, 280.0], dtype=float)
    w_size = normalize_weights([0.07, 0.11, 0.15, 0.19, 0.18, 0.14, 0.09, 0.05, 0.02])

    phi_vec = phi_size_factor(sizes_um, d_pm_um, d_pmax_um)

    # Convert rate constants from mm/s to m/s
    k_val = k_valuable_mm_s * 1e-3
    k_gan = k_gangue_mm_s * 1e-3

    # Species classes: (mineral j in {0=valuable, 1=gangue}, rate class r in {0=floatable, 1=non-floatable})
    g_val = feed_valuable_grade_pct / 100.0
    nf_val = non_floatable_val_pct / 100.0
    nf_gan = non_floatable_gangue_pct / 100.0

    # Feed mass fractions f_mat[i, s] across size i and species s=(val_float, val_nonfloat, gan_float, gan_nonfloat)
    species_fracs = np.array([
        g_val * (1.0 - nf_val),
        g_val * nf_val,
        (1.0 - g_val) * (1.0 - nf_gan),
        (1.0 - g_val) * nf_gan,
    ])
    species_k = np.array([k_val, 0.0, k_gan, 0.0])
    species_rho = np.array([rho_valuable_kg_m3, rho_valuable_kg_m3, rho_gangue_kg_m3, rho_gangue_kg_m3])

    w_f_kg_s = feed_solids_tph / 3.6
    s_f = feed_solids_pct / 100.0
    s_c = conc_solids_pct / 100.0
    q_w_f = w_f_kg_s * (1.0 - s_f) / (WATER_DENSITY * s_f)  # m3/s feed water

    f_mat = np.outer(w_size, species_fracs)  # sums to 1.0
    wf_mat = w_f_kg_s * f_mat

    v_p = cell_volume_m3 * pulp_volume_frac
    q_a_m3_s = air_flow_m3_min / 60.0
    g_v = q_a_m3_s / cell_volume_m3
    d_b_m = bubble_diameter_mm * 1e-3
    s_v = (6.0 * g_v * bubble_res_time_s) / d_b_m  # m^-1 initial bubble surface area per cell volume

    # Iterative solution of Eq. (9.118), (9.123), (9.124), (9.125), (9.130)-(9.131)
    wt_mat = wf_mat.copy() * 0.85
    theta_t = v_p / max(w_f_kg_s / 2800.0 + q_w_f, 1e-6)
    s_av = s_v
    converged = False
    iters = 0

    for it in range(1, 150):
        iters = it
        w_t = float(np.sum(wt_mat))
        w_c = max(0.0, w_f_kg_s - w_t)
        p_t_mat = wt_mat / max(w_t, 1e-12)

        # Eq. (9.116)-(9.118): Pogorely average available bubble surface area
        k_bar = float(np.sum(p_t_mat * (phi_vec[:, None] * species_k[None, :])))
        m_solids = w_t * theta_t
        x_pog = (m_solids * bubble_res_time_s * k_bar) / cell_volume_m3
        if x_pog < 1e-7:
            s_av = s_v * (1.0 - 0.5 * x_pog)
        else:
            s_av = s_v * (1.0 - math.exp(-x_pog)) / x_pog

        # Eq. (9.125): continuous cell balance
        rate_mat = froth_transmission * (phi_vec[:, None] * species_k[None, :]) * s_av * theta_t
        wt_new = wf_mat / (1.0 + rate_mat)

        wc_new = max(0.0, w_f_kg_s - float(np.sum(wt_new)))
        # Water balance Eq. (9.129)-(9.131)
        q_w_c = ((1.0 - s_c) / (WATER_DENSITY * s_c)) * wc_new
        if q_w_c > q_w_f:
            q_w_c = q_w_f
        q_w_t = q_w_f - q_w_c

        # Eq. (9.124) & (9.123): tailings slurry volumetric flow & residence time
        q_s_t = float(np.sum(np.sum(wt_new, axis=0) / species_rho))
        q_t = max(q_s_t + q_w_t, 1e-9)
        theta_new = v_p / q_t

        err = max(
            float(np.max(np.abs(wt_new - wt_mat))) / max(w_f_kg_s, 1e-9),
            abs(theta_new - theta_t) / max(theta_t, 1e-9),
        )
        wt_mat = 0.65 * wt_new + 0.35 * wt_mat
        theta_t = 0.65 * theta_new + 0.35 * theta_t
        if err < 1e-7:
            converged = True
            break

    # Final consistent stream values from Eq. (9.125)
    rate_mat = froth_transmission * (phi_vec[:, None] * species_k[None, :]) * s_av * theta_t
    wt_mat = wf_mat / (1.0 + rate_mat)
    wc_mat = wf_mat - wt_mat

    w_t = float(np.sum(wt_mat))
    w_c = float(np.sum(wc_mat))

    q_w_c_req = ((1.0 - s_c) / (WATER_DENSITY * s_c)) * w_c
    if q_w_c_req > q_w_f:
        warnings.append(
            build_warning(
                "conc_solids_pct",
                "Concentrate water demand exceeds feed water flowrate (wash water would be required); Q_w^C clamped to Q_w^F.",
            )
        )
        q_w_c = q_w_f
    else:
        q_w_c = q_w_c_req
    q_w_t = q_w_f - q_w_c

    # Recoveries and grades
    wf_val = float(np.sum(wf_mat[:, :2]))
    wc_val = float(np.sum(wc_mat[:, :2]))
    wt_val = float(np.sum(wt_mat[:, :2]))
    wf_gan = float(np.sum(wf_mat[:, 2:]))
    wc_gan = float(np.sum(wc_mat[:, 2:]))

    val_recovery = wc_val / max(wf_val, 1e-12)
    gan_recovery = wc_gan / max(wf_gan, 1e-12)
    mass_pull = w_c / max(w_f_kg_s, 1e-12)
    conc_grade = wc_val / max(w_c, 1e-12) if w_c > 1e-12 else 0.0
    tail_grade = wt_val / max(w_t, 1e-12) if w_t > 1e-12 else 0.0
    enrichment_ratio = conc_grade / max(g_val, 1e-12)
    water_rec_conc = q_w_c / max(q_w_f, 1e-12)

    # Size-by-size recovery curves (valuable & gangue)
    size_val_rec = np.sum(wc_mat[:, :2], axis=1) / np.maximum(np.sum(wf_mat[:, :2], axis=1), 1e-12)
    size_gan_rec = np.sum(wc_mat[:, 2:], axis=1) / np.maximum(np.sum(wf_mat[:, 2:], axis=1), 1e-12)

    # Batch kinetic curve Eq. (9.114) & (9.127) over 0..16 min
    t_min_grid = np.linspace(0.0, 16.0, 33)
    t_sec_grid = t_min_grid * 60.0
    batch_val_rec = []
    batch_gan_rec = []
    for t_s in t_sec_grid:
        # Integrated over size classes with R_inf = 1 - non_floatable
        r_v_i = (1.0 - nf_val) * (1.0 - np.exp(-froth_transmission * k_val * s_av * phi_vec * t_s))
        r_g_i = (1.0 - nf_gan) * (1.0 - np.exp(-froth_transmission * k_gan * s_av * phi_vec * t_s))
        batch_val_rec.append(round(float(np.sum(w_size * r_v_i)) * 100.0, 2))
        batch_gan_rec.append(round(float(np.sum(w_size * r_g_i)) * 100.0, 2))

    # Grade-recovery trade-off curve by sweeping froth transmission / residence time factor
    res_mults = np.geomspace(0.15, 4.0, 20)
    tradeoff_rec = []
    tradeoff_grade = []
    for rmul in res_mults:
        wt_m = wf_mat / (1.0 + rate_mat * rmul)
        wc_m = wf_mat - wt_m
        rv_m = float(np.sum(wc_m[:, :2])) / max(wf_val, 1e-12)
        cg_m = float(np.sum(wc_m[:, :2])) / max(float(np.sum(wc_m)), 1e-12)
        tradeoff_rec.append(round(rv_m * 100.0, 2))
        tradeoff_grade.append(round(cg_m * 100.0, 2))

    solids_bal_err = abs((w_c + w_t) - w_f_kg_s) / max(w_f_kg_s, 1e-12) * 100.0
    water_bal_err = abs((q_w_c + q_w_t) - q_w_f) / max(q_w_f, 1e-12) * 100.0

    table_rows = [
        {
            "size_um": float(sizes_um[i]),
            "feed_mass_pct": round(float(w_size[i]) * 100.0, 2),
            "phi_factor": round(float(phi_vec[i]), 4),
            "valuable_recovery_pct": round(float(size_val_rec[i]) * 100.0, 2),
            "gangue_recovery_pct": round(float(size_gan_rec[i]) * 100.0, 2),
            "conc_tph": round(float(np.sum(wc_mat[i, :])) * 3.6, 3),
            "tail_tph": round(float(np.sum(wt_mat[i, :])) * 3.6, 3),
        }
        for i in range(len(sizes_um))
    ]

    return {
        "machine": "flotation",
        "metrics": {
            "valuable_recovery_pct": round(val_recovery * 100.0, 2),
            "gangue_recovery_pct": round(gan_recovery * 100.0, 2),
            "mass_pull_pct": round(mass_pull * 100.0, 2),
            "conc_grade_pct": round(conc_grade * 100.0, 2),
            "tail_grade_pct": round(tail_grade * 100.0, 2),
            "enrichment_ratio": round(enrichment_ratio, 2),
            "conc_solids_tph": round(w_c * 3.6, 2),
            "tail_solids_tph": round(w_t * 3.6, 2),
            "residence_time_min": round(theta_t / 60.0, 2),
            "bubble_surface_s_av_m1": round(s_av, 1),
            "water_recovery_conc_pct": round(water_rec_conc * 100.0, 2),
            "solver_iterations": iters,
            "mass_balance_error_pct": round(max(solids_bal_err, water_bal_err), 6),
        },
        "series": {
            "sizes_um": [float(x) for x in sizes_um],
            "phi_factor": [round(float(x), 4) for x in phi_vec],
            "size_valuable_rec_pct": [round(float(x) * 100.0, 2) for x in size_val_rec],
            "size_gangue_rec_pct": [round(float(x) * 100.0, 2) for x in size_gan_rec],
            "t_min_grid": [round(float(x), 2) for x in t_min_grid],
            "batch_val_rec_pct": batch_val_rec,
            "batch_gan_rec_pct": batch_gan_rec,
            "tradeoff_rec_pct": tradeoff_rec,
            "tradeoff_grade_pct": tradeoff_grade,
        },
        "table": table_rows,
        "warnings": warnings,
    }
