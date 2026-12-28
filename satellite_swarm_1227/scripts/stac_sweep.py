#!/usr/bin/env python3
"""
Real-data Sentinel-2 L2A STAC sweep & change-detection engine.
Streams exact AOI windows from Element 84 Earth Search public COGs,
applies PB 04.00 radiometric offset harmonization + SCL cloud/shadow masking,
computes exact UTM pixel-area physical changes, and saves reproducible arrays.
"""
import concurrent.futures
import datetime as dt
import json
import math
import pathlib
import sys
import traceback
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pyproj
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds
import requests
from scipy import ndimage

STAC_URL = "https://earth-search.aws.element84.com/v1/search"
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw_sources"
RES_DIR = BASE_DIR / "results"
RAW_DIR.mkdir(parents=True, exist_ok=True)
RES_DIR.mkdir(parents=True, exist_ok=True)


def bbox_wgs84(lat: float, lon: float, half_width_km: float) -> List[float]:
    dlat = half_width_km / 111.32
    dlon = half_width_km / (111.32 * max(0.15, math.cos(math.radians(lat))))
    return [round(lon - dlon, 5), round(lat - dlat, 5), round(lon + dlon, 5), round(lat + dlat, 5)]


def utm_epsg(lat: float, lon: float) -> int:
    zone = int((lon + 180) / 6) + 1
    return (32600 + zone) if lat >= 0 else (32700 + zone)


def stac_search(bbox: List[float], year_start: int, year_end: int, max_cloud: float = 12.0, limit: int = 80) -> List[dict]:
    payload = {
        "collections": ["sentinel-2-l2a"],
        "bbox": bbox,
        "datetime": f"{year_start}-01-01T00:00:00Z/{year_end}-12-31T23:59:59Z",
        "query": {
            "eo:cloud_cover": {"lt": max_cloud},
            "s2:nodata_pixel_percentage": {"lt": 25},
        },
        "limit": limit,
    }
    r = requests.post(STAC_URL, json=payload, timeout=30)
    r.raise_for_status()
    return r.json().get("features", [])


def bbox_covered_by_item(item: dict, bbox: List[float]) -> bool:
    ib = item.get("bbox")
    if not ib or len(ib) < 4:
        return False
    # Check rough bounding box containment with tiny margin
    return ib[0] <= bbox[0] + 0.01 and ib[1] <= bbox[1] + 0.01 and ib[2] >= bbox[2] - 0.01 and ib[3] >= bbox[3] - 0.01


def select_best_pair(
    before_items: List[dict],
    after_items: List[dict],
    bbox: List[float],
    dry_months: List[int],
) -> Optional[Tuple[dict, dict]]:
    def filter_items(items, prefer_months):
        good = [it for it in items if bbox_covered_by_item(it, bbox)]
        if not good:
            good = items
        if not good:
            return []
        in_dry = [it for it in good if int(it["properties"]["datetime"][5:7]) in prefer_months]
        return in_dry if in_dry else good

    b_pool = filter_items(before_items, dry_months)
    a_pool = filter_items(after_items, dry_months)
    if not b_pool or not a_pool:
        return None

    # Prefer same MGRS tile (grid:code) and closely matched day-of-year, low cloud cover, widest year span
    best_score = 1e18
    best_pair = None
    for b in b_pool:
        b_dt = dt.datetime.fromisoformat(b["properties"]["datetime"].replace("Z", "+00:00"))
        b_cc = b["properties"].get("eo:cloud_cover", 10.0)
        b_nd = b["properties"].get("s2:nodata_pixel_percentage", 0.0)
        b_tile = b["properties"].get("grid:code", "")
        b_doy = b_dt.timetuple().tm_yday
        for a in a_pool:
            a_dt = dt.datetime.fromisoformat(a["properties"]["datetime"].replace("Z", "+00:00"))
            a_cc = a["properties"].get("eo:cloud_cover", 10.0)
            a_nd = a["properties"].get("s2:nodata_pixel_percentage", 0.0)
            a_tile = a["properties"].get("grid:code", "")
            a_doy = a_dt.timetuple().tm_yday
            doy_diff = min(abs(a_doy - b_doy), 365 - abs(a_doy - b_doy))
            year_span = (a_dt - b_dt).days / 365.25
            if year_span < 1.5:
                continue
            tile_pen = 0.0 if (b_tile and b_tile == a_tile) else 40.0
            # Lower score is better: prioritize low cloud cover, full swath (low nodata), matched season, same tile
            score = (b_cc + a_cc) * 2.5 + (b_nd + a_nd) * 1.5 + doy_diff * 0.6 + tile_pen - year_span * 2.5
            if score < best_score:
                best_score = score
                best_pair = (b, a)
    return best_pair


