"""Tests for WHIMS Dobby & Finch model (R.P. King Sec. 8.6)."""

import math
import numpy as np
import pytest

from models.whims import DOBBY_REGIMES, capture_recovery_dobby, simulate_whims


def test_hand_calculation_dobby_finch_eq_8_52_and_8_53():
    """Verify Eq. 8.53 at M_L = M_50 -> R_M = 0.50 and clamping at 0.05 / 0.95."""
    for reg in DOBBY_REGIMES.values():
        b_slope = reg["b_slope"]
        m50 = reg["m50"]
        assert math.isclose(float(capture_recovery_dobby(m50, b_slope, m50)), 0.50, rel_tol=1e-9)
        assert math.isclose(float(capture_recovery_dobby(m50 * 1e-6, b_slope, m50)), 0.05, rel_tol=1e-9)
        assert math.isclose(float(capture_recovery_dobby(m50 * 1e6, b_slope, m50)), 0.95, rel_tol=1e-9)


def test_whims_limits_saturation_and_mass_balance():
    """Recoveries in [0, 1], mass balance closes, and field saturation caps G at Hs."""
    for reg in DOBBY_REGIMES:
        res = simulate_whims(param_regime=reg)
        m = res["metrics"]
        assert 0.0 <= m["magnetics_yield_pct"] <= 100.0
        assert 0.0 <= m["paramag_recovery_pct"] <= 100.0
        assert m["mass_balance_error_pct"] < 1e-4

    sat = simulate_whims(field_h_t=2.2, saturation_hs_t=1.6)
    assert math.isclose(sat["metrics"]["effective_gradient_g_t"], 1.6, rel_tol=1e-9)


def test_whims_validation():
    with pytest.raises(ValueError):
        simulate_whims(field_h_t=0.0)
    with pytest.raises(ValueError):
        simulate_whims(param_regime="invalid")
