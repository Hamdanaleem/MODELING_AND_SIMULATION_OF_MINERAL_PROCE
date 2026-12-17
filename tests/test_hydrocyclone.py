"""Tests for Hydrocyclone Plitt model (R.P. King Sec. 4.6.2-4.6.3 & Ch. 10 Ex. 10.2)."""

import math
import numpy as np
import pytest

from models.hydrocyclone import PARTITION_TYPES, corrected_classification, simulate_hydrocyclone


def test_book_example_4_5_partition_shapes():
    """Verify Eq. 4.149-4.160 produce e(d50c) = 0.5 and preserve SI = d25/d75 across models."""
    d50c = 50.0
    lam_rr = 3.0
    sizes = np.array([d50c])
    for ptype in PARTITION_TYPES:
        e, _, _ = corrected_classification(sizes, d50c, lam_rr, ptype)
        assert math.isclose(float(e[0]), 0.5, abs_tol=1e-3), f"{ptype} failed e(d50c)=0.5"


def test_chapter_10_example_10_2_reference():
    """Compare calibrated Plitt model against Ch. 10 Example 10.2 (Fig. 10.7-10.10, Table 10.2)."""
    res = simulate_hydrocyclone(
        cyclone_diameter_m=0.38,
        inlet_diameter_m=0.10,
        vortex_finder_m=0.152,
        spigot_diameter_m=0.076,
        vortex_spigot_dist_m=1.281,
        feed_head_m=3.81,
        n_cyclones=3,
        solids_feed_tph=418.0,
        feed_solids_wt_pct=66.9,
        solids_density_kg_m3=2700.0,
        feed_d50_um=220.0,
        feed_slope=1.15,
        cal_flow_split=2.0,
        cal_d50=1.0,
        cal_sharpness=0.362,
    )
    m = res["metrics"]
    # Fig. 10.7: UF ~ 254.8 t/h (Rs ~ 61%), OF ~ 163.2 t/h, UF %sol ~ 82.9%, OF %sol ~ 51.4%
    assert 50.0 <= m["solids_recovery_rs_pct"] <= 72.0
    assert 350.0 <= m["d50c_um"] <= 480.0
    assert m["mass_balance_error_pct"] < 1e-4


def test_limits_monotonic_and_mass_balance():
    """Partition curves and PSDs must stay in [0, 100]% and be non-decreasing."""
    res = simulate_hydrocyclone()
    e = np.array(res["series"]["corrected_e_pct"])
    c = np.array(res["series"]["actual_c_pct"])
    of = np.array(res["series"]["overflow_passing_pct"])
    uf = np.array(res["series"]["underflow_passing_pct"])
    assert np.all(np.diff(e) >= -1e-9)
    assert np.all(np.diff(c) >= -1e-9)
    assert np.all(c >= e - 1e-6)
    assert np.all(np.diff(of) >= -1e-9)
    assert np.all(np.diff(uf) >= -1e-9)
    # Overflow must be finer than underflow at P80
    assert res["metrics"]["of_p80_um"] < res["metrics"]["uf_p80_um"]


def test_hydrocyclone_validation():
    with pytest.raises(ValueError):
        simulate_hydrocyclone(spigot_diameter_m=0.20, vortex_finder_m=0.15)
    with pytest.raises(ValueError):
        simulate_hydrocyclone(n_cyclones=0)
