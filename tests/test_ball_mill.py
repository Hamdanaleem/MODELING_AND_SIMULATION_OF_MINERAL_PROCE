"""Tests for Ball Mill power draw model (R.P. King Sec. 5.7.2-5.7.3)."""

import math
import numpy as np
import pytest

from models.ball_mill import (
    charge_density_kg_m3,
    critical_speed_rpm,
    morrell_alpha_delta,
    simulate_ball_mill,
)


def test_hand_calculation_critical_speed_and_morrell_factors():
    """Verify Eq. 5.61, 5.71, 5.74, 5.75 against Fig. 5.23 & hand calculation."""
    d_m = 4.0
    n_c_rps, n_c_rpm = critical_speed_rpm(d_m)
    assert math.isclose(n_c_rps, 0.705 / math.sqrt(d_m), rel_tol=1e-3)
    assert math.isclose(n_c_rpm, 42.3 / math.sqrt(d_m), rel_tol=1e-3)

    # Check Fig. 5.23 point: J_t = 0.40, phi_c = 0.75 -> alpha * delta ~ 0.179
    omega, alpha, phi_max, delta = morrell_alpha_delta(j_t=0.40, phi_c=0.75)
    expected_omega = 2.0 * (2.986 * 0.75 - 2.213 * (0.75**2) - 0.4927)
    assert math.isclose(omega, expected_omega, rel_tol=1e-9)
    assert math.isclose(phi_max, 0.900, rel_tol=1e-9)
    assert 0.17 <= alpha * delta <= 0.19

    # Check charge density Eq. 5.71 for pure steel ball load J_t = J_b = 0.35, E = 0.4, U = 1.0, phi_v = 0.45
    rho_c = charge_density_kg_m3(0.35, 0.35, 0.40, 1.0, 0.45, 7800.0, 2700.0)
    slurry_rho = 0.55 * 1000.0 + 0.45 * 2700.0
    expected_rho_c = 0.60 * 7800.0 + 0.40 * slurry_rho
    assert math.isclose(rho_c, expected_rho_c, rel_tol=1e-9)


def test_table_10_3_reference_mill_and_limits():
    """Verify Table 10.3 ball mill (3.51 x 4.11 m, 35% charge) produces realistic ~600 kW net power."""
    res = simulate_ball_mill(
        diameter_m=3.51,
        belly_length_m=4.11,
        centerline_length_m=4.11,
        total_charge_filling=0.35,
        ball_filling=0.35,
        fraction_critical_speed=0.70,
        discharge_type="overflow",
    )
    m = res["metrics"]
    assert 500.0 <= m["net_power_kw"] <= 750.0
    assert m["gross_power_kw"] > m["net_power_kw"] > 0
    assert m["no_load_power_kw"] > 0
    assert m["mass_balance_error_pct"] < 1e-4

    # At very high speed near centrifuging (phi_c -> 1.0), net power must drop sharply (Fig. 5.23)
    res_fast = simulate_ball_mill(fraction_critical_speed=0.98)
    assert res_fast["metrics"]["net_power_kw"] < res["metrics"]["net_power_kw"]


def test_ball_mill_validation():
    with pytest.raises(ValueError):
        simulate_ball_mill(ball_filling=0.40, total_charge_filling=0.30)
    with pytest.raises(ValueError):
        simulate_ball_mill(centerline_length_m=3.0, belly_length_m=4.0)
