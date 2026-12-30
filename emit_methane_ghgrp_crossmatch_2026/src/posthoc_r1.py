"""POST-HOC reporting requested by referee R1 (no tier changes). Writes results/posthoc_r1.json (counts only)."""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
kw = dict(keep_default_na=False, na_values=[""])
m2 = pd.read_csv(os.path.join(RES, "held/match_R2.csv"), **kw)
c = pd.read_csv(os.path.join(RES, "held/candidates_plumes_R2.csv"), **kw)
g = pd.read_csv(os.path.join(RES, "held/candidates_facilities_R2.csv"), **kw)
out = {}


def sector(s):
    if "W-" in s:
        return "oil & gas, Subpart W (processing / transmission compression)"
    if "FF" in s:
        return "underground coal mine (FF)"
    if "HH" in s or "TT" in s:
        return "landfill"
    return "combustion/process-only reporter"


g["sector"] = g.subparts.map(sector)
out["M1_groups_by_sector"] = g.sector.value_counts().to_dict()
out["M1_groups_by_sector_same_year"] = g[g.any_same_year].sector.value_counts().to_dict()
out["M1_lastRY2015_groups"] = int(g.last_ry_2015.sum())
rated = m2[m2.has_rate]
out["m1_rated_with_RY_facility_within_2km"] = int((rated.n_fac > 0).sum())
out["m1_rated_near_nonRY_site_only"] = int(((rated.n_fac == 0) & rated.any_year_site).sum())
out["m1_rated_U"] = int((rated.tier == "U").sum())
na = m2[~m2.has_rate]
for lab, s in (("all", na), ("same_year", na[~na.stale]), ("stale", na[na.stale])):
    out[f"M6_NA_{lab}"] = dict(n=len(s), with_RY_facility=int((s.n_fac > 0).sum()),
                               nonRY_site_only=int(((s.n_fac == 0) & s.any_year_site).sum()),
                               no_site=int(((s.n_fac == 0) & ~s.any_year_site).sum()))
out["M6_frac_at_facility_NA_vs_rated"] = [float((na.n_fac > 0).mean()), float((rated.n_fac > 0).mean())]
hits = c
out["m5_hits_fail_geom_ok"] = int((~hits.geom_ok).sum())
out["m5_hits_not_AB_at_R1"] = int((~hits.tier_R1.isin(["A", "B"])).sum())
sy = hits[~hits.stale]
out["m5_same_year_plumes"] = len(sy)
out["m5_same_year_overpasses"] = int(sy.assign(k=sy.group + sy.time_utc.str[:13]).k.nunique())
r1 = sy[sy.tier_R1.isin(["A", "B"])]
out["m5_same_year_at_R1"] = dict(plumes=len(r1), facilities=int(r1.group.nunique()),
                                 overpasses=int(r1.assign(k=r1.group + r1.time_utc.str[:13]).k.nunique()))
out["F1_hits_by_kind"] = dict(
    B_same_year=int(((hits.tier == "B") & ~hits.stale).sum()), B_stale=int(((hits.tier == "B") & hits.stale).sum()),
    A_reports_zero=int(((hits.tier == "A") & (hits.n_fac > 0)).sum()),
    A_site_absent_same_year=int(((hits.tier == "A") & (hits.n_fac == 0) & ~hits.stale).sum()),
    A_site_absent_stale=int(((hits.tier == "A") & (hits.n_fac == 0) & hits.stale).sum()))
json.dump(out, open(os.path.join(RES, "posthoc_r1.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
