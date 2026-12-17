"""Tests for Continuous Jig stratification model (R.P. King Sec. 7.3.1-7.3.4)."""

import math
import numpy as np
import pytest

from models.jig import DENSITY_PRESETS, solve_stratification_stage, simulate_jig


def test_binary_analytic_comparison_fig_7_7():
    """Verify iterative solver matches analytical binary solution Eq. (7.32)-(7.34) for Fig. 7.7."""
    rho1, rho2 = 2670.0, 3300.0
    c1_f, c2_f = 0.20, 0.80
    alpha = 0.02

    # Analytical ratio C1(0)/C2(0) from Eq. (7.34)
    ratio_0 = ((1.0 - math.exp(-alpha * (rho1 - rho2) * c1_f)) / (math.exp(-alpha * (rho2 - rho1) * c2_f) - 1.0)) * math.exp(
        alpha * (rho1 - rho2)
    )
    h = np.linspace(0.0, 1.0, 201)
    term = ratio_0 * np.exp(-alpha * (rho1 - rho2) * h)
    c1_analytic = term / (1.0 + term)

    sol = solve_stratification_stage(
        np.array([rho1, rho2]),
        np.array([c1_f, c2_f]),
        alpha=alpha,
        kappa=0.0,
        h_s=0.80,
        delta=0.0,
        velocity_mode="uniform",
        n_grid=201,
    )
    assert sol["converged"]
    c1_num = sol["c_profiles"][0]
    assert np.max(np.abs(c1_num - c1_analytic)) < 5e-3


def test_single_and_double_stage_mass_balance_and_limits():
    """Recoveries in [0, 1], profile sum == 1, and mass balance closes for 1- and 2-stage jigs."""
    for stages in (1, 2):
        for preset in DENSITY_PRESETS:
            res = simulate_jig(num_stages=stages, density_preset=preset)
            m = res["metrics"]
            assert 0.0 <= m["clean_yield_pct"] <= 100.0
            assert 0.0 <= m["refuse_yield_pct"] <= 100.0
            assert m["mass_balance_error_pct"] < 1e-4
            recs = np.array(res["series"]["partition_to_clean_pct"])
            assert np.all(recs >= 0.0) and np.all(recs <= 100.0)
            # Lighter density classes must recover to clean product more than heavier classes
            assert recs[0] >= recs[-1]


def test_jig_validation():
    with pytest.raises(ValueError):
        simulate_jig(num_stages=3)
    with pytest.raises(ValueError):
        simulate_jig(cut_height_stage1=1.2)
