"""Referee: N2 label shuffle within (ry, state) [as in run_all.py] vs within (ry, state, Subpart-W yes/no)."""
import sys, os
import numpy as np, pandas as pd
ROOT = sys.argv[1]; sys.path.insert(0, os.path.join(ROOT, "src"))
import emitghg as E, fastmatch as F
pl = pd.read_csv(os.path.join(ROOT, "results/plumes_all.csv"))
us = pl[(pl.country == "USA") & pl.has_rate].reset_index(drop=True)
fac = E.load_ghgrp(os.path.join(ROOT, "data/raw/ghgrp/summary"))
s = fac.subparts; fac["sector"] = np.where(s.str.contains("W"), "W", np.where(s.str.contains("HH|TT"), "LF", np.where(s.str.contains("FF"), "FF", np.where(s.str.contains(r"\bD\b"), "D", "oth"))))
rng = np.random.default_rng(11)
for keys in (["ry", "state"], ["ry", "state", "sector"]):
    H = []
    groups = list(fac.groupby(keys).indices.values())
    for it in range(200):
        lat = fac.lat.values.copy(); lon = fac.lon.values.copy()
        for g in groups:
            p = rng.permutation(g); lat[g] = fac.lat.values[p]; lon[g] = fac.lon.values[p]
        t, _, _ = F.Index(fac, lat, lon).tiers(us.lat.values, us.lon.values, us.report_year.values, us.Q_lo.values,
                                               np.ones(len(us), bool), 2.0)
        H.append(np.isin(t, ["A", "B"]).sum())
    H = np.array(H)
    print(keys, f"null hits mean {H.mean():.1f}  p5 {np.percentile(H,5):.1f}  p95 {np.percentile(H,95):.1f}  P(null<=39) {np.mean(H<=39):.3f}")
