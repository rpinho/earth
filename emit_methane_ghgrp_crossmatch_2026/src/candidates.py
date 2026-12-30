"""Facility-level candidate table (tiers A/B at R = 2 km). Names facilities -> results/held/ only.
Also writes results/held/candidates_anon.csv (no names; still re-identifiable from plume time and rate, so held too)."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emitghg as E  # noqa: E402

ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
fac = E.load_ghgrp(os.path.join(ROOT, "data/raw/ghgrp/summary"))
pl = E.load_plumes(os.path.join(ROOT, "data/raw/emit/meta")).set_index("plume_id")
m = pd.read_csv(os.path.join(RES, "held/match_R2.csv"), keep_default_na=False, na_values=[""])
m3 = pd.read_csv(os.path.join(RES, "held/match_R1.csv"), keep_default_na=False, na_values=[""]).set_index("plume_id")
hits = m[m.tier.isin(["A", "B"])].copy()

rows = []
for r in hits.itertuples():
    if r.n_fac > 0:
        ids = [int(i) for i in str(r.fac_ids).split(";")]
        f = fac[(fac.ry == r.report_year) & fac.fac_id.isin(ids)]
        site_note = ""
    else:  # site within R that is not in the RY list: report its last reporting year
        d = E.haversine_km(r.lat, r.lon, fac.lat.values, fac.lon.values)
        ry_ids = set(fac.fac_id[fac.ry == r.report_year])
        f0 = fac[(d <= 2.0) & ~fac.fac_id.isin(ry_ids)]
        f = f0.sort_values("ry").groupby("fac_id").tail(1)
        ids = list(f.fac_id)
        site_note = "last reported RY " + ";".join(f"{a}:{b}" for a, b in zip(f.fac_id, f.ry))
    poly = min(E.poly_dist_km(x.lat, x.lon, pl.loc[r.plume_id, "ring"]) for x in f.itertuples())
    rows.append(dict(
        group=";".join(map(str, sorted(ids))), plume_id=r.plume_id, time_utc=r.time_utc, stale=r.stale,
        report_year=r.report_year, tier=r.tier, tier_R1=m3.loc[r.plume_id, "tier"],
        Q_kgph=round(r.Q), sigma_tot=round(r.sigma_tot), Q_lo=round(r.Q_lo), Q_hi=round(r.Q_hi),
        reported_kgph=None if pd.isna(r.r_kgph) else round(r.r_kgph, 1),
        ratio_lo=None if pd.isna(r.ratio_lo) else round(r.ratio_lo, 1),
        ratio_hi=None if pd.isna(r.r_kgph) or r.r_kgph <= 0 else round(r.Q_hi / r.r_kgph, 1),
        d_km=round(r.d_min_km, 2), poly_km=round(poly, 2), geom_ok=poly <= 1.0, n_fac=r.n_fac,
        names=" | ".join(f.name.astype(str)), subparts=" | ".join(f.subparts), state=";".join(sorted(set(f.state))),
        site_note=site_note))
c = pd.DataFrame(rows).sort_values(["stale", "group", "time_utc"])
# POST-HOC label (not frozen): does any matched facility report a subpart that covers fugitive/vented CH4?
FUG = ("W-", "HH", "TT", "FF", "II")
c["scope"] = ["fugitive-covering" if any(k in s for k in FUG) else "combustion/process only" for s in c.subparts]
# POST-HOC label: tier-A site whose last report is RY2015 (EPA moved gathering & boosting to basin-level from RY2016)
c["last_ry_2015"] = c.site_note.str.contains(":2015")
c["n_plumes_group"] = c.groupby("group").plume_id.transform("count")
c["n_dates_group"] = c.groupby("group").time_utc.transform(lambda s: s.str[:10].nunique())
c.to_csv(os.path.join(RES, "held/candidates_plumes_R2.csv"), index=False)
g = c.groupby("group").agg(names=("names", "first"), subparts=("subparts", "first"), state=("state", "first"),
                           n_plumes=("plume_id", "count"), n_dates=("n_dates_group", "first"),
                           first=("time_utc", "min"), last=("time_utc", "max"),
                           any_same_year=("stale", lambda s: (~s).any()), tiers=("tier", lambda s: "".join(sorted(s))),
                           Q_median=("Q_kgph", "median"), ratio_lo_min=("ratio_lo", "min"),
                           geom_ok_all=("geom_ok", "all"), robust_R1=("tier_R1", lambda s: s.isin(["A", "B"]).all()),
                           site_note=("site_note", "first"), scope=("scope", "first"),
                           last_ry_2015=("last_ry_2015", "first")).reset_index().sort_values(["any_same_year", "n_dates"],
                                                                                        ascending=False)
g.to_csv(os.path.join(RES, "held/candidates_facilities_R2.csv"), index=False)
anon = g.drop(columns=["group", "names", "site_note"]).copy()
anon.insert(0, "candidate", [f"C{i+1:02d}" for i in range(len(anon))])
anon["sector"] = np.where(anon.subparts.str.contains("W"), "oil & gas (Subpart W)",
                          np.where(anon.subparts.str.contains("HH|TT"), "landfill",
                                   np.where(anon.subparts.str.contains("FF"), "coal mine", "other")))
anon.drop(columns=["subparts", "state"]).to_csv(os.path.join(RES, "held/candidates_anon.csv"), index=False)
print(g.drop(columns=["group"]).to_string(max_colwidth=40))
print(anon.groupby(["any_same_year", "sector", "scope", "tiers"]).size().to_string())
print("\nfacility groups:", len(g), " plumes:", len(c), " same-year groups:", int(g.any_same_year.sum()))
