"""Tests for Dry Drum Magnetic Separator Hopstock model (R.P. King Sec. 8.5)."""

import math
import numpy as np
import pytest

from models.drum_magnetic import (
    MAG_ORE_PRESETS,
    MU_0,
    particle_magnetic_volume_per_kg,
    simulate_drum_magnetic,
)


def test_hand_calculation_hopstock_equations_8_42_8_46_8_49():
    """Verify surface force density (Eq. 8.42), critical speed (Eq. 8.46), and capacity (Eq. 8.49)."""
    R = 0.45
    W = 1.50
    rpm = 45.0
    h0 = 120_000.0
    phi0_deg = 30.0
    phi0 = math.radians(phi0_deg)
    b_m = 0.004
    rho_b = 2200.0

    expected_fm = 2.0 * math.pi * MU_0 * (h0**2) / (phi0 * R)
    omega = rpm * 2.0 * math.pi / 60.0
    expected_cap_tph = omega * R * rho_b * b_m * W * 3.6

    res = simulate_drum_magnetic(
        drum_radius_m=R,
        drum_width_m=W,
        drum_rpm=rpm,
        field_h0_ka_m=120.0,
        pole_pitch_angle_deg=phi0_deg,
        bed_depth_mm=4.0,
        bulk_density_kg_m3=rho_b,
        ore_preset="ilmenite_sand",
    )
    assert math.isclose(res["metrics"]["surface_force_density_kn_m3"], expected_fm / 1000.0, rel_tol=1e-3)
    assert math.isclose(res["metrics"]["capacity_tph"], expected_cap_tph, rel_tol=1e-3)

    # Check critical speed Eq. 8.46 for pure ilmenite
    preset = MAG_ORE_PRESETS["ilmenite_sand"]
    _, _, vm_per_kg = particle_magnetic_volume_per_kg(
        1.0, preset["rho_mag"], preset["rho_gangue"], preset["chi_mag"], preset["chi_gangue"], 0.333
    )
    expected_rpm_crit = math.sqrt((2.0 * math.pi * vm_per_kg * MU_0) / phi0) * (h0 / R) * 60.0 / (2.0 * math.pi)
    assert math.isclose(res["metrics"]["critical_speed_rpm"], expected_rpm_crit, rel_tol=1e-2)


def test_yields_sum_to_100_and_field_monotonic():
    """Magnetics + Middlings + Tailings == 100%; higher field increases magnetic recovery."""
    for preset in MAG_ORE_PRESETS:
        res = simulate_drum_magnetic(ore_preset=preset)
        m = res["metrics"]
        total_y = m["magnetics_yield_pct"] + m["middlings_yield_pct"] + m["tailings_yield_pct"]
        assert math.isclose(total_y, 100.0, abs_tol=0.05)
        assert 0.0 <= m["mag_mineral_recovery_pct"] <= 100.0
        assert m["mass_balance_error_pct"] < 1e-4

    # Default magnetite LIMS must achieve meaningful separation (> 40% recovery)
    default_res = simulate_drum_magnetic()
    assert default_res["metrics"]["mag_mineral_recovery_pct"] > 40.0

    low_h = simulate_drum_magnetic(field_h0_ka_m=45.0)
    high_h = simulate_drum_magnetic(field_h0_ka_m=150.0)
    assert high_h["metrics"]["mag_mineral_recovery_pct"] >= low_h["metrics"]["mag_mineral_recovery_pct"]


def test_drum_magnetic_validation():
    with pytest.raises(ValueError):
        simulate_drum_magnetic(tailing_splitter_deg=60.0, middling_splitter_deg=50.0)
    with pytest.raises(ValueError):
        simulate_drum_magnetic(drum_rpm=-10.0)
