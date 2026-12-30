import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import emitghg as E  # noqa: E402


def test_haversine_known():
    # 1 degree of latitude ~ 111.19 km
    assert abs(E.haversine_km(0, 0, 1, 0) - 111.195) < 0.01
    assert E.haversine_km(32.8, -117.1, 32.8, -117.1) == 0


def test_unit_conversion():
    # 115294.5 t CO2e (GWP 25) -> 4611.78 t CH4/yr -> 526.5 kg/h (Menoud: 0.526 t/h)
    assert abs(float(E.co2e_to_kgph(115294.5)) - 526.46) < 0.1


def test_kb():
    assert abs(E.K_B - 12.1667) < 1e-3


def test_report_year():
    assert list(E.report_year([2022, 2023, 2024, 2026])) == [2022, 2023, 2023, 2023]


def test_sigma():
    s = E.sigma_tot(1000.0, 50.0)
    assert abs(s - np.sqrt(50**2 + 500**2)) < 1e-9


@pytest.mark.parametrize("n,r,site,qlo,rate,exp", [
    (0, 0, False, 100, True, "U"),
    (0, 0, True, 100, True, "A"),
    (1, 0, True, 100, True, "A"),
    (1, 25 * 8760 / 1000 * 10, True, 130, True, "B"),   # r = 10 kg/h, ratio 13
    (1, 25 * 8760 / 1000 * 10, True, 120, True, "C"),   # ratio 12 < 12.17
    (1, 25 * 8760 / 1000 * 10, True, 10, True, "D"),
    (1, 0, True, 100, False, "NA"),
])
def test_classify(n, r, site, qlo, rate, exp):
    assert E.classify(n, r, site, qlo, rate) == exp


def _fac(rows):
    return pd.DataFrame(rows, columns=["ry", "fac_id", "lat", "lon", "ch4_co2e"]).assign(name="x", state="CA", subparts="HH")


def _plume(lat, lon, Q, year, pid="p"):
    st = float(E.sigma_tot(Q, 0))
    return pd.DataFrame([dict(plume_id=pid, lat=lat, lon=lon, Q=Q, Q_lo=max(Q - st, 0), has_rate=True,
                              year=year, report_year=int(E.report_year([year])[0]))])


def test_joint_attribution_sums_all_within_R():
    # two facilities 0.5 km apart, both within 2 km; a third at 5 km is ignored
    fac = _fac([(2023, 1, 32.0, -100.0, 1000.0), (2023, 2, 32.0045, -100.0, 3000.0), (2023, 3, 32.045, -100.0, 1e9)])
    m = E.match(_plume(32.001, -100.0, 5000, 2023), fac, 2.0)
    assert m.n_fac[0] == 2
    assert m.r_sum_t_co2e[0] == 4000.0


def test_year_rule_and_not_reporting_site():
    # facility reported only in 2015; plume in 2023 -> tier A ("site not reporting in RY")
    fac = _fac([(2015, 9, 32.0, -100.0, 50000.0)])
    m = E.match(_plume(32.0, -100.0, 1000, 2023), fac, 2.0)
    assert m.tier[0] == "A" and m.n_fac[0] == 0
    # 2025 plume uses RY2023 list
    fac = _fac([(2023, 9, 32.0, -100.0, 25 * 8760 / 1000 * 1000)])  # r = 1000 kg/h
    m = E.match(_plume(32.0, -100.0, 1000, 2025), fac, 2.0)
    assert m.n_fac[0] == 1 and m.tier[0] == "D"


def test_radius_boundary():
    fac = _fac([(2023, 1, 32.0, -100.0, 0.0)])
    lat_19 = 32.0 + 1.9 / 111.195
    lat_21 = 32.0 + 2.1 / 111.195
    assert E.match(_plume(lat_19, -100.0, 1000, 2023), fac, 2.0).tier[0] == "A"
    assert E.match(_plume(lat_21, -100.0, 1000, 2023), fac, 2.0).tier[0] == "U"


def test_pip_square():
    sq = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    assert list(E._pip([5, 15], [5, 5], sq)) == [True, False]


def test_country_of_polygon_with_hole(tmp_path):
    outer = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    hole = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]
    ne = {"features": [{"properties": {"ADM0_A3": "USA"}, "geometry": {"type": "Polygon", "coordinates": [outer, hole]}}]}
    p = tmp_path / "ne.json"
    p.write_text(json.dumps(ne))
    assert list(E.country_of([2, 5, 20], [2, 5, 5], str(p))) == ["USA", "OTHER", "OTHER"]


def test_poly_dist():
    ring = json.dumps([[-100, 32], [-99.99, 32], [-99.99, 32.01], [-100, 32.01], [-100, 32]])
    assert E.poly_dist_km(32.005, -99.995, ring) == 0.0
    assert abs(E.poly_dist_km(32.005 + 1 / 111.195 + 0.005, -99.995, ring) - 1.0) < 0.3


