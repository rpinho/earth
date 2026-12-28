#!/usr/bin/env python3
"""
Wave 2 Ocean Realm Expansion (v2 - Refereed Post-Audit):
- Integrates Wave 1 published blue_holes_2026 results directly from astra_redteam_verdict.json
  (Pourtales Terrace C1: -262.82 m floor, 68.14 m / 223.6 ft background relief, 19.63-58.52 m escape bounds;
  Marathon control: 61.03 m / 200.2 ft background relief).
- Sweeps ALL 44 additional 8 m NOAA BlueTopo tiles (no top-12 cap!) across Miami Terrace,
  Dry Tortugas / Lower Keys, and Puerto Rico / USVI.
- Apples-to-apples rejection accounting: computes native D4 escape relief & geometry FIRST,
  deduplicates candidate floor locations, and THEN evaluates modern-multibeam provenance,
  rim/escape-path seam safety (restricted-contributor D4 >= 15 m), and vertical uncertainty (u < drop).
"""
import concurrent.futures
import json
import math
import os
import sqlite3
import heapq
import time
import xml.etree.ElementTree as ET
from collections import Counter
import numpy as np
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
from scipy import ndimage
import requests
from shapely import wkb

BLUE_BASE = "../ocean/blue_holes_2026"
GPKG_PATH = os.path.join(BLUE_BASE, "data", "BlueTopo_Tile_Scheme.gpkg")
OUT_TILES = "./raw_sources/ocean/tiles_wave2"
RES = "./results"
os.makedirs(OUT_TILES, exist_ok=True)
os.makedirs(RES, exist_ok=True)
FT_PER_M = 3.280839895

def parse_gpkg_geom(blob):
    env_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    return wkb.loads(blob[8 + env_sizes[(blob[3] >> 1) & 0x07]:])

def select_wave2_tiles():
    existing_manifest = json.load(open(os.path.join(BLUE_BASE, "data", "tile_manifest.json")))
    existing_ids = {t["tile"] for t in existing_manifest}
    con = sqlite3.connect(GPKG_PATH)
    cur = con.cursor()
    tname = "BlueTopo_Tile_Scheme_20261224_125714"
    selected = []
    for tile, tif, rat, res, utm, ddate, sha, blob in cur.execute(
        f"SELECT tile, GeoTIFF_Link, RAT_Link, Resolution, UTM, Delivered_Date, GeoTIFF_SHA256_Checksum, geom FROM {tname} WHERE Resolution='8m' AND GeoTIFF_Link IS NOT NULL"
    ):
        if tile in existing_ids:
            continue
        minx, miny, maxx, maxy = parse_gpkg_geom(blob).bounds
        region = None
        if maxx >= -80.3 and minx <= -79.8 and maxy >= 25.2 and miny <= 26.3:
            region = "Miami_Terrace_8m"
        elif maxx >= -83.1 and minx <= -81.9 and maxy >= 24.3 and miny <= 25.0:
            region = "Dry_Tortugas_LowerKeys_8m"
        elif maxx >= -67.3 and minx <= -64.6 and maxy >= 17.7 and miny <= 18.6:
            region = "PR_USVI_Caribbean_8m"
        if region:
            selected.append({
                "tile": tile, "region": region, "resolution": res, "utm": utm,
                "delivered_date": ddate, "bounds": [round(minx, 4), round(miny, 4), round(maxx, 4), round(maxy, 4)],
                "geotiff_url": tif, "rat_url": rat
            })
    return selected

def parse_rat(rat_path):
    if not os.path.exists(rat_path):
        return {}
    try:
        root = ET.parse(rat_path).getroot()
        tab = root.find(".//PAMRasterBand[@band='3']/GDALRasterAttributeTable")
        if tab is None:
            return {}
        names = [n.findtext("Name") for n in tab.findall("FieldDefn")]
        out = {}
        for row in tab.findall("Row"):
            d = dict(zip(names, [v.text for v in row.findall("F")]))
            if "value" in d and d["value"] is not None:
                out[int(d["value"])] = {
                    "source_survey_id": d.get("source_survey_id", ""),
                    "survey_date_start": d.get("survey_date_start", ""),
                    "survey_date_end": d.get("survey_date_end", ""),
                    "bathy_coverage": d.get("bathy_coverage", ""),
                }
        return out
    except Exception:
        return {}