def get_scale_offset(item: dict, asset_key: str) -> Tuple[float, float]:
    # Element 84 Earth Search v1 sets earthsearch:boa_offset_applied=True when the COG
    # ALREADY has the PB04+ (-1000 DN) offset subtracted, even though raster:bands
    # still lists offset=-0.1. Never subtract -0.1 twice!
    if item["properties"].get("earthsearch:boa_offset_applied", False):
        return 0.0001, 0.0
    asset = item["assets"][asset_key]
    rb = asset.get("raster:bands")
    if rb and isinstance(rb, list) and len(rb) > 0:
        scale = float(rb[0].get("scale", 0.0001))
        offset = float(rb[0].get("offset", 0.0))
        return scale, offset
    return 0.0001, 0.0


def read_band_to_grid(
    url: str,
    dst_crs: str,
    dst_transform: rasterio.Affine,
    dst_shape: Tuple[int, int],
    resampling: Resampling = Resampling.bilinear,
) -> np.ndarray:
    dst = np.zeros(dst_shape, dtype=np.float32)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF"):
        with rasterio.open(url) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=dst,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=dst_transform,
                dst_crs=dst_crs,
                resampling=resampling,
                dst_nodata=0.0,
            )
    return dst


def extract_scene_stack(
    item: dict,
    dst_crs: str,
    dst_transform: rasterio.Affine,
    dst_shape: Tuple[int, int],
) -> Dict[str, np.ndarray]:
    assets = item["assets"]
    band_map = {
        "blue": "blue",
        "green": "green",
        "red": "red",
        "nir": "nir",
        "swir16": "swir16",
        "scl": "scl",
    }
    stack = {}
    for k, ak in band_map.items():
        href = assets[ak]["href"]
        resamp = Resampling.nearest if k == "scl" else Resampling.bilinear
        arr = read_band_to_grid(href, dst_crs, dst_transform, dst_shape, resampling=resamp)
        if k == "scl":
            stack[k] = arr.astype(np.uint8)
        else:
            scale, offset = get_scale_offset(item, ak)
            # Zero is nodata in Sentinel-2 L2A
            valid = arr > 0
            refl = np.zeros_like(arr, dtype=np.float32)
            refl[valid] = np.clip(arr[valid] * scale + offset, 0.0001, 1.0)
            stack[k] = refl
    return stack


