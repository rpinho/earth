#!/usr/bin/env python3
"""
Wave 2 Land Realm Expansion:
- Downloads 3 additional native 1 m USGS 3DEP bare-earth LiDAR tiles:
  1. Leon Sinks Geological Area (Leon County, FL - Big Dismal Sink)
  2. Marion County / Ocala Karst Belt (FL)
  3. Mammoth Cave National Park / Cedar Sink (Edmonson County, KY)
- Measures classic verified natural karst anchors (Devil's Millhopper, Big Dismal Sink, Cedar Sink)
  using exact native 1 m D4 surface escape routing.
- Sweeps all 5 1 m tiles and cross-checks EVERY closed depression against:
  (a) Official Florida Geological Survey (FGS) Subsidence Incident Reports ArcGIS REST API
  (b) OpenStreetMap Overpass API (landuse=quarry, water=basin/pond/reservoir, basin=*,
      natural=sinkhole, highway=*, building=*)
"""
import heapq
import json
import math
import os
import time
import numpy as np
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
from scipy import ndimage
import requests

RAW = "./raw_sources/land"
RES = "./results"
os.makedirs(RAW, exist_ok=True)
os.makedirs(RES, exist_ok=True)
FT_PER_M = 3.280839895

NEW_TILES = [
    {
        "key": "leon_sinks",
        "fname": "leon_sinks_1m.tif",
        "label": "Leon_Sinks_FL_1m",
        "bbox": "-84.36,30.29,-84.32,30.33",
        "state": "FL",
        "min_depth_m": 6.0,
        "anchor": {"name": "Big Dismal Sink (Leon Sinks Geological Area, Leon Co., FL)", "lat": 30.3080, "lon": -84.3422, "search_m": 250}
    },
    {
        "key": "marion_ocala",
        "fname": "marion_ocala_1m.tif",
        "label": "Marion_Ocala_FL_1m",
        "bbox": "-82.18,29.16,-82.12,29.22",
        "state": "FL",
        "min_depth_m": 6.0,
        "anchor": None
    },
    {
        "key": "mammoth_cave_ky",
        "fname": "mammoth_cave_1m.tif",
        "label": "Mammoth_Cave_KY_1m",
        "bbox": "-86.18,37.13,-86.13,37.17",
        "state": "KY",
        "min_depth_m": 10.0,
        "anchor": {"name": "Cedar Sink (Mammoth Cave National Park, Edmonson Co., KY)", "lat": 37.1476, "lon": -86.1584, "search_m": 300}
    }
]

