"""Referee R2 checks on held outputs. Prints plume IDs, subpart codes and counts only (no names)."""
import os, sys
import numpy as np, pandas as pd
ROOT = sys.argv[1]; sys.path.insert(0, os.path.join(ROOT, "src"))
import emitghg as E
kw = dict(keep_default_na=False, na_values=[""])
H = os.path.join(ROOT, "results/held")
c = pd.read_csv(f"{H}/candidates_plumes_R2.csv", **kw)
g = pd.read_csv(f"{H}/candidates_facilities_R2.csv", **kw)
m2 = pd.read_csv(f"{H}/match_R2.csv", **kw)
pl = pd.read_csv(os.path.join(ROOT, "results/plumes_all.csv"), **kw)

print("== B ratio_lo min/median:", c[c.tier == "B"].ratio_lo.min(), c[c.tier == "B"].ratio_lo.median())
print("== groups:", len(g), " n_dates>1:", int((g.n_dates > 1).sum()), " n_plumes>1:", int((g.n_plumes > 1).sum()))
print(g[g.n_plumes > 1][["n_plumes", "n_dates", "any_same_year", "tiers"]].to_string())
print("== rated US time range:", pl[(pl.country == "USA") & pl.has_rate].time_utc.min(), pl[(pl.country == "USA") & pl.has_rate].time_utc.max())
print("== all US time range:", pl[pl.country == "USA"].time_utc.min(), pl[pl.country == "USA"].time_utc.max())

# sector buckets as in posthoc_r1
def sector(s):
    if "W-" in s: return "W"
    if "FF" in s: return "FF"
    if "HH" in s or "TT" in s: return "LF"
    return "comb"
g["sector"] = g.subparts.map(sector)
print("== groups by sector x last_ry_2015 x any_same_year x tiers")
print(g.groupby(["sector", "last_ry_2015", "any_same_year", "tiers"]).size().to_string())
print("== W subpart codes in W groups:")
print(sorted({p.strip() for s in g[g.sector == 'W'].subparts for p in s.replace('|', ',').split(',') if p.strip().startswith('W')}))
print("== subparts of 'comb' groups (codes only):")
for r in g[g.sector == "comb"].itertuples():
    print("  ", r.subparts, "| last2015:", r.last_ry_2015, "| tiers:", r.tiers, "| same-year:", r.any_same_year)
print("== tier-A plumes (plume, stale, last RY of matched sites, sector):")
fac = E.load_ghgrp(os.path.join(ROOT, "data/raw/ghgrp/summary"))
for r in c[c.tier == "A"].itertuples():
    ids = [int(i) for i in r.group.split(";")]
    yrs = sorted(set(fac[fac.fac_id.isin(ids)].ry))
    print("  ", r.plume_id, r.time_utc[:10], "stale" if r.stale else "same-year", "RY", r.report_year,
          "site years", yrs, "subparts", r.subparts, "d_km", r.d_km, "geom_ok", r.geom_ok, "tier_R1", r.tier_R1)
print("== same-year hits:")
print(c[~c.stale][["plume_id", "time_utc", "tier", "tier_R1", "ratio_lo", "d_km", "poly_km", "n_fac", "subparts"]].to_string())
print("== hits with n_fac>1:", c[c.n_fac > 1][["plume_id", "tier", "n_fac", "subparts"]].to_string())

# A4: basin rows in raw sheets and distance to any plume
raw = []
for y in range(2010, 2024):
    d = E._read_point_sheet(os.path.join(ROOT, f"data/raw/ghgrp/summary/ghgp_data_{y}.xlsx"))
    s = d["Industry Type (subparts)"].astype(str)
    b = s.str.contains(E.BASIN_RE, regex=True)
    for k in np.where(b)[0]:
        raw.append(dict(ry=y, sub=s.iloc[k], lat=d["Latitude"].iloc[k], lon=d["Longitude"].iloc[k], fid=int(d["Facility Id"].iloc[k])))
raw = pd.DataFrame(raw)
print("== A4 basin rows:", len(raw))
for code in ["W-ONSH", "W-GB", "W-LDC", "W-TRANS"]:
    s = raw[raw["sub"].str.contains(code)]
    print("  ", code, len(s), "RY", sorted(set(s.ry)))
dm = np.array([E.haversine_km(r.lat, r.lon, pl.lat.values, pl.lon.values).min() for r in raw.itertuples()])
print("  min distance basin row -> any plume (km):", dm.min().round(2))
# do basin-row facility ids also appear in non-basin rows (could create/remove any-year sites)?
print("  basin ids also present as non-basin rows:", len(set(raw.fid) & set(fac.fac_id)))

# NA plumes and selection numbers
rated = m2[m2.has_rate]; na = m2[~m2.has_rate]
print("== NA within RY fac:", int((na.n_fac > 0).sum()), "nonRY only", int(((na.n_fac == 0) & na.any_year_site).sum()),
      "frac(RY)", round((na.n_fac > 0).mean(), 3), "frac(RY or nonRY)", round(((na.n_fac > 0) | na.any_year_site).mean(), 3),
      "| rated frac(RY)", round((rated.n_fac > 0).mean(), 3), "frac(any)", round(((rated.n_fac > 0) | rated.any_year_site).mean(), 3))
# m11: any same-year tier A whose site appears only in later years?
for r in m2[(m2.tier == "A") & (~m2.stale)].itertuples():
    d = E.haversine_km(r.lat, r.lon, fac.lat.values, fac.lon.values)
    near = fac[d <= 2.0]
    print("== same-year A", r.plume_id, "RY", r.report_year, "near site years", sorted(set(near.ry)))
