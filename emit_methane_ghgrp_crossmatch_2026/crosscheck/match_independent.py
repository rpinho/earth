"""Independent second implementation of FREEZE.md "Plume set", "Matching", "Tiers".

Written without reading src/, tests/ or results/. Different code path from a vectorised
haversine: explicit loops, a latitude-sorted bisect prefilter, and the spherical law of
cosines on unit vectors (ECEF dot product), Earth radius 6371.0088 km.

Run:  .venv/bin/python -I crosscheck/match_independent.py
"""
import bisect
import csv
import glob
import json
import math
import os
from collections import Counter

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.dirname(HERE)
R_EARTH = 6371.0088
RADII = (1.0, 2.0, 3.0)
B_THRESH = 8760.0 / 720.0
CH4_COL = "Methane (CH4) emissions "
GWP = 25.0


# ---------------------------------------------------------------- geometry
def unit_vec(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    c = math.cos(la)
    return (c * math.cos(lo), c * math.sin(lo), math.sin(la))


def dist_km(u, v):
    # spherical law of cosines: cos(d) = u . v
    d = u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
    if d > 1.0:
        d = 1.0
    elif d < -1.0:
        d = -1.0
    return R_EARTH * math.acos(d)


def ring_crossings(x, y, ring):
    n = 0
    m = len(ring)
    for i in range(m):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[(i + 1) % m][0], ring[(i + 1) % m][1]
        if (y1 > y) != (y2 > y):
            xc = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xc:
                n += 1
    return n


def in_multipolygon(lon, lat, polys):
    # even-odd over all rings of each polygon (outer + holes)
    for poly in polys:
        if sum(ring_crossings(lon, lat, r) for r in poly) % 2 == 1:
            return True
    return False


def load_usa():
    d = json.load(open(os.path.join(LANE, "data/raw/ne/ne_50m_admin_0_countries.geojson")))
    polys = []
    for f in d["features"]:
        p = f["properties"]
        if p.get("ISO_A3") == "USA" or p.get("ADM0_A3") == "USA":
            g = f["geometry"]
            polys.extend(g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])
    assert polys
    return polys


# ---------------------------------------------------------------- inputs
def num(v):
    if v is None:
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def load_plumes():
    plumes = {}
    for fn in sorted(glob.glob(os.path.join(LANE, "data/raw/emit/meta/*.json"))):
        d = json.load(open(fn))
        for ft in d.get("features", []):
            if (ft.get("geometry") or {}).get("type") != "Polygon":
                continue
            p = ft["properties"]
            pid = p["Plume ID"]
            if pid in plumes:
                continue
            plumes[pid] = dict(
                plume_id=pid,
                time_utc=p["UTC Time Observed"],
                year=int(p["UTC Time Observed"][:4]),
                lat=float(p["Latitude of max concentration"]),
                lon=float(p["Longitude of max concentration"]),
                Q=num(p.get("Emissions Rate Estimate (kg/hr)")),
                sig=num(p.get("Emissions Rate Estimate Uncertainty (kg/hr)")),
            )
    return list(plumes.values())


def load_ghgrp():
    """year -> list of (facility_id, lat, lon, ch4_t_or_None)"""
    out = {}
    for y in range(2010, 2024):
        wb = openpyxl.load_workbook(
            os.path.join(LANE, f"data/raw/ghgrp/summary/ghgp_data_{y}.xlsx"), read_only=True)
        name = "Direct Point Emitters" if "Direct Point Emitters" in wb.sheetnames else "Direct Emitters"
        rows = wb[name].iter_rows(values_only=True)
        hdr = None
        for r in rows:
            if r and r[0] == "Facility Id":
                hdr = list(r)
                break
        iid, ila, ilo, ich = (hdr.index("Facility Id"), hdr.index("Latitude"),
                              hdr.index("Longitude"), hdr.index(CH4_COL))
        lst = []
        for r in rows:
            if r[iid] is None:
                continue
            la, lo = num(r[ila]), num(r[ilo])
            if la is None or lo is None:
                continue
            c = num(r[ich])
            lst.append((int(r[iid]), la, lo, None if c is None else c / GWP))
        wb.close()
        out[y] = lst
    return out


