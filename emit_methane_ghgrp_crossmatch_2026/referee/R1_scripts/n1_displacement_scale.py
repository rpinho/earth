"""Referee sensitivity: N1 displaced-plume null at several displacement bands (same code path as src/run_all.py N1)."""
import sys, os
import numpy as np, pandas as pd
ROOT = sys.argv[1]; sys.path.insert(0, os.path.join(ROOT, "src"))
import emitghg as E, fastmatch as F
NE = os.path.join(ROOT, "data/raw/ne/ne_50m_admin_0_countries.geojson")
pl = pd.read_csv(os.path.join(ROOT, "results/plumes_all.csv"))
us = pl[(pl.country == "USA") & pl.has_rate].reset_index(drop=True)
fac = E.load_ghgrp(os.path.join(ROOT, "data/raw/ghgrp/summary"))
idx = F.Index(fac)
t_real, _, _ = idx.tiers(us.lat.values, us.lon.values, us.report_year.values, us.Q_lo.values, np.ones(len(us), bool), 2.0)
real_hits = np.isin(t_real, ["A", "B"]); same = ~us.stale.values
print("real hits", real_hits.sum(), "same-year", (real_hits & same).sum())
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
NREAL = 300
for lo, hi in [(2.5, 5), (5, 10), (10, 20), (20, 60)]:
    H, HS, M = [], [], []
    for it in range(NREAL):
        n = len(us)
        dist = rng.uniform(lo, hi, n); brg = rng.uniform(0, 2 * np.pi, n)
        lat2 = us.lat.values + dist * np.cos(brg) / 111.195
        lon2 = us.lon.values + dist * np.sin(brg) / (111.195 * np.cos(np.radians(us.lat.values)))
        keep = E.country_of(lon2, lat2, NE, codes=("USA",)) == "USA"
        t, _, _ = idx.tiers(lat2[keep], lon2[keep], us.report_year.values[keep], us.Q_lo.values[keep], np.ones(keep.sum(), bool), 2.0)
        h = np.isin(t, ["A", "B"]); sc = n / keep.sum()
        H.append(h.sum() * sc); HS.append((h & same[keep]).sum() * sc); M.append(np.isin(t, list("ABCD")).mean())
    print(f"displace {lo:>4}-{hi:<3} km: match rate {np.mean(M):.3f}  null hits mean {np.mean(H):5.1f} (p95 {np.percentile(H,95):5.1f})"
          f"  -> chance frac {np.mean(H)/real_hits.sum():.2f};  same-year null hits {np.mean(HS):.2f} of {(real_hits&same).sum()}")
