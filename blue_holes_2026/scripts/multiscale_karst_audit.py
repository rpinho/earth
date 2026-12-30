#!/usr/bin/env python3
"""
Provenance-strict multi-scale submarine karst sinkhole audit on NOAA BlueTopo.
Strictly requires modern multibeam sonar (W00*, H1*, E0*, excluding legacy H01-H09,
GMRT, NBS Generalization, interpolated fill, and narrow single-swath D00158).
"""
import glob
import json
import math
import os
import re
from collections import Counter

import numpy as np
import rasterio
from pyproj import Transformer
from scipy import ndimage
from scripts.detect_blue_holes import parse_rat

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES_DIR = os.path.join(BASE_DIR, "data", "tiles")
RESULTS_DIR = os.path.join(BASE_DIR, "results")

# Known published Florida Keys / Pourtales / WFS reference features (Reed et al., Land & Paull 2000, Mote/NOAA)
KNOWN_FEATURES = [
    {"name": "Amberjack Hole (WFS)", "lat": 27.0000, "lon": -83.3000, "type": "known_wfs_blue_hole"},
    {"name": "Green Banana (WFS)", "lat": 26.8012, "lon": -83.0820, "type": "known_wfs_blue_hole"},
    {"name": "Jewfish Sink (WFS)", "lat": 28.4293, "lon": -82.7091, "type": "known_wfs_blue_hole"},
    {"name": "Jordan Sinkhole (Pourtales)", "lat": 24.2737, "lon": -81.0364, "type": "known_pourtales_sinkhole"},
    {"name": "Marathon Sinkhole (Pourtales)", "lat": 24.2555, "lon": -80.9045, "type": "known_pourtales_sinkhole"},
    {"name": "NR-1 Sinkhole (Pourtales)", "lat": 24.2333, "lon": -82.3042, "type": "known_pourtales_sinkhole"},
    {"name": "Alligator Bioherm #4", "lat": 24.7452, "lon": -80.4598, "type": "known_bioherm"},
    {"name": "Alligator Bioherm #3", "lat": 24.7076, "lon": -80.5175, "type": "known_bioherm"},
    {"name": "Tennessee Bioherm #2", "lat": 24.5878, "lon": -80.5889, "type": "known_bioherm"},
    {"name": "Tennessee Bioherm #1", "lat": 24.5028, "lon": -80.6698, "type": "known_bioherm"},
    {"name": "Key West Bioherm", "lat": 24.3634, "lon": -81.8457, "type": "known_bioherm"},
]


def is_modern_multibeam(cid, rat):
    """True ONLY for modern full-coverage NOAA multibeam (W00*, H11-H14*, E0*), excluding D00158 single-swath."""
    if cid <= 0:
        return False, ""
    sid = (rat.get(int(cid), {}).get("survey_id") or "")
    sl = sid.lower()
    if "interp" in sl or "gmrt" in sl or "generalization" in sl or "chart" in sl:
        return False, sid
    # Modern multibeam prefixes: W00xxx, H11xxx-H14xxx, E0xxxx (exclude D00158 narrow transit swath)
    if re.match(r"^(W00\d+|H1[1-4]\d+|E0\d+)", sid):
        base = sid.split("_")[0]
        return True, base
    return False, sid


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def calibrate_known():
    """Check exact BlueTopo elevation & survey provenance at every known reference feature."""
    tifs = sorted(glob.glob(os.path.join(TILES_DIR, "*.tiff")))
    calib = []
    for feat in KNOWN_FEATURES:
        rec = dict(feat)
        rec["found_in_tiles"] = False
        for tif in tifs:
            with rasterio.open(tif) as src:
                tr = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
                x, y = tr.transform(feat["lon"], feat["lat"])
                if not (src.bounds.left <= x <= src.bounds.right and src.bounds.bottom <= y <= src.bounds.top):
                    continue
                rec["found_in_tiles"] = True
                rec["tile"] = os.path.basename(tif).replace(".tiff", "")
                res = abs(src.transform.a)
                rec["res_m"] = res
                r, c = src.index(x, y)
                hp = int(round(1000.0 / res))  # +-1000m window
                r0, r1 = max(0, r - hp), min(src.height, r + hp + 1)
                c0, c1 = max(0, c - hp), min(src.width, c + hp + 1)
                z = src.read(1, window=((r0, r1), (c0, c1))).astype(np.float32)
                c3 = src.read(3, window=((r0, r1), (c0, c1)))
                rat = parse_rat(tif + ".aux.xml")
                v = np.isfinite(z) & (z < -0.5) & (z > -2000)
                if v.any():
                    zmin = float(np.nanmin(z[v]))
                    zmed = float(np.nanmedian(z[v]))
                    zmax = float(np.nanmax(z[v]))
                    zpt = float(z[r - r0, c - c0]) if np.isfinite(z[r - r0, c - c0]) else None
                    # Survey provenance in +-200m
                    hp2 = int(round(200.0 / res))
                    cr0, cr1 = max(0, (r - r0) - hp2), min(z.shape[0], (r - r0) + hp2 + 1)
                    cc0, cc1 = max(0, (c - c0) - hp2), min(z.shape[1], (c - c0) + hp2 + 1)
                    sub_c3 = c3[cr0:cr1, cc0:cc1]
                    uc = np.unique(sub_c3[np.isfinite(sub_c3)]).astype(int)
                    sids = [rat.get(int(u), {}).get("survey_id", str(u)) for u in uc[:4]]
                    rec.update({
                        "z_at_pt_m": round(zpt, 2) if zpt is not None else None,
                        "local_1km_min_m": round(zmin, 2),
                        "local_1km_med_m": round(zmed, 2),
                        "local_1km_max_m": round(zmax, 2),
                        "local_drop_m": round(zmed - zmin, 2),
                        "surveys": sids,
                    })
                break
        calib.append(rec)
    return calib