def is_modern_multibeam(rat_entry):
    if not rat_entry:
        return False
    sid = (rat_entry.get("source_survey_id") or "").lower()
    if any(bad in sid for bad in ("interpolated", "smooth", "nos_h0", "gmrt", "gebco", "crm", "etopo", "blue_topo_interp")):
        return False
    if not any(good in sid for good in ("_mb_", "mb_", "w00", "h1", "f00", "d00")):
        return False
    d_end = (rat_entry.get("survey_date_end") or rat_entry.get("survey_date_start") or "").strip()
    try:
        yr = int(d_end[:4])
        if yr < 1995:
            return False
    except Exception:
        pass
    return True

def native_d4_escape(z, fr, fc):
    h, w = z.shape
    valid = np.isfinite(z)
    if not valid[fr, fc]:
        return float("nan")
    visited = np.zeros((h, w), dtype=np.bool_)
    visited[fr, fc] = True
    heap = [(float(z[fr, fc]), fr, fc)]
    max_z = float(z[fr, fc])
    while heap:
        elev, r, c = heapq.heappop(heap)
        if elev > max_z:
            max_z = elev
        if r == 0 or r == h - 1 or c == 0 or c == w - 1:
            return max_z
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            rr, cc = r + dr, c + dc
            if not valid[rr, cc]:
                return max_z
            if not visited[rr, cc]:
                visited[rr, cc] = True
                heapq.heappush(heap, (float(z[rr, cc]), rr, cc))
    return max_z

def priority_flood_d4(dem):
    h, w = dem.shape
    filled = np.copy(dem)
    visited = np.zeros((h, w), dtype=np.bool_)
    heap = []
    valid = np.isfinite(dem)
    for r in range(h):
        for c in (0, w - 1):
            if valid[r, c] and not visited[r, c]:
                visited[r, c] = True
                heapq.heappush(heap, (float(dem[r, c]), r, c))
    for c in range(w):
        for r in (0, h - 1):
            if valid[r, c] and not visited[r, c]:
                visited[r, c] = True
                heapq.heappush(heap, (float(dem[r, c]), r, c))
    nodata_dil = ndimage.binary_dilation(~valid) & valid
    nr, nc = np.where(nodata_dil)
    for r, c in zip(nr, nc):
        if not visited[r, c]:
            visited[r, c] = True
            heapq.heappush(heap, (float(dem[r, c]), int(r), int(c)))
    while heap:
        z, r, c = heapq.heappop(heap)
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < h and 0 <= cc < w and not visited[rr, cc] and valid[rr, cc]:
                visited[rr, cc] = True
                nz = float(dem[rr, cc])
                if nz < z:
                    filled[rr, cc] = z
                    heapq.heappush(heap, (z, rr, cc))
                else:
                    heapq.heappush(heap, (nz, rr, cc))
    return filled