def compute_indices(s: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    eps = 1e-6
    r, g, b, nir, swir = s["red"], s["green"], s["blue"], s["nir"], s["swir16"]
    ndvi = (nir - r) / (nir + r + eps)
    ndwi = (g - nir) / (g + nir + eps)
    mndwi = (g - swir) / (g + swir + eps)
    ndbi = (swir - nir) / (swir + nir + eps)
    bsi = ((swir + r) - (nir + b)) / ((swir + r) + (nir + b) + eps)
    return {"ndvi": ndvi, "ndwi": ndwi, "mndwi": mndwi, "ndbi": ndbi, "bsi": bsi}


def process_candidate(cand: dict) -> dict:
    cid = cand["id"]
    lat, lon = float(cand["lat"]), float(cand["lon"])
    hw = float(cand.get("half_width_km", 6.0))
    dry_months = cand.get("dry_months", [6, 7, 8, 9])
    b_yr = cand.get("before_year_range", [2017, 2019])
    a_yr = cand.get("after_year_range", [2024, 2026])
    bbox = bbox_wgs84(lat, lon, hw)

    try:
        b_items = stac_search(bbox, b_yr[0], b_yr[1], max_cloud=12.0)
        a_items = stac_search(bbox, a_yr[0], a_yr[1], max_cloud=12.0)
        pair = select_best_pair(b_items, a_items, bbox, dry_months)
        if not pair:
            # Widen cloud cover slightly to 18% and retry
            b_items = stac_search(bbox, b_yr[0], b_yr[1], max_cloud=18.0)
            a_items = stac_search(bbox, a_yr[0], a_yr[1], max_cloud=18.0)
            pair = select_best_pair(b_items, a_items, bbox, dry_months)
        if not pair:
            return {"id": cid, "ok": False, "error": f"No valid cloud-free pair (b={len(b_items)}, a={len(a_items)})"}

        b_item, a_item = pair
        epsg = utm_epsg(lat, lon)
        dst_crs = f"EPSG:{epsg}"
        transformer = pyproj.Transformer.from_crs("EPSG:4326", dst_crs, always_xy=True)
        cx, cy = transformer.transform(lon, lat)
        half_m = hw * 1000.0
        res = 10.0  # 10m native Sentinel-2 resolution
        width = int(round((2 * half_m) / res))
        height = int(round((2 * half_m) / res))
        # Cap dimensions to 2000x2000 (20km x 20km at 10m)
        if width > 2000:
            res = (2 * half_m) / 2000.0
            width = height = 2000
        minx = cx - half_m
        maxy = cy + half_m
        dst_transform = rasterio.Affine(res, 0.0, minx, 0.0, -res, maxy)
        dst_shape = (height, width)

        b_stack = extract_scene_stack(b_item, dst_crs, dst_transform, dst_shape)
        a_stack = extract_scene_stack(a_item, dst_crs, dst_transform, dst_shape)

        # Clear-sky SCL mask (exclude 0=nodata, 1=sat, 3=cloud_shadow, 8=cloud_med, 9=cloud_high, 10=cirrus)
        bad_scl = {0, 1, 3, 8, 9, 10}
        b_clear = (~np.isin(b_stack["scl"], list(bad_scl))) & (b_stack["nir"] > 0.0)
        a_clear = (~np.isin(a_stack["scl"], list(bad_scl))) & (a_stack["nir"] > 0.0)
        valid = b_clear & a_clear
        clear_frac = float(valid.mean())
        if clear_frac < 0.85:
            return {
                "id": cid,
                "ok": False,
                "error": f"Clear-sky overlap too low ({clear_frac*100:.1f}%)",
                "before_id": b_item["id"],
                "after_id": a_item["id"],
            }

        bi = compute_indices(b_stack)
        ai = compute_indices(a_stack)

        px_area_km2 = (res * res) / 1e6
        cat = cand["category"]

        # Category-specific physical change masks (morphologically opened 3x3 to kill 1px jitter)
        struct = np.ones((3, 3), dtype=bool)
        if cat == "mining":
            # Vegetation loss (NDVI drop >= 0.25 from vegetated > 0.45) OR strong bare-soil/pit surge (dBSI >= 0.20)
            raw_veg_loss = valid & (bi["ndvi"] >= 0.45) & ((bi["ndvi"] - ai["ndvi"]) >= 0.25)
            raw_soil_gain = valid & ((ai["bsi"] - bi["bsi"]) >= 0.22) & (ai["ndvi"] < 0.35)
            change_mask = ndimage.binary_opening(raw_veg_loss | raw_soil_gain, structure=struct)
            metric_name = "forest_to_pit_or_bare_km2"
            delta_idx_mean = float((ai["ndvi"][change_mask] - bi["ndvi"][change_mask]).mean()) if change_mask.any() else 0.0
        elif cat == "infrastructure":
            # Built-up / excavation / brine-pond / solar-panel conversion
            # Check both NDBI/BSI increase (construction/concrete) AND solar/brine-pond water/dark-panel shift
            raw_built = valid & (
                (((ai["ndbi"] - bi["ndbi"]) >= 0.18) & (ai["ndvi"] < 0.30))
                | ((bi["ndvi"] >= 0.40) & ((bi["ndvi"] - ai["ndvi"]) >= 0.25))
                | (((ai["mndwi"] - bi["mndwi"]) >= 0.25) & (ai["mndwi"] > 0.0))  # lithium brine ponds!
            )
            # Also capture dark solar arrays on bright desert (large reflectance drop in red+green+blue)
            b_albedo = (b_stack["red"] + b_stack["green"] + b_stack["blue"]) / 3.0
            a_albedo = (a_stack["red"] + a_stack["green"] + a_stack["blue"]) / 3.0
            raw_solar = valid & (b_albedo > 0.16) & ((b_albedo - a_albedo) >= 0.08) & (ai["ndvi"] < 0.20)
            change_mask = ndimage.binary_opening(raw_built | raw_solar, structure=struct)
            metric_name = "engineered_footprint_km2"
            delta_idx_mean = float((ai["ndbi"][change_mask] - bi["ndbi"][change_mask]).mean()) if change_mask.any() else 0.0
        else:
            # earth_change: water loss, water gain, or lava/landslide scar
            # Detect water loss (MNDWI or NDWI > 0.05 before -> < -0.05 after)
            w_before = valid & ((bi["mndwi"] > 0.05) | (bi["ndwi"] > 0.08))
            w_after = valid & ((ai["mndwi"] > 0.05) | (ai["ndwi"] > 0.08))
            water_loss = ndimage.binary_opening(w_before & (~w_after), structure=struct)
            water_gain = ndimage.binary_opening((~w_before) & w_after, structure=struct)
            # Also detect fresh volcanic lava / dark basalt / landslide (albedo or NDVI collapse)
            veg_or_ice_loss = ndimage.binary_opening(valid & ((bi["ndvi"] - ai["ndvi"]) >= 0.25), structure=struct)
            if water_loss.sum() >= max(water_gain.sum(), veg_or_ice_loss.sum()):
                change_mask = water_loss
                metric_name = "water_loss_km2"
                delta_idx_mean = float((ai["ndwi"][change_mask] - bi["ndwi"][change_mask]).mean()) if change_mask.any() else 0.0
            elif water_gain.sum() >= veg_or_ice_loss.sum():
                change_mask = water_gain
                metric_name = "water_gain_km2"
                delta_idx_mean = float((ai["ndwi"][change_mask] - bi["ndwi"][change_mask]).mean()) if change_mask.any() else 0.0
            else:
                change_mask = veg_or_ice_loss
                metric_name = "surface_change_km2"
                delta_idx_mean = float((ai["ndvi"][change_mask] - bi["ndvi"][change_mask]).mean()) if change_mask.any() else 0.0

        changed_km2 = float(change_mask.sum() * px_area_km2)
        total_valid_km2 = float(valid.sum() * px_area_km2)

        # Save raw arrays for exact reproducibility, visual rendering, and Astra red-team verification
        npz_path = RAW_DIR / f"{cid}_stack.npz"
        np.savez_compressed(
            npz_path,
            b_red=b_stack["red"], b_green=b_stack["green"], b_blue=b_stack["blue"],
            b_nir=b_stack["nir"], b_swir16=b_stack["swir16"], b_scl=b_stack["scl"],
            a_red=a_stack["red"], a_green=a_stack["green"], a_blue=a_stack["blue"],
            a_nir=a_stack["nir"], a_swir16=a_stack["swir16"], a_scl=a_stack["scl"],
            valid=valid, change_mask=change_mask,
            pixel_res_m=np.array([res], dtype=np.float32),
        )

        rec = {
            "id": cid,
            "ok": True,
            "name": cand["name"],
            "category": cat,
            "lat": lat,
            "lon": lon,
            "half_width_km": hw,
            "bbox_wgs84": bbox,
            "utm_epsg": epsg,
            "pixel_res_m": res,
            "grid_shape": [height, width],
            "before_scene_id": b_item["id"],
            "before_date": b_item["properties"]["datetime"][:10],
            "before_cloud_cover_scene_pct": round(float(b_item["properties"].get("eo:cloud_cover", -1)), 2),
            "after_scene_id": a_item["id"],
            "after_date": a_item["properties"]["datetime"][:10],
            "after_cloud_cover_scene_pct": round(float(a_item["properties"].get("eo:cloud_cover", -1)), 2),
            "clear_sky_aoi_pct": round(clear_frac * 100.0, 2),
            "total_valid_aoi_km2": round(total_valid_km2, 3),
            "metric_name": metric_name,
            "changed_km2": round(changed_km2, 3),
            "changed_acres": round(changed_km2 * 247.105, 1),
            "changed_football_fields": round(changed_km2 * 186.88, 1),  # NFL field 5351 m^2
            "delta_index_mean_in_mask": round(delta_idx_mean, 4),
            "expected_change": cand.get("expected_change", ""),
            "wikipedia_novelty_hypothesis": cand.get("wikipedia_novelty_hypothesis", ""),
            "npz_path": str(npz_path),
        }
        (RES_DIR / f"{cid}_metrics.json").write_text(json.dumps(rec, indent=2))
        return rec
    except Exception as e:
        return {"id": cid, "ok": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-400:]}


def main():
    cands = []
    for p in sorted(RES_DIR.glob("scout_*.json")):
        if p.name.endswith("_raw.json"):
            continue
        data = json.loads(p.read_text())
        cands.extend(data.get("candidates", []))
    print(f"Loaded {len(cands)} candidates from scouts.", flush=True)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(process_candidate, c): c["id"] for c in cands}
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            status = f"OK {res['changed_km2']} km2 ({res['before_date']} -> {res['after_date']}, clear {res['clear_sky_aoi_pct']}%)" if res.get("ok") else f"FAIL: {res.get('error')}"
            print(f"[{res['id']}] {status}", flush=True)

    results.sort(key=lambda r: (r.get("ok", False), r.get("changed_km2", 0.0)), reverse=True)
    (RES_DIR / "sweep_summary.json").write_text(json.dumps(results, indent=2))
    print(f"\nSaved sweep_summary.json ({sum(1 for r in results if r.get('ok'))}/{len(results)} succeeded).")


if __name__ == "__main__":
    main()
