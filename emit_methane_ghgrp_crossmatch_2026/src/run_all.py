"""Run the frozen analysis: controls first, then the real match. Usage: python -I src/run_all.py
Outputs in results/. Results that name facilities go to results/held/ (not for release)."""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emitghg as E  # noqa: E402
import fastmatch as F  # noqa: E402

ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
HELD = os.path.join(RES, "held")
os.makedirs(HELD, exist_ok=True)
NE = os.path.join(ROOT, "data/raw/ne/ne_50m_admin_0_countries.geojson")
SEED = 20261215
N_REAL = 1000
log = {}


def say(k, v):
    log[k] = v
    print(k, v)


# ---------------- data ----------------
pl = E.load_plumes(os.path.join(ROOT, "data/raw/emit/meta"))
pl["country"] = E.country_of(pl.lon.values, pl.lat.values, NE)
fac = E.load_ghgrp(os.path.join(ROOT, "data/raw/ghgrp/summary"))
dup = fac.duplicated(["ry", "fac_id"]).sum()
assert dup == 0, f"duplicate facility ids within a year: {dup}"
say("n_plumes_all", len(pl))
say("plumes_by_country", pl.country.value_counts().to_dict())
us = pl[pl.country == "USA"].reset_index(drop=True)
say("n_us", len(us))
say("n_us_with_rate", int(us.has_rate.sum()))
say("n_us_rate_by_year", us[us.has_rate].year.value_counts().sort_index().to_dict())
pl.drop(columns=["ring"]).to_csv(os.path.join(RES, "plumes_all.csv"), index=False)

rng = np.random.default_rng(SEED)
idx = F.Index(fac)

# ---------------- P2 injection ----------------
f23 = fac[fac.ry == 2023].reset_index(drop=True)
pos = f23[f23.ch4_co2e > 0].reset_index(drop=True)
zero = f23[f23.ch4_co2e <= 0].reset_index(drop=True)


def inject(base, mult, n=1000):
    k = rng.integers(0, len(base), n)
    b = base.iloc[k]
    dlat = rng.normal(0, 0.3, n) / 111.195
    dlon = rng.normal(0, 0.3, n) / (111.195 * np.cos(np.radians(b.lat.values)))
    r = E.co2e_to_kgph(b.ch4_co2e.values)
    Q = np.where(r > 0, mult * r, 1000.0)
    Q_lo = np.maximum(Q - E.sigma_tot(Q, 0), 0)
    t, _, _ = idx.tiers(b.lat.values + dlat, b.lon.values + dlon, np.full(n, 2023), Q_lo, np.ones(n, bool), 2.0)
    return t


# Q is set so the *central* rate is mult x reported; Q_lo = 0.5 Q
t40 = inject(pos, 40.0)
t1 = inject(pos, 1.0)
t0 = inject(zero, 1.0) if len(zero) else np.array([])
p2 = dict(B_rate_at_40x=float((t40 == "B").mean()), B_rate_at_1x=float((t1 == "B").mean()),
          A_rate_at_zero=float((t0 == "A").mean()) if len(t0) else None, n_zero_fac=len(zero),
          note="40x and 1x central rate; tier uses Q_lo=0.5Q; other facilities within 2 km of the injected one add to r_sum")
p2["pass"] = p2["B_rate_at_40x"] >= 0.95 and p2["B_rate_at_1x"] <= 0.05 and (p2["A_rate_at_zero"] is None or p2["A_rate_at_zero"] >= 0.95)
say("P2", p2)

# ---------------- real match (slow reference matcher) ----------------
real = {}
for R in (1.0, 2.0, 3.0):
    m = E.match(us, fac, R)
    real[R] = us.merge(m, on="plume_id")
    t_fast, nf, _ = idx.tiers(us.lat.values, us.lon.values, us.report_year.values, us.Q_lo.fillna(0).values,
                              us.has_rate.values, R)
    assert (t_fast == real[R].tier.values).all(), "fast and reference matchers disagree"
say("fast_vs_reference", "identical tiers at R=1,2,3")

# ---------------- N3 non-reporting land ----------------
nonus = pl[pl.country.isin(["MEX", "CAN"])].reset_index(drop=True)
if len(nonus):
    t3, nf3, _ = idx.tiers(nonus.lat.values, nonus.lon.values, nonus.report_year.values,
                           nonus.Q_lo.fillna(0).values, nonus.has_rate.values, 2.0)
    # expectation: only plumes within 2 km of any US facility can match; compute that directly
    allxyz = F.cKDTree(F.xyz(fac.lat.values, fac.lon.values))
    d, _ = allxyz.query(F.xyz(nonus.lat.values, nonus.lon.values))
    d_km = 2 * E.R_EARTH * np.arcsin(np.minimum(d / 2, 1))
    say("N3", dict(n_nonus=len(nonus), n_with_rate=int(nonus.has_rate.sum()),
                   n_matched_any=int(((t3 != "U") & (t3 != "NA")).sum() + ((t3 == "NA") & (d_km <= 2)).sum()),
                   n_within_2km_of_us_fac=int((d_km <= 2).sum()),
                   min_dist_to_us_fac_km=float(d_km.min()),
                   pass_=bool(((t3 == "A") | (t3 == "B") | (t3 == "C") | (t3 == "D")).sum() == ((d_km <= 2) & nonus.has_rate.values).sum())))