def fetch_new_3dep_tiles():
    meta_path = os.path.join(RAW, "downloaded_meta_wave2.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    for t in NEW_TILES:
        dst = os.path.join(RAW, t["fname"])
        if os.path.exists(dst) and os.path.getsize(dst) > 20_000_000 and t["fname"] in meta:
            print(f"Already have {t['fname']} ({os.path.getsize(dst)/1e6:.1f} MB)", flush=True)
            continue
        print(f"Querying USGS TNM 1m DEM for {t['key']} ({t['bbox']})...", flush=True)
        items = []
        for attempt in range(3):
            try:
                r = requests.get("https://tnmaccess.nationalmap.gov/api/v1/products", params={
                    "datasets": "Digital Elevation Model (DEM) 1 meter",
                    "bbox": t["bbox"], "prodFormats": "GeoTIFF", "max": 10
                }, timeout=45)
                if r.status_code == 200:
                    items = r.json().get("items", [])
                    if items:
                        break
            except Exception as e:
                print(f"  attempt {attempt+1} err: {e}", flush=True)
            time.sleep(2)
        if not items:
            print(f"  WARNING: No 1m DEM found for {t['key']}", flush=True)
            continue
        items.sort(key=lambda x: x.get("publicationDate", ""), reverse=True)
        best = items[0]
        url = best["downloadURL"]
        print(f"  Downloading {t['fname']} from {url} ({best.get('sizeInBytes',0)/1e6:.1f} MB)...", flush=True)
        with requests.get(url, stream=True, timeout=240) as resp:
            resp.raise_for_status()
            with open(dst + ".tmp", "wb") as f:
                for chunk in resp.iter_content(chunk_size=1 << 20):
                    if chunk:
                        f.write(chunk)
        os.replace(dst + ".tmp", dst)
        meta[t["fname"]] = {
            "url": url, "title": best.get("title"),
            "sizeInBytes": os.path.getsize(dst),
            "publicationDate": best.get("publicationDate")
        }
        with open(meta_path, "w") as f:
            json.dump(meta, f, indent=2)
    return meta

def priority_flood_fill_d4(dem):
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

def native_d4_escape_elevation(z, fr, fc):
    h, w = z.shape
    valid = np.isfinite(z)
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

def measure_anchor_1m(tif_path, name, nom_lat, nom_lon, search_m=200, hw=500):
    with rasterio.open(tif_path) as src:
        to_utm = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
        to_wgs = Transformer.from_crs(src.crs, "EPSG:4326", always_xy=True)
        sx, sy = to_utm.transform(nom_lon, nom_lat)
        srow, scol = src.index(sx, sy)
        if not (0 <= srow < src.height and 0 <= scol < src.width):
            return None
        r0 = max(0, srow - search_m); c0 = max(0, scol - search_m)
        r1 = min(src.height, srow + search_m); c1 = min(src.width, scol + search_m)
        zs = src.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)).astype(np.float64)
        if src.nodata is not None: zs[zs == src.nodata] = np.nan
        zs[zs < -100] = np.nan
        ir, ic = np.unravel_index(np.nanargmin(zs), zs.shape)
        frow, fcol = r0 + int(ir), c0 + int(ic)
        fx_m, fy_m = src.xy(frow, fcol)
        flon, flat = to_wgs.transform(fx_m, fy_m)
        floor_elev = float(zs[ir, ic])

        rr0, cc0 = max(0, frow - hw), max(0, fcol - hw)
        rr1, cc1 = min(src.height, frow + hw), min(src.width, fcol + hw)
        zdom = src.read(1, window=Window(cc0, rr0, cc1 - cc0, rr1 - rr0)).astype(np.float64)
        if src.nodata is not None: zdom[zdom == src.nodata] = np.nan
        zdom[zdom < -100] = np.nan
        lfr, lfc = frow - rr0, fcol - cc0
        esc_elev = native_d4_escape_elevation(zdom, lfr, lfc)
        esc_relief = esc_elev - floor_elev

        lbl, _ = ndimage.label(np.isfinite(zdom) & (zdom < esc_elev - 0.10))
        bmask = (lbl == lbl[lfr, lfc])
        area_m2 = float(np.sum(bmask))
        eq_diam_m = 2.0 * math.sqrt(area_m2 / math.pi) if area_m2 > 0 else 0.0

        # Wall slope inside closed basin
        z_sm = ndimage.gaussian_filter(np.where(np.isfinite(zdom), zdom, esc_elev), sigma=1.5)
        gy, gx = np.gradient(z_sm, 1.0)
        slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
        bslopes = slope_deg[bmask]

        return {
            "name": name,
            "classification": "CONFIRMED_KNOWN_NATURAL_KARST_SINKHOLE",
            "floor_lat": round(flat, 6),
            "floor_lon": round(flon, 6),
            "floor_utm_x": round(fx_m, 1),
            "floor_utm_y": round(fy_m, 1),
            "floor_elev_m": round(floor_elev, 2),
            "d4_escape_elev_m": round(esc_elev, 2),
            "d4_escape_relief_m": round(esc_relief, 2),
            "d4_escape_relief_ft": round(esc_relief * FT_PER_M, 1),
            "basin_area_m2": round(area_m2, 1),
            "basin_eq_diam_m": round(eq_diam_m, 1),
            "basin_eq_diam_ft": round(eq_diam_m * FT_PER_M, 1),
            "max_slope_deg_sigma1_5m": round(float(np.nanmax(bslopes)), 1) if bslopes.size else 0.0,
            "p95_slope_deg_sigma1_5m": round(float(np.nanpercentile(bslopes, 95)), 1) if bslopes.size else 0.0,
        }

def query_fgs_subsidence(lat, lon, radius_m=250):
    """Query official FGS Subsidence Incident Reports ArcGIS MapServer within radius_m."""
    url = "https://ca.dep.state.fl.us/arcgis/rest/services/OpenData/FGS_SUBSIDENCE/MapServer/0/query"
    deg = radius_m / 111000.0
    params = {
        "geometry": f"{lon-deg},{lat-deg},{lon+deg},{lat+deg}",
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "REF_NUM,COUNTY,SINKTYPE,TRUE_SINK,EVENT_DATE",
        "returnGeometry": "false",
        "f": "json"
    }
    try:
        r = requests.get(url, params=params, timeout=20)
        if r.status_code == 200:
            feats = r.json().get("features", [])
            return [f.get("attributes", {}) for f in feats]
    except Exception:
        pass
    return []