def audit_multibeam_depressions():
    """Re-verify every candidate strictly inside modern full-coverage multibeam surveys."""
    with open(os.path.join(RESULTS_DIR, "raw_candidates.json")) as f:
        raw = json.load(f)

    # Filter raw candidates to modern multibeam, multi-pixel, high-SNR, flat-ish terrace
    verified = []
    # Cache open rasters & RATs per tile
    by_tile = {}
    for c in raw:
        if c["halfmax_diam_m"] < 40.0 or c["depth_drop_m"] < 12.0 or c["aspect_ratio"] > 2.2:
            continue
        by_tile.setdefault(c["tile"], []).append(c)

    for tile, clist in sorted(by_tile.items()):
        tif = os.path.join(TILES_DIR, f"{tile}.tiff")
        rat = parse_rat(tif + ".aux.xml")
        with rasterio.open(tif) as src:
            res = abs(src.transform.a)
            tr = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
            for c in clist:
                x, y = tr.transform(c["lon"], c["lat"])
                r, col = src.index(x, y)
                # Check +-600m patch for BOTH interior AND surrounding terrace provenance!
                hp = int(round(600.0 / res))
                r0, r1 = max(0, r - hp), min(src.height, r + hp + 1)
                c0, c1 = max(0, col - hp), min(src.width, col + hp + 1)
                z = src.read(1, window=((r0, r1), (c0, c1))).astype(np.float32)
                u = src.read(2, window=((r0, r1), (c0, c1))).astype(np.float32)
                c3 = src.read(3, window=((r0, r1), (c0, c1)))
                v = np.isfinite(z) & (z < -1.0) & (z > -2000.0)
                if v.mean() < 0.90:
                    continue

                # Check fraction of BOTH pit interior (<200m) AND outer rim (200-500m) covered by modern multibeam
                yy, xx = np.mgrid[r0:r1, c0:c1]
                dist = np.hypot((yy - r) * res, (xx - col) * res)
                inner = (dist <= max(120.0, c["halfmax_diam_m"] * 0.6)) & v
                outer = (dist >= max(200.0, c["halfmax_diam_m"] * 0.8)) & (dist <= max(500.0, c["halfmax_diam_m"] * 1.8)) & v
                if inner.sum() < 10 or outer.sum() < 50:
                    continue

                def mb_stats(mask):
                    vals = c3[mask]
                    vals = vals[np.isfinite(vals)].astype(int)
                    cnt = Counter(vals)
                    mb_pix = 0
                    bases = Counter()
                    for cid, n in cnt.items():
                        ok, b = is_modern_multibeam(cid, rat)
                        if ok:
                            mb_pix += n
                            bases[b] += n
                    return mb_pix / max(1, len(vals)), dict(bases)

                in_mb_frac, in_bases = mb_stats(inner)
                out_mb_frac, out_bases = mb_stats(outer)

                # STRICT GATE: BOTH pit interior AND surrounding terrace must be >= 95% modern multibeam!
                # This completely kills narrow single-swath offsets (D00158) and survey-edge cliffs!
                if in_mb_frac < 0.95 or out_mb_frac < 0.95:
                    continue

                # Check if pit is genuinely BELOW the regional 1km terrace median (not just a valley between positive mounds!)
                z_terrace_med = float(np.median(z[outer]))
                z_terrace_p25 = float(np.percentile(z[outer], 25))
                z_min = float(z[r - r0, col - c0])
                drop_below_terrace_med = z_terrace_med - z_min
                drop_below_terrace_p25 = z_terrace_p25 - z_min  # drop below the LOWEST quarter of surrounding seafloor!
                # If it's just a gap between positive mounds, z_terrace_p25 will be near z_min -> drop_below_terrace_p25 ~ 0!
                # If it's a TRUE sunken collapse pit carved into the terrace, drop_below_terrace_p25 is LARGE (>= 10m)!
                if drop_below_terrace_p25 < 10.0:
                    continue

                # Nearest known reference feature
                nearest = min(
                    ((haversine_km(c["lat"], c["lon"], k["lat"], k["lon"]), k["name"], k["type"]) for k in KNOWN_FEATURES),
                    key=lambda t: t[0]
                )

                rec = dict(c)
                rec.update({
                    "inner_mb_frac": round(in_mb_frac, 3),
                    "outer_mb_frac": round(out_mb_frac, 3),
                    "mb_campaigns": sorted(set(list(in_bases.keys()) + list(out_bases.keys()))),
                    "terrace_med_m": round(z_terrace_med, 2),
                    "terrace_p25_m": round(z_terrace_p25, 2),
                    "drop_below_p25_m": round(drop_below_terrace_p25, 2),
                    "nearest_known_km": round(nearest[0], 2),
                    "nearest_known_name": nearest[1],
                })
                verified.append(rec)

    # Deduplicate within 300m
    verified.sort(key=lambda x: x["drop_below_p25_m"], reverse=True)
    dedup = []
    for v in verified:
        if any(haversine_km(v["lat"], v["lon"], d["lat"], d["lon"]) < 0.30 for d in dedup):
            continue
        dedup.append(v)
    return dedup


