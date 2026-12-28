#!/usr/bin/env python3
"""Track 1: Forensic audit of @benhylak's Maurepas Swamp site (30.151633, -90.597721).

Downloads real USGS 3DEP 1m Bare-Earth DEM (float32 GeoTIFF) and Esri World Imagery
at exact 1:1 pixel registration (1.0 m/px true ground scale), computes Local Relief Model
(LRM) and multi-directional hillshade, and measures radial pullboat logging run geometry.
"""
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
from scipy.ndimage import gaussian_filter, maximum_filter1d

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "maurepas"
RESULTS_DIR = ROOT / "results"
DATA_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

LAT = 30.151633
LON = -90.597721

R_EARTH = 6378137.0


def latlon_to_3857(lat: float, lon: float) -> tuple[float, float]:
    x = R_EARTH * math.radians(lon)
    y = R_EARTH * math.log(math.tan(math.pi / 4.0 + math.radians(lat) / 2.0))
    return x, y


def bbox_3857_for_ground_m(lat: float, lon: float, half_ground_m: float) -> tuple[float, float, float, float]:
    cx, cy = latlon_to_3857(lat, lon)
    # 1 meter on ground = 1 / cos(lat) meters in EPSG:3857
    half_wm = half_ground_m / math.cos(math.radians(lat))
    return (cx - half_wm, cy - half_wm, cx + half_wm, cy + half_wm)


def fetch_3dep_dem(bbox: tuple[float, float, float, float], size: int, out_tif: Path) -> np.ndarray:
    if out_tif.exists() and out_tif.stat().st_size > 10000:
        return tifffile.imread(out_tif).astype(np.float32)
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
    for attempt in range(5):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 200 and len(r.content) > 10000:
            out_tif.write_bytes(r.content)
            return tifffile.imread(BytesIO(r.content)).astype(np.float32)
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()
    raise RuntimeError("Failed to fetch 3DEP DEM")


def fetch_esri_satellite(bbox: tuple[float, float, float, float], size: int, out_jpg: Path) -> np.ndarray:
    if out_jpg.exists() and out_jpg.stat().st_size > 5000:
        return np.array(Image.open(out_jpg).convert("RGB"))
    url = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
    params = {
        "bbox": f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}",
        "bboxSR": "3857",
        "imageSR": "3857",
        "size": f"{size},{size}",
        "format": "jpg",
        "f": "image",
    }
    for attempt in range(5):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 200 and len(r.content) > 5000:
            out_jpg.write_bytes(r.content)
            return np.array(Image.open(BytesIO(r.content)).convert("RGB"))
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()
    raise RuntimeError("Failed to fetch Esri imagery")


def multidir_hillshade(dem: np.ndarray, pixel_m: float, z_factor: float = 10.0) -> np.ndarray:
    dy, dx = np.gradient(dem * z_factor, pixel_m)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    azimuths = [315.0, 45.0, 135.0, 225.0]
    weights = [0.35, 0.25, 0.20, 0.20]
    alt = math.radians(35.0)
    hs = np.zeros_like(dem, dtype=np.float32)
    for az_deg, w in zip(azimuths, weights):
        az = math.radians(az_deg)
        h = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        hs += w * np.clip(h, 0.0, 1.0)
    return hs


def compute_lrm(dem: np.ndarray, sigma_px: float = 20.0) -> np.ndarray:
    valid = np.isfinite(dem) & (dem > -500) & (dem < 10000)
    clean = np.where(valid, dem, np.nanmedian(dem[valid]))
    smooth = gaussian_filter(clean, sigma=sigma_px)
    return clean - smooth


def canopy_greenness_stats(rgb: np.ndarray) -> dict:
    r = rgb[:, :, 0].astype(np.float32)
    g = rgb[:, :, 1].astype(np.float32)
    b = rgb[:, :, 2].astype(np.float32)
    # Excess Green Index (ExG) and Green-Red Vegetation Index (GRVI)
    grvi = (g - r) / (g + r + 1e-5)
    dark_forest = (g >= r * 0.95) & (g >= b * 1.05) & (r < 140) & (g < 160)
    return {
        "mean_rgb": [round(float(r.mean()), 1), round(float(g.mean()), 1), round(float(b.mean()), 1)],
        "mean_grvi": round(float(grvi.mean()), 4),
        "forest_canopy_frac": round(float(dark_forest.mean()), 4),
    }