def sweep_ocean_tile(item):
    tile = item["tile"]
    tif_path = os.path.join(OUT_TILES, f"{tile}.tiff")
    rat_path = os.path.join(OUT_TILES, f"{tile}.tiff.aux.xml")
    rat = parse_rat(rat_path)
    modern_cids = {cid for cid, info in rat.items() if is_modern_multibeam(info)}

    stats = Counter()
    survivors = []
    downgraded = []
    with rasterio.open(tif_path) as src:
        stride = 4
        zc = src.read(1, out_shape=(src.height // stride, src.width // stride)).astype(np.float64)
        if src.nodata is not None:
            zc[zc == src.nodata] = np.nan
        zc[zc >= 0.0] = np.nan
        if np.sum(np.isfinite(zc)) < 100:
            return stats, survivors, downgraded

        filled = priority_flood_d4(zc)
        depth = filled - zc
        lbl, nlbl = ndimage.label(np.isfinite(depth) & (depth >= 12.0))
        if nlbl == 0:
            return stats, survivors, downgraded

        to_wgs = Transformer.from_crs(src.crs, "EPSG:4326", always_xy=True)
        scale_r = src.height / zc.shape[0]
        scale_c = src.width / zc.shape[1]
        cands = []
        for i in range(1, nlbl + 1):
            ys, xs = np.where(lbl == i)
            if len(ys) < 2:
                continue
            b = int(np.argmax(depth[ys, xs]))
            r0 = int(round((ys[b] + 0.5) * scale_r))
            c0 = int(round((xs[b] + 0.5) * scale_c))
            cands.append((float(depth[ys[b], xs[b]]), r0, c0))
        cands.sort(reverse=True)

        # Evaluate ALL coarse candidates (no top-12 cap), deduplicating by exact native floor location
        seen_floors = set()
        seen_coarse = []
        for _, r0, c0 in cands:
            if any(math.hypot(r0 - sr, c0 - sc) < 35 for sr, sc in seen_coarse):
                continue
            hw = 100
            rr0, cc0 = max(0, r0 - hw), max(0, c0 - hw)
            rr1, cc1 = min(src.height, r0 + hw), min(src.width, c0 + hw)
            win = Window(cc0, rr0, cc1 - cc0, rr1 - rr0)
            z = src.read(1, window=win).astype(np.float64)
            u = src.read(2, window=win).astype(np.float64)
            cid = src.read(3, window=win).astype(np.float64)
            if src.nodata is not None:
                z[z == src.nodata] = np.nan
            z[z >= 0.0] = np.nan
            lr, lc = r0 - rr0, c0 - cc0
            sub = z[max(0, lr-15):min(z.shape[0], lr+16), max(0, lc-15):min(z.shape[1], lc+16)]
            if not np.any(np.isfinite(sub)):
                continue
            ir, ic = np.unravel_index(np.nanargmin(sub), sub.shape)
            fr, fc = max(0, lr-15) + int(ir), max(0, lc-15) + int(ic)
            abs_floor = (rr0 + fr, cc0 + fc)
            if abs_floor in seen_floors:
                continue
            seen_floors.add(abs_floor)
            seen_coarse.append(abs_floor)

            floor_z = float(z[fr, fc])
            esc_z = native_d4_escape(z, fr, fc)
            drop_m = esc_z - floor_z
            if not np.isfinite(drop_m) or drop_m < 15.0:
                stats["below_15m_native"] += 1
                continue

            mlbl, _ = ndimage.label(np.isfinite(z) & (z < esc_z - 0.5))
            dmask = (mlbl == mlbl[fr, fc])
            px_area = abs(src.res[0] * src.res[1])
            area_m2 = float(np.sum(dmask)) * px_area
            eq_diam_m = 2.0 * math.sqrt(area_m2 / math.pi) if area_m2 > 0 else 0.0
            if eq_diam_m > 1800.0 or eq_diam_m < 60.0:
                stats["outside_diameter_bounds"] += 1
                continue

            # Now this is a genuine deduplicated native >= 15 m, 60-1800 m closed depression!
            stats["eligible_native_ge15m_dedup"] += 1

            floor_u = float(u[fr, fc]) if np.isfinite(u[fr, fc]) else None
            floor_cid = int(cid[fr, fc]) if np.isfinite(cid[fr, fc]) else -1
            rat_info = rat.get(floor_cid, {})

            if floor_cid not in modern_cids:
                stats["rejected_legacy_or_gmrt_floor"] += 1
                continue

            basin_cids = cid[dmask]
            finite_cids = basin_cids[np.isfinite(basin_cids)].astype(int)
            same_survey_frac = float(np.mean(finite_cids == floor_cid)) if finite_cids.size else 0.0
            if same_survey_frac < 0.85:
                stats["rejected_mixed_basin_seam"] += 1
                continue

            # Rim / escape-path seam test: restrict z strictly to pixels with floor_cid (foreign contributors = NaN)
            cid_int = np.where(np.isfinite(cid), cid, -1).astype(int)
            z_strict = np.where(cid_int == floor_cid, z, np.nan)
            esc_strict = native_d4_escape(z_strict, fr, fc)
            drop_strict_m = esc_strict - floor_z if np.isfinite(esc_strict) else 0.0

            gy, gx = np.gradient(np.where(np.isfinite(z), z, esc_z), src.res[0])
            slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
            max_slope = float(np.nanmax(slope_deg[dmask])) if np.any(dmask) else 0.0

            fx_m, fy_m = src.xy(rr0 + fr, cc0 + fc)
            lon, lat = to_wgs.transform(fx_m, fy_m)
            rec = {
                "tile": tile, "region": item["region"],
                "lat": round(lat, 5), "lon": round(lon, 5),
                "floor_depth_m": round(floor_z, 1),
                "escape_elev_m": round(esc_z, 1),
                "d4_drop_m": round(drop_m, 2),
                "d4_drop_ft": round(drop_m * FT_PER_M, 1),
                "restricted_single_survey_d4_drop_m": round(drop_strict_m, 2),
                "restricted_single_survey_d4_drop_ft": round(drop_strict_m * FT_PER_M, 1),
                "eq_diam_m": round(eq_diam_m, 1),
                "max_wall_slope_deg": round(max_slope, 1),
                "same_survey_basin_frac": round(same_survey_frac, 3),
                "vertical_uncertainty_m": round(floor_u, 2) if floor_u is not None else None,
                "survey_id": rat_info.get("source_survey_id", ""),
                "survey_date_end": rat_info.get("survey_date_end", ""),
            }

            if drop_strict_m < 15.0 or (floor_u is not None and floor_u >= drop_strict_m):
                stats["rejected_rim_seam_or_uncertainty"] += 1
                rec["downgrade_reason"] = (
                    f"restricted_single_survey_d4={drop_strict_m:.2f}m (<15m) or u={floor_u}m >= drop"
                )
                downgraded.append(rec)
            else:
                stats["accepted_rim_safe_modern_mb"] += 1
                rec["classification"] = "RIM_SAFE_MODERN_HYDROGRAPHIC_DEPRESSION_KARST_OR_SCOUR_AMBIGUOUS"
                survivors.append(rec)

    return stats, survivors, downgraded

def main():
    tiles = select_wave2_tiles()
    total_mb = sum(os.path.getsize(os.path.join(OUT_TILES, f"{t['tile']}.tiff")) for t in tiles) / 1e6

    tot_stats = Counter()
    all_survivors = []
    all_downgraded = []
    for it in tiles:
        st, surv, down = sweep_ocean_tile(it)
        tot_stats.update(st)
        all_survivors.extend(surv)
        all_downgraded.extend(down)

    all_survivors.sort(key=lambda x: x["restricted_single_survey_d4_drop_m"], reverse=True)
    all_downgraded.sort(key=lambda x: x["d4_drop_m"], reverse=True)

    # Read Wave 1 C1 / Marathon directly from published astra_redteam_verdict.json
    w1_verdict = json.load(open(os.path.join(BLUE_BASE, "results", "astra_redteam_verdict.json")))
    c1_row = next(c for c in w1_verdict["candidates"] if c["id"] == "C1")
    mar_row = w1_verdict["marathon"]

    elig = tot_stats["eligible_native_ge15m_dedup"]
    rej = (tot_stats["rejected_legacy_or_gmrt_floor"]
           + tot_stats["rejected_mixed_basin_seam"]
           + tot_stats["rejected_rim_seam_or_uncertainty"])
    acc = tot_stats["accepted_rim_safe_modern_mb"]

    out = {
        "published_wave1_summary": {
            "repo": "rpinho/ocean/blue_holes_2026/",
            "tiles_swept": 57,
            "data_mb": 946.6,
            "marathon_control_background_relief_m": round(mar_row["drop_m"], 2),
            "marathon_control_background_relief_ft": round(mar_row["drop_m"] * FT_PER_M, 1),
            "pourtales_C1": {
                "lat": round(c1_row["lat"], 6), "lon": round(c1_row["lon"], 6),
                "floor_depth_m": round(c1_row["bottom_m"], 2),
                "background_relief_m": round(c1_row["drop_m"], 2),
                "background_relief_ft": round(c1_row["drop_m"] * FT_PER_M, 1),
                "escape_closure_bounds_m": [round(c1_row["spill_m"]["500"], 2), round(c1_row["spill_excluding_gaps_m"], 2)],
                "survey_campaign": "W00424 (multi-product campaign)",
                "classification": "REAL_KARST_OR_SCOUR_AMBIGUOUS",
                "comparability_note": "Wave 1 C1 relief (68.14 m / 223.6 ft) is background-referenced relief across the multi-product W00424 campaign (escape-closure bounds 19.63-58.52 m); it is NOT directly comparable to single-contributor-ID restricted D4 routing used in Wave 2."
            }
        },
        "wave2_expansion": {
            "additional_tiles_swept": len(tiles),
            "total_tiles_combined": 57 + len(tiles),
            "total_data_gb_combined": round((946.6 + total_mb) / 1000.0, 2),
            "additional_regions": dict(Counter(t["region"] for t in tiles)),
            "additional_data_mb": round(total_mb, 1),
            "uncapped_coarse_search": True,
            "dedup_eligible_native_ge15m_60_to_1800m": elig,
            "rejected_total_among_eligible": rej,
            "rejected_pct_among_eligible": round(100.0 * rej / elig, 1) if elig else 0.0,
            "rejection_breakdown": {
                "legacy_or_gmrt_floor": tot_stats["rejected_legacy_or_gmrt_floor"],
                "mixed_basin_seam_lt85pct": tot_stats["rejected_mixed_basin_seam"],
                "rim_seam_or_uncertainty_downgraded": tot_stats["rejected_rim_seam_or_uncertainty"],
            },
            "accepted_rim_safe_modern_ge15m": acc,
            "rim_safe_survivors": all_survivors,
            "downgraded_rim_seam_or_uncertainty_examples": all_downgraded[:10],
        },
        "caveat": "All modern-hydrographic closed seafloor depressions remain karst-or-scour ambiguous without submersible/ROV lithology or sub-bottom profiles. 1950s interpolated smooth sheets, GMRT synthesis fills, multi-survey seams, rim-seam artifacts (restricted single-contributor D4 < 15 m), and high-uncertainty hits (u >= drop) are strictly excluded."
    }

    with open(os.path.join(RES, "ocean_realm_wave2_results.json"), "w") as f:
        json.dump(out, f, indent=2)

    print(f"=== OCEAN REALM WAVE 2 (UNCAPPED + APPLES-TO-APPLES + RIM-SAFE GATE) ===")
    print(f"Eligible dedup >=15m (60-1800m): {elig} | Rejected: {rej} ({out['wave2_expansion']['rejected_pct_among_eligible']}%) | Rim-safe survivors: {acc}")
    print("Breakdown:", out["wave2_expansion"]["rejection_breakdown"])
    for s in all_survivors:
        print(f"  SURVIVOR [{s['region']}] {s['tile']} ({s['lat']}, {s['lon']}): D4={s['d4_drop_m']}m ({s['d4_drop_ft']}ft), strict_D4={s['restricted_single_survey_d4_drop_m']}m ({s['restricted_single_survey_d4_drop_ft']}ft), floor={s['floor_depth_m']}m, u={s['vertical_uncertainty_m']}m, survey={s['survey_id']}")
    for d in all_downgraded[:5]:
        print(f"  DOWNGRADED [{d['region']}] {d['tile']} ({d['lat']}, {d['lon']}): D4={d['d4_drop_m']}m -> strict_D4={d['restricted_single_survey_d4_drop_m']}m, u={d['vertical_uncertainty_m']}m ({d['downgrade_reason']})")

if __name__ == "__main__":
    main()
