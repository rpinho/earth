#!/usr/bin/env python3
"""Reproducible measurement of Maurepas Swamp linear pullboat-scar candidate segments
at 30.151633, -90.597721 (St. John the Baptist Parish, LA).

Addresses all cross-lab referee checks:
- Excludes winding bayou channel (LRM < -0.15m) + 25m levee buffer from both mask AND relief transects
- Excludes the southern modern dredged canal in the 3km tile from candidate pullboat counts
- Runs a 200-sample random interior null-transect test to verify coherent relief above background noise
- Computes feet directly from unrounded meter statistics (fixes rounding discrepancy)
- Logs SHA-256 hashes of cached USGS 3DEP GeoTIFFs for exact reproducibility
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter, binary_opening, binary_dilation
from skimage.morphology import disk
from skimage.transform import probabilistic_hough_line

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "maurepas"
RESULTS_DIR = ROOT / "results"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_candidate_runs(dem_path: Path, pixel_m: float, exclude_southern_canal: bool = False) -> dict:
    dem = tifffile.imread(dem_path).astype(np.float32)
    valid = np.isfinite(dem) & (dem > -100) & (dem < 1000)
    clean = np.where(valid, dem, float(np.nanmedian(dem[valid])))

    lrm = gaussian_filter(clean, sigma=2.5 / pixel_m) - gaussian_filter(clean, sigma=22.0 / pixel_m)

    # Mask main winding bayou AND its +/- 25m natural levee buffer
    bayou_core = lrm < -0.15
    bayou_buffer = binary_dilation(bayou_core, structure=disk(int(round(25.0 / pixel_m))))

    mask = ((lrm > 0.035) & (lrm < 0.25)) | ((lrm < -0.028) & (lrm > -0.15))
    mask[bayou_buffer] = False
    mask = binary_opening(mask, structure=disk(max(1, int(round(1.5 / pixel_m)))))

    # Fixed rng=42 for deterministic Probabilistic Hough
    segs = probabilistic_hough_line(
        mask,
        threshold=int(round(90 / pixel_m)),
        line_length=int(round(140 / pixel_m)),
        line_gap=int(round(12 / pixel_m)),
        rng=42,
    )

    h, w = lrm.shape
    verified = []
    canal_excluded = []

    for (x0, y0), (x1, y1) in segs:
        dx_m = (x1 - x0) * pixel_m
        dy_m = (y1 - y0) * pixel_m
        length_m = math.hypot(dx_m, dy_m)
        if length_m < 140.0 or length_m > 1600.0:
            continue

        n_pts = int(length_m / 2.0)
        xs = np.linspace(x0, x1, n_pts)
        ys = np.linspace(y0, y1, n_pts)
        xi = np.clip(np.round(xs).astype(int), 0, w - 1)
        yi = np.clip(np.round(ys).astype(int), 0, h - 1)

        occ = float(mask[yi, xi].mean())
        if occ < 0.55:
            continue

        az = math.degrees(math.atan2(dx_m, -dy_m)) % 180.0
        rad = math.radians(az)
        nx, ny = math.cos(rad), math.sin(rad)
        offsets = np.arange(-14, 15, 2.0) / pixel_m

        # Strictly exclude any perpendicular transect pixels touching bayou_buffer
        prof_vals = []
        valid_off_count = 0
        for off in offsets:
            px = np.clip(np.round(xs + off * nx).astype(int), 0, w - 1)
            py = np.clip(np.round(ys + off * ny).astype(int), 0, h - 1)
            ok = ~bayou_buffer[py, px]
            if ok.mean() < 0.5:
                continue
            prof_vals.append(float(np.median(lrm[py[ok], px[ok]])))
            valid_off_count += 1
        if valid_off_count < 8:
            continue
        prof_arr = np.array(prof_vals)
        relief_cm = float((prof_arr.max() - prof_arr.min()) * 100.0)
        if relief_cm < 4.5:
            continue

        touches_border = (
            min(x0, x1) <= 2 or max(x0, x1) >= w - 3 or
            min(y0, y1) <= 2 or max(y0, y1) >= h - 3
        )
        rec = {
            "x0_px": int(x0), "y0_px": int(y0),
            "x1_px": int(x1), "y1_px": int(y1),
            "x0_m": round(x0 * pixel_m, 1), "y0_m": round(y0 * pixel_m, 1),
            "x1_m": round(x1 * pixel_m, 1), "y1_m": round(y1 * pixel_m, 1),
            "azimuth_deg": round(az, 1),
            "length_m": round(length_m, 1),
            "length_ft": int(round(length_m * 3.28084)),
            "occupancy": round(occ, 3),
            "relief_cm": round(relief_cm, 1),
            "touches_tile_border": touches_border,
        }

        # Exclude modern southern dredged canal corridor in 3km tile (y > 2400m and ~95-108 deg)
        my_m = 0.5 * (rec["y0_m"] + rec["y1_m"])
        if exclude_southern_canal and my_m > 2400.0 and (85.0 <= az <= 115.0):
            canal_excluded.append(rec)
            continue
        verified.append(rec)

    # Deduplicate overlapping segments
    verified.sort(key=lambda d: d["length_m"], reverse=True)
    kept = []
    for cand in verified:
        rad = math.radians(cand["azimuth_deg"])
        nx, ny = math.cos(rad), math.sin(rad)
        cmx = 0.5 * (cand["x0_m"] + cand["x1_m"])
        cmy = 0.5 * (cand["y0_m"] + cand["y1_m"])
        dup = False
        for k in kept:
            da = abs(cand["azimuth_deg"] - k["azimuth_deg"])
            da = min(da, 180.0 - da)
            if da > 6.0:
                continue
            kmx = 0.5 * (k["x0_m"] + k["x1_m"])
            kmy = 0.5 * (k["y0_m"] + k["y1_m"])
            d_perp = abs((cmx - kmx) * nx + (cmy - kmy) * ny)
            d_tot = math.hypot(cmx - kmx, cmy - kmy)
            if d_perp < 22.0 and d_tot < 0.6 * (cand["length_m"] + k["length_m"]):
                dup = True
                break
        if not dup:
            kept.append(cand)

    # Null transect test: 200 random interior 180m segments outside bayou_buffer
    rng = np.random.default_rng(42)
    null_reliefs = []
    offsets = np.arange(-14, 15, 2.0) / pixel_m
    margin = int(round(120.0 / pixel_m))
    for _ in range(200):
        cx = rng.integers(margin, w - margin)
        cy = rng.integers(margin, h - margin)
        az_r = rng.uniform(0, math.pi)
        dx = math.sin(az_r) * (90.0 / pixel_m)
        dy = -math.cos(az_r) * (90.0 / pixel_m)
        xs = np.linspace(cx - dx, cx + dx, 90)
        ys = np.linspace(cy - dy, cy + dy, 90)
        nx, ny = math.cos(az_r), math.sin(az_r)
        pvals = []
        for off in offsets:
            px = np.clip(np.round(xs + off * nx).astype(int), 0, w - 1)
            py = np.clip(np.round(ys + off * ny).astype(int), 0, h - 1)
            ok = ~bayou_buffer[py, px]
            if ok.mean() >= 0.8:
                pvals.append(float(np.median(lrm[py[ok], px[ok]])))
        if len(pvals) >= 10:
            null_reliefs.append(float((max(pvals) - min(pvals)) * 100.0))

    # Inter-run spacing
    spacings = []
    for i, a in enumerate(kept):
        rad = math.radians(a["azimuth_deg"])
        nx, ny = math.cos(rad), math.sin(rad)
        amx, amy = 0.5 * (a["x0_m"] + a["x1_m"]), 0.5 * (a["y0_m"] + a["y1_m"])
        best_d = 1e9
        for j, b in enumerate(kept):
            if i == j:
                continue
            da = abs(a["azimuth_deg"] - b["azimuth_deg"])
            da = min(da, 180.0 - da)
            if da > 10.0:
                continue
            bmx, bmy = 0.5 * (b["x0_m"] + b["x1_m"]), 0.5 * (b["y0_m"] + b["y1_m"])
            d_perp = abs((bmx - amx) * nx + (bmy - amy) * ny)
            d_tot = math.hypot(bmx - amx, bmy - amy)
            if 25.0 <= d_perp <= 220.0 and d_tot < 700.0:
                best_d = min(best_d, d_perp)
        if best_d < 1e8:
            spacings.append(best_d)

    med_len_m = float(np.median([r["length_m"] for r in kept])) if kept else 0.0
    max_len_m = float(np.max([r["length_m"] for r in kept])) if kept else 0.0
    med_sp_m = float(np.median(spacings)) if spacings else 0.0
    az_hist, _ = np.histogram([r["azimuth_deg"] for r in kept], bins=18, range=(0, 180))

    return {
        "tile": dem_path.name,
        "tile_sha256": sha256_file(dem_path),
        "pixel_m": pixel_m,
        "tile_km": round(dem.shape[0] * pixel_m / 1000.0, 2),
        "hough_rng_seed": 42,
        "candidate_linear_segments": len(kept),
        "excluded_southern_canal_segments": len(canal_excluded),
        "median_length_m": round(med_len_m, 1),
        "median_length_ft": int(round(med_len_m * 3.28084)),
        "p90_length_m": round(float(np.percentile([r["length_m"] for r in kept], 90)), 1) if kept else 0.0,
        "max_length_m": round(max_len_m, 1),
        "max_length_ft": int(round(max_len_m * 3.28084)),
        "max_segment_touches_border": bool(kept[0]["touches_tile_border"]) if kept else False,
        "median_spacing_m": round(med_sp_m, 1),
        "median_spacing_ft": int(round(med_sp_m * 3.28084)),
        "median_relief_cm": round(float(np.median([r["relief_cm"] for r in kept])), 1) if kept else 0.0,
        "max_relief_cm": round(float(np.max([r["relief_cm"] for r in kept])), 1) if kept else 0.0,
        "null_transect_median_relief_cm": round(float(np.median(null_reliefs)), 2) if null_reliefs else 0.0,
        "null_transect_p95_relief_cm": round(float(np.percentile(null_reliefs, 95)), 2) if null_reliefs else 0.0,
        "azimuth_10deg_bins_0_180": [int(x) for x in az_hist],
        "runs": kept,
    }


def main():
    s1 = detect_candidate_runs(DATA_DIR / "maurepas_1600m_1m_3dep.tif", 1.0, exclude_southern_canal=False)
    s2 = detect_candidate_runs(DATA_DIR / "maurepas_3000m_2m_3dep.tif", 2.0, exclude_southern_canal=True)
    out = {"tile_1600m_1m": s1, "tile_3000m_2m": s2}
    (RESULTS_DIR / "maurepas_verified_runs.json").write_text(json.dumps(out, indent=2))
    for k, v in out.items():
        print(f"\n=== {k} ({v['tile_km']} km x {v['tile_km']} km @ {v['pixel_m']}m/px) ===")
        print(f"  Candidate linear segments (>=140m): {v['candidate_linear_segments']} (excluded southern canal: {v['excluded_southern_canal_segments']})")
        print(f"  Length: median={v['median_length_m']}m ({v['median_length_ft']} ft), p90={v['p90_length_m']}m, max={v['max_length_m']}m ({v['max_length_ft']} ft, border={v['max_segment_touches_border']})")
        print(f"  Inter-run spacing: median={v['median_spacing_m']}m ({v['median_spacing_ft']} ft)")
        print(f"  Levee-clean relief: median={v['median_relief_cm']} cm, max={v['max_relief_cm']} cm | Null-transect median={v['null_transect_median_relief_cm']} cm, p95={v['null_transect_p95_relief_cm']} cm")
        print(f"  Azimuth 10-deg bins (0..180): {v['azimuth_10deg_bins_0_180']}")


if __name__ == "__main__":
    main()
