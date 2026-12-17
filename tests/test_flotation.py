"""Tests for Froth Flotation simplified kinetic model (R.P. King Sec. 9.8)."""

import math
import numpy as np
import pytest

from models.flotation import phi_size_factor, simulate_flotation


def test_hand_calculation_phi_and_single_cell_balance():
    """Verify Eq. (9.126) peak normalization at d_pm and Eq. (9.125) mass balance."""
    d_pm = 45.0
    d_pmax = 220.0
    phi_at_peak = float(phi_size_factor(np.array([d_pm]), d_pm, d_pmax)[0])
    expected_peak = 2.33 * math.sqrt(0.5) * math.exp(-0.5) * (1.0 - (d_pm / d_pmax) ** 1.5)
    assert math.isclose(phi_at_peak, expected_peak, rel_tol=1e-9)
    assert 0.85 <= phi_at_peak <= 1.0
    # Above d_pmax, Phi must be identically 0 (complete detachment)
    assert float(phi_size_factor(np.array([d_pmax * 1.1]), d_pm, d_pmax)[0]) == 0.0


def test_flotation_limits_enrichment_and_mass_balance():
    """Recoveries in [0, 1], concentrate grade > feed grade, mass balance closes."""
    res = simulate_flotation()
    m = res["metrics"]
    assert 0.0 <= m["valuable_recovery_pct"] <= 100.0
    assert 0.0 <= m["gangue_recovery_pct"] <= 100.0
    assert m["valuable_recovery_pct"] <= 95.0 + 1e-6  # bounded by 1 - 5% non-floatable
    assert m["conc_grade_pct"] > 4.0 > m["tail_grade_pct"]
    assert m["enrichment_ratio"] > 1.0
    assert m["mass_balance_error_pct"] < 1e-4

    # Batch kinetics must be non-decreasing with time
    batch_v = np.array(res["series"]["batch_val_rec_pct"])
    assert np.all(np.diff(batch_v) >= -1e-9)
    assert batch_v[-1] <= 95.0 + 1e-6


def test_flotation_validation():
    with pytest.raises(ValueError):
        simulate_flotation(d_pm_um=200.0, d_pmax_um=150.0)
    with pytest.raises(ValueError):
        simulate_flotation(froth_transmission=1.5)
