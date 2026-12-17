"""Dry Drum Magnetic Separator Hopstock Model (R.P. King, 2nd ed., Sec. 8.5.1-8.5.2, PDF pp. 284-288)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from models.common import build_warning, check_range_warning, normalize_weights, validate_finite_positive

MU_0 = 4.0 * math.pi * 1e-7  # H/m
GRAVITY = 9.81

# Ore presets with liberation grade classes (mass fraction of magnetic mineral in particle, feed weight, density, susceptibility)
MAG_ORE_PRESETS: dict[str, dict[str, Any]] = {
    "magnetite_silica": {
        "label": "Magnetite-Silica LIMS Ore (32% head grade)",
        "rho_mag": 5180.0,
        "rho_gangue": 2650.0,
        "chi_mag": 3.5e-4,  # ferromagnetic magnetite effective mass susceptibility [m3/kg]
        "chi_gangue": 6.19e-9,  # Quartz Table 8.2
        "grade_classes": [0.0, 0.10, 0.25, 0.45, 0.65, 0.85, 1.00],
        "feed_weights": [0.46, 0.09, 0.07, 0.06, 0.06, 0.08, 0.18],
    },
    "ilmenite_sand": {
        "label": "Ilmenite-Quartz Rare-Earth Roll (28% head grade)",
        "rho_mag": 4700.0,
        "rho_gangue": 2650.0,
        "chi_mag": 1.8e-6,  # m3/kg (~8.5e-3 volumetric kappa)
        "chi_gangue": 6.19e-9,
        "grade_classes": [0.0, 0.15, 0.35, 0.55, 0.75, 0.90, 1.00],
        "feed_weights": [0.48, 0.10, 0.08, 0.06, 0.06, 0.08, 0.14],
    },
    "siderite_calcite": {
        "label": "Siderite-Calcite High-Field Drum (30% head grade)",
        "rho_mag": 3960.0,
        "rho_gangue": 2710.0,
        "chi_mag": 1.23e-6,  # Siderite Table 8.2 (123e-8 m3/kg)
        "chi_gangue": 4.80e-9,
        "grade_classes": [0.0, 0.15, 0.35, 0.55, 0.75, 0.90, 1.00],
        "feed_weights": [0.46, 0.10, 0.08, 0.07, 0.07, 0.08, 0.14],
    },
}


def particle_magnetic_volume_per_kg(
    grade: float,
    rho_mag: float,
    rho_gangue: float,
    chi_mag: float,
    chi_gangue: float,
    demag_factor: float,
) -> tuple[float, float, float]:
    """Compute particle density, volumetric susceptibility kappa, and V_m / m_p [m3/kg] (Eq. 8.25-8.29)."""
    # Volume fraction of magnetic component from mass grade g
    vol_mag_part = grade / rho_mag
    vol_gan_part = (1.0 - grade) / rho_gangue
    v_frac_mag = vol_mag_part / (vol_mag_part + vol_gan_part)
    rho_p = 1.0 / (vol_mag_part + vol_gan_part)
    kappa_p = v_frac_mag * (rho_mag * chi_mag) + (1.0 - v_frac_mag) * (rho_gangue * chi_gangue)
    vm_over_vp = 0.5 * kappa_p / (1.0 + kappa_p * demag_factor)
    vm_per_kg = vm_over_vp / rho_p
    return rho_p, kappa_p, vm_per_kg


def simulate_drum_magnetic(
    drum_radius_m: float = 0.45,
    drum_width_m: float = 1.50,
    drum_rpm: float = 42.0,
    field_h0_ka_m: float = 80.0,
    pole_pitch_angle_deg: float = 30.0,
    tailing_splitter_deg: float = 35.0,
    middling_splitter_deg: float = 75.0,
    bed_depth_mm: float = 4.0,
    bulk_density_kg_m3: float = 2200.0,
    demag_factor: float = 0.333,
    field_spread_cv: float = 0.22,
    ore_preset: str = "magnetite_silica",
) -> dict[str, Any]:
    """Simulate a dry rotating-drum magnetic separator using Hopstock's model (Sec. 8.5)."""
    drum_radius_m = validate_finite_positive("drum_radius_m", drum_radius_m)
    drum_width_m = validate_finite_positive("drum_width_m", drum_width_m)
    drum_rpm = validate_finite_positive("drum_rpm", drum_rpm)
    field_h0_ka_m = validate_finite_positive("field_h0_ka_m", field_h0_ka_m)
    pole_pitch_angle_deg = validate_finite_positive("pole_pitch_angle_deg", pole_pitch_angle_deg)
    tailing_splitter_deg = validate_finite_positive("tailing_splitter_deg", tailing_splitter_deg, allow_zero=True)
    middling_splitter_deg = validate_finite_positive("middling_splitter_deg", middling_splitter_deg)
    bed_depth_mm = validate_finite_positive("bed_depth_mm", bed_depth_mm)
    bulk_density_kg_m3 = validate_finite_positive("bulk_density_kg_m3", bulk_density_kg_m3)
    demag_factor = validate_finite_positive("demag_factor", demag_factor, allow_zero=True)
    field_spread_cv = validate_finite_positive("field_spread_cv", field_spread_cv)

    if middling_splitter_deg <= tailing_splitter_deg:
        raise ValueError("middling_splitter_deg (phi_C) must exceed tailing_splitter_deg (phi_T).")
    if middling_splitter_deg > 90.0:
        raise ValueError("middling_splitter_deg (phi_C) must be <= 90 deg.")
    if ore_preset not in MAG_ORE_PRESETS:
        raise ValueError(f"Unknown ore_preset '{ore_preset}'.")

    warnings: list[dict[str, str]] = []
    check_range_warning(warnings, "drum_radius_m", drum_radius_m, 0.15, 1.0, "m")
    check_range_warning(warnings, "drum_rpm", drum_rpm, 10.0, 150.0, "rpm")
    check_range_warning(warnings, "field_h0_ka_m", field_h0_ka_m, 20.0, 750.0, "kA/m")
    check_range_warning(warnings, "bed_depth_mm", bed_depth_mm, 0.5, 15.0, "mm")

    preset = MAG_ORE_PRESETS[ore_preset]
    grades = np.asarray(preset["grade_classes"], dtype=float)
    w_feed = normalize_weights(preset["feed_weights"])

    h0 = field_h0_ka_m * 1000.0  # A/m
    phi_0 = math.radians(pole_pitch_angle_deg)
    sin_phi_t = math.sin(math.radians(tailing_splitter_deg))
    sin_phi_c = math.sin(math.radians(middling_splitter_deg))
    omega = drum_rpm * 2.0 * math.pi / 60.0
    bed_depth_m = bed_depth_mm / 1000.0

    # Eq. (8.42): nominal radial magnetic force density at drum surface [N/m3]
    f_m_surface = (2.0 * math.pi * MU_0 * (h0**2)) / (phi_0 * drum_radius_m)

    # Eq. (8.49): Drum capacity [kg/s -> t/h]
    capacity_kg_s = omega * drum_radius_m * bulk_density_kg_m3 * bed_depth_m * drum_width_m
    capacity_tph = capacity_kg_s * 3.6

    # Distribute effective f_m across bed depth (Eq. 8.39 decay) + serrated field variation (Eq. 8.48)
    # 11 radial bed layers x 11 lognormal field-perturbation quadrature points
    r_layers = np.linspace(0.0, bed_depth_m, 11)
    decay_factors = np.exp(-2.0 * math.pi * r_layers / (phi_0 * drum_radius_m))
    z_grid = np.linspace(-2.5, 2.5, 11)
    z_weights = np.exp(-0.5 * (z_grid**2))
    z_weights = z_weights / np.sum(z_weights)
    sigma_ln = math.sqrt(math.log(1.0 + field_spread_cv**2))
    fluct_factors = np.exp(z_grid * sigma_ln - 0.5 * (sigma_ln**2))

    # Combined f_m sample matrix (121 weighted points)
    fm_samples = f_m_surface * np.outer(decay_factors, fluct_factors).ravel()
    fm_weights = np.outer(np.full(len(r_layers), 1.0 / len(r_layers)), z_weights).ravel()

    def _evaluate_at_omega(om: float) -> tuple[float, float, float, float, float, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        y_tail_g = np.zeros(len(grades))
        y_mid_g = np.zeros(len(grades))
        y_mag_g = np.zeros(len(grades))
        nom_detach_deg = np.zeros(len(grades))
        centrifugal_accel = (om**2) * drum_radius_m / GRAVITY

        for k, g in enumerate(grades):
            _, _, vm_per_kg = particle_magnetic_volume_per_kg(
                float(g), preset["rho_mag"], preset["rho_gangue"], preset["chi_mag"], preset["chi_gangue"], demag_factor
            )
            # Eq. (8.47) nominal detachment angle at surface
            sin_nom = (vm_per_kg * f_m_surface) / GRAVITY - centrifugal_accel
            sin_nom_clamped = float(np.clip(sin_nom, -1.0, 1.0))
            nom_detach_deg[k] = math.degrees(math.asin(sin_nom_clamped))

            # Eq. (8.48) distributed detachment integration
            sin_vals = (vm_per_kg * fm_samples) / GRAVITY - centrifugal_accel
            y_tail_g[k] = float(np.sum(fm_weights[sin_vals < sin_phi_t]))
            y_mid_g[k] = float(np.sum(fm_weights[(sin_vals >= sin_phi_t) & (sin_vals < sin_phi_c)]))
            y_mag_g[k] = float(np.sum(fm_weights[sin_vals >= sin_phi_c]))

        yt = float(np.sum(w_feed * y_tail_g))
        ym = float(np.sum(w_feed * y_mid_g))
        yc = float(np.sum(w_feed * y_mag_g))
        head_grade = float(np.sum(w_feed * grades))
        mag_rec = float(np.sum(w_feed * grades * y_mag_g) / max(head_grade, 1e-12))
        conc_grade = float(np.sum(w_feed * grades * y_mag_g) / max(yc, 1e-12)) if yc > 1e-9 else 0.0
        return yt, ym, yc, mag_rec, conc_grade, nom_detach_deg, y_tail_g, y_mid_g, y_mag_g

    yt, ym, yc, mag_rec, conc_grade, nom_detach_deg, y_tail_g, y_mid_g, y_mag_g = _evaluate_at_omega(omega)

    # Critical speed Eq. (8.46) for pure magnetic mineral (g = 1.0)
    _, _, vm_pure_per_kg = particle_magnetic_volume_per_kg(
        1.0, preset["rho_mag"], preset["rho_gangue"], preset["chi_mag"], preset["chi_gangue"], demag_factor
    )
    omega_crit_pure = math.sqrt((2.0 * math.pi * vm_pure_per_kg * MU_0) / phi_0) * (h0 / drum_radius_m)
    rpm_crit_pure = omega_crit_pure * 60.0 / (2.0 * math.pi)

    if drum_rpm > rpm_crit_pure:
        warnings.append(
            build_warning(
                "drum_rpm",
                f"Drum speed ({drum_rpm:.1f} rpm) exceeds critical speed ({rpm_crit_pure:.1f} rpm) for pure magnetic mineral; centrifugal force exceeds peak magnetic adhesion.",
            )
        )

    # Sweep 1: Product split & recovery vs drum speed (10 to max(150, 1.3*rpm_crit))
    max_rpm_sweep = max(140.0, min(350.0, rpm_crit_pure * 1.4))
    rpm_grid = np.linspace(10.0, max_rpm_sweep, 28)
    sweep_mag_yield = []
    sweep_mid_yield = []
    sweep_tail_yield = []
    sweep_mag_rec = []
    for r_i in rpm_grid:
        om_i = float(r_i) * 2.0 * math.pi / 60.0
        yt_i, ym_i, yc_i, mrec_i, _, _, _, _, _ = _evaluate_at_omega(om_i)
        sweep_tail_yield.append(round(yt_i * 100.0, 2))
        sweep_mid_yield.append(round(ym_i * 100.0, 2))
        sweep_mag_yield.append(round(yc_i * 100.0, 2))
        sweep_mag_rec.append(round(mrec_i * 100.0, 2))

    # Sweep 2: Field strength decay H(r)/H0 vs distance from drum surface (Eq. 8.39)
    dist_mm = np.linspace(0.0, max(15.0, bed_depth_mm * 2.5), 30)
    h_decay_ratio = np.exp(-math.pi * (dist_mm / 1000.0) / (phi_0 * drum_radius_m))

    head_grade = float(np.sum(w_feed * grades))
    mag_tph = capacity_tph * yc
    mid_tph = capacity_tph * ym
    tail_tph = capacity_tph * yt
    mass_err = abs((mag_tph + mid_tph + tail_tph) - capacity_tph) / max(capacity_tph, 1e-9) * 100.0

    table_rows = [
        {
            "grade_pct": round(float(grades[k]) * 100.0, 1),
            "feed_mass_pct": round(float(w_feed[k]) * 100.0, 2),
            "nominal_detach_deg": round(float(nom_detach_deg[k]), 1),
            "to_magnetics_pct": round(float(y_mag_g[k]) * 100.0, 2),
            "to_middlings_pct": round(float(y_mid_g[k]) * 100.0, 2),
            "to_tailings_pct": round(float(y_tail_g[k]) * 100.0, 2),
        }
        for k in range(len(grades))
    ]

    return {
        "machine": "drum_magnetic",
        "metrics": {
            "magnetics_yield_pct": round(yc * 100.0, 2),
            "middlings_yield_pct": round(ym * 100.0, 2),
            "tailings_yield_pct": round(yt * 100.0, 2),
            "mag_mineral_recovery_pct": round(mag_rec * 100.0, 2),
            "concentrate_grade_pct": round(conc_grade * 100.0, 2),
            "head_grade_pct": round(head_grade * 100.0, 2),
            "critical_speed_rpm": round(rpm_crit_pure, 1),
            "capacity_tph": round(capacity_tph, 2),
            "magnetics_tph": round(mag_tph, 2),
            "surface_force_density_kn_m3": round(f_m_surface / 1000.0, 2),
            "mass_balance_error_pct": round(mass_err, 6),
        },
        "series": {
            "rpm_grid": [round(float(x), 1) for x in rpm_grid],
            "sweep_mag_yield_pct": sweep_mag_yield,
            "sweep_mid_yield_pct": sweep_mid_yield,
            "sweep_tail_yield_pct": sweep_tail_yield,
            "sweep_mag_recovery_pct": sweep_mag_rec,
            "dist_mm": [round(float(x), 2) for x in dist_mm],
            "field_ratio": [round(float(x), 4) for x in h_decay_ratio],
            "grade_classes_pct": [round(float(g) * 100.0, 1) for g in grades],
            "detach_angles_deg": [round(float(a), 1) for a in nom_detach_deg],
        },
        "table": table_rows,
        "warnings": warnings,
    }