# ---------------- N1 displaced plumes ----------------
R = 2.0
rated = us[us.has_rate].reset_index(drop=True)
real_t = real[R].set_index("plume_id").loc[rated.plume_id].tier.values
real_match = float(np.isin(real_t, ["A", "B", "C", "D"]).mean())
real_hits = int(np.isin(real_t, ["A", "B"]).sum())
real_hits_same = int((np.isin(real_t, ["A", "B"]) & ~rated.stale.values).sum())
n1_match, n1_hits, n1_hits_same = [], [], []
for it in range(N_REAL):
    n = len(rated)
    dist = rng.uniform(20, 60, n)
    brg = rng.uniform(0, 2 * np.pi, n)
    lat2 = rated.lat.values + dist * np.cos(brg) / 111.195
    lon2 = rated.lon.values + dist * np.sin(brg) / (111.195 * np.cos(np.radians(rated.lat.values)))
    keep = E.country_of(lon2, lat2, NE, codes=("USA",)) == "USA"
    t, _, _ = idx.tiers(lat2[keep], lon2[keep], rated.report_year.values[keep], rated.Q_lo.values[keep],
                        np.ones(keep.sum(), bool), R)
    n1_match.append(float(np.isin(t, ["A", "B", "C", "D"]).mean()))
    hit = np.isin(t, ["A", "B"])
    n1_hits.append(int(hit.sum()) * n / max(keep.sum(), 1))  # rescaled to the full plume count
    n1_hits_same.append(int((hit & ~rated.stale.values[keep]).sum()) * n / max(keep.sum(), 1))
n1 = dict(real_match_rate=real_match, null_match_mean=float(np.mean(n1_match)),
          null_match_p95=float(np.percentile(n1_match, 95)), real_hits=real_hits,
          null_hits_mean=float(np.mean(n1_hits)), null_hits_p95=float(np.percentile(n1_hits, 95)),
          real_hits_same_year=real_hits_same, null_hits_same_year_mean=float(np.mean(n1_hits_same)))
n1["chance_fraction_of_hits"] = n1["null_hits_mean"] / real_hits if real_hits else None
n1["pass"] = real_match > n1["null_match_p95"]
say("N1", n1)

# ---------------- N2 facility shuffle within state ----------------
n2_hits, n2_match = [], []
for it in range(N_REAL):
    lat = fac.lat.values.copy(); lon = fac.lon.values.copy()
    for _, g in fac.groupby(["ry", "state"]).indices.items():
        perm = rng.permutation(g)
        lat[g] = fac.lat.values[perm]; lon[g] = fac.lon.values[perm]
    ix = F.Index(fac, lat, lon)
    t, _, _ = ix.tiers(rated.lat.values, rated.lon.values, rated.report_year.values, rated.Q_lo.values,
                       np.ones(len(rated), bool), R)
    n2_hits.append(int(np.isin(t, ["A", "B"]).sum()))
    n2_match.append(float(np.isin(t, ["A", "B", "C", "D"]).mean()))
n2 = dict(null_match_mean=float(np.mean(n2_match)), null_match_p95=float(np.percentile(n2_match, 95)),
          null_hits_mean=float(np.mean(n2_hits)), null_hits_p95=float(np.percentile(n2_hits, 95)), real_hits=real_hits)
n2["pass"] = real_match > n2["null_match_p95"]
say("N2", n2)

# ---------------- P1 Miramar ----------------
mir = (32.83582, -117.15236)
d = E.haversine_km(mir[0], mir[1], us.lat.values, us.lon.values)
t = pd.to_datetime(us.time_utc)
win = (d <= 2.0) & (t >= "2023-08-01") & (t < "2024-09-01")
p1rows = real[2.0][real[2.0].plume_id.isin(us.plume_id[win])]
p1 = dict(n_plumes=int(win.sum()), n_with_rate=int(us.has_rate[win].sum()),
          plumes=[dict(id=r.plume_id, time=r.time_utc, Q=r.Q, Q_lo=r.Q_lo, fac_ids=r.fac_ids, tier=r.tier,
                       ratio_mid=r.ratio_mid) for r in p1rows.itertuples()])
a = all(set(str(r.fac_ids).split(";")) <= {"1005061", "1007558"} and r.fac_ids for r in p1rows.itertuples())
big = [r for r in p1rows.itertuples() if r.has_rate and r.Q >= 20000]
p1["attrib_ok"] = bool(a)
p1["big_plume_tierB"] = None if not big else all(r.tier == "B" for r in big)
p1["status"] = ("UNINFORMATIVE" if p1["n_with_rate"] == 0 else
                ("PASS" if a and p1["n_plumes"] > 0 and p1["big_plume_tierB"] in (None, True) else "FAIL"))
say("P1", p1)

# ---------------- outputs ----------------
for R, df in real.items():
    df.drop(columns=["ring"]).to_csv(os.path.join(HELD, f"match_R{R:g}.csv"), index=False)
summ = []
for R, df in real.items():
    for stale in (False, True):
        s = df[df.stale == stale]
        c = s.tier.value_counts().to_dict()
        summ.append(dict(R_km=R, stale=stale, n=len(s), **{k: c.get(k, 0) for k in ["A", "B", "C", "D", "U", "NA"]}))
summ = pd.DataFrame(summ)
summ.to_csv(os.path.join(RES, "tier_counts.csv"), index=False)
print(summ.to_string())
json.dump(log, open(os.path.join(RES, "controls.json"), "w"), indent=1, default=str)