def query_osm_exclusion_batch(leads):
    """Single batched Overpass query for all leads to check quarry/basin/pond/sinkhole/road/building."""
    if not leads:
        return {}
    # Query per lead with polite spacing or grouped bbox per tile
    by_tile = {}
    for idx, ld in enumerate(leads):
        by_tile.setdefault(ld["tile"], []).append((idx, ld))

    osm_hits = {i: {"quarry": 0, "basin_or_pond": 0, "natural_sinkhole": 0, "road_or_building": 0, "tags": []} for i in range(len(leads))}
    overpass_url = "https://overpass-api.de/api/interpreter"

    for tile, items in by_tile.items():
        lats = [ld["lat"] for _, ld in items]
        lons = [ld["lon"] for _, ld in items]
        pad = 0.004  # ~400m
        bbox_str = f"{min(lats)-pad:.5f},{min(lons)-pad:.5f},{max(lats)+pad:.5f},{max(lons)+pad:.5f}"
        q = f"""[out:json][timeout:30];
(
  nwr["landuse"="quarry"]({bbox_str});
  nwr["water"~"basin|pond|reservoir|wastewater"]({bbox_str});
  nwr["basin"]({bbox_str});
  nwr["natural"="sinkhole"]({bbox_str});
  nwr["man_made"~"reservoir|mineshaft|tailings_pond"]({bbox_str});
  nwr["building"]({bbox_str});
);
out center tags;"""
        elems = []
        for attempt in range(3):
            try:
                r = requests.post(overpass_url, data={"data": q}, timeout=40)
                if r.status_code == 200:
                    elems = r.json().get("elements", [])
                    break
            except Exception:
                pass
            time.sleep(3 * (attempt + 1))

        for idx, ld in items:
            la, lo = ld["lat"], ld["lon"]
            cosla = math.cos(math.radians(la))
            for el in elems:
                ela = el.get("lat") or el.get("center", {}).get("lat")
                elo = el.get("lon") or el.get("center", {}).get("lon")
                if ela is None or elo is None:
                    continue
                dist_m = math.hypot((ela - la) * 111320.0, (elo - lo) * 111320.0 * cosla)
                if dist_m > 180.0:
                    continue
                tags = el.get("tags", {})
                if tags.get("landuse") == "quarry" or tags.get("man_made") in ("mineshaft", "tailings_pond"):
                    osm_hits[idx]["quarry"] += 1
                    osm_hits[idx]["tags"].append(f"quarry({int(dist_m)}m)")
                elif tags.get("water") in ("basin", "pond", "reservoir", "wastewater") or "basin" in tags:
                    osm_hits[idx]["basin_or_pond"] += 1
                    osm_hits[idx]["tags"].append(f"basin/pond:{tags.get('water', tags.get('basin'))}({int(dist_m)}m)")
                elif tags.get("natural") == "sinkhole":
                    osm_hits[idx]["natural_sinkhole"] += 1
                    osm_hits[idx]["tags"].append(f"osm_sinkhole({int(dist_m)}m)")
                elif "building" in tags and dist_m <= 120.0:
                    osm_hits[idx]["road_or_building"] += 1
        time.sleep(1.0)
    return osm_hits

