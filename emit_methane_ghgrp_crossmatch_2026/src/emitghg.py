"""Core library: load EMIT plumes and GHGRP point facilities, match, assign tiers (FREEZE.md)."""
import glob
import json
import os

import numpy as np
import pandas as pd

R_EARTH = 6371.0088
GWP_CH4 = 25.0
HOURS_YR = 8760.0
K_B = HOURS_YR / 720.0          # 30-day duration floor -> 12.17
LAST_RY = 2023
FIRST_RY = 2010
REL_SIGMA = 0.5
CH4_COL = "Methane (CH4) emissions "
BASIN_RE = r"W-ONSH|W-GB|W-LDC|W-TRANS"


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def co2e_to_kgph(co2e_t):
    """GHGRP t CO2e/yr of CH4 (GWP 25) -> average kg CH4/h."""
    return np.asarray(co2e_t, float) / GWP_CH4 * 1000.0 / HOURS_YR


def sigma_tot(q, sig_rep):
    return np.sqrt(np.asarray(sig_rep, float) ** 2 + (REL_SIGMA * np.asarray(q, float)) ** 2)


def report_year(y):
    return np.where(np.asarray(y) <= LAST_RY, np.asarray(y), LAST_RY)


# ---------------- loading ----------------
def _num(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan


def load_plumes(meta_dir):
    rows = []
    for f in sorted(glob.glob(os.path.join(meta_dir, "*.json"))):
        d = json.load(open(f))
        for ft in d["features"]:
            p = ft["properties"]
            ring = ft["geometry"]["coordinates"][0] if ft["geometry"]["type"] == "Polygon" else []
            rows.append(dict(
                plume_id=p["Plume ID"], granule=os.path.basename(f)[:-5],
                time_utc=p["UTC Time Observed"],
                lat=_num(p["Latitude of max concentration"]), lon=_num(p["Longitude of max concentration"]),
                Q=_num(p.get("Emissions Rate Estimate (kg/hr)")),
                sig_rep=_num(p.get("Emissions Rate Estimate Uncertainty (kg/hr)")),
                max_ppmm=_num(p.get("Max Plume Concentration (ppm m)")),
                wind=_num(p.get("Wind Speed (m/s)")),
                ring=json.dumps(ring)))
    df = pd.DataFrame(rows).drop_duplicates("plume_id").reset_index(drop=True)
    df["year"] = pd.to_datetime(df.time_utc).dt.year
    df["report_year"] = report_year(df.year)
    df["stale"] = df.year > LAST_RY
    df["has_rate"] = df.Q.notna() & (df.Q > 0)
    st = sigma_tot(df.Q, df.sig_rep.fillna(0))
    df["sigma_tot"] = np.where(df.has_rate, st, np.nan)
    df["Q_lo"] = np.where(df.has_rate, np.maximum(df.Q - st, 0), np.nan)
    df["Q_hi"] = np.where(df.has_rate, df.Q + st, np.nan)
    return df


def _read_point_sheet(path):
    # sheet is "Direct Emitters" in RY2010-2017 files, "Direct Point Emitters" from RY2018 (same table)
    sheet = next(n for n in pd.ExcelFile(path).sheet_names if n in ("Direct Point Emitters", "Direct Emitters"))
    raw = pd.read_excel(path, sheet, header=None, nrows=10)
    hdr = next(i for i in range(10) if str(raw.iloc[i, 0]).strip() == "Facility Id")
    d = pd.read_excel(path, sheet, header=hdr)
    return d


def load_ghgrp(summary_dir, years=range(FIRST_RY, LAST_RY + 1)):
    out = []
    for y in years:
        d = _read_point_sheet(os.path.join(summary_dir, f"ghgp_data_{y}.xlsx"))
        out.append(pd.DataFrame(dict(
            ry=y, fac_id=d["Facility Id"].astype(int), name=d["Facility Name"], state=d["State"],
            lat=pd.to_numeric(d["Latitude"], errors="coerce"), lon=pd.to_numeric(d["Longitude"], errors="coerce"),
            subparts=d["Industry Type (subparts)"].astype(str),
            ch4_co2e=pd.to_numeric(d[CH4_COL], errors="coerce").fillna(0.0))))
    g = pd.concat(out, ignore_index=True)
    # FREEZE exclusion made explicit (amendment A4): basin/system-level segments are not point-matchable.
    # A few such rows appear in the point sheet (W-ONSH RY2011-2022, W-LDC RY2011-2013); none is within 3 km of a plume.
    basin = g.subparts.str.contains(BASIN_RE, regex=True)
    return g[g.lat.notna() & g.lon.notna() & ~basin].reset_index(drop=True)


# ---------------- country test ----------------
def _pip(lon, lat, ring):
    ring = np.asarray(ring, float)
    x, y = ring[:, 0], ring[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    lon = np.asarray(lon, float)[:, None]
    lat = np.asarray(lat, float)[:, None]
    cond = (y > lat) != (y2 > lat)
    with np.errstate(divide="ignore", invalid="ignore"):
        xin = x + (lat - y) * (x2 - x) / (y2 - y)
    return (cond & (lon < xin)).sum(axis=1) % 2 == 1


_NE_CACHE = {}


def country_of(lon, lat, ne_path, codes=("USA", "MEX", "CAN")):
    if ne_path not in _NE_CACHE:
        _NE_CACHE[ne_path] = json.load(open(ne_path))
    ne = _NE_CACHE[ne_path]
    lon = np.asarray(lon, float); lat = np.asarray(lat, float)
    res = np.array(["OTHER"] * len(lon), dtype=object)
    for f in ne["features"]:
        a3 = f["properties"].get("ADM0_A3")
        if a3 not in codes:
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        inside = np.zeros(len(lon), bool)
        for poly in polys:
            ins = _pip(lon, lat, poly[0])
            for hole in poly[1:]:
                ins &= ~_pip(lon, lat, hole)
            inside |= ins
        res[inside] = a3
    return res


# ---------------- matching ----------------
def poly_dist_km(lat, lon, ring_json):
    ring = np.asarray(json.loads(ring_json), float)
    if len(ring) == 0:
        return np.nan
    if _pip([lon], [lat], ring)[0]:
        return 0.0
    return float(haversine_km(lat, lon, ring[:, 1], ring[:, 0]).min())


def classify(n_fac, r_sum_t, any_year_site, Q_lo, has_rate):
    """Tier per FREEZE.md. r_sum_t = summed reported CH4 (t CO2e) of RY facilities within R."""
    if not has_rate:
        return "NA"
    if n_fac == 0:
        return "A" if any_year_site else "U"
    r = co2e_to_kgph(r_sum_t)
    if r <= 0:
        return "A"
    ratio = Q_lo / r
    if ratio >= K_B:
        return "B"
    if ratio > 1:
        return "C"
    return "D"


def match(plumes, fac, R_km, fac_lat=None, fac_lon=None):
    """Attribute each plume jointly to all report-year point facilities within R_km.
    fac_lat/fac_lon optionally override facility coordinates (shuffle control)."""
    flat = fac.lat.values if fac_lat is None else np.asarray(fac_lat)
    flon = fac.lon.values if fac_lon is None else np.asarray(fac_lon)
    ry = fac.ry.values
    out = []
    for p in plumes.itertuples(index=False):
        d = haversine_km(p.lat, p.lon, flat, flon)
        near = d <= R_km
        cur = near & (ry == p.report_year)
        ids_cur = np.unique(fac.fac_id.values[cur])
        ry_ids = set(fac.fac_id.values[ry == p.report_year])
        # "site not reporting in RY": a facility id within R (any year) that is absent from the RY list.
        # A facility that is in the RY list but whose old coordinates fall within R does not count.
        any_site = any(i not in ry_ids for i in fac.fac_id.values[near])
        # one row per facility in the RY list (ids are unique within a year)
        r_sum = float(fac.ch4_co2e.values[cur].sum())
        tier = classify(len(ids_cur), r_sum, any_site, p.Q_lo, p.has_rate)
        r = float(co2e_to_kgph(r_sum)) if len(ids_cur) else np.nan
        out.append(dict(plume_id=p.plume_id, R_km=R_km, n_fac=len(ids_cur),
                        fac_ids=";".join(map(str, ids_cur)), r_sum_t_co2e=r_sum if len(ids_cur) else np.nan,
                        r_kgph=r, ratio_lo=(p.Q_lo / r if (len(ids_cur) and r > 0 and p.has_rate) else np.nan),
                        ratio_mid=(p.Q / r if (len(ids_cur) and r > 0 and p.has_rate) else np.nan),
                        d_min_km=float(d[cur].min()) if cur.any() else (float(d[near].min()) if any_site else np.nan),
                        any_year_site=any_site, tier=tier))
    return pd.DataFrame(out)
