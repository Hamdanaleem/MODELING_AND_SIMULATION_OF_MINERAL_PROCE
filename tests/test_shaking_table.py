"""Tests for Shaking Table generalized partition model (R.P. King Sec. 7.2 & 7.4)."""

import math
import numpy as np
import pytest

from models.shaking_table import (
    COAL_PRESETS,
    TABLE_7_1_MODELS,
    evaluate_table_7_1,
    simulate_shaking_table,
)


def test_hand_calculation_gottfried_jacobsen_and_table_7_1():
    """Verify Eq. 7.53-7.54 cut-point shift and Table 7.1 at x=1.0 -> Rc=0.5."""
    target_sg = 1.60
    a, b, c = 0.97, 0.30, 7.70  # Table 7.5 shaking table parameters
    # Check Eq. 7.54 at d/d_bar = 0.2 -> 0.97 + 0.30*exp(-1.54)
    expected_ratio = a + b * math.exp(-c * 0.2)
    assert math.isclose(expected_ratio, 1.03431, rel_tol=1e-4)

    for mtype in TABLE_7_1_MODELS:
        rc = evaluate_table_7_1(np.array([1.0]), ic=0.15, model_type=mtype)
        assert math.isclose(float(rc[0]), 0.5, abs_tol=1e-3), f"{mtype} failed Rc(1)=0.5"


def test_shaking_table_partition_limits_and_ash_reduction():
    """Clean coal ash must be lower than feed ash, partition non-increasing, mass balance closes."""
    for preset in COAL_PRESETS:
        res = simulate_shaking_table(coal_preset=preset)
        m = res["metrics"]
        assert 0.0 <= m["clean_yield_pct"] <= 100.0
        assert 0.0 <= m["combustible_recovery_pct"] <= 100.0
        assert m["clean_ash_pct"] < m["feed_ash_pct"] < m["refuse_ash_pct"]
        assert m["mass_balance_error_pct"] < 1e-4
        comp = np.array(res["series"]["composite_partition_pct"])
        assert np.all(comp >= 0.0) and np.all(comp <= 100.0)
        assert np.all(np.diff(comp) <= 1e-6)


def test_shaking_table_validation():
    with pytest.raises(ValueError):
        simulate_shaking_table(alpha_short_sinks=0.5, beta_short_floats=0.5)
    with pytest.raises(ValueError):
        simulate_shaking_table(target_sg=0.95)