def main():
    calib = calibrate_known()
    print("=== CALIBRATION RESULTS ON KNOWN FLORIDA BLUE HOLES & POURTALES FEATURES ===")
    for r in calib:
        if r["found_in_tiles"]:
            print(f"  {r['name']:32s} | {r['tile']:9s} ({r['res_m']:.0f}m) | pt={r.get('z_at_pt_m')}m med={r.get('local_1km_med_m')}m min={r.get('local_1km_min_m')}m drop={r.get('local_drop_m')}m | {r.get('surveys')}")
        else:
            print(f"  {r['name']:32s} | NOT IN DOWNLOADED TILES")

    with open(os.path.join(RESULTS_DIR, "calibration_results.json"), "w") as f:
        json.dump(calib, f, indent=2)

    verified = audit_multibeam_depressions()
    with open(os.path.join(RESULTS_DIR, "verified_karst_candidates.json"), "w") as f:
        json.dump(verified, f, indent=2)

    print(f"\n=== STRICT MODERN-MULTIBEAM KARST COLLAPSE CANDIDATES (in_mb>=95%, out_mb>=95%, drop_below_p25>=10m) ===")
    print(f"Total surviving: {len(verified)}")
    for i, c in enumerate(verified, 1):
        print(
            f"{i:2d}. {c['tile']:9s} ({c['lat']:8.5f}, {c['lon']:9.5f}) "
            f"terrace={c['terrace_med_m']:6.1f}m bot={c['bottom_depth_m']:6.1f}m "
            f"drop_med={c['depth_drop_m']:5.1f}m drop_p25={c['drop_below_p25_m']:5.1f}m "
            f"diam={c['halfmax_diam_m']:4.0f}m slp={c['max_slope_deg']:4.1f}° clos={c['rim_closure_frac']:.2f} "
            f"snr={c['snr']} MB={c['mb_campaigns']} nearest={c['nearest_known_name']}({c['nearest_known_km']}km)"
        )


if __name__ == "__main__":
    main()