def analyze_radial_spokes(lrm: np.ndarray, pixel_m: float, center_rc: tuple[int, int]) -> dict:
    """Measure radial pullboat runs emanating from a detected hub center."""
    h, w = lrm.shape
    cy, cx = center_rc
    # Sample polar coordinates: angles 0..359 deg (1-deg steps), radii 40m .. 550m
    angles_deg = np.arange(0, 360, 0.5)
    r_min_m, r_max_m = 45.0, min(550.0, cy * pixel_m - 10, (h - cy) * pixel_m - 10,
                                  cx * pixel_m - 10, (w - cx) * pixel_m - 10)
    radii_m = np.arange(r_min_m, r_max_m, pixel_m)

    # Pullboat runs are incised linear ditches (negative LRM) flanked by slight spoil banks,
    # or alternating trough/ridge. Measure negative LRM trough strength along each ray.
    ray_trough = np.zeros(len(angles_deg), dtype=np.float32)
    ray_profiles = np.zeros((len(angles_deg), len(radii_m)), dtype=np.float32)

    for i, ang in enumerate(angles_deg):
        rad = math.radians(ang)
        # Compass azimuth: 0 = North (-row), 90 = East (+col)
        xs = cx + (radii_m / pixel_m) * math.sin(rad)
        ys = cy - (radii_m / pixel_m) * math.cos(rad)
        xi = np.clip(np.round(xs).astype(int), 0, w - 1)
        yi = np.clip(np.round(ys).astype(int), 0, h - 1)
        prof = lrm[yi, xi]
        ray_profiles[i] = prof
        # Trough depth (negative LRM = incised channel)
        ray_trough[i] = -np.mean(np.minimum(prof, 0.0))

    # Smooth angular profile slightly and detect peaks (spokes)
    sm = gaussian_filter(ray_trough, sigma=1.5, mode="wrap")
    loc_max = maximum_filter1d(sm, size=9, mode="wrap")
    thresh = np.percentile(sm, 65)
    peak_idx = np.where((sm == loc_max) & (sm > thresh))[0]

    spokes = []
    for idx in peak_idx:
        ang = float(angles_deg[idx])
        prof = ray_profiles[idx]
        # Estimate run length: farthest radius where smoothed trough stays below -0.04m
        prof_sm = gaussian_filter(prof, sigma=8.0)
        in_ditch = np.where(prof_sm < -0.03)[0]
        length_m = float(radii_m[in_ditch[-1]]) if len(in_ditch) > 5 else 0.0
        max_depth_m = float(-np.percentile(prof, 5))
        if length_m >= 100.0:
            spokes.append({
                "azimuth_deg": round(ang, 1),
                "length_m": round(length_m, 1),
                "length_ft": round(length_m * 3.28084, 0),
                "depth_p95_m": round(max_depth_m, 3),
            })

    azimuths = [s["azimuth_deg"] for s in spokes]
    spacings = []
    if len(azimuths) >= 2:
        for a, b in zip(azimuths[:-1], azimuths[1:]):
            d = b - a
            if d < 60:
                spacings.append(d)

    return {
        "center_rc": [int(cy), int(cx)],
        "spoke_count": len(spokes),
        "median_length_m": round(float(np.median([s["length_m"] for s in spokes])), 1) if spokes else 0.0,
        "max_length_m": round(float(np.max([s["length_m"] for s in spokes])), 1) if spokes else 0.0,
        "median_length_ft": round(float(np.median([s["length_ft"] for s in spokes])), 0) if spokes else 0.0,
        "max_length_ft": round(float(np.max([s["length_ft"] for s in spokes])), 0) if spokes else 0.0,
        "median_depth_m": round(float(np.median([s["depth_p95_m"] for s in spokes])), 3) if spokes else 0.0,
        "median_angular_spacing_deg": round(float(np.median(spacings)), 1) if spacings else 0.0,
        "spokes": spokes,
    }


