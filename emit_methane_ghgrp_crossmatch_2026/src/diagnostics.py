"""POST-HOC diagnostics (labelled; not part of the frozen tests).
D1: P2 injection split by whether the injected facility has another RY2023 point facility within 2 km.
D2: P1 radius check: distance of every catalogue plume to the Miramar landfill GHGRP point.
D3: hit composition by GHGRP subpart (sector) and tier, with the N1 chance expectation per tier."""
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
rng = np.random.default_rng(777)
fac = E.load_ghgrp(os.path.join(ROOT, "data/raw/ghgrp/summary"))
idx = F.Index(fac)
f23 = fac[fac.ry == 2023].reset_index(drop=True)
tree = F.cKDTree(F.xyz(f23.lat.values, f23.lon.values))
nb = np.array([len(h) - 1 for h in tree.query_ball_point(F.xyz(f23.lat.values, f23.lon.values), F.chord(2.0))])
f23["isolated"] = nb == 0
out = {"D1": {}}
for label, base in [("pos", f23[f23.ch4_co2e > 0]), ("zero", f23[f23.ch4_co2e <= 0])]:
    for iso in (True, False):
        b0 = base[base.isolated == iso].reset_index(drop=True)
        if len(b0) == 0:
            continue
        n = 1000
        b = b0.iloc[rng.integers(0, len(b0), n)]
        dlat = rng.normal(0, 0.3, n) / 111.195
        dlon = rng.normal(0, 0.3, n) / (111.195 * np.cos(np.radians(b.lat.values)))
        r = E.co2e_to_kgph(b.ch4_co2e.values)
        Q = np.where(r > 0, 40 * r, 1000.0)
        t, _, _ = idx.tiers(b.lat.values + dlat, b.lon.values + dlon, np.full(n, 2023),
                            np.maximum(Q - E.sigma_tot(Q, 0), 0), np.ones(n, bool), 2.0)
        # jitter can push a plume beyond 2 km (300 m sigma -> rare)
        out["D1"][f"{label}_isolated={iso}"] = dict(n_fac=len(b0), B=float((t == "B").mean()),
                                                    A=float((t == "A").mean()), U=float((t == "U").mean()))
out["D1"]["n_2023_fac"] = len(f23)
out["D1"]["frac_isolated"] = float(f23.isolated.mean())

pl = pd.read_csv(os.path.join(RES, "plumes_all.csv"), keep_default_na=False, na_values=[""])
d = E.haversine_km(32.83582, -117.15236, pl.lat.values, pl.lon.values)
j = np.argsort(d)[:3]
out["D2"] = [dict(plume_id=pl.plume_id[k], time=pl.time_utc[k], dist_km=float(d[k]),
                  Q=None if pd.isna(pl.Q[k]) else float(pl.Q[k])) for k in j]

m = pd.read_csv(os.path.join(RES, "held/match_R2.csv"), keep_default_na=False, na_values=[""])
sub = fac.set_index(["ry", "fac_id"]).subparts.to_dict()


def sectors(r):
    if pd.isna(r.fac_ids) or not str(r.fac_ids):
        return ""
    return "|".join(sorted({sub.get((r.report_year, int(i)), "?") for i in str(r.fac_ids).split(";")}))


m["subparts"] = [sectors(r) for r in m.itertuples()]
hits = m[m.tier.isin(["A", "B"])]
out["D3"] = dict(
    hits_by_tier_stale=hits.groupby(["tier", "stale"]).size().rename("n").reset_index().to_dict("records"),
    hits_with_HH=int(hits.subparts.str.contains("HH").sum()),
    hits_with_W=int(hits.subparts.str.contains("W").sum()),
    hits_with_FF=int(hits.subparts.str.contains("FF").sum()),
    tierA_with_no_RY_facility=int(((hits.tier == "A") & (hits.n_fac == 0)).sum()),
    hits_multi_fac=int((hits.n_fac > 1).sum()),
)
json.dump(out, open(os.path.join(RES, "diagnostics_posthoc.json"), "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
