"""Tests for Jaw Crusher product size distribution model (R.P. King Sec. 5.6.1)."""

import math
import numpy as np
import pytest

from models.jaw_crusher import (
    MATERIAL_TYPES,
    compute_product_parameters,
    cumulative_passing_king,
    simulate_jaw_crusher,
)


def test_hand_calculation_equations_5_36_to_5_39():
    """Verify exact hand-calculated K_U, P_b, K_L, and P(D) at OSS and 0.5*OSS."""
    p_t = 0.90
    expected_ku = math.log(1.0 / 0.10) ** (-0.67)
    expected_pb = 1.0 - math.exp(-((0.5 / expected_ku) ** 1.5))
    expected_kl = 0.5 * (math.log(1.0 / (1.0 - expected_pb)) ** (-1.18))

    k_u, p_b, k_l = compute_product_parameters(p_t)
    assert math.isclose(k_u, expected_ku, rel_tol=1e-9)
    assert math.isclose(p_b, expected_pb, rel_tol=1e-9)
    assert math.isclose(k_l, expected_kl, rel_tol=1e-9)

    # At D = OSS (r = 1.0), Eq. 5.39 with rounded book exponent -0.67 (~ -2/3)
    # evaluates to 1 - exp(-K_U^(-1.5)), matching P_T within ~0.1%.
    oss = 100.0
    expected_at_oss = 1.0 - math.exp(-((1.0 / expected_ku) ** 1.5))
    p_at_oss = cumulative_passing_king(np.array([oss]), oss, k_u, k_l)[0]
    assert math.isclose(p_at_oss, expected_at_oss, rel_tol=1e-9)
    assert abs(p_at_oss - p_t) < 0.002

    # Continuity at the r = 0.5 boundary: note Eq. 5.37 uses exponent -1.18 (~ -1/0.85)
    p_below = cumulative_passing_king(np.array([0.5 * oss]), oss, k_u, k_l)[0]
    p_above = cumulative_passing_king(np.array([0.500001 * oss]), oss, k_u, k_l)[0]
    assert abs(p_below - p_above) < 1e-2


def test_size_distribution_monotonic_and_bounded():
    """Cumulative size distribution must be non-decreasing and within [0, 100]%."""
    for mat_key in MATERIAL_TYPES:
        res = simulate_jaw_crusher(material_type=mat_key)
        prod = np.array(res["series"]["product_passing_pct"])
        feed = np.array(res["series"]["feed_passing_pct"])
        assert np.all(prod >= 0.0) and np.all(prod <= 100.0)
        assert np.all(np.diff(prod) >= -1e-9)
        assert np.all(feed >= 0.0) and np.all(feed <= 100.0)
        assert np.all(np.diff(feed) >= -1e-9)
        assert res["metrics"]["mass_balance_error_pct"] < 1e-4


def test_validation_and_warnings():
    """Invalid CSS >= OSS raises ValueError; OSS >= feed_d50 triggers warning."""
    with pytest.raises(ValueError):
        simulate_jaw_crusher(oss_mm=100.0, css_mm=100.0)

    res = simulate_jaw_crusher(oss_mm=150.0, css_mm=120.0, feed_d50_mm=140.0, feed_f80_mm=800.0, gape_mm=900.0)
    warning_fields = {w["field"] for w in res["warnings"]}
    assert "oss_mm" in warning_fields
    assert "feed_f80_mm" in warning_fields
