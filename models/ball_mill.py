"""Ball Mill power draw model (R.P. King, 2nd ed., Sec. 5.7.2-5.7.3, PDF pp. 198-205)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import build_warning, check_range_warning, validate_finite_positive

GRAVITY_M_S2 = 9.81
WATER_DENSITY_KG_M3 = 1000.0

DISCHARGE_CONSTANTS: dict[str, dict[str, Any]] = {
    "overflow": {"label": "Overflow ball mill (K = 7.98)", "k": 7.98},
    "grate": {"label": "Grate-discharge ball mill (K = 9.10)", "k": 9.10},
    "sag_overflow": {"label": "Overflow SAG/AG mill (K = 9.32)", "k": 9.32},
}


def critical_speed_rpm(diameter_m: float) -> tuple[float, float]:
    """Compute critical rotation speed in rev/s and rev/min (Eq. 5.60-5.61)."""
    n_c_rps = math.sqrt(2.0 * GRAVITY_M_S2 / diameter_m) / (2.0 * math.pi)
    n_c_rpm = n_c_rps * 60.0
    return n_c_rps, n_c_rpm


def mill_volume_m3(diameter_m: float, belly_length_m: float, centerline_length_m: float, trunnion_diameter_m: float) -> float:
    """Compute total inside-liner volume V_m including conical ends (Eq. 5.69)."""
    if centerline_length_m <= belly_length_m:
        return 0.25 * math.pi * (diameter_m**2) * belly_length_m
    ratio = trunnion_diameter_m / diameter_m
    cone_factor = (1.0 - ratio**3) / (1.0 - ratio)
    return 0.25 * math.pi * (diameter_m**2) * belly_length_m * (
        1.0 + (2.0 * (centerline_length_m - belly_length_m) / belly_length_m) * cone_factor
    )


def charge_density_kg_m3(
    j_t: float,
    j_b: float,
    voidage: float,
    void_slurry_fill: float,
    slurry_solids_vol_frac: float,
    ball_density_kg_m3: float,
    ore_density_kg_m3: float,
) -> float:
    """Compute bulk operating charge density rho_c from Eq. (5.70)-(5.71)."""
    # Divide out V_m since V_B, V_Med, V_S are all linear in V_m
    v_b_rel = j_b * (1.0 - voidage)
    v_med_rel = (j_t - j_b) * (1.0 - voidage)
    v_s_rel = j_t * void_slurry_fill * voidage
    numerator = (
        v_b_rel * ball_density_kg_m3
        + v_med_rel * ore_density_kg_m3
        + v_s_rel * (1.0 - slurry_solids_vol_frac) * WATER_DENSITY_KG_M3
        + v_s_rel * slurry_solids_vol_frac * ore_density_kg_m3
    )
    return numerator / j_t


def effective_length_m(
    belly_length_m: float,
    centerline_length_m: float,
    diameter_m: float,
    trunnion_diameter_m: float,
    j_t: float,
    method: str = "morrell",
) -> float:
    """Compute effective length L_e via Morrell Eq. (5.73) or Austin Eq. (5.72)."""
    l_d = max(0.0, 0.5 * (centerline_length_m - belly_length_m))
    if l_d == 0.0:
        return belly_length_m
    if method == "austin" or j_t >= 0.495:
        return belly_length_m * (1.0 + 2.28 * j_t * (1.0 - j_t) * (l_d / belly_length_m))
    # Morrell Eq. (5.73)
    term_cone = l_d / (belly_length_m * (1.0 - trunnion_diameter_m / diameter_m))
    x = 0.625 / (0.5 - j_t)
    f_3 = (0.092 / (j_t * (1.0 - 1.03 * j_t))) * term_cone * ((x**0.1) - (x**4))
    return belly_length_m * max(1.0, 1.0 + f_3)


def morrell_alpha_delta(j_t: float, phi_c: float) -> tuple[float, float, float, float]:
    """Compute omega, alpha (Eq. 5.74) and phi_max, delta (Eq. 5.75)."""
    omega = 2.0 * (2.986 * phi_c - 2.213 * (phi_c**2) - 0.4927)
    if omega <= 1e-6 or j_t >= omega:
        alpha = 0.0
    else:
        alpha = (j_t * (omega - j_t)) / (omega**2)
    phi_max = 0.954 - 0.135 * j_t
    delta = phi_c * (1.0 - (1.0 - phi_max) * math.exp(-19.42 * (phi_max - phi_c)))
    delta = max(0.0, delta)
    return omega, alpha, phi_max, delta


def simulate_ball_mill(
    diameter_m: float = 3.51,
    belly_length_m: float = 4.11,
    centerline_length_m: float = 4.11,
    trunnion_diameter_m: float = 0.90,
    discharge_type: str = "overflow",
    fraction_critical_speed: float = 0.72,
    total_charge_filling: float = 0.35,
    ball_filling: float = 0.35,
    voidage: float = 0.40,
    void_slurry_fill: float = 1.00,
    slurry_solids_vol_frac: float = 0.45,
    ball_density_kg_m3: float = 7800.0,
    ore_density_kg_m3: float = 2700.0,
    effective_length_model: str = "morrell",
) -> dict[str, Any]:
    """Simulate ball mill critical speed, charge density, and Morrell power draw."""
    diameter_m = validate_finite_positive("diameter_m", diameter_m)
    belly_length_m = validate_finite_positive("belly_length_m", belly_length_m)
    centerline_length_m = validate_finite_positive("centerline_length_m", centerline_length_m)
    trunnion_diameter_m = validate_finite_positive("trunnion_diameter_m", trunnion_diameter_m)
    fraction_critical_speed = validate_finite_positive("fraction_critical_speed", fraction_critical_speed)
    total_charge_filling = validate_finite_positive("total_charge_filling", total_charge_filling)
    ball_filling = validate_finite_positive("ball_filling", ball_filling, allow_zero=True)
    voidage = validate_finite_positive("voidage", voidage)
    void_slurry_fill = validate_finite_positive("void_slurry_fill", void_slurry_fill, allow_zero=True)
    slurry_solids_vol_frac = validate_finite_positive("slurry_solids_vol_frac", slurry_solids_vol_frac, allow_zero=True)
    ball_density_kg_m3 = validate_finite_positive("ball_density_kg_m3", ball_density_kg_m3)
    ore_density_kg_m3 = validate_finite_positive("ore_density_kg_m3", ore_density_kg_m3)

    if centerline_length_m < belly_length_m:
        raise ValueError("centerline_length_m (L_c) must be >= belly_length_m (L).")
    if trunnion_diameter_m >= diameter_m:
        raise ValueError("trunnion_diameter_m (D_t) must be < diameter_m (D_m).")
    if ball_filling > total_charge_filling + 1e-9:
        raise ValueError("ball_filling (J_b) cannot exceed total_charge_filling (J_t).")
    if voidage >= 0.8:
        raise ValueError("voidage (E) must be < 0.8.")
    if slurry_solids_vol_frac > 0.85:
        raise ValueError("slurry_solids_vol_frac (phi_v) must be <= 0.85.")
    if discharge_type not in DISCHARGE_CONSTANTS:
        raise ValueError(f"Unknown discharge_type '{discharge_type}'.")
    if effective_length_model not in {"morrell", "austin"}:
        raise ValueError("effective_length_model must be 'morrell' or 'austin'.")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "diameter_m", diameter_m, 0.5, 12.0, "m")
    check_range_warning(warnings, "fraction_critical_speed", fraction_critical_speed, 0.65, 0.82, "", "typical operating range 65%-82%, Sec. 5.7.2")
    check_range_warning(warnings, "total_charge_filling", total_charge_filling, 0.15, 0.48, "", "Morrell Eq. 5.73 requires J_t < 0.50")
    check_range_warning(warnings, "voidage", voidage, 0.30, 0.50, "")
    check_range_warning(warnings, "void_slurry_fill", void_slurry_fill, 0.0, 1.15, "")
    check_range_warning(warnings, "slurry_solids_vol_frac", slurry_solids_vol_frac, 0.20, 0.65, "")

    if effective_length_model == "morrell" and centerline_length_m > belly_length_m and total_charge_filling >= 0.495:
        warnings.append(
            build_warning(
                "total_charge_filling",
                "J_t >= 0.495 approaches the Morrell Eq. (5.73) singularity at 0.5; falling back to Austin Eq. (5.72) for L_e.",
            )
        )

    k_const = float(DISCHARGE_CONSTANTS[discharge_type]["k"])
    l_d = 0.5 * (centerline_length_m - belly_length_m)
    n_c_rps, n_c_rpm = critical_speed_rpm(diameter_m)
    n_op_rpm = fraction_critical_speed * n_c_rpm

    v_m = mill_volume_m3(diameter_m, belly_length_m, centerline_length_m, trunnion_diameter_m)
    rho_c = charge_density_kg_m3(
        total_charge_filling,
        ball_filling,
        voidage,
        void_slurry_fill,
        slurry_solids_vol_frac,
        ball_density_kg_m3,
        ore_density_kg_m3,
    )
    l_e = effective_length_m(
        belly_length_m,
        centerline_length_m,
        diameter_m,
        trunnion_diameter_m,
        total_charge_filling,
        effective_length_model,
    )
    omega, alpha, phi_max, delta = morrell_alpha_delta(total_charge_filling, fraction_critical_speed)

    # Eq. (5.67) returns Watts; convert to kW
    net_power_kw = (k_const * (diameter_m**2.5) * l_e * rho_c * alpha * delta) / 1000.0
    # Eq. (5.68) returns kW
    no_load_kw = 1.68 * (diameter_m**2.05) * ((fraction_critical_speed * (0.667 * l_d + belly_length_m)) ** 0.82)
    gross_power_kw = no_load_kw + net_power_kw

    # Charge component masses (tonnes) for mass-balance / inventory display
    v_b = ball_filling * (1.0 - voidage) * v_m
    v_med = (total_charge_filling - ball_filling) * (1.0 - voidage) * v_m
    v_s = total_charge_filling * void_slurry_fill * voidage * v_m
    ball_mass_t = v_b * ball_density_kg_m3 / 1000.0
    ore_media_mass_t = v_med * ore_density_kg_m3 / 1000.0
    slurry_solids_mass_t = v_s * slurry_solids_vol_frac * ore_density_kg_m3 / 1000.0
    water_mass_t = v_s * (1.0 - slurry_solids_vol_frac) * WATER_DENSITY_KG_M3 / 1000.0
    total_charge_mass_t = ball_mass_t + ore_media_mass_t + slurry_solids_mass_t + water_mass_t
    charge_mass_check_t = total_charge_filling * v_m * rho_c / 1000.0

    # Sweep 1: Power vs fraction of critical speed (0.45 -> 1.00, cf. Fig. 5.23)
    speed_grid = np.linspace(0.45, 1.00, 34)
    speed_net_kw = []
    speed_noload_kw = []
    speed_gross_kw = []
    speed_dimless = []
    for phi in speed_grid:
        _, a_i, _, d_i = morrell_alpha_delta(total_charge_filling, float(phi))
        p_net_i = (k_const * (diameter_m**2.5) * l_e * rho_c * a_i * d_i) / 1000.0
        p_nl_i = 1.68 * (diameter_m**2.05) * ((float(phi) * (0.667 * l_d + belly_length_m)) ** 0.82)
        speed_net_kw.append(round(p_net_i, 2))
        speed_noload_kw.append(round(p_nl_i, 2))
        speed_gross_kw.append(round(p_net_i + p_nl_i, 2))
        speed_dimless.append(round(a_i * d_i, 5))

    # Sweep 2: Power vs total charge filling J_t (0.10 -> 0.49)
    fill_grid = np.linspace(0.10, 0.49, 28)
    fill_net_kw = []
    fill_gross_kw = []
    for jt_i in fill_grid:
        jb_i = min(ball_filling, float(jt_i))
        rho_i = charge_density_kg_m3(
            float(jt_i), jb_i, voidage, void_slurry_fill, slurry_solids_vol_frac, ball_density_kg_m3, ore_density_kg_m3
        )
        le_i = effective_length_m(belly_length_m, centerline_length_m, diameter_m, trunnion_diameter_m, float(jt_i), effective_length_model)
        _, a_i, _, d_i = morrell_alpha_delta(float(jt_i), fraction_critical_speed)
        p_net_i = (k_const * (diameter_m**2.5) * le_i * rho_i * a_i * d_i) / 1000.0
        fill_net_kw.append(round(p_net_i, 2))
        fill_gross_kw.append(round(p_net_i + no_load_kw, 2))

    # Table rows across speed sweep
    table_rows = [
        {
            "phi_critical": round(float(phi), 3),
            "speed_rpm": round(float(phi) * n_c_rpm, 2),
            "net_power_kw": speed_net_kw[idx],
            "no_load_kw": speed_noload_kw[idx],
            "gross_power_kw": speed_gross_kw[idx],
            "alpha_delta": speed_dimless[idx],
        }
        for idx, phi in enumerate(speed_grid)
    ]

    return {
        "machine": "ball_mill",
        "metrics": {
            "gross_power_kw": round(gross_power_kw, 2),
            "net_power_kw": round(net_power_kw, 2),
            "no_load_power_kw": round(no_load_kw, 2),
            "critical_speed_rpm": round(n_c_rpm, 2),
            "operating_speed_rpm": round(n_op_rpm, 2),
            "mill_volume_m3": round(v_m, 2),
            "effective_length_m": round(l_e, 3),
            "charge_density_kg_m3": round(rho_c, 1),
            "total_charge_mass_t": round(total_charge_mass_t, 2),
            "ball_mass_t": round(ball_mass_t, 2),
            "alpha_factor": round(alpha, 4),
            "delta_factor": round(delta, 4),
            "specific_power_kw_m3": round(gross_power_kw / v_m, 2),
            "mass_balance_error_pct": round(abs(total_charge_mass_t - charge_mass_check_t) / max(1e-9, charge_mass_check_t) * 100.0, 6),
        },
        "series": {
            "speed_sweep_phi": [round(float(x), 4) for x in speed_grid],
            "speed_net_kw": speed_net_kw,
            "speed_noload_kw": speed_noload_kw,
            "speed_gross_kw": speed_gross_kw,
            "speed_alpha_delta": speed_dimless,
            "fill_sweep_jt": [round(float(x), 4) for x in fill_grid],
            "fill_net_kw": fill_net_kw,
            "fill_gross_kw": fill_gross_kw,
        },
        "table": table_rows,
        "warnings": warnings,
    }