class LatIndex:
    def __init__(self, recs):
        self.recs = sorted(recs, key=lambda t: t[1])
        self.lats = [t[1] for t in self.recs]
        self.vecs = [unit_vec(t[1], t[2]) for t in self.recs]

    def within(self, lat, u, r_km):
        dlat = math.degrees(r_km / R_EARTH) + 1e-6
        i0 = bisect.bisect_left(self.lats, lat - dlat)
        i1 = bisect.bisect_right(self.lats, lat + dlat)
        for i in range(i0, i1):
            if dist_km(u, self.vecs[i]) <= r_km:
                yield self.recs[i]


# ---------------------------------------------------------------- main
def main():
    usa = load_usa()
    plumes = [p for p in load_plumes() if in_multipolygon(p["lon"], p["lat"], usa)]
    gh = load_ghgrp()
    idx = {y: LatIndex(v) for y, v in gh.items()}
    ids_by_year = {y: {t[0] for t in v} for y, v in gh.items()}

    rows = []
    moved = Counter()
    for p in sorted(plumes, key=lambda q: q["plume_id"]):
        Y = p["year"]
        ry = Y if Y <= 2023 else 2023
        stale = Y >= 2024
        u = unit_vec(p["lat"], p["lon"])
        Q = p["Q"]
        rated = Q is not None and Q > 0
        if rated:
            sr = p["sig"] if p["sig"] is not None else 0.0
            stot = math.sqrt(sr * sr + (0.5 * Q) ** 2)
            qlo = max(Q - stot, 0.0)
        else:
            stot = qlo = None
        for R in RADII:
            ryfac = {}
            for t in idx[ry].within(p["lat"], u, R):
                ryfac[t[0]] = t  # ids unique per year (checked); dict guards anyway
            n_fac = len(ryfac)
            r_sum = sum((t[3] or 0.0) for t in ryfac.values())
            r_kgph = r_sum * 1000.0 / 8760.0
            other_nonry = False
            any_site = n_fac > 0
            for y in range(2010, 2024):
                if y == ry:
                    continue
                for t in idx[y].within(p["lat"], u, R):
                    any_site = True
                    if t[0] not in ids_by_year[ry]:
                        other_nonry = True
            ratio = None
            if n_fac > 0 and r_sum > 0 and rated:
                ratio = qlo / r_kgph
            if not rated:
                tier = "NA"
            elif n_fac > 0:
                if r_sum == 0:
                    tier = "A"
                elif ratio >= B_THRESH:
                    tier = "B"
                elif ratio > 1.0:
                    tier = "C"
                else:
                    tier = "D"
            elif other_nonry:
                tier = "A"
            elif any_site:
                # only RY-listed facilities, at an other-year coordinate, are within R
                tier = "U"
                moved[R] += 1
            else:
                tier = "U"
            rows.append(dict(
                plume_id=p["plume_id"], R_km=R, time_utc=p["time_utc"], year=Y, report_year=ry,
                stale=stale, lat=p["lat"], lon=p["lon"],
                Q_kgph="" if Q is None else Q,
                sigma_tot="" if stot is None else stot,
                Q_lo="" if qlo is None else qlo,
                n_fac=n_fac, r_sum_t=r_sum, r_kgph=r_kgph,
                ratio_lo="" if ratio is None else ratio, tier=tier))

    cols = ["plume_id", "R_km", "time_utc", "year", "report_year", "stale", "lat", "lon", "Q_kgph",
            "sigma_tot", "Q_lo", "n_fac", "r_sum_t", "r_kgph", "ratio_lo", "tier"]
    with open(os.path.join(HERE, "tiers_independent.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    print(f"US plumes: {len(plumes)}  (rated Q>0: "
          f"{sum(1 for p in plumes if p['Q'] is not None and p['Q'] > 0)})")
    tiers = ["A", "B", "C", "D", "U", "NA"]
    print(f"{'R_km':>5} {'stale':>6} " + " ".join(f"{t:>4}" for t in tiers) + "  total")
    for R in RADII:
        for st in (False, True, None):
            c = Counter(r["tier"] for r in rows
                        if r["R_km"] == R and (st is None or r["stale"] == st))
            lab = "all" if st is None else str(st)
            print(f"{R:>5} {lab:>6} " + " ".join(f"{c.get(t, 0):>4}" for t in tiers)
                  + f"  {sum(c.values()):>5}")
    print("U plumes whose only in-R site is an RY-listed id at an other-year coordinate:",
          dict(moved))


if __name__ == "__main__":
    main()
