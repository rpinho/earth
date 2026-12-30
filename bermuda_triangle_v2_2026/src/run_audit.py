#!/usr/bin/env python3
"""Bermuda Triangle Multi-Modality Real-Data Audit v2.1 (Referee-Hardened).

Evaluates 4 independent real primary US government datasets:
  1. NTSB Aviation Accident Database (2008-01-01 to 2026-11-30, over-water filter via Natural Earth 10m land)
  2. NOAA WMM2025 & IGRF-14 Broad-Scale Geomagnetic Models (1900-2026, unit-tested against WMM2025_TestValues.txt)
  3. NOAA NDBC Historical Buoy Wave, Wind & Pressure Records (2015-2024 UTC, 14 buoys, 1 reading/hr)
  4. NOAA AOML Global Drifter Program 6-Hour QC Trajectories (2019-2024, DOI 10.25921/7ntx-z961, drogue-stratified)
"""
from __future__ import annotations

import gzip
import json
import math
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Geod
from scipy import stats
from shapely.geometry import Point, Polygon
from shapely.ops import nearest_points, unary_union
from shapely.prepared import prep

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_sources"
RESULTS = ROOT / "results"
RESULTS.mkdir(parents=True, exist_ok=True)
GEOD = Geod(ellps="WGS84")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0088
    p1 = np.radians(lat1)
    p2 = np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2.0) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2.0) ** 2
    return 2.0 * R * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def densify_polygon(coords: list[tuple[float, float]], step_deg: float = 0.05) -> Polygon:
    """Densify straight lon/lat edges before equal-area projection so boundary == point test."""
    pts = []
    ring = list(coords) + [coords[0]]
    for (x0, y0), (x1, y1) in zip(ring[:-1], ring[1:]):
        dist = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(math.ceil(dist / step_deg)))
        for k in range(n):
            t = k / n
            pts.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0)))
    return Polygon(pts)


def poisson_ci(k: int, alpha: float = 0.05) -> tuple[float, float]:
    lo = 0.0 if k == 0 else float(stats.chi2.ppf(alpha / 2.0, 2 * k) / 2.0)
    hi = float(stats.chi2.ppf(1.0 - alpha / 2.0, 2 * (k + 1)) / 2.0)
    return lo, hi


def rate_ratio_ci(k1: int, e1: float, k2: int, e2: float) -> dict:
    r1 = k1 / e1 if e1 > 0 else 0.0
    r2 = k2 / e2 if e2 > 0 else 0.0
    rr = r1 / r2 if r2 > 0 else None
    if k1 + k2 == 0 or e1 <= 0 or e2 <= 0:
        return {"rr": rr, "ci95": [None, None], "p_two_sided": 1.0}
    n = k1 + k2
    p0 = e1 / (e1 + e2)
    pval = float(stats.binomtest(k1, n, p0).pvalue)
    p_lo = 0.0 if k1 == 0 else float(stats.beta.ppf(0.025, k1, k2 + 1))
    p_hi = 1.0 if k2 == 0 else float(stats.beta.ppf(0.975, k1 + 1, k2))
    rr_lo = (p_lo / (1.0 - p_lo)) * (e2 / e1) if p_lo < 1.0 else None
    rr_hi = (p_hi / (1.0 - p_hi)) * (e2 / e1) if p_hi < 1.0 else None
    return {
        "rr": round(rr, 4) if rr is not None else None,
        "ci95": [round(rr_lo, 4) if rr_lo is not None else None, round(rr_hi, 4) if rr_hi is not None else None],
        "p_two_sided": float(f"{pval:.4g}"),
    }