def test_moved_facility_is_not_a_nonreporting_site():
    # regression (found by the independent crosscheck): facility 7 reports in 2023 at a new location
    # 10 km away; its 2015 location is within R. That is not "a site not reporting in RY" -> U.
    fac = _fac([(2015, 7, 32.0, -100.0, 5e4), (2023, 7, 32.09, -100.0, 5e4)])
    m = E.match(_plume(32.0, -100.0, 1000, 2023), fac, 2.0)
    assert m.tier[0] == "U"
    import fastmatch as F
    t, _, _ = F.Index(fac).tiers([32.0], [-100.0], [2023], [500.0], [True], 2.0)
    assert t[0] == "U"


def test_fast_equals_reference_random():
    import fastmatch as F
    rng = np.random.default_rng(1)
    n = 300
    fac = _fac([(int(rng.integers(2020, 2024)), int(i % 200), 32 + rng.uniform(0, 0.2), -100 + rng.uniform(0, 0.2),
                 float(rng.choice([0, 1e3, 1e5]))) for i in range(n)]).drop_duplicates(["ry", "fac_id"])
    pl = pd.concat([_plume(32 + rng.uniform(0, 0.2), -100 + rng.uniform(0, 0.2), float(rng.uniform(100, 5000)),
                           int(rng.integers(2020, 2026)), pid=str(k)) for k in range(200)], ignore_index=True)
    for R in (1.0, 2.0):
        ref = E.match(pl, fac, R).tier.values
        t, _, _ = F.Index(fac).tiers(pl.lat.values, pl.lon.values, pl.report_year.values, pl.Q_lo.values,
                                     pl.has_rate.values, R)
        assert (ref == t).all()


# ---- synthetic behaviour of the controls (FREEZE "Tests") ----
def _grid_fac(n=400, seed=3, ch4=1e5):
    rng = np.random.default_rng(seed)
    lat = 30 + rng.uniform(0, 5, n)
    lon = -100 + rng.uniform(0, 5, n)
    return _fac([(2023, i, a, b, ch4 if i % 4 else 0.0) for i, (a, b) in enumerate(zip(lat, lon))])


def test_P2_injection_isolated_recovery():
    import fastmatch as F
    fac = _grid_fac(n=50)  # sparse -> nearly all isolated at 2 km
    rng = np.random.default_rng(5)
    pos = fac[fac.ch4_co2e > 0]
    r = E.co2e_to_kgph(pos.ch4_co2e.values)
    for mult, want, cmp in ((40.0, "B", 0.95), (1.0, "B", 0.05)):
        Q = mult * r
        jl = rng.normal(0, 0.3, len(pos)) / 111.195
        t, _, _ = F.Index(fac).tiers(pos.lat.values + jl, pos.lon.values, np.full(len(pos), 2023),
                                     np.maximum(Q - E.sigma_tot(Q, 0), 0), np.ones(len(pos), bool), 2.0)
        frac = (t == want).mean()
        assert (frac >= cmp) if mult == 40 else (frac <= cmp)
    zero = fac[fac.ch4_co2e <= 0]
    t, _, _ = F.Index(fac).tiers(zero.lat.values, zero.lon.values, np.full(len(zero), 2023), np.full(len(zero), 500.0),
                                 np.ones(len(zero), bool), 2.0)
    assert (t == "A").mean() >= 0.95


def test_N1_displacement_kills_planted_matches():
    import fastmatch as F
    fac = _grid_fac(n=100)
    # plumes planted exactly on facilities match 100%; displaced 20-60 km they match at ~ density * pi R^2
    t0, _, _ = F.Index(fac).tiers(fac.lat.values, fac.lon.values, np.full(len(fac), 2023), np.full(len(fac), 1e4),
                                  np.ones(len(fac), bool), 2.0)
    assert (t0 != "U").all()
    rng = np.random.default_rng(9)
    d = rng.uniform(20, 60, len(fac)); b = rng.uniform(0, 2 * np.pi, len(fac))
    lat2 = fac.lat.values + d * np.cos(b) / 111.195
    lon2 = fac.lon.values + d * np.sin(b) / (111.195 * np.cos(np.radians(fac.lat.values)))
    t1, _, _ = F.Index(fac).tiers(lat2, lon2, np.full(len(fac), 2023), np.full(len(fac), 1e4), np.ones(len(fac), bool), 2.0)
    expected = len(fac) * np.pi * 2.0 ** 2 / (5 * 111.195 * 5 * 111.195 * np.cos(np.radians(32.5)))
    assert (t1 != "U").mean() < 0.05 and expected < 0.05


def test_N3_far_plumes_never_match():
    import fastmatch as F
    fac = _grid_fac(n=100)
    t, _, _ = F.Index(fac).tiers(np.full(10, 20.0), np.linspace(-100, -95, 10), np.full(10, 2023), np.full(10, 1e4),
                                 np.ones(10, bool), 3.0)
    assert (t == "U").all()


def test_basin_level_rows_excluded(tmp_path):
    # A4: W-ONSH / W-GB / W-LDC rows in the point sheet are dropped by load_ghgrp
    g = pd.DataFrame(dict(subparts=["C,W-ONSH", "C,W-PROC", "C,NN-LDC,W-LDC", "HH"]))
    basin = g.subparts.str.contains(E.BASIN_RE, regex=True)
    assert list(basin) == [True, False, True, False]
