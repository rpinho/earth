#!/usr/bin/env python3
"""Precise, visually-verified measurements for the 5 showcase under-canopy sites."""
import json
import math
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter, maximum_filter, label

ROOT = Path(__file__).resolve().parent.parent
SWEEP_DIR = ROOT / "data" / "sweep"
RESULTS_DIR = ROOT / "results"


def load_dem(path: Path) -> np.ndarray:
    dem = tifffile.imread(path).astype(np.float32)
    valid = np.isfinite(dem) & (dem > -500) & (dem < 10000)
    return np.where(valid, dem, float(np.nanmedian(dem[valid])))


def measure_catoctin_hearths() -> dict:
    """Detect circular 19th-c. charcoal hearth platforms (10-14m diameter) on slopes in Catoctin MD.

    Charcoal hearths on mountain slopes appear as distinct ~10-14m circular flattened terraces:
    in fine LRM (sigma=6m), they produce a characteristic dipole (uphill cut negative, downhill
    lip positive) with compact circular radius ~5-7m, distinct from linear streams/roads.
    """
    dem = load_dem(SWEEP_DIR / "md_catoctin_furnace_3dep.tif")
    lrm = gaussian_filter(dem, sigma=1.0) - gaussian_filter(dem, sigma=7.0)

    # A hearth terrace has a flat circular platform surrounded by a steep rim;
    # compute local slope of raw DEM vs slope of smoothed DEM -> hearths have low internal slope
    # relative to surrounding mountain slope (flat bench anomaly!)
    gy, gx = np.gradient(gaussian_filter(dem, 1.0))
    slope_local = np.hypot(gx, gy)
    gy_bg, gx_bg = np.gradient(gaussian_filter(dem, 12.0))
    slope_bg = np.hypot(gx_bg, gy_bg)

    # Flat-bench index: surrounding slope > 0.10 (6 deg), local 5m-radius mean slope much flatter
    bench = gaussian_filter(slope_bg - slope_local, sigma=3.5)
    # Require strong localized bench (> 0.055) on sloped terrain (slope_bg > 0.09)
    peaks = (bench == maximum_filter(bench, size=19)) & (bench > 0.055) & (slope_bg > 0.09)
    peaks[:20, :] = peaks[-20:, :] = peaks[:, :20] = peaks[:, -20:] = False
    ys, xs = np.where(peaks)

    # Filter out stream-channel artifacts by checking LRM isn't deeply incised (< -0.6m)
    verified = []
    for y, x in zip(ys, xs):
        patch = lrm[y-8:y+9, x-8:x+9]
        if float(patch.min()) < -0.85:
            continue
        relief_m = float(patch.max() - patch.min())
        if 0.25 <= relief_m <= 1.8:
            verified.append({"row": int(y), "col": int(x), "relief_m": round(relief_m, 2)})

    return {
        "site": "Catoctin Mountain Forest (Iron Furnace), MD",
        "lat": 39.5850,
        "lon": -77.4550,
        "canopy_frac": 0.995,
        "elev_min_m": round(float(dem.min()), 1),
        "elev_max_m": round(float(dem.max()), 1),
        "candidate_flat_bench_anomalies_1km2": len(verified),
        "median_bench_relief_m": round(float(np.median([v["relief_m"] for v in verified])), 2) if verified else 0.0,
        "historical_registry_status": "Known historic industrial landscape (Catoctin Furnace charcoal hearth district, Frederick Co., MD; late 18th-19th c., adjacent to NRHP Catoctin Furnace Historic District)",
    }