# ---------------------------------------------------------------------------
# MODALITY 1: NTSB Over-Water Aviation Accidents (2008-01-01 to 2026-11-30)
# ---------------------------------------------------------------------------
def run_ntsb_audit() -> dict:
    print("[1/4] Running NTSB Over-Water Aviation Audit (densified polygons + geodesic offshore + placeholder filter)...")
    land_gdf = gpd.read_file(RAW / "ne" / "ne_10m_land.shp")

    raw_coords = {
        "bermuda_triangle": [(-80.1918, 25.7617), (-64.7505, 32.3078), (-66.1057, 18.4655)],
        "gulf_of_mexico": [(-97.5, 24.5), (-81.0, 24.5), (-81.0, 30.5), (-97.5, 30.5)],
        "california_coast": [(-124.5, 32.0), (-117.0, 32.0), (-117.0, 38.5), (-124.5, 38.5)],
        "ne_atlantic": [(-76.0, 35.0), (-67.0, 35.0), (-67.0, 42.5), (-76.0, 42.5)],
    }
    regions_poly = {k: densify_polygon(v, step_deg=0.05) for k, v in raw_coords.items()}

    bbox_poly = Polygon([(-130, 15), (-60, 15), (-60, 46), (-130, 46)])
    land_sub_gdf = gpd.clip(land_gdf, bbox_poly)
    land_sub_wgs = unary_union(land_sub_gdf.geometry)
    land_prep_wgs = prep(land_sub_wgs)
    land_sub_eq = unary_union(land_sub_gdf.to_crs("EPSG:8857").geometry)

    # For >5 km open-water area, use region-centered Azimuthal Equidistant (preserves radial distance from coast)
    water_areas_km2 = {}
    water_areas_5km_km2 = {}
    for name, poly in regions_poly.items():
        reg_eq = gpd.GeoSeries([poly], crs="EPSG:4326").to_crs("EPSG:8857").iloc[0]
        water_areas_km2[name] = float((reg_eq.area - reg_eq.intersection(land_sub_eq).area) / 1e6)

        c = poly.centroid
        aeqd = f"+proj=aeqd +lat_0={c.y:.4f} +lon_0={c.x:.4f} +datum=WGS84 +units=m"
        reg_aeqd = gpd.GeoSeries([poly], crs="EPSG:4326").to_crs(aeqd).iloc[0]
        land_aeqd = land_sub_gdf.to_crs(aeqd)
        land_near = land_aeqd[land_aeqd.intersects(reg_aeqd.buffer(20000.0))]
        buf5_aeqd = unary_union(land_near.geometry.buffer(5000.0))
        buf5_eq = gpd.GeoSeries([buf5_aeqd], crs=aeqd).to_crs("EPSG:8857").iloc[0]
        water_areas_5km_km2[name] = float((reg_eq.area - reg_eq.intersection(buf5_eq).area) / 1e6)

    ev = pd.read_csv(
        RAW / "ntsb_events.csv",
        usecols=[
            "ev_id", "ntsb_no", "ev_type", "ev_date", "ev_year",
            "ev_city", "ev_state", "ev_country", "ev_highest_injury",
            "inj_tot_f", "dec_latitude", "dec_longitude", "latlong_acq",
        ],
        low_memory=False,
    )
    ac = pd.read_csv(
        RAW / "ntsb_aircraft.csv",
        usecols=["ev_id", "damage", "regis_no", "acft_category"],
        low_memory=False,
    )
    ac_agg = ac.groupby("ev_id").agg(
        any_damaged=("damage", lambda s: int(s.astype(str).str.upper().isin(["SUBS", "DEST"]).any())),
        any_us_reg=("regis_no", lambda s: int(s.astype(str).str.upper().str.startswith("N").any())),
    ).reset_index()
    ev = ev.merge(ac_agg, on="ev_id", how="left")
    ev["any_damaged"] = ev["any_damaged"].fillna(0).astype(int)
    ev["any_us_reg"] = ev["any_us_reg"].fillna(0).astype(int)
    ev["inj_tot_f"] = pd.to_numeric(ev["inj_tot_f"], errors="coerce").fillna(0).astype(int)
    ev["dec_latitude"] = pd.to_numeric(ev["dec_latitude"], errors="coerce")
    ev["dec_longitude"] = pd.to_numeric(ev["dec_longitude"], errors="coerce")
    ev["ev_year"] = pd.to_numeric(ev["ev_year"], errors="coerce")
    ev["ev_dt"] = pd.to_datetime(ev["ev_date"], format="%m/%d/%y %H:%M:%S", errors="coerce")

    total_ntsb_rows = int(len(ev))
    acc_raw = ev[(ev["ev_type"] == "ACC") & ev["dec_latitude"].notna() & ev["dec_longitude"].notna()].copy()
    valid_coord_mask = (
        (acc_raw["dec_latitude"] >= -90.0) & (acc_raw["dec_latitude"] <= 90.0) &
        (acc_raw["dec_longitude"] >= -180.0) & (acc_raw["dec_longitude"] <= 180.0) &
        ~((acc_raw["dec_latitude"] == 0.0) & (acc_raw["dec_longitude"] == 0.0))
    )
    n_invalid_coords = int((~valid_coord_mask).sum())
    acc = acc_raw[valid_coord_mask].copy()
    total_valid_geocoded_acc = int(len(acc))

    acc_sub = acc[
        (acc["dec_latitude"] >= 18.0) & (acc["dec_latitude"] <= 43.0) &
        (acc["dec_longitude"] >= -125.0) & (acc["dec_longitude"] <= -64.0)
    ].copy()

    # Exact geodesic distance to nearest Natural Earth 10m land point for each over-water candidate
    reg_preps = {k: prep(v) for k, v in regions_poly.items()}
    region_rows_raw = {k: [] for k in regions_poly}

    for name, poly_prep in reg_preps.items():
        minx, miny, maxx, maxy = regions_poly[name].bounds
        cand = acc_sub[
            (acc_sub["dec_longitude"] >= minx) & (acc_sub["dec_longitude"] <= maxx) &
            (acc_sub["dec_latitude"] >= miny) & (acc_sub["dec_latitude"] <= maxy)
        ]
        # Pre-clip land near this region for fast nearest_points
        reg_land = unary_union(land_sub_gdf.cx[minx - 1.5:maxx + 1.5, miny - 1.5:maxy + 1.5].geometry)
        for row in cand.itertuples(index=False):
            pt = Point(row.dec_longitude, row.dec_latitude)
            if poly_prep.contains(pt) and not land_prep_wgs.contains(pt):
                p_land, _ = nearest_points(reg_land, pt)
                _, _, dist_m = GEOD.inv(pt.x, pt.y, p_land.x, p_land.y)
                region_rows_raw[name].append((row, dist_m / 1000.0))

    # Detect suspected open-ocean placeholder clusters: >= 3 offshore (>5 km) events within 1.0 km of each other
    offshore_pts = []
    for name, items in region_rows_raw.items():
        for row, dist_km in items:
            if dist_km > 5.0:
                offshore_pts.append((row.ntsb_no, float(row.dec_latitude), float(row.dec_longitude)))
    placeholder_ntsb = set()
    placeholder_clusters = []
    visited = set()
    for idx, (nid, la, lo) in enumerate(offshore_pts):
        if nid in visited:
            continue
        cluster = [
            (nid2, la2, lo2) for (nid2, la2, lo2) in offshore_pts
            if float(haversine_km(la, lo, la2, lo2)) <= 1.0
        ]
        if len(cluster) >= 3:
            for c_id, _, _ in cluster:
                placeholder_ntsb.add(c_id)
                visited.add(c_id)
            placeholder_clusters.append({
                "center_lat": round(float(np.mean([c[1] for c in cluster])), 4),
                "center_lon": round(float(np.mean([c[2] for c in cluster])), 4),
                "count": len(cluster),
                "sample_ntsb_nos": sorted([c[0] for c in cluster])[:6],
            })

    def summarize_rows(items: list[tuple], area_km2: float, drop_placeholders: bool = True, damaged_only: bool = False) -> dict:
        rows = []
        n_dropped_ph = 0
        for r, dkm in items:
            if drop_placeholders and dkm > 5.0 and r.ntsb_no in placeholder_ntsb:
                n_dropped_ph += 1
                continue
            if damaged_only and not r.any_damaged:
                continue
            rows.append(r)
        n = len(rows)
        n_fatal = sum(1 for r in rows if (r.inj_tot_f > 0 or str(r.ev_highest_injury).upper() == "FATL"))
        tot_fat = sum(int(r.inj_tot_f) for r in rows)
        n_us = sum(int(r.any_us_reg) for r in rows)
        n_dmg = sum(int(r.any_damaged) for r in rows)
        area_100k = area_km2 / 1e5
        lo, hi = poisson_ci(n)
        flo, fhi = poisson_ci(n_fatal)
        return {
            "n_accidents": n,
            "n_damaged_accidents": n_dmg,
            "n_fatal_accidents": n_fatal,
            "total_fatalities": tot_fat,
            "n_us_registered": n_us,
            "n_placeholders_excluded": n_dropped_ph,
            "open_water_km2": round(area_km2, 1),
            "acc_per_100k_km2": round(n / area_100k, 2),
            "acc_per_100k_km2_ci95": [round(lo / area_100k, 2), round(hi / area_100k, 2)],
            "fatal_per_100k_km2": round(n_fatal / area_100k, 2),
            "fatal_per_100k_km2_ci95": [round(flo / area_100k, 2), round(fhi / area_100k, 2)],
        }

    summary = {}
    for name, items in region_rows_raw.items():
        off5 = [(r, d) for r, d in items if d > 5.0]
        summary[name] = {
            "all_over_water_clean": summarize_rows(items, water_areas_km2[name], drop_placeholders=True, damaged_only=False),
            "offshore_gt_5km_clean": summarize_rows(off5, water_areas_5km_km2[name], drop_placeholders=True, damaged_only=False),
            "offshore_gt_5km_damaged_only": summarize_rows(off5, water_areas_5km_km2[name], drop_placeholders=True, damaged_only=True),
            "offshore_gt_5km_raw_unfiltered": summarize_rows(off5, water_areas_5km_km2[name], drop_placeholders=False, damaged_only=False),
        }

    comparisons = {}
    ctrl_names = ["gulf_of_mexico", "california_coast", "ne_atlantic"]
    for ctrl in ctrl_names:
        comparisons[f"triangle_vs_{ctrl}"] = {
            "all_over_water_clean_total": rate_ratio_ci(
                summary["bermuda_triangle"]["all_over_water_clean"]["n_accidents"],
                summary["bermuda_triangle"]["all_over_water_clean"]["open_water_km2"],
                summary[ctrl]["all_over_water_clean"]["n_accidents"],
                summary[ctrl]["all_over_water_clean"]["open_water_km2"],
            ),
            "offshore_5km_clean_total": rate_ratio_ci(
                summary["bermuda_triangle"]["offshore_gt_5km_clean"]["n_accidents"],
                summary["bermuda_triangle"]["offshore_gt_5km_clean"]["open_water_km2"],
                summary[ctrl]["offshore_gt_5km_clean"]["n_accidents"],
                summary[ctrl]["offshore_gt_5km_clean"]["open_water_km2"],
            ),
            "offshore_5km_clean_fatal": rate_ratio_ci(
                summary["bermuda_triangle"]["offshore_gt_5km_clean"]["n_fatal_accidents"],
                summary["bermuda_triangle"]["offshore_gt_5km_clean"]["open_water_km2"],
                summary[ctrl]["offshore_gt_5km_clean"]["n_fatal_accidents"],
                summary[ctrl]["offshore_gt_5km_clean"]["open_water_km2"],
            ),
            "offshore_5km_damaged_only": rate_ratio_ci(
                summary["bermuda_triangle"]["offshore_gt_5km_damaged_only"]["n_accidents"],
                summary["bermuda_triangle"]["offshore_gt_5km_damaged_only"]["open_water_km2"],
                summary[ctrl]["offshore_gt_5km_damaged_only"]["n_accidents"],
                summary[ctrl]["offshore_gt_5km_damaged_only"]["open_water_km2"],
            ),
        }

    for key in ["all_over_water_clean", "offshore_gt_5km_clean", "offshore_gt_5km_damaged_only"]:
        c_n = sum(summary[c][key]["n_accidents"] for c in ctrl_names)
        c_f = sum(summary[c][key]["n_fatal_accidents"] for c in ctrl_names)
        c_a = sum(summary[c][key]["open_water_km2"] for c in ctrl_names)
        comparisons[f"triangle_vs_pooled_controls_{key}"] = {
            "total": rate_ratio_ci(
                summary["bermuda_triangle"][key]["n_accidents"],
                summary["bermuda_triangle"][key]["open_water_km2"],
                c_n, c_a,
            ),
            "fatal": rate_ratio_ci(
                summary["bermuda_triangle"][key]["n_fatal_accidents"],
                summary["bermuda_triangle"][key]["open_water_km2"],
                c_f, c_a,
            ),
            "pooled_ctrl_acc_per_100k_km2": round(c_n / (c_a / 1e5), 2),
            "pooled_ctrl_fatal_per_100k_km2": round(c_f / (c_a / 1e5), 2),
        }

    return {
        "source": "NTSB Aviation Accident Database (avall.mdb exported 2026-12-01)",
        "date_range": [
            str(acc["ev_dt"].min().date()),
            str(acc["ev_dt"].max().date()),
        ],
        "total_ntsb_events": total_ntsb_rows,
        "total_valid_geocoded_accidents": total_valid_geocoded_acc,
        "invalid_out_of_range_coords_excluded": n_invalid_coords,
        "placeholder_ocean_coords_detected": placeholder_clusters,
        "acft_missing_coding_note": "Excluded from headline rates because avall.mdb contains zero 'Y' values in acft_missing across 2009-2018.",
        "regions": summary,
        "comparisons": comparisons,
    }