def main():
    print("Fetching 1600m x 1600m (1.0 m/px) Maurepas Swamp 3DEP DEM + Esri Satellite...")
    half_m = 800.0
    size = 1600
    bbox = bbox_3857_for_ground_m(LAT, LON, half_m)

    dem = fetch_3dep_dem(bbox, size, DATA_DIR / "maurepas_1600m_1m_3dep.tif")
    sat = fetch_esri_satellite(bbox, size, DATA_DIR / "maurepas_1600m_1m_esri.jpg")

    print(f"DEM shape={dem.shape}, min={np.nanmin(dem):.3f}m, max={np.nanmax(dem):.3f}m, "
          f"p05={np.nanpercentile(dem, 5):.3f}m, p95={np.nanpercentile(dem, 95):.3f}m")

    lrm = compute_lrm(dem, sigma_px=18.0)
    hs = multidir_hillshade(dem, pixel_m=1.0, z_factor=12.0)
    canopy = canopy_greenness_stats(sat)
    print("Canopy stats:", canopy)

    # Also fetch wider 3000m x 3000m (2.0 m/px) context view to see full pullboat complex
    print("Fetching 3000m x 3000m (2.0 m/px) wider context...")
    bbox_wide = bbox_3857_for_ground_m(LAT, LON, 1500.0)
    dem_wide = fetch_3dep_dem(bbox_wide, 1500, DATA_DIR / "maurepas_3000m_2m_3dep.tif")
    sat_wide = fetch_esri_satellite(bbox_wide, 1500, DATA_DIR / "maurepas_3000m_2m_esri.jpg")
    lrm_wide = compute_lrm(dem_wide, sigma_px=12.0)
    hs_wide = multidir_hillshade(dem_wide, pixel_m=2.0, z_factor=12.0)

    # Initial spoke analysis centered at exact coordinate (800, 800)
    spoke_stats = analyze_radial_spokes(lrm, pixel_m=1.0, center_rc=(800, 800))
    print(f"Initial spoke count at center (800,800): {spoke_stats['spoke_count']}, "
          f"median len={spoke_stats['median_length_m']}m ({spoke_stats['median_length_ft']}ft), "
          f"max len={spoke_stats['max_length_m']}m, median depth={spoke_stats['median_depth_m']}m")

    # Save 2x2 diagnostic figure for visual inspection
    fig, axes = plt.subplots(2, 2, figsize=(14, 14), dpi=130)
    axes[0, 0].imshow(sat)
    axes[0, 0].set_title(f"Esri Satellite (1.6 km × 1.6 km)\n{LAT:.6f}, {LON:.6f}", fontsize=11)
    axes[0, 0].plot(800, 800, "r+", ms=12, mew=1.5)

    v = np.percentile(np.abs(lrm), 98)
    axes[0, 1].imshow(hs, cmap="gray", vmin=0.1, vmax=0.95)
    axes[0, 1].imshow(lrm, cmap="RdBu_r", vmin=-v, vmax=v, alpha=0.45)
    axes[0, 1].set_title(f"USGS 3DEP 1m Bare-Earth LiDAR (Hillshade + LRM ±{v:.2f}m)", fontsize=11)
    axes[0, 1].plot(800, 800, "r+", ms=12, mew=1.5)

    axes[1, 0].imshow(sat_wide)
    axes[1, 0].set_title("Esri Satellite — Wider 3.0 km × 3.0 km Context", fontsize=11)
    axes[1, 0].plot(750, 750, "r+", ms=12, mew=1.5)

    vw = np.percentile(np.abs(lrm_wide), 98)
    axes[1, 1].imshow(hs_wide, cmap="gray", vmin=0.1, vmax=0.95)
    axes[1, 1].imshow(lrm_wide, cmap="RdBu_r", vmin=-vw, vmax=vw, alpha=0.45)
    axes[1, 1].set_title(f"USGS 3DEP 2m Wider Context (3.0 km × 3.0 km, LRM ±{vw:.2f}m)", fontsize=11)
    axes[1, 1].plot(750, 750, "r+", ms=12, mew=1.5)

    for ax in axes.flat:
        ax.set_xticks([])
        ax.set_yticks([])

    plt.tight_layout()
    out_png = RESULTS_DIR / "maurepas_audit_preview.png"
    plt.savefig(out_png, dpi=130)
    plt.close()

    summary = {
        "site": "Maurepas Swamp, Louisiana (@benhylak viral site)",
        "lat": LAT,
        "lon": LON,
        "dem_1m_stats": {
            "min_m": round(float(np.nanmin(dem)), 3),
            "max_m": round(float(np.nanmax(dem)), 3),
            "p05_m": round(float(np.nanpercentile(dem, 5)), 3),
            "p50_m": round(float(np.nanpercentile(dem, 50)), 3),
            "p95_m": round(float(np.nanpercentile(dem, 95)), 3),
        },
        "canopy_stats": canopy,
        "initial_center_spoke_stats": spoke_stats,
    }
    (RESULTS_DIR / "maurepas_audit.json").write_text(json.dumps(summary, indent=2))
    print("Saved preview:", out_png)


if __name__ == "__main__":
    main()
