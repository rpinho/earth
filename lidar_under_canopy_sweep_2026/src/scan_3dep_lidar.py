#!/usr/bin/env python3
"""Track 2: Automated Multi-Region USGS 3DEP 1m Bare-Earth LiDAR Under-Canopy Scanner.

Pulls real USGS 3DEP 1m Bare-Earth DEMs (float32 TIFF) + Esri World Imagery (1:1 registered)
across 5 dense-canopy US regions (30 tiles = 30 km^2 at 1.0 m/px), computes multi-scale
Local Relief Models (LRM) and multi-directional hillshades, runs deterministic CV detectors
(radial starburst, circular hearth/sinkhole/mound blobs, orthogonal stone-wall/grid lines),
measures canopy concealment, and renders side-by-side inspection sheets.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import math
import time
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import requests
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter, sobel, maximum_filter
from skimage.transform import probabilistic_hough_line

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "sweep"
RESULTS_DIR = ROOT / "results" / "sweep_cutouts"
DATA_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

R_EARTH = 6378137.0

# 30 targeted 1 km x 1 km dense-canopy tiles across 5 US regions
CANDIDATES = [
    # Region 1: Louisiana Cypress Swamps (Maurepas & Atchafalaya — distinct from @benhylak's site)
    {"id": "la_maurepas_north", "region": "Louisiana Swamps", "label": "Maurepas Swamp North (Blind River)", "lat": 30.1880, "lon": -90.6150, "expected": "pullboat_starburst"},
    {"id": "la_maurepas_west", "region": "Louisiana Swamps", "label": "Maurepas Swamp West (Garyville Tract)", "lat": 30.1320, "lon": -90.6350, "expected": "pullboat_starburst"},
    {"id": "la_maurepas_east", "region": "Louisiana Swamps", "label": "Maurepas Swamp East (Reserve Canal)", "lat": 30.1450, "lon": -90.5350, "expected": "pullboat_starburst"},
    {"id": "la_manchac_swamp", "region": "Louisiana Swamps", "label": "Manchac Swamp Interior", "lat": 30.2950, "lon": -90.4250, "expected": "pullboat_starburst"},
    {"id": "la_atchafalaya_north", "region": "Louisiana Swamps", "label": "Atchafalaya Basin (Bayou Sorrel)", "lat": 30.1400, "lon": -91.3750, "expected": "pullboat_starburst"},
    {"id": "la_verret_swamp", "region": "Louisiana Swamps", "label": "Lake Verret Cypress Tract", "lat": 29.9350, "lon": -91.1950, "expected": "pullboat_starburst"},

    # Region 2: Ohio / Lower Mississippi River Valley (Earthworks & Mounds under Forest)
    {"id": "oh_fort_ancient", "region": "Ohio & Lower MS Valley", "label": "Fort Ancient Wooded Escarpment, OH", "lat": 39.4060, "lon": -84.0910, "expected": "earthwork_ring"},
    {"id": "oh_spruce_hill", "region": "Ohio & Lower MS Valley", "label": "Spruce Hill Wooded Ridge, Ross Co. OH", "lat": 39.2570, "lon": -83.1730, "expected": "earthwork_ring"},
    {"id": "oh_fort_hill", "region": "Ohio & Lower MS Valley", "label": "Fort Hill Forested Plateau, Highland Co. OH", "lat": 39.1155, "lon": -83.4045, "expected": "earthwork_ring"},
    {"id": "la_poverty_point_woods", "region": "Ohio & Lower MS Valley", "label": "Poverty Point / Bayou Macon Forest Edge, LA", "lat": 32.6370, "lon": -91.4090, "expected": "earthwork_ring"},
    {"id": "ms_winterville_woods", "region": "Ohio & Lower MS Valley", "label": "Delta Forested Alluvial Ridge, MS", "lat": 33.4800, "lon": -91.0550, "expected": "earthwork_ring"},
    {"id": "oh_scioto_terrace", "region": "Ohio & Lower MS Valley", "label": "Scioto Trail State Forest Ridge, OH", "lat": 39.2250, "lon": -82.9350, "expected": "earthwork_ring"},

    # Region 3: Appalachian Forests (19th-c. Iron-Furnace Charcoal Hearths & Civil War Trenches)
    {"id": "pa_michaux_south", "region": "Appalachian Forests", "label": "Michaux State Forest (Pine Grove Furnace), PA", "lat": 40.0250, "lon": -77.3200, "expected": "charcoal_hearths"},
    {"id": "pa_michaux_west", "region": "Appalachian Forests", "label": "Michaux State Forest (Caledonia Ridge), PA", "lat": 39.9250, "lon": -77.4550, "expected": "charcoal_hearths"},
    {"id": "pa_rothrock_furnace", "region": "Appalachian Forests", "label": "Rothrock State Forest (Greenwood Furnace), PA", "lat": 40.6600, "lon": -77.7650, "expected": "charcoal_hearths"},
    {"id": "md_catoctin_furnace", "region": "Appalachian Forests", "label": "Catoctin Mountain Forest (Iron Furnace), MD", "lat": 39.5850, "lon": -77.4550, "expected": "charcoal_hearths"},
    {"id": "va_wilderness_woods", "region": "Appalachian Forests", "label": "Wilderness Battlefield Dense Woods, VA", "lat": 38.3130, "lon": -77.7540, "expected": "trench_grid"},
    {"id": "va_spotsylvania_woods", "region": "Appalachian Forests", "label": "Spotsylvania Forested Earthworks, VA", "lat": 38.2250, "lon": -77.5950, "expected": "trench_grid"},

    # Region 4: Florida / Georgia Karst & Coastal Forests (Hidden Sinkhole Clusters & Logging Grids)
    {"id": "fl_ocala_karst", "region": "FL/GA Karst & Coastal", "label": "Ocala National Forest Karst Field, FL", "lat": 29.2150, "lon": -81.7750, "expected": "karst_sinkholes"},
    {"id": "fl_withlacoochee_citrus", "region": "FL/GA Karst & Coastal", "label": "Withlacoochee State Forest (Citrus Tract), FL", "lat": 28.7650, "lon": -82.4150, "expected": "karst_sinkholes"},
    {"id": "fl_san_felasco", "region": "FL/GA Karst & Coastal", "label": "San Felasco Hammock Karst Woods, FL", "lat": 29.7350, "lon": -82.4550, "expected": "karst_sinkholes"},
    {"id": "fl_apalachicola_woods", "region": "FL/GA Karst & Coastal", "label": "Apalachicola NF Logging Tramway Woods, FL", "lat": 30.2250, "lon": -84.7250, "expected": "trench_grid"},
    {"id": "ga_okefenokee_edge", "region": "FL/GA Karst & Coastal", "label": "Okefenokee / Osceola Pine Forest, GA/FL", "lat": 30.3550, "lon": -82.4350, "expected": "trench_grid"},
    {"id": "fl_woodville_karst", "region": "FL/GA Karst & Coastal", "label": "Leon Sinks / Woodville Karst Plain, FL", "lat": 30.3090, "lon": -84.3420, "expected": "karst_sinkholes"},

    # Region 5: New England Forests (18th-19th c. Stone-Wall Farm Grids & Colonial Ghost Towns)
    {"id": "ct_pachaug_walls", "region": "New England Forests", "label": "Pachaug State Forest Stone Walls, CT", "lat": 41.5950, "lon": -71.8750, "expected": "stone_walls"},
    {"id": "ct_meshomasic_walls", "region": "New England Forests", "label": "Meshomasic State Forest Stone Walls, CT", "lat": 41.6150, "lon": -72.5450, "expected": "stone_walls"},
    {"id": "ma_quabbin_prescott", "region": "New England Forests", "label": "Quabbin Forest (Prescott Ghost Town), MA", "lat": 42.4450, "lon": -72.3450, "expected": "stone_walls"},
    {"id": "ma_savoy_walls", "region": "New England Forests", "label": "Savoy Mountain State Forest Farms, MA", "lat": 42.6150, "lon": -73.0350, "expected": "stone_walls"},
    {"id": "nh_pisgah_walls", "region": "New England Forests", "label": "Pisgah State Park Forested Farms, NH", "lat": 42.8450, "lon": -72.4250, "expected": "stone_walls"},
    {"id": "nh_bear_brook_walls", "region": "New England Forests", "label": "Bear Brook State Park Stone Walls, NH", "lat": 43.1250, "lon": -71.3650, "expected": "stone_walls"},
]


def latlon_to_3857(lat: float, lon: float) -> tuple[float, float]:
    x = R_EARTH * math.radians(lon)
    y = R_EARTH * math.log(math.tan(math.pi / 4.0 + math.radians(lat) / 2.0))
    return x, y


def bbox_3857_for_ground_m(lat: float, lon: float, half_ground_m: float) -> tuple[float, float, float, float]:
    cx, cy = latlon_to_3857(lat, lon)
    half_wm = half_ground_m / math.cos(math.radians(lat))
    return (cx - half_wm, cy - half_wm, cx + half_wm, cy + half_wm)


def fetch_tile(cand: dict, half_m: float = 500.0, size: int = 1000) -> dict:
    cid = cand["id"]
    dem_path = DATA_DIR / f"{cid}_3dep.tif"
    sat_path = DATA_DIR / f"{cid}_esri.jpg"
    bbox = bbox_3857_for_ground_m(cand["lat"], cand["lon"], half_m)

    if dem_path.exists() and dem_path.stat().st_size > 10000:
        dem = tifffile.imread(dem_path).astype(np.float32)
    else:
        url = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
        params = {
            "bbox": f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}",
            "bboxSR": "3857",
            "imageSR": "3857",
            "size": f"{size},{size}",
            "format": "tiff",
            "pixelType": "F32",
            "interpolation": "RSP_BilinearInterpolation",
            "f": "image",
        }
        dem = None
        for attempt in range(5):
            r = requests.get(url, params=params, timeout=60)
            if r.status_code == 200 and len(r.content) > 10000:
                dem_path.write_bytes(r.content)
                dem = tifffile.imread(BytesIO(r.content)).astype(np.float32)
                break
            time.sleep(2 * (attempt + 1))
        if dem is None:
            r.raise_for_status()

    if sat_path.exists() and sat_path.stat().st_size > 5000:
        sat = np.array(Image.open(sat_path).convert("RGB"))
    else:
        url = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
        params = {
            "bbox": f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}",
            "bboxSR": "3857",
            "imageSR": "3857",
            "size": f"{size},{size}",
            "format": "jpg",
            "f": "image",
        }
        sat = None
        for attempt in range(5):
            r = requests.get(url, params=params, timeout=60)
            if r.status_code == 200 and len(r.content) > 5000:
                sat_path.write_bytes(r.content)
                sat = np.array(Image.open(BytesIO(r.content)).convert("RGB"))
                break
            time.sleep(2 * (attempt + 1))
        if sat is None:
            r.raise_for_status()

    return analyze_tile(cand, dem, sat, pixel_m=(2.0 * half_m / size))


def multidir_hillshade(dem: np.ndarray, pixel_m: float, z_factor: float = 5.0) -> np.ndarray:
    dy, dx = np.gradient(dem * z_factor, pixel_m)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    hs = np.zeros_like(dem, dtype=np.float32)
    for az_deg, w in [(315.0, 0.35), (45.0, 0.25), (135.0, 0.20), (225.0, 0.20)]:
        az = math.radians(az_deg)
        alt = math.radians(35.0)
        h = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        hs += w * np.clip(h, 0.0, 1.0)
    return hs


def analyze_tile(cand: dict, dem: np.ndarray, sat: np.ndarray, pixel_m: float = 1.0) -> dict:
    valid = np.isfinite(dem) & (dem > -500) & (dem < 10000)
    valid_frac = float(valid.mean())
    if valid_frac < 0.90:
        return {**cand, "status": "invalid_dem", "valid_frac": valid_frac}

    med = float(np.nanmedian(dem[valid]))
    clean = np.where(valid, dem, med)
    elev_range = float(np.percentile(clean, 99) - np.percentile(clean, 1))

    # Multi-scale Local Relief Models
    lrm_fine = clean - gaussian_filter(clean, sigma=5.0)   # stone walls, charcoal hearths, trenches
    lrm_med = clean - gaussian_filter(clean, sigma=18.0)   # pullboat canals, mounds, sinkholes

    # Canopy concealment from Esri satellite
    r = sat[:, :, 0].astype(np.float32)
    g = sat[:, :, 1].astype(np.float32)
    b = sat[:, :, 2].astype(np.float32)
    grvi = (g - r) / (g + r + 1e-5)
    # Dense forest canopy: dark-to-medium green, low brightness, not bright concrete/roads/fields
    forest_mask = (g >= r * 0.90) & (g >= b * 1.02) & (r < 135) & (g < 155) & (b < 125)
    canopy_frac = float(forest_mask.mean())

    # 1) Circular blob / hearth / sinkhole detector via DoG on lrm_fine & lrm_med
    # Hearths (r ~ 4-8m): positive flattened bench or subtle rim; Sinkholes (r ~ 8-25m): strong negative bowl
    dog_hearth = gaussian_filter(lrm_fine, sigma=3.5) - gaussian_filter(lrm_fine, sigma=8.0)
    dog_sink = -(gaussian_filter(lrm_med, sigma=6.0) - gaussian_filter(lrm_med, sigma=16.0))

    # Count distinct local maxima above relief threshold
    h_peaks = (dog_hearth == maximum_filter(dog_hearth, size=15)) & (dog_hearth > 0.12) & (dog_hearth < 1.5)
    # Border exclusion
    h_peaks[:20, :] = h_peaks[-20:, :] = h_peaks[:, :20] = h_peaks[:, -20:] = False
    hearth_count = int(h_peaks.sum())

    s_peaks = (dog_sink == maximum_filter(dog_sink, size=25)) & (dog_sink > 0.45)
    s_peaks[:25, :] = s_peaks[-25:, :] = s_peaks[:, :25] = s_peaks[:, -25:] = False
    sinkhole_count = int(s_peaks.sum())

    # 2) Linear / Orthogonal / Radial detector via Probabilistic Hough on fine-LRM ridges & troughs
    # Normalize lrm_fine by local MAD so both flat swamps (0.15m) and hills (0.5m) trigger cleanly
    mad_fine = float(np.median(np.abs(lrm_fine))) + 1e-4
    # Thin ridge/trough binary mask (stone walls are +LRM ridges; pullboat canals are -LRM troughs)
    ridge_mask = (lrm_fine > max(0.08, 3.0 * mad_fine)) & (lrm_fine < 2.5)
    trough_mask = (lrm_med < -max(0.06, 2.5 * float(np.median(np.abs(lrm_med))) + 1e-4)) & (lrm_med > -4.0)

    # Downsample 2x for fast Hough
    lines_ridge = probabilistic_hough_line(
        ridge_mask[::2, ::2], threshold=18, line_length=20, line_gap=5, rng=42
    )
    lines_trough = probabilistic_hough_line(
        trough_mask[::2, ::2], threshold=20, line_length=28, line_gap=6, rng=42
    )

    # Orthogonal concentration score for ridge lines (stone walls / grids)
    ortho_score = 0.0
    if len(lines_ridge) >= 5:
        angs = []
        lengths = []
        for (x0, y0), (x1, y1) in lines_ridge:
            angs.append(math.degrees(math.atan2(y1 - y0, x1 - x0)) % 90.0)
            lengths.append(math.hypot(x1 - x0, y1 - y0) * 2.0)
        hist, _ = np.histogram(angs, bins=18, range=(0, 90), weights=lengths)
        top2 = float(np.sort(hist)[-2:].sum())
        ortho_score = round(top2 / (sum(lengths) + 1e-5) * min(len(lines_ridge), 120), 2)

    # Radial convergence score for trough lines (pullboat fans)
    # Count how many trough lines have distinct orientations (wide angular spread) & high total length
    radial_score = 0.0
    if len(lines_trough) >= 8:
        angs_t = []
        lens_t = []
        for (x0, y0), (x1, y1) in lines_trough:
            angs_t.append(math.degrees(math.atan2(y1 - y0, x1 - x0)) % 180.0)
            lens_t.append(math.hypot(x1 - x0, y1 - y0) * 2.0)
        hist_t, _ = np.histogram(angs_t, bins=12, range=(0, 180))
        bins_occupied = int((hist_t >= 2).sum())
        radial_score = round(float(bins_occupied) * math.log1p(sum(lens_t) / 100.0), 2)

    # Satellite edge density vs LiDAR LRM edge density (invisibility contrast)
    sat_gray = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    sat_edge = float(np.hypot(sobel(sat_gray, axis=0), sobel(sat_gray, axis=1)).mean())
    lrm_norm = np.clip(lrm_fine / (max(0.25, 4.0 * mad_fine)), -1, 1)
    lidar_edge = float(np.hypot(sobel(lrm_norm, axis=0), sobel(lrm_norm, axis=1)).mean())

    # Composite anomaly score tailored to expected feature family
    exp = cand["expected"]
    if exp == "pullboat_starburst":
        primary_score = radial_score * (0.5 + canopy_frac)
    elif exp == "charcoal_hearths":
        primary_score = hearth_count * (0.5 + canopy_frac)
    elif exp == "karst_sinkholes":
        primary_score = sinkhole_count * (0.5 + canopy_frac)
    elif exp in ("stone_walls", "trench_grid"):
        primary_score = ortho_score * (0.5 + canopy_frac)
    else:  # earthwork_ring
        primary_score = (ortho_score * 0.5 + hearth_count * 0.3 + sinkhole_count * 0.5 + radial_score) * (0.5 + canopy_frac)

    return {
        **cand,
        "status": "ok",
        "valid_frac": round(valid_frac, 4),
        "elev_min_m": round(float(np.min(clean)), 2),
        "elev_max_m": round(float(np.max(clean)), 2),
        "elev_range_m": round(elev_range, 2),
        "lrm_fine_p98_m": round(float(np.percentile(np.abs(lrm_fine), 98)), 3),
        "lrm_med_p98_m": round(float(np.percentile(np.abs(lrm_med), 98)), 3),
        "canopy_frac": round(canopy_frac, 4),
        "mean_grvi": round(float(grvi.mean()), 4),
        "hearth_count": hearth_count,
        "sinkhole_count": sinkhole_count,
        "ridge_line_count": len(lines_ridge),
        "trough_line_count": len(lines_trough),
        "ortho_score": ortho_score,
        "radial_score": radial_score,
        "sat_edge": round(sat_edge, 4),
        "lidar_edge": round(lidar_edge, 4),
        "primary_score": round(float(primary_score), 2),
    }


def render_cutout(rec: dict) -> Path:
    cid = rec["id"]
    dem = tifffile.imread(DATA_DIR / f"{cid}_3dep.tif").astype(np.float32)
    sat = np.array(Image.open(DATA_DIR / f"{cid}_esri.jpg").convert("RGB"))
    valid = np.isfinite(dem) & (dem > -500) & (dem < 10000)
    clean = np.where(valid, dem, float(np.nanmedian(dem[valid])))

    # Choose appropriate LRM scale and hillshade z-factor
    if rec["expected"] in ("stone_walls", "charcoal_hearths", "trench_grid"):
        lrm = clean - gaussian_filter(clean, sigma=5.0)
        z_fac = 3.5 if rec["elev_range_m"] > 20 else 8.0
    else:
        lrm = clean - gaussian_filter(clean, sigma=16.0)
        z_fac = 10.0 if rec["elev_range_m"] < 8 else 3.0

    hs = multidir_hillshade(clean, pixel_m=1.0, z_factor=z_fac)
    v = max(0.15, float(np.percentile(np.abs(lrm), 98)))

    fig, axes = plt.subplots(1, 2, figsize=(11, 5.5), dpi=130)
    axes[0].imshow(sat)
    axes[0].set_title(f"Esri Satellite (1 km × 1 km) | Canopy {rec['canopy_frac']*100:.0f}%", fontsize=10)
    axes[1].imshow(hs, cmap="gray", vmin=0.08, vmax=0.95)
    axes[1].imshow(lrm, cmap="RdBu_r", vmin=-v, vmax=v, alpha=0.38)
    axes[1].set_title(f"USGS 3DEP 1m Bare-Earth LiDAR (LRM ±{v:.2f}m)", fontsize=10)
    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])

    fig.suptitle(
        f"{rec['label']} ({rec['lat']:.4f}, {rec['lon']:.4f}) — {rec['region']}\n"
        f"Score={rec['primary_score']} | Hearths={rec['hearth_count']} Sinks={rec['sinkhole_count']} "
        f"Ortho={rec['ortho_score']} Radial={rec['radial_score']}",
        fontsize=10.5,
        fontweight="bold",
    )
    plt.tight_layout()
    out = RESULTS_DIR / f"{cid}_cutout.png"
    plt.savefig(out, dpi=130)
    plt.close()
    return out


def main():
    print(f"Scanning {len(CANDIDATES)} tiles (30 km^2 at 1.0 m/px) across 5 US dense-canopy regions...")
    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(fetch_tile, c): c for c in CANDIDATES}
        for fut in as_completed(futs):
            c = futs[fut]
            try:
                res = fut.result()
                results.append(res)
                print(
                    f"  [OK] {res['id']:25s} | canopy={res.get('canopy_frac',0)*100:4.1f}% "
                    f"| score={res.get('primary_score',0):6.1f} | H={res.get('hearth_count',0):3d} "
                    f"S={res.get('sinkhole_count',0):3d} O={res.get('ortho_score',0):5.1f} R={res.get('radial_score',0):5.1f}"
                )
            except Exception as e:
                print(f"  [ERR] {c['id']}: {e}")
                results.append({**c, "status": "error", "error": str(e)})

    ok = [r for r in results if r.get("status") == "ok"]
    ok.sort(key=lambda x: x["primary_score"], reverse=True)

    # Group top 2 per region and render side-by-side cutouts
    by_region: dict[str, list[dict]] = {}
    for r in ok:
        by_region.setdefault(r["region"], []).append(r)

    top_cutouts = []
    print("\n=== TOP 2 CANDIDATES PER REGION ===")
    for reg, items in by_region.items():
        items.sort(key=lambda x: x["primary_score"], reverse=True)
        print(f"\n[{reg}]")
        for r in items[:2]:
            p = render_cutout(r)
            top_cutouts.append(str(p))
            print(f"  {r['id']:25s} ({r['lat']:.4f}, {r['lon']:.4f}) score={r['primary_score']} canopy={r['canopy_frac']*100:.1f}% -> {p.name}")

    out_json = ROOT / "results" / "sweep_catalog.json"
    out_json.write_text(json.dumps({"total_tiles": len(CANDIDATES), "ok_tiles": len(ok), "results": results, "top_cutouts": top_cutouts}, indent=2))
    print(f"\nSaved catalog: {out_json} ({len(top_cutouts)} cutouts rendered)")


if __name__ == "__main__":
    main()