# ---------------------------------------------------------------------------
# MODALITY 2: NOAA WMM2025 & IGRF-14 Broad-Scale Geomagnetic Audit (1900-2026)
# ---------------------------------------------------------------------------
def load_wmm_cof(path: Path) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    nmax = 12
    g = np.zeros((nmax + 1, nmax + 1))
    h = np.zeros((nmax + 1, nmax + 1))
    dg = np.zeros((nmax + 1, nmax + 1))
    dh = np.zeros((nmax + 1, nmax + 1))
    lines = path.read_text().splitlines()
    epoch = float(lines[0].split()[0])
    for line in lines[1:]:
        parts = line.split()
        if len(parts) < 6 or parts[0].startswith("9999"):
            continue
        n, m = int(parts[0]), int(parts[1])
        if n <= nmax:
            g[n, m] = float(parts[2])
            h[n, m] = float(parts[3])
            dg[n, m] = float(parts[4])
            dh[n, m] = float(parts[5])
    return epoch, g, h, dg, dh


def load_igrf14(path: Path) -> tuple[list[float], dict[float, tuple[np.ndarray, np.ndarray]], tuple[np.ndarray, np.ndarray]]:
    lines = [ln.strip() for ln in path.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    hdr = None
    data_start = 0
    for i, ln in enumerate(lines):
        if ln.startswith("g/h"):
            hdr = ln.split()
            data_start = i + 1
            break
    epochs = [float(x) for x in hdr[3:-1]]
    nmax = 13
    models = {ep: (np.zeros((nmax + 1, nmax + 1)), np.zeros((nmax + 1, nmax + 1))) for ep in epochs}
    sv_g = np.zeros((nmax + 1, nmax + 1))
    sv_h = np.zeros((nmax + 1, nmax + 1))
    for ln in lines[data_start:]:
        parts = ln.split()
        gh, n, m = parts[0], int(parts[1]), int(parts[2])
        vals = [float(x) for x in parts[3:-1]]
        sv = float(parts[-1])
        for ep, v in zip(epochs, vals):
            if gh == "g":
                models[ep][0][n, m] = v
            else:
                models[ep][1][n, m] = v
        if gh == "g":
            sv_g[n, m] = sv
        else:
            sv_h[n, m] = sv
    return epochs, models, (sv_g, sv_h)


def geomagnetic_declination(lat_deg: float, lon_deg: float, alt_km: float, g: np.ndarray, h: np.ndarray) -> float:
    a_wgs = 6378.137
    b_wgs = 6356.7523142
    a_ref = 6371.2
    phi = math.radians(lat_deg)
    lam = math.radians(lon_deg)
    sp, cp = math.sin(phi), math.cos(phi)

    rc = a_wgs / math.sqrt(1.0 - (1.0 - (b_wgs / a_wgs) ** 2) * sp * sp)
    xp = (rc + alt_km) * cp
    zp = (rc * (b_wgs / a_wgs) ** 2 + alt_km) * sp
    r = math.hypot(xp, zp)
    phi_gc = math.atan2(zp, xp)
    theta = math.pi / 2.0 - phi_gc
    st = max(1e-10, math.sin(theta))
    ct = math.cos(theta)

    nmax = g.shape[0] - 1
    P = np.zeros((nmax + 1, nmax + 1))
    dP = np.zeros((nmax + 1, nmax + 1))
    P[0, 0] = 1.0
    P[1, 0] = ct
    dP[1, 0] = -st
    P[1, 1] = st
    dP[1, 1] = ct

    for n in range(2, nmax + 1):
        for m in range(0, n + 1):
            if n == m:
                factor = math.sqrt((2 * n - 1) / (2 * n))
                P[n, m] = factor * st * P[n - 1, m - 1]
                dP[n, m] = factor * (st * dP[n - 1, m - 1] + ct * P[n - 1, m - 1])
            elif m == n - 1:
                P[n, m] = math.sqrt(2 * n - 1) * ct * P[n - 1, m]
                dP[n, m] = math.sqrt(2 * n - 1) * (ct * dP[n - 1, m] - st * P[n - 1, m])
            else:
                k1 = (2 * n - 1) / math.sqrt(n * n - m * m)
                k2 = math.sqrt(((n - 1) ** 2 - m * m) / (n * n - m * m))
                P[n, m] = k1 * ct * P[n - 1, m] - k2 * P[n - 2, m]
                dP[n, m] = k1 * (ct * dP[n - 1, m] - st * P[n - 1, m]) - k2 * dP[n - 2, m]

    cos_m = np.cos(np.arange(nmax + 1) * lam)
    sin_m = np.sin(np.arange(nmax + 1) * lam)

    Bx_gc = 0.0
    By_gc = 0.0
    Bz_gc = 0.0
    ar = a_ref / r
    ar_pow = ar * ar
    for n in range(1, nmax + 1):
        ar_pow *= ar
        for m in range(0, n + 1):
            gnm = g[n, m]
            hnm = h[n, m]
            c = gnm * cos_m[m] + hnm * sin_m[m]
            s = gnm * sin_m[m] - hnm * cos_m[m]
            Bx_gc += ar_pow * c * dP[n, m]
            By_gc += ar_pow * m * s * P[n, m] / st
            Bz_gc -= (n + 1) * ar_pow * c * P[n, m]

    psi = phi - phi_gc
    X = Bx_gc * math.cos(psi) + Bz_gc * math.sin(psi)
    return math.degrees(math.atan2(By_gc, X))


def get_igrf_gh(year: float, epochs: list[float], models: dict, sv: tuple) -> tuple[np.ndarray, np.ndarray]:
    if year >= epochs[-1]:
        dt = year - epochs[-1]
        g0, h0 = models[epochs[-1]]
        return g0 + dt * sv[0], h0 + dt * sv[1]
    for i in range(len(epochs) - 1):
        if epochs[i] <= year <= epochs[i + 1]:
            f = (year - epochs[i]) / (epochs[i + 1] - epochs[i])
            g0, h0 = models[epochs[i]]
            g1, h1 = models[epochs[i + 1]]
            return g0 + f * (g1 - g0), h0 + f * (h1 - h0)
    return models[epochs[0]]


def run_geomagnetic_audit() -> dict:
    print("[2/4] Running NOAA WMM2025 & IGRF-14 Broad-Scale Geomagnetic Audit (1900-2026)...")
    wmm_epoch, wg, wh, wdg, wdh = load_wmm_cof(RAW / "wmm2025" / "WMM2025COF" / "WMM2025.COF")

    test_errs = []
    for ln in (RAW / "wmm2025" / "WMM2025COF" / "WMM2025_TestValues.txt").read_text().splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        p = ln.split()
        yr, alt, lat, lon, expected_dec = float(p[0]), float(p[1]), float(p[2]), float(p[3]), float(p[4])
        dt = yr - wmm_epoch
        pred_dec = geomagnetic_declination(lat, lon, alt, wg + dt * wdg, wh + dt * wdh)
        diff = ((pred_dec - expected_dec + 180.0) % 360.0) - 180.0
        test_errs.append(abs(diff))
    max_wmm_err = float(max(test_errs))
    assert max_wmm_err < 0.02

    # Load archived NOAA live API spot-check JSON
    api_json = json.loads((RAW / "noaa_wmm_api_spotcheck.json").read_text())
    api_row = api_json["result"][0]
    spot_2025 = geomagnetic_declination(float(api_row["latitude"]), float(api_row["longitude"]), 0.0, wg, wh)
    api_dec = float(api_row["declination"])

    epochs, models, sv = load_igrf14(RAW / "igrf14coeffs.txt")

    def find_zero_year(lat: float, lon: float, y0: float = 1950.0, y1: float = 1975.0) -> float:
        lo, hi = y0, y1
        d_lo = geomagnetic_declination(lat, lon, 0.0, *get_igrf_gh(lo, epochs, models, sv))
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            d_mid = geomagnetic_declination(lat, lon, 0.0, *get_igrf_gh(mid, epochs, models, sv))
            if (d_lo > 0 and d_mid > 0) or (d_lo < 0 and d_mid < 0):
                lo, d_lo = mid, d_mid
            else:
                hi = mid
        return round(0.5 * (lo + hi), 2)

    # Exact polygon edge at 25.0N along Miami (-80.1918, 25.7617) -> San Juan (-66.1057, 18.4655)
    t_25 = (25.0 - 25.7617) / (18.4655 - 25.7617)
    edge_lon_25N = -80.1918 + t_25 * (-66.1057 - (-80.1918))
    exit_year_25N = find_zero_year(25.0, edge_lon_25N, 1945.0, 1965.0)
    exit_year_miami_whole_triangle = find_zero_year(25.7617, -80.1918, 1955.0, 1975.0)

    agonic_history = []
    for yr in list(range(1900, 2025, 5)) + [2025, 2026]:
        g, h = get_igrf_gh(float(yr), epochs, models, sv)
        lo, hi = -110.0, -50.0
        d_lo = geomagnetic_declination(25.0, lo, 0.0, g, h)
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            d_mid = geomagnetic_declination(25.0, mid, 0.0, g, h)
            if (d_lo > 0 and d_mid > 0) or (d_lo < 0 and d_mid < 0):
                lo, d_lo = mid, d_mid
            else:
                hi = mid
        agonic_lon_25n = round(0.5 * (lo + hi), 3)
        dec_miami = round(geomagnetic_declination(25.7617, -80.1918, 0.0, g, h), 3)
        agonic_history.append({
            "year": yr,
            "agonic_lon_at_25N": agonic_lon_25n,
            "miami_declination_deg": dec_miami,
            "triangle_center_declination_deg": round(geomagnetic_declination(25.5, -70.3, 0.0, g, h), 3),
        })

    tri_poly = Polygon([(-80.1918, 25.7617), (-64.7505, 32.3078), (-66.1057, 18.4655)])
    dt26 = 2026.0 - wmm_epoch
    g26, h26 = wg + dt26 * wdg, wh + dt26 * wdh
    g25, h25 = wg, wh

    tri_decs, natl_decs, tri_grads, natl_grads, tri_svs, natl_svs = [], [], [], [], [], []
    for lat in np.arange(15.0, 50.5, 1.0):
        for lon in np.arange(-85.0, -9.5, 1.0):
            d26 = geomagnetic_declination(lat, lon, 0.0, g26, h26)
            d25 = geomagnetic_declination(lat, lon, 0.0, g25, h25)
            sv_yr = abs(d26 - d25)
            d_n = geomagnetic_declination(lat + 0.5, lon, 0.0, g26, h26)
            d_s = geomagnetic_declination(lat - 0.5, lon, 0.0, g26, h26)
            d_e = geomagnetic_declination(lat, lon + 0.5, 0.0, g26, h26)
            d_w = geomagnetic_declination(lat, lon - 0.5, 0.0, g26, h26)
            grad_100km = math.hypot((d_n - d_s) / 111.132, (d_e - d_w) / (111.320 * math.cos(math.radians(lat)))) * 100.0
            if tri_poly.contains(Point(lon, lat)):
                tri_decs.append(d26); tri_grads.append(grad_100km); tri_svs.append(sv_yr)
            else:
                natl_decs.append(d26); natl_grads.append(grad_100km); natl_svs.append(sv_yr)

    landmarks_2026 = {
        nm: round(geomagnetic_declination(la, lo, 0.0, g26, h26), 2)
        for nm, (la, lo) in [
            ("Miami", (25.7617, -80.1918)),
            ("Bermuda", (32.3078, -64.7505)),
            ("San Juan", (18.4655, -66.1057)),
            ("Triangle Center", (25.5, -70.3)),
        ]
    }
    ag_2026 = agonic_history[-1]["agonic_lon_at_25N"]
    dist_miami_km = float(haversine_km(25.7617, -80.1918, 25.0, ag_2026))

    return {
        "source": "NOAA NCEI WMM2025 (WMM2025.COF) + IGRF-14 (igrf14coeffs.txt, 1900-2030)",
        "scope_note": "Broad-scale main-field spherical harmonic models (degree 12-13); does not measure localized crustal anomalies or transient geomagnetic storms.",
        "wmm2025_unit_test_points": len(test_errs),
        "wmm2025_unit_test_max_abs_err_deg": round(max_wmm_err, 5),
        "wmm2025_archived_api_spotcheck": {
            "archived_file": "raw_sources/noaa_wmm_api_spotcheck.json",
            "lat": float(api_row["latitude"]),
            "lon": float(api_row["longitude"]),
            "year": float(api_row["date"]),
            "computed_deg": round(spot_2025, 5),
            "noaa_api_deg": api_dec,
            "abs_diff_deg": round(abs(spot_2025 - api_dec), 5),
        },
        "agonic_exit_year_at_25N": exit_year_25N,
        "agonic_exit_year_whole_triangle_miami": exit_year_miami_whole_triangle,
        "landmarks_2026_declination_deg": landmarks_2026,
        "agonic_line_2026_lon_at_25N": ag_2026,
        "distance_miami_to_agonic_2026_km": round(dist_miami_km, 1),
        "distance_miami_to_agonic_2026_miles": round(dist_miami_km * 0.621371, 1),
        "agonic_history_1900_2026": agonic_history,
        "grid_2026_comparison": {
            "triangle_n_pts": len(tri_decs),
            "natl_outside_n_pts": len(natl_decs),
            "triangle_declination_range_deg": [round(float(min(tri_decs)), 2), round(float(max(tri_decs)), 2)],
            "triangle_mean_grad_deg_per_100km": round(float(np.mean(tri_grads)), 3),
            "natl_mean_grad_deg_per_100km": round(float(np.mean(natl_grads)), 3),
            "triangle_max_grad_deg_per_100km": round(float(np.max(tri_grads)), 3),
            "natl_max_grad_deg_per_100km": round(float(np.max(natl_grads)), 3),
            "triangle_mean_sv_deg_per_yr": round(float(np.mean(tri_svs)), 3),
            "natl_mean_sv_deg_per_yr": round(float(np.mean(natl_svs)), 3),
        },
    }


# ---------------------------------------------------------------------------
# MODALITY 3: NOAA NDBC Historical Buoys (2015-2024 UTC, 1st reading/hr)
# ---------------------------------------------------------------------------
NDBC_STATIONS = {
    # Strictly inside the Miami-Bermuda-San Juan polygon
    "41046": {"group": "triangle_region", "inside_polygon": True, "name": "East Bahamas"},
    "41047": {"group": "triangle_region", "inside_polygon": True, "name": "NE Bahamas"},
    # Perimeter / apex buoys (110-240 km outside polygon edges)
    "41048": {"group": "triangle_region", "inside_polygon": False, "name": "West Bermuda (Perimeter)"},
    "41049": {"group": "triangle_region", "inside_polygon": False, "name": "South Bermuda (Perimeter)"},
    "41010": {"group": "triangle_region", "inside_polygon": False, "name": "Canaveral East (Perimeter)"},
    "41043": {"group": "triangle_region", "inside_polygon": False, "name": "NE Puerto Rico (Perimeter)"},
    # Controls
    "42001": {"group": "gulf_control", "inside_polygon": False, "name": "Mid Gulf"},
    "42002": {"group": "gulf_control", "inside_polygon": False, "name": "West Gulf"},
    "42003": {"group": "gulf_control", "inside_polygon": False, "name": "East Gulf"},
    "42039": {"group": "gulf_control", "inside_polygon": False, "name": "Pensacola"},
    "41002": {"group": "natl_control", "inside_polygon": False, "name": "South Hatteras"},
    "44008": {"group": "natl_control", "inside_polygon": False, "name": "Nantucket"},
    "44011": {"group": "natl_control", "inside_polygon": False, "name": "Georges Bank"},
    "44014": {"group": "natl_control", "inside_polygon": False, "name": "Virginia Beach"},
}


def parse_ndbc_station(st: str) -> tuple[pd.DataFrame, int]:
    files = sorted((RAW / "ndbc").glob(f"{st}h*.txt.gz"))
    frames = []
    for f in files:
        with gzip.open(f, "rt", encoding="utf-8", errors="ignore") as fh:
            lines = fh.readlines()
        if len(lines) < 3:
            continue
        header = lines[0].lstrip("#").split()
        rows = [ln.split()[:14] for ln in lines[2:] if len(ln.split()) >= 13]
        if not rows:
            continue
        df = pd.DataFrame(rows, columns=header[:14])
        df["yr"] = pd.to_numeric(df.iloc[:, 0], errors="coerce")
        df["mo"] = pd.to_numeric(df.iloc[:, 1], errors="coerce")
        df["dy"] = pd.to_numeric(df.iloc[:, 2], errors="coerce")
        df["hr"] = pd.to_numeric(df.iloc[:, 3], errors="coerce")
        df["mn"] = pd.to_numeric(df.iloc[:, 4], errors="coerce")
        # Strictly enforce 2015-2024 UTC
        df = df[(df["yr"] >= 2015) & (df["yr"] <= 2024)]
        for col in ["WSPD", "GST", "WVHT", "DPD", "PRES"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        df.loc[df["WVHT"] >= 90.0, "WVHT"] = np.nan
        df.loc[df["DPD"] >= 90.0, "DPD"] = np.nan
        df.loc[df["WSPD"] >= 90.0, "WSPD"] = np.nan
        df.loc[df["GST"] >= 90.0, "GST"] = np.nan
        df.loc[(df["PRES"] >= 9000.0) | (df["PRES"] < 850.0), "PRES"] = np.nan
        # Pair WVHT and DPD at the exact same raw timestamp BEFORE hourly downsampling
        df["STEEP_FLAG"] = np.where(
            df["WVHT"].notna() & df["DPD"].notna() & (df["DPD"] > 2.0),
            ((df["WVHT"] >= 4.0) & ((df["WVHT"] / (1.56 * (df["DPD"] ** 2))) >= 0.045)).astype(float),
            np.nan,
        )
        frames.append(df[["yr", "mo", "dy", "hr", "mn", "WSPD", "GST", "WVHT", "DPD", "PRES", "STEEP_FLAG"]])

    if not frames:
        return pd.DataFrame(), 0
    full = pd.concat(frames, ignore_index=True).dropna(subset=["yr", "mo", "dy", "hr", "mn"])
    full = full.sort_values(["yr", "mo", "dy", "hr", "mn"])
    # Standardize cadence by taking the FIRST valid observation in each UTC hour (eliminates 10-min max bias)
    hourly = full.groupby(["yr", "mo", "dy", "hr"], as_index=False).agg(
        WVHT=("WVHT", "first"),
        GST=("GST", "first"),
        PRES=("PRES", "first"),
        STEEP_FLAG=("STEEP_FLAG", "first"),
    )
    hourly["dt"] = pd.to_datetime(
        dict(year=hourly["yr"].astype(int), month=hourly["mo"].astype(int),
             day=hourly["dy"].astype(int), hour=hourly["hr"].astype(int)),
        errors="coerce",
    )
    hourly = hourly.dropna(subset=["dt"]).sort_values("dt").reset_index(drop=True)
    return hourly, len(files)


def run_ndbc_audit() -> dict:
    print("[3/4] Running NOAA NDBC Buoy Wave, Wind & Pressure Audit (2015-2024 UTC, 1st reading/hr)...")
    station_stats = {}
    total_station_years = 0

    for st, meta in NDBC_STATIONS.items():
        df, n_files = parse_ndbc_station(st)
        total_station_years += n_files
        if df.empty:
            continue
        wv = df["WVHT"].dropna()
        n_wv = int(len(wv))
        gt6 = int((wv > 6.0).sum())
        gt8 = int((wv > 8.0).sum())

        st_flag = df["STEEP_FLAG"].dropna()
        n_steep_valid = int(len(st_flag))
        n_steep = int((st_flag == 1.0).sum())

        gst = df["GST"].dropna()
        n_gst = int(len(gst))
        gst20 = int((gst > 20.0).sum())

        p_df = df[["dt", "PRES"]].dropna().copy()
        p_df["dt_diff_3"] = p_df["dt"].diff(3).dt.total_seconds() / 3600.0
        p_df["dp_3h"] = p_df["PRES"].diff(3)
        valid_3h = p_df[p_df["dt_diff_3"] == 3.0]
        drop_6hpa_3h = int((valid_3h["dp_3h"] <= -6.0).sum())

        station_stats[st] = {
            "station": st,
            "name": meta["name"],
            "group": meta["group"],
            "inside_polygon": meta["inside_polygon"],
            "station_years_files": n_files,
            "n_wave_hours": n_wv,
            "wvht_mean_m": round(float(wv.mean()), 3),
            "wvht_p99_m": round(float(wv.quantile(0.99)), 2),
            "wvht_max_m": round(float(wv.max()), 2),
            "hours_hs_gt_6m": gt6,
            "rate_hs_gt_6m_per_10k_hrs": round(1e4 * gt6 / n_wv, 2) if n_wv else 0.0,
            "hours_hs_gt_8m": gt8,
            "rate_hs_gt_8m_per_10k_hrs": round(1e4 * gt8 / n_wv, 2) if n_wv else 0.0,
            "n_steep_valid_hours": n_steep_valid,
            "hours_steep_ge4m_S045": n_steep,
            "rate_steep_per_10k_hrs": round(1e4 * n_steep / n_steep_valid, 2) if n_steep_valid else 0.0,
            "n_gust_hours": n_gst,
            "hours_gust_gt_20ms": gst20,
            "rate_gust_gt_20ms_per_10k_hrs": round(1e4 * gst20 / n_gst, 2) if n_gst else 0.0,
            "n_pres_3h_pairs": int(len(valid_3h)),
            "hours_dp_le_neg6hpa_3h": drop_6hpa_3h,
            "rate_dp_neg6hpa_3h_per_10k_hrs": round(1e4 * drop_6hpa_3h / len(valid_3h), 2) if len(valid_3h) else 0.0,
        }

    def agg_group(rows: list[dict]) -> dict:
        tot_wv = sum(r["n_wave_hours"] for r in rows)
        tot_gt6 = sum(r["hours_hs_gt_6m"] for r in rows)
        tot_gt8 = sum(r["hours_hs_gt_8m"] for r in rows)
        tot_st_n = sum(r["n_steep_valid_hours"] for r in rows)
        tot_st = sum(r["hours_steep_ge4m_S045"] for r in rows)
        tot_gst = sum(r["n_gust_hours"] for r in rows)
        tot_g20 = sum(r["hours_gust_gt_20ms"] for r in rows)
        tot_p3 = sum(r["n_pres_3h_pairs"] for r in rows)
        tot_dp6 = sum(r["hours_dp_le_neg6hpa_3h"] for r in rows)
        return {
            "n_stations": len(rows),
            "stations": [r["station"] for r in rows],
            "total_wave_hours": tot_wv,
            "mean_station_wvht_m": round(float(np.mean([r["wvht_mean_m"] for r in rows])), 3),
            "mean_station_p99_wvht_m": round(float(np.mean([r["wvht_p99_m"] for r in rows])), 2),
            "max_observed_wvht_m": round(float(max(r["wvht_max_m"] for r in rows)), 2),
            "pooled_rate_hs_gt_6m_per_10k_hrs": round(1e4 * tot_gt6 / tot_wv, 2),
            "pooled_rate_hs_gt_8m_per_10k_hrs": round(1e4 * tot_gt8 / tot_wv, 2),
            "pooled_rate_steep_per_10k_hrs": round(1e4 * tot_st / tot_st_n, 2),
            "pooled_rate_gust_gt_20ms_per_10k_hrs": round(1e4 * tot_g20 / tot_gst, 2),
            "pooled_rate_dp_neg6hpa_3h_per_10k_hrs": round(1e4 * tot_dp6 / tot_p3, 2),
        }

    tri_in = [r for r in station_stats.values() if r["inside_polygon"]]
    tri_all = [r for r in station_stats.values() if r["group"] == "triangle_region"]
    gulf_rows = [r for r in station_stats.values() if r["group"] == "gulf_control"]
    natl_rows = [r for r in station_stats.values() if r["group"] == "natl_control"]

    groups = {
        "triangle_interior_2": agg_group(tri_in),
        "triangle_region_6": agg_group(tri_all),
        "gulf_control": agg_group(gulf_rows),
        "natl_control": agg_group(natl_rows),
    }

    mw_tests = {}
    for gname, grows in [("triangle_interior_2", tri_in), ("triangle_region_6", tri_all)]:
        for cname, crows in [("gulf_control", gulf_rows), ("natl_control", natl_rows)]:
            u, p = stats.mannwhitneyu(
                [r["rate_hs_gt_6m_per_10k_hrs"] for r in grows],
                [r["rate_hs_gt_6m_per_10k_hrs"] for r in crows],
                alternative="two-sided",
            )
            mw_tests[f"hs_gt_6m_{gname}_vs_{cname}"] = {"u_stat": float(u), "p_two_sided": round(float(p), 4)}

    return {
        "source": "NOAA NDBC Historical Standard Meteorological Data (2015-2024 UTC, first valid reading per hour)",
        "total_station_years": total_station_years,
        "total_wave_hours_all_stations": sum(r["n_wave_hours"] for r in station_stats.values()),
        "groups": groups,
        "mann_whitney_station_tests": mw_tests,
        "stations": station_stats,
    }


# ---------------------------------------------------------------------------
# MODALITY 4: NOAA AOML GDP Drifters (Un-censored, Non-overlapping, Drogue-Stratified)
# ---------------------------------------------------------------------------
def run_gdp_audit() -> dict:
    print("[4/4] Running NOAA AOML GDP Drifter Audit (un-censored, non-overlapping 72h, drogue-stratified)...")
    tri_poly = prep(densify_polygon([(-80.1918, 25.7617), (-64.7505, 32.3078), (-66.1057, 18.4655)], step_deg=0.05))

    def load_box(prefix: str) -> pd.DataFrame:
        dfs = [pd.read_csv(f, skiprows=[1], low_memory=False) for f in sorted((RAW / "gdp").glob(f"gdp_{prefix}_*.csv"))]
        full = pd.concat(dfs, ignore_index=True)
        for col in ["latitude", "longitude", "vn", "ve"]:
            full[col] = pd.to_numeric(full[col], errors="coerce")
        full = full.dropna(subset=["ID", "time", "latitude", "longitude", "vn", "ve"])
        full = full[(full["vn"].abs() < 5.0) & (full["ve"].abs() < 5.0)]
        full["speed_ms"] = np.hypot(full["vn"], full["ve"])
        full["dt"] = pd.to_datetime(full["time"], utc=True, errors="coerce")
        full["drogue_lost_dt"] = pd.to_datetime(full["drogue_lost_date"], utc=True, errors="coerce")
        full = full.dropna(subset=["dt"]).sort_values(["ID", "dt"]).drop_duplicates(["ID", "dt"])
        # Drogued if drogue_lost_dt is NaT (never lost) OR dt < drogue_lost_dt
        full["is_drogued"] = full["drogue_lost_dt"].isna() | (full["dt"] < full["drogue_lost_dt"])
        return full

    bt_box = load_box("bermuda_triangle_box")
    gulf_box = load_box("gulf_of_mexico")
    ne_box = load_box("ne_atlantic")
    cal_box = load_box("california_coast")

    total_downloaded_box_fixes = int(len(bt_box) + len(gulf_box) + len(ne_box) + len(cal_box))

    # Build uncensored trajectory lookup on the FULL box before filtering by start-point membership
    def analyze_region(full_box: pd.DataFrame, start_mask: np.ndarray, drogue_filter: str = "all") -> dict:
        if drogue_filter == "drogued":
            sub_fixes = full_box[start_mask & full_box["is_drogued"]]
        elif drogue_filter == "undrogued":
            sub_fixes = full_box[start_mask & (~full_box["is_drogued"])]
        else:
            sub_fixes = full_box[start_mask]

        if len(sub_fixes) == 0:
            return {"n_6h_fixes": 0, "n_unique_drifters": 0, "n_72h_windows": 0}

        spd = sub_fixes["speed_ms"].to_numpy()
        frac_drogued = float(sub_fixes["is_drogued"].mean())

        # Non-overlapping windows: step=4 (24h), step=12 (72h), tracked across full_box (no boundary censoring!)
        work = full_box.copy()
        work["_in_start"] = start_mask
        if drogue_filter == "drogued":
            work["_drogue_ok"] = work["is_drogued"]
        elif drogue_filter == "undrogued":
            work["_drogue_ok"] = ~work["is_drogued"]
        else:
            work["_drogue_ok"] = True

        d24_end, d72_end, d72_max = [], [], []
        drifters_24, drifters_72 = set(), set()

        for did, grp in work.groupby("ID", sort=False):
            n = len(grp)
            if n < 5:
                continue
            ts = (grp["dt"] - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().to_numpy()
            lats = grp["latitude"].to_numpy()
            lons = grp["longitude"].to_numpy()
            in_s = grp["_in_start"].to_numpy()
            dok = grp["_drogue_ok"].to_numpy()

            # Strictly non-overlapping 24h windows (full-window drogue check when stratified)
            i = 0
            while i < n - 4:
                if in_s[i] and bool(np.all(dok[i:i + 5])) and abs((ts[i + 4] - ts[i]) - 86400.0) < 600.0:
                    d24_end.append(float(haversine_km(lats[i], lons[i], lats[i + 4], lons[i + 4])))
                    drifters_24.add(did)
                    i += 4
                else:
                    i += 1

            # Strictly non-overlapping 72h windows (full-window drogue check when stratified)
            i = 0
            while i < n - 12:
                if in_s[i] and bool(np.all(dok[i:i + 13])) and abs((ts[i + 12] - ts[i]) - 259200.0) < 600.0:
                    end_d = float(haversine_km(lats[i], lons[i], lats[i + 12], lons[i + 12]))
                    seg_d = haversine_km(lats[i], lons[i], lats[i + 1:i + 13], lons[i + 1:i + 13])
                    d72_end.append(end_d)
                    d72_max.append(float(np.max(seg_d)))
                    drifters_72.add(did)
                    i += 12
                else:
                    i += 1

        res = {
            "n_6h_fixes": int(len(sub_fixes)),
            "n_unique_drifters": int(sub_fixes["ID"].nunique()),
            "frac_drogued_15m": round(frac_drogued, 4),
            "speed_mean_ms": round(float(np.mean(spd)), 3),
            "speed_median_ms": round(float(np.median(spd)), 3),
            "speed_p95_ms": round(float(np.percentile(spd, 95)), 3),
            "speed_max_ms": round(float(np.max(spd)), 3),
            "speed_p95_mph": round(float(np.percentile(spd, 95)) * 2.23694, 2),
            "speed_max_mph": round(float(np.max(spd)) * 2.23694, 2),
            "frac_ge_1_5_ms": round(float(np.mean(spd >= 1.5)), 4),
            "n_24h_windows": len(d24_end),
            "n_24h_drifters": len(drifters_24),
            "n_72h_windows": len(d72_end),
            "n_72h_drifters": len(drifters_72),
        }
        if d24_end:
            a24 = np.array(d24_end)
            res["drift_24h_median_km"] = round(float(np.median(a24)), 1)
            res["drift_24h_p90_km"] = round(float(np.percentile(a24, 90)), 1)
            res["frac_gt_50mi_radius_24h"] = round(float(np.mean(a24 >= 80.467)), 4)
        else:
            res["drift_24h_median_km"] = None
            res["drift_24h_p90_km"] = None
            res["frac_gt_50mi_radius_24h"] = None

        if d72_end:
            a72 = np.array(d72_end)
            m72 = np.array(d72_max)
            res["drift_72h_median_km"] = round(float(np.median(a72)), 1)
            res["drift_72h_p90_km"] = round(float(np.percentile(a72, 90)), 1)
            res["drift_72h_median_miles"] = round(float(np.median(a72)) * 0.621371, 1)
            res["drift_72h_p90_miles"] = round(float(np.percentile(a72, 90)) * 0.621371, 1)
            res["frac_end_gt_50mi_radius_72h"] = round(float(np.mean(a72 >= 80.467)), 4)
            res["frac_ever_gt_50mi_radius_72h"] = round(float(np.mean(m72 >= 80.467)), 4)
            res["frac_end_gt_100mi_radius_72h"] = round(float(np.mean(a72 >= 160.934)), 4)
        else:
            res["drift_72h_median_km"] = None
            res["drift_72h_p90_km"] = None
            res["drift_72h_median_miles"] = None
            res["drift_72h_p90_miles"] = None
            res["frac_end_gt_50mi_radius_72h"] = None
            res["frac_ever_gt_50mi_radius_72h"] = None
            res["frac_end_gt_100mi_radius_72h"] = None
        return res

    in_tri_mask = np.array([tri_poly.contains(Point(lo, la)) for la, lo in zip(bt_box["latitude"], bt_box["longitude"])])
    gs_core_mask = (
        (bt_box["latitude"].to_numpy() >= 25.0) & (bt_box["latitude"].to_numpy() <= 30.0) &
        (bt_box["longitude"].to_numpy() >= -80.2) & (bt_box["longitude"].to_numpy() <= -79.0)
    )
    sargasso_mask = in_tri_mask & (bt_box["longitude"].to_numpy() > -76.0)

    regions = {
        "florida_current_gulf_stream_core": {
            "all": analyze_region(bt_box, gs_core_mask, "all"),
            "drogued_15m": analyze_region(bt_box, gs_core_mask, "drogued"),
            "undrogued_surface": analyze_region(bt_box, gs_core_mask, "undrogued"),
        },
        "bermuda_triangle_polygon_all": {
            "all": analyze_region(bt_box, in_tri_mask, "all"),
            "drogued_15m": analyze_region(bt_box, in_tri_mask, "drogued"),
            "undrogued_surface": analyze_region(bt_box, in_tri_mask, "undrogued"),
        },
        "bermuda_triangle_sargasso_interior": {
            "all": analyze_region(bt_box, sargasso_mask, "all"),
        },
        "gulf_of_mexico": {
            "all": analyze_region(gulf_box, np.ones(len(gulf_box), dtype=bool), "all"),
            "drogued_15m": analyze_region(gulf_box, np.ones(len(gulf_box), dtype=bool), "drogued"),
        },
        "ne_atlantic": {
            "all": analyze_region(ne_box, np.ones(len(ne_box), dtype=bool), "all"),
            "drogued_15m": analyze_region(ne_box, np.ones(len(ne_box), dtype=bool), "drogued"),
        },
        "california_coast": {
            "all": analyze_region(cal_box, np.ones(len(cal_box), dtype=bool), "all"),
            "drogued_15m": analyze_region(cal_box, np.ones(len(cal_box), dtype=bool), "drogued"),
        },
    }

    return {
        "source": "NOAA AOML Global Drifter Program 6-Hour QC Dataset (DOI: 10.25921/7ntx-z961, 2019-2024)",
        "total_valid_fixes_4_downloaded_boxes": total_downloaded_box_fixes,
        "florida_current_core_note": "Florida Current / Gulf Stream core (25-30N, 80.2-79.0W) borders the western Miami-Bahamas gateway of the Triangle (mostly just west of the Miami-Bermuda rhumb line).",
        "regions": regions,
    }


def main() -> None:
    t0 = time.time()
    out = {
        "study": "Bermuda Triangle Multi-Modality Real-Data Audit v2.1",
        "upgrades_doi": "10.5281/zenodo.25134699",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "modality_1_ntsb_aviation": run_ntsb_audit(),
        "modality_2_noaa_geomagnetic": run_geomagnetic_audit(),
        "modality_3_noaa_ndbc_buoys": run_ndbc_audit(),
        "modality_4_noaa_gdp_drifters": run_gdp_audit(),
        "elapsed_sec": round(time.time() - t0, 1),
    }
    dest = RESULTS / "bermuda_v2_audit.json"
    dest.write_text(json.dumps(out, indent=2))
    print(f"WROTE {dest} in {out['elapsed_sec']}s")


if __name__ == "__main__":
    main()