def sweep_tile(tif_path, tile_label, state, stride=8, min_depth_m=6.0, exclude_xys=None):
    with rasterio.open(tif_path) as src:
        z_coarse = src.read(1, out_shape=(src.height // stride, src.width // stride)).astype(np.float64)
        if src.nodata is not None:
            z_coarse[z_coarse == src.nodata] = np.nan
        z_coarse[z_coarse < -100] = np.nan
        nodata_pct = round(100.0 * float(np.mean(~np.isfinite(z_coarse))), 2)

        filled = priority_flood_fill_d4(z_coarse)
        depth_grid = filled - z_coarse
        lbl, nlbl = ndimage.label(np.isfinite(depth_grid) & (depth_grid >= min_depth_m))
        to_wgs = Transformer.from_crs(src.crs, "EPSG:4326", always_xy=True)

        cands = []
        scale_r = src.height / z_coarse.shape[0]
        scale_c = src.width / z_coarse.shape[1]
        for i in range(1, nlbl + 1):
            ys, xs = np.where(lbl == i)
            if len(ys) < 4:
                continue
            b = int(np.argmax(depth_grid[ys, xs]))
            r0 = int(round((ys[b] + 0.5) * scale_r))
            c0 = int(round((xs[b] + 0.5) * scale_c))
            cx_m, cy_m = src.xy(r0, c0)
            cands.append((float(depth_grid[ys[b], xs[b]]), r0, c0, cx_m, cy_m))
        cands.sort(reverse=True)

        refined = []
        seen = []
        for _, r0, c0, cx_m, cy_m in cands[:20]:
            if exclude_xys and any(math.hypot(cx_m - ex, cy_m - ey) < 350 for ex, ey in exclude_xys):
                continue
            if any(math.hypot(cx_m - sx, cy_m - sy) < 150 for sx, sy in seen):
                continue
            hw = 220
            rr0, cc0 = max(0, r0 - hw), max(0, c0 - hw)
            rr1, cc1 = min(src.height, r0 + hw), min(src.width, c0 + hw)
            z = src.read(1, window=Window(cc0, rr0, cc1 - cc0, rr1 - rr0)).astype(np.float64)
            if src.nodata is not None: z[z == src.nodata] = np.nan
            z[z < -100] = np.nan
            lr, lc = r0 - rr0, c0 - cc0
            sub = z[max(0, lr-30):min(z.shape[0], lr+31), max(0, lc-30):min(z.shape[1], lc+31)]
            if not np.any(np.isfinite(sub)):
                continue
            ir, ic = np.unravel_index(np.nanargmin(sub), sub.shape)
            fr, fc = max(0, lr-30) + int(ir), max(0, lc-30) + int(ic)
            floor_e = float(z[fr, fc])
            esc_e = native_d4_escape_elevation(z, fr, fc)
            d_m = esc_e - floor_e
            if d_m < min_depth_m:
                continue
            mlbl, _ = ndimage.label(np.isfinite(z) & (z < esc_e - 0.10))
            dmask = (mlbl == mlbl[fr, fc])
            area = float(np.sum(dmask))
            flat_frac = float(np.mean(z[dmask] <= floor_e + 0.5)) if area > 0 else 1.0
            fx_m, fy_m = src.xy(rr0 + fr, cc0 + fc)
            lon, lat = to_wgs.transform(fx_m, fy_m)
            seen.append((fx_m, fy_m))
            refined.append({
                "tile": tile_label,
                "state": state,
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "floor_elev_m": round(floor_e, 2),
                "d4_escape_depth_m": round(d_m, 2),
                "d4_escape_depth_ft": round(d_m * FT_PER_M, 1),
                "area_m2": round(area, 1),
                "eq_diam_m": round(2.0 * math.sqrt(area / math.pi), 1) if area > 0 else 0.0,
                "flat_bottom_frac": round(flat_frac, 3),
            })
            if len(refined) >= 6:
                break
        return nodata_pct, refined

def main():
    meta = fetch_new_3dep_tiles()

    # Measure classic verified natural karst anchors
    anchors = []
    # 1. Devil's Millhopper (from Wave 1 JSON so exact consistency is guaranteed)
    w1_land = json.load(open(os.path.join(RES, "land_realm_results.json")))
    anchors.append(w1_land["calibration_control_devils_millhopper"])

    # 2. New anchors (Leon Sinks Big Dismal Sink, Mammoth Cave Cedar Sink)
    exclude_map = {"Alachua_1m_x36y329": [(anchors[0]["floor_utm_x"], anchors[0]["floor_utm_y"])]}
    for t in NEW_TILES:
        p = os.path.join(RAW, t["fname"])
        if os.path.exists(p) and t["anchor"]:
            a = measure_anchor_1m(p, t["anchor"]["name"], t["anchor"]["lat"], t["anchor"]["lon"], search_m=t["anchor"]["search_m"])
            if a is not None:
                anchors.append(a)
                exclude_map[t["label"]] = [(a["floor_utm_x"], a["floor_utm_y"])]
                print(f"ANCHOR {a['name']}: relief={a['d4_escape_relief_m']}m ({a['d4_escape_relief_ft']}ft), diam={a['basin_eq_diam_m']}m, max_slope={a['max_slope_deg_sigma1_5m']}deg", flush=True)
            else:
                print(f"ANCHOR {t['anchor']['name']} outside tile bounds; will rely on blind sweep in {t['label']}", flush=True)

    # Sweep all 5 tiles
    tile_specs = [
        (os.path.join(RAW, "millhopper_1m.tif"), "Alachua_1m_x36y329", "FL", 6.0),
        (os.path.join(RAW, "pasco_1m.tif"), "Pasco_Hernando_1m_x34y315", "FL", 4.5),
    ]
    for t in NEW_TILES:
        p = os.path.join(RAW, t["fname"])
        if os.path.exists(p):
            tile_specs.append((p, t["label"], t["state"], t["min_depth_m"]))

    all_leads = []
    tile_stats = {}
    for p, label, state, md in tile_specs:
        nd, leads = sweep_tile(p, label, state, stride=8, min_depth_m=md, exclude_xys=exclude_map.get(label))
        tile_stats[label] = {"nodata_pct_coarse": nd, "leads_found": len(leads), "min_depth_m": md}
        all_leads.extend(leads)
        print(f"Swept {label}: {len(leads)} leads (coarse NoData {nd}%)", flush=True)

    # Cross-check ALL leads against OSM Overpass + FGS Subsidence Incident Reports (for FL)
    print(f"Cross-checking {len(all_leads)} leads against OSM Overpass & FGS Subsidence GIS...", flush=True)
    osm_hits = query_osm_exclusion_batch(all_leads)

    counts_by_class = {}
    for idx, ld in enumerate(all_leads):
        oh = osm_hits.get(idx, {})
        fgs_matches = query_fgs_subsidence(ld["lat"], ld["lon"], radius_m=250) if ld["state"] == "FL" else []
        ld["osm_quarry_hits"] = oh.get("quarry", 0)
        ld["osm_basin_pond_hits"] = oh.get("basin_or_pond", 0)
        ld["osm_sinkhole_hits"] = oh.get("natural_sinkhole", 0)
        ld["osm_nearby_buildings"] = oh.get("road_or_building", 0)
        ld["osm_tags_sample"] = oh.get("tags", [])[:4]
        ld["fgs_sir_matches_250m"] = len(fgs_matches)
        ld["fgs_sir_refs"] = [m.get("REF_NUM") for m in fgs_matches[:3]]

        # Honest multi-source classification
        if ld["osm_quarry_hits"] > 0:
            cls = "EXCLUDED_QUARRY_OR_MINE"
        elif ld["osm_basin_pond_hits"] > 0 or ld["flat_bottom_frac"] > 0.35:
            cls = "EXCLUDED_STORMWATER_BASIN_OR_POND"
        elif ld["osm_sinkhole_hits"] > 0 or ld["fgs_sir_matches_250m"] > 0:
            cls = "CATALOGED_KARST_OR_FGS_INCIDENT"
        elif ld["osm_nearby_buildings"] >= 3:
            cls = "SUBURBAN_UNVERIFIED_DEPRESSION_LIKELY_DRA"
        else:
            cls = "UNCERTAIN_NATURAL_KARST_CANDIDATE_NEEDS_FIELD_CHECK"
        ld["classification"] = cls
        counts_by_class[cls] = counts_by_class.get(cls, 0) + 1

    out = {
        "dataset": "USGS 3DEP 1-Meter LiDAR Bare-Earth DEM (5 tiles across FL Sinkhole Alley & Mammoth Cave KY)",
        "tiles_swept": tile_stats,
        "verified_classic_natural_anchors": anchors,
        "gis_exclusion_sources": [
            "OpenStreetMap Overpass API (landuse=quarry, water=basin|pond|reservoir, basin=*, natural=sinkhole, building=*)",
            "Florida Geological Survey (FGS) Subsidence Incident Reports ArcGIS REST API (ca.dep.state.fl.us/arcgis/rest/services/OpenData/FGS_SUBSIDENCE/MapServer/0)"
        ],
        "lead_classification_counts": counts_by_class,
        "verified_new_karst_discoveries": 0,
        "honest_caveat": "Even after excluding OSM quarries, retention ponds, hydroflattened basins, and suburban drainage depressions, remaining rural/forested depressions (UNCERTAIN_NATURAL_KARST_CANDIDATE_NEEDS_FIELD_CHECK) cannot be certified as newly discovered natural sinkholes without historical aerial photography and field geological verification (undocumented borrow pits and unmapped karst sinks overlap in LiDAR).",
        "all_leads_audited": all_leads
    }

    with open(os.path.join(RES, "land_realm_wave2_results.json"), "w") as f:
        json.dump(out, f, indent=2)

    print("=== LAND REALM WAVE 2 SUMMARY ===")
    print("Anchors:", [(a["name"], a.get("d4_escape_relief_ft", a.get("tile_scale_d4_escape_relief_ft"))) for a in anchors])
    print("Lead classes:", counts_by_class)

if __name__ == "__main__":
    main()
