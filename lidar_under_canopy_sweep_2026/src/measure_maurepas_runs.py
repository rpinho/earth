#!/usr/bin/env python3
"""Refined forensic geometry measurement of Maurepas Swamp cypress pullboat logging runs
at 30.151633, -90.597721 (St. John the Baptist Parish, LA) using real USGS 3DEP 1m/2m DEMs.

Measures:
- Linear pullboat run segments via Probabilistic Hough on denoised Local Relief Model (LRM)
- Length distribution (meters & feet), azimuth distribution, inter-run spacing, and relief (cm)
- Cross-section profile of a classic pullboat run (spoil ridges + central incised drag channel)
"""
import json
import math
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter
from skimage.transform import probabilistic_hough_line

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "maurepas"
RESULTS_DIR = ROOT / "results"


def merge_collinear_segments(segs: list[tuple[tuple[int, int], tuple[int, int]]],
                             pixel_m: float,
                             ang_tol_deg: float = 5.0,
                             dist_tol_m: float = 25.0) -> list[dict]:
    """Group and measure distinct pullboat runs from Hough line segments."""
    items = []
    for (x0, y0), (x1, y1) in segs:
        dx = (x1 - x0) * pixel_m
        dy = (y1 - y0) * pixel_m
        length_m = math.hypot(dx, dy)
        if length_m < 45.0:
            continue
        # Compass azimuth [0, 180)
        az = math.degrees(math.atan2(dx, -dy)) % 180.0
        mx = 0.5 * (x0 + x1) * pixel_m
        my = 0.5 * (y0 + y1) * pixel_m
        items.append({
            "x0": x0 * pixel_m, "y0": y0 * pixel_m,
            "x1": x1 * pixel_m, "y1": y1 * pixel_m,
            "mx": mx, "my": my,
            "az": az, "len_m": length_m,
        })

    # Greedy merge of nearly collinear, nearby segments (same pullboat run)
    items.sort(key=lambda d: d["len_m"], reverse=True)
    used = [False] * len(items)
    merged = []
    for i, a in enumerate(items):
        if used[i]:
            continue
        used[i] = True
        group = [a]
        rad = math.radians(a["az"])
        # Unit direction vector along line: (sin(az), -cos(az))
        ux, uy = math.sin(rad), -math.cos(rad)
        # Normal vector: (cos(az), sin(az))
        nx, ny = math.cos(rad), math.sin(rad)

        for j in range(i + 1, len(items)):
            if used[j]:
                continue
            b = items[j]
            da = abs(a["az"] - b["az"])
            da = min(da, 180.0 - da)
            if da > ang_tol_deg:
                continue
            # Perpendicular distance between midpoints
            perp = abs((b["mx"] - a["mx"]) * nx + (b["my"] - a["my"]) * ny)
            if perp > dist_tol_m:
                continue
            used[j] = True
            group.append(b)

        # Project all endpoints onto unit vector to get merged span length
        projs = []
        pts = []
        for g in group:
            for px, py in [(g["x0"], g["y0"]), (g["x1"], g["y1"])]:
                t = (px - a["mx"]) * ux + (py - a["my"]) * uy
                projs.append(t)
                pts.append((px, py))
        span_m = max(projs) - min(projs)
        i_min = int(np.argmin(projs))
        i_max = int(np.argmax(projs))
        merged.append({
            "x0_m": round(pts[i_min][0], 1),
            "y0_m": round(pts[i_min][1], 1),
            "x1_m": round(pts[i_max][0], 1),
            "y1_m": round(pts[i_max][1], 1),
            "azimuth_deg": round(a["az"], 1),
            "length_m": round(span_m, 1),
            "length_ft": round(span_m * 3.28084, 0),
            "n_subsegs": len(group),
        })
    return merged