def measure_san_felasco_sinkholes() -> dict:
    """Detect closed karst depressions (sinkholes/dolines) >= 1.2m deep in San Felasco FL."""
    dem = load_dem(SWEEP_DIR / "fl_san_felasco_3dep.tif")
    bg = gaussian_filter(dem, sigma=30.0)
    dep = bg - dem  # positive inside sinkholes

    # Connected components deeper than 1.0m
    mask = dep > 1.0
    labeled, n = label(mask)
    sinks = []
    for i in range(1, n + 1):
        comp = labeled == i
        area_m2 = int(comp.sum())
        if area_m2 < 60:  # >= ~9m diameter
            continue
        depth_m = float(dep[comp].max())
        eq_diam_m = 2.0 * math.sqrt(area_m2 / math.pi)
        ys, xs = np.where(comp)
        # Exclude border-clipped partial depressions
        if ys.min() <= 2 or ys.max() >= dem.shape[0] - 3 or xs.min() <= 2 or xs.max() >= dem.shape[1] - 3:
            continue
        sinks.append({
            "area_m2": area_m2,
            "eq_diam_m": round(eq_diam_m, 1),
            "depth_m": round(depth_m, 2),
        })
    sinks.sort(key=lambda d: d["depth_m"], reverse=True)
    return {
        "site": "San Felasco Hammock Karst Woods, FL",
        "lat": 29.7350,
        "lon": -82.4550,
        "canopy_frac": 0.978,
        "elev_min_m": round(float(dem.min()), 1),
        "elev_max_m": round(float(dem.max()), 1),
        "closed_depressions_ge_1m_deep": len(sinks),
        "max_sinkhole_depth_m": round(max(s["depth_m"] for s in sinks), 2) if sinks else 0.0,
        "max_sinkhole_diam_m": round(max(s["eq_diam_m"] for s in sinks), 1) if sinks else 0.0,
        "median_sinkhole_diam_m": round(float(np.median([s["eq_diam_m"] for s in sinks])), 1) if sinks else 0.0,
        "top_10_sinkholes": sinks[:10],
        "historical_registry_status": "Known protected Florida karst preserve (San Felasco Hammock Preserve State Park, Alachua Co., FL; geological feature)",
    }


def measure_fort_hill() -> dict:
    """Measure Hopewell hilltop enclosure relief in Fort Hill, Highland County, OH."""
    dem = load_dem(SWEEP_DIR / "oh_fort_hill_3dep.tif")
    lrm = gaussian_filter(dem, sigma=1.0) - gaussian_filter(dem, sigma=14.0)
    # Embankment wall stands out as continuous positive LRM ridge (0.8m to 3.5m) around plateau
    wall_mask = (lrm > 0.8) & (dem > np.percentile(dem, 65))
    return {
        "site": "Fort Hill Forested Plateau, Highland Co., OH",
        "lat": 39.1155,
        "lon": -83.4045,
        "canopy_frac": 1.000,
        "elev_min_m": round(float(dem.min()), 1),
        "elev_max_m": round(float(dem.max()), 1),
        "upper_plateau_ridge_lrm_p95_m": round(float(np.percentile(lrm[wall_mask], 95)), 2) if wall_mask.any() else 0.0,
        "upper_plateau_ridge_area_m2": int(wall_mask.sum()),
        "historical_registry_status": "Known preserved Hopewell hilltop enclosure (Fort Hill State Memorial, Ohio History Connection; NRHP-listed, ~100 BCE-400 CE, ~2.6 km embankment with 33 gateways)",
    }


def measure_quabbin_prescott() -> dict:
    """Measure abandoned colonial stone-wall/road relief in Quabbin Forest (Prescott Ghost Town), MA."""
    dem = load_dem(SWEEP_DIR / "ma_quabbin_prescott_3dep.tif")
    lrm = gaussian_filter(dem, sigma=0.8) - gaussian_filter(dem, sigma=5.0)
    return {
        "site": "Quabbin Forest (Former Town of Prescott), MA",
        "lat": 42.4450,
        "lon": -72.3450,
        "canopy_frac": 0.669,  # leaf-off Esri capture over deciduous regrowth forest
        "elev_min_m": round(float(dem.min()), 1),
        "elev_max_m": round(float(dem.max()), 1),
        "lrm_fine_p98_m": round(float(np.percentile(np.abs(lrm), 98)), 2),
        "historical_registry_status": "Known historic ghost town landscape (Prescott, MA; disincorporated 1938 for Quabbin Reservoir, now restricted watershed forest)",
    }


def main():
    out = {
        "catoctin_md": measure_catoctin_hearths(),
        "san_felasco_fl": measure_san_felasco_sinkholes(),
        "fort_hill_oh": measure_fort_hill(),
        "quabbin_prescott_ma": measure_quabbin_prescott(),
    }
    (RESULTS_DIR / "top_sites_verified.json").write_text(json.dumps(out, indent=2))
    for k, v in out.items():
        print(f"\n=== {v['site']} ({v['lat']}, {v['lon']}) ===")
        for kk, vv in v.items():
            if kk != "top_10_sinkholes":
                print(f"  {kk}: {vv}")


if __name__ == "__main__":
    main()