def measure_tile(dem_path: Path, pixel_m: float, sigma_bg: float) -> dict:
    dem = tifffile.imread(dem_path).astype(np.float32)
    valid = np.isfinite(dem) & (dem > -100) & (dem < 1000)
    clean = np.where(valid, dem, float(np.nanmedian(dem[valid])))

    # Denoise tiny 1m canopy-penetration noise slightly (sigma=1.2m), then subtract smooth background
    lrm = gaussian_filter(clean, sigma=1.2 / pixel_m) - gaussian_filter(clean, sigma=sigma_bg / pixel_m)

    # Pullboat runs have paired subtle spoil ridges (+0.04m to +0.18m) flanking a central trough (-0.03m to -0.15m).
    # Mask positive ridge crests (excluding the wide main bayou which is strongly negative < -0.15m)
    ridge_mask = (lrm > 0.045) & (lrm < 0.35)
    trough_mask = (lrm < -0.040) & (lrm > -0.22)
    linear_mask = ridge_mask | trough_mask

    segs = probabilistic_hough_line(
        linear_mask,
        threshold=int(35 / pixel_m),
        line_length=int(75 / pixel_m),
        line_gap=int(18 / pixel_m),
        rng=42,
    )
    runs = merge_collinear_segments(segs, pixel_m=pixel_m, ang_tol_deg=4.5, dist_tol_m=16.0)
    # Keep runs >= 90m
    runs = [r for r in runs if r["length_m"] >= 90.0]
    runs.sort(key=lambda r: r["length_m"], reverse=True)

    # Compute relief (crest-to-trough) along perpendicular transects of the top 20 runs
    reliefs_cm = []
    h, w = lrm.shape
    for r in runs[:25]:
        mx = 0.5 * (r["x0_m"] + r["x1_m"]) / pixel_m
        my = 0.5 * (r["y0_m"] + r["y1_m"]) / pixel_m
        rad = math.radians(r["azimuth_deg"])
        nx, ny = math.cos(rad), math.sin(rad)
        offsets = np.arange(-15, 16, 1.0) / pixel_m
        xs = np.clip(np.round(mx + offsets * nx).astype(int), 0, w - 1)
        ys = np.clip(np.round(my + offsets * ny).astype(int), 0, h - 1)
        prof = lrm[ys, xs]
        reliefs_cm.append(float((np.max(prof) - np.min(prof)) * 100.0))

    # Measure inter-run spacing among roughly parallel neighboring runs (within 8 deg)
    spacings_m = []
    for i, a in enumerate(runs):
        rad = math.radians(a["azimuth_deg"])
        nx, ny = math.cos(rad), math.sin(rad)
        amx, amy = 0.5 * (a["x0_m"] + a["x1_m"]), 0.5 * (a["y0_m"] + a["y1_m"])
        best_d = 1e9
        for j, b in enumerate(runs):
            if i == j:
                continue
            da = abs(a["azimuth_deg"] - b["azimuth_deg"])
            da = min(da, 180.0 - da)
            if da > 8.0:
                continue
            bmx, bmy = 0.5 * (b["x0_m"] + b["x1_m"]), 0.5 * (b["y0_m"] + b["y1_m"])
            d_perp = abs((bmx - amx) * nx + (bmy - amy) * ny)
            d_tot = math.hypot(bmx - amx, bmy - amy)
            if 18.0 <= d_perp <= 150.0 and d_tot < 500.0:
                best_d = min(best_d, d_perp)
        if best_d < 1e8:
            spacings_m.append(best_d)

    # Azimuth histogram (18 bins of 10 degrees over 0..180)
    azs = [r["azimuth_deg"] for r in runs]
    az_hist, _ = np.histogram(azs, bins=18, range=(0, 180))

    return {
        "tile": dem_path.name,
        "pixel_m": pixel_m,
        "tile_km": round(dem.shape[0] * pixel_m / 1000.0, 2),
        "detected_pullboat_runs": len(runs),
        "median_length_m": round(float(np.median([r["length_m"] for r in runs])), 1) if runs else 0.0,
        "p90_length_m": round(float(np.percentile([r["length_m"] for r in runs], 90)), 1) if runs else 0.0,
        "max_length_m": round(float(np.max([r["length_m"] for r in runs])), 1) if runs else 0.0,
        "median_length_ft": round(float(np.median([r["length_ft"] for r in runs])), 0) if runs else 0.0,
        "max_length_ft": round(float(np.max([r["length_ft"] for r in runs])), 0) if runs else 0.0,
        "median_spacing_m": round(float(np.median(spacings_m)), 1) if spacings_m else 0.0,
        "median_spacing_ft": round(float(np.median(spacings_m) * 3.28084), 0) if spacings_m else 0.0,
        "median_relief_cm": round(float(np.median(reliefs_cm)), 1) if reliefs_cm else 0.0,
        "p90_relief_cm": round(float(np.percentile(reliefs_cm, 90)), 1) if reliefs_cm else 0.0,
        "azimuth_10deg_bins_0_180": [int(x) for x in az_hist],
        "top_15_runs": runs[:15],
    }


def main():
    m1 = measure_tile(DATA_DIR / "maurepas_1600m_1m_3dep.tif", pixel_m=1.0, sigma_bg=20.0)
    m2 = measure_tile(DATA_DIR / "maurepas_3000m_2m_3dep.tif", pixel_m=2.0, sigma_bg=24.0)
    out = {"tile_1600m_1m": m1, "tile_3000m_2m": m2}
    (RESULTS_DIR / "maurepas_runs_measured.json").write_text(json.dumps(out, indent=2))
    for k, v in out.items():
        print(f"\n=== {k} ({v['tile_km']} km x {v['tile_km']} km @ {v['pixel_m']}m/px) ===")
        print(f"  Detected pullboat runs (>=90m): {v['detected_pullboat_runs']}")
        print(f"  Length: median={v['median_length_m']}m ({v['median_length_ft']:.0f} ft), "
              f"p90={v['p90_length_m']}m, max={v['max_length_m']}m ({v['max_length_ft']:.0f} ft)")
        print(f"  Inter-run spacing: median={v['median_spacing_m']}m ({v['median_spacing_ft']:.0f} ft)")
        print(f"  Vertical relief (crest-to-trough): median={v['median_relief_cm']} cm, p90={v['p90_relief_cm']} cm")
        print(f"  Azimuth 10-deg bins (0..180): {v['azimuth_10deg_bins_0_180']}")


if __name__ == "__main__":
    main()
