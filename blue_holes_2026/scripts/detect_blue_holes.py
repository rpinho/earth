#!/usr/bin/env python3
"""
NOAA BlueTopo Underwater Sinkhole ("Blue Hole") Calibration & Sweep Detector.
Uses all 3 BlueTopo bands:
  Band 1: Elevation (m)
  Band 2: Vertical Uncertainty (m)
  Band 3: Contributor ID (linked to .tiff.aux.xml RAT for survey provenance)
"""
import glob
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter

import numpy as np
import rasterio
from pyproj import Transformer
from scipy import ndimage

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES_DIR = os.path.join(BASE_DIR, "data", "tiles")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def parse_rat(rat_path):
    """Parse BlueTopo .tiff.aux.xml GDALRasterAttributeTable -> dict[value -> info]."""
    rat = {}
    if not os.path.exists(rat_path):
        return rat
    try:
        tree = ET.parse(rat_path)
        root = tree.getroot()
        for tbl in root.iter("GDALRasterAttributeTable"):
            fields = [f.find("Name").text for f in tbl.findall("FieldDefn")]
            for row in tbl.findall("Row"):
                vals = [f.text for f in row.findall("F")]
                d = dict(zip(fields, vals))
                if "value" in d and d["value"] is not None:
                    try:
                        vid = int(float(d["value"]))
                    except ValueError:
                        continue
                    rat[vid] = {
                        "survey_id": d.get("source_survey_id", ""),
                        "institution": d.get("source_institution", ""),
                        "date_start": d.get("survey_date_start", ""),
                        "date_end": d.get("survey_date_end", ""),
                        "data_assessment": d.get("data_assessment", ""),
                        "significant_features": d.get("significant_features", ""),
                    }
    except Exception as e:
        print(f"  [WARN] RAT parse failed for {rat_path}: {e}", file=sys.stderr)
    return rat


def is_interpolated_contrib(cid, rat):
    """Return True if contributor ID is gap-fill / interpolated rather than real survey."""
    if cid <= 0:
        return True
    info = rat.get(int(cid), {})
    sid = (info.get("survey_id") or "").lower()
    inst = (info.get("institution") or "").lower()
    if not sid or "interp" in sid or "interpolat" in inst or sid in ("none", "n/a", "0"):
        return True
    return False


def analyze_tile(tif_path, min_drop_m=8.0, seed_drop_m=4.0):
    tile = os.path.basename(tif_path).replace(".tiff", "")
    rat_path = tif_path + ".aux.xml"
    rat = parse_rat(rat_path)

    candidates = []
    with rasterio.open(tif_path) as src:
        res_x = abs(src.transform.a)
        res_y = abs(src.transform.e)
        res_m = 0.5 * (res_x + res_y)
        crs = src.crs
        transformer = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)

        elev = src.read(1).astype(np.float32)
        nodata = src.nodata
        valid = np.isfinite(elev)
        if nodata is not None and np.isfinite(nodata):
            valid &= (elev != nodata)
        # Filter out land / above sea level (keep submerged < -1.0 m)
        valid &= (elev < -1.0) & (elev > -2000.0)

        if valid.sum() < 500:
            return tile, res_m, 0, []

        unc = src.read(2).astype(np.float32) if src.count >= 2 else np.full_like(elev, np.nan)
        contrib = src.read(3).astype(np.int32) if src.count >= 3 else np.zeros(elev.shape, dtype=np.int32)

        # Build fast local background using downsampled percentile/median filter
        # Target window ~400m to capture depressions up to ~250m diameter
        # Downsample by factor ds so 400m window is ~15-25 pixels in coarse grid
        ds = max(1, int(round(32.0 / res_m)))  # ~32m coarse grid
        H, W = elev.shape
        Hc = (H + ds - 1) // ds
        Wc = (W + ds - 1) // ds

        # Pad and compute coarse nanmedian / 75th percentile
        elev_nan = np.where(valid, elev, np.nan)
        pad_h = Hc * ds - H
        pad_w = Wc * ds - W
        ep = np.pad(elev_nan, ((0, pad_h), (0, pad_w)), constant_values=np.nan)
        ep_blk = ep.reshape(Hc, ds, Wc, ds)
        with np.errstate(all="ignore"):
            coarse_med = np.nanmedian(ep_blk, axis=(1, 3))
        coarse_valid = np.isfinite(coarse_med)

        # Fill coarse NaNs with nearest for filtering, then mask back
        if not coarse_valid.any():
            return tile, res_m, 0, []
        _, idx = ndimage.distance_transform_edt(~coarse_valid, return_indices=True)
        coarse_filled = coarse_med[idx[0], idx[1]]

        # 75th percentile in ~500m box (radius ~8 coarse pixels -> size 17)
        win_c = max(9, int(round(512.0 / (ds * res_m))) | 1)
        coarse_bg = ndimage.percentile_filter(coarse_filled, percentile=75, size=win_c)
        # Upsample back to full resolution with bilinear zoom
        bg = ndimage.zoom(coarse_bg, (H / Hc, W / Wc), order=1).astype(np.float32)

        drop = np.where(valid, bg - elev, 0.0)
        seed_mask = (drop >= seed_drop_m) & valid

        # Label connected components
        labeled, n_comp = ndimage.label(seed_mask)
        if n_comp == 0:
            return tile, res_m, 0, []

        slices = ndimage.find_objects(labeled)
        for comp_id, sl in enumerate(slices, start=1):
            if sl is None:
                continue
            r0, r1 = sl[0].start, sl[0].stop
            c0, c1 = sl[1].start, sl[1].stop
            comp_mask = (labeled[sl] == comp_id)
            n_pix = int(comp_mask.sum())
            if n_pix < 4:
                continue

            comp_drop = drop[sl][comp_mask]
            peak_drop_coarse = float(comp_drop.max())
            if peak_drop_coarse < min_drop_m:
                continue

            # Locate deepest point inside component
            sub_elev = np.where(comp_mask, elev[sl], np.inf)
            min_idx = np.unravel_index(np.argmin(sub_elev), sub_elev.shape)
            pr = r0 + int(min_idx[0])
            pc = c0 + int(min_idx[1])
            z_min = float(elev[pr, pc])

            # Equivalent radius of seed footprint
            area_m2 = n_pix * (res_m ** 2)
            eq_diam_m = 2.0 * math.sqrt(area_m2 / math.pi)
            eq_rad_m = eq_diam_m / 2.0

            # Skip huge regional troughs (>1200m diameter) or single-pixel spikes (<16m)
            if eq_diam_m < max(16.0, 2.2 * res_m) or eq_diam_m > 1200.0:
                continue

            # Extract local patch centered on (pr, pc) out to max(3.5 * eq_rad, 150m)
            patch_rad_m = min(max(3.5 * eq_rad_m, 160.0), 800.0)
            patch_rad_px = int(math.ceil(patch_rad_m / res_m))
            pr0 = max(0, pr - patch_rad_px)
            pr1 = min(H, pr + patch_rad_px + 1)
            pc0 = max(0, pc - patch_rad_px)
            pc1 = min(W, pc + patch_rad_px + 1)

            p_elev = elev[pr0:pr1, pc0:pc1]
            p_valid = valid[pr0:pr1, pc0:pc1]
            p_unc = unc[pr0:pr1, pc0:pc1]
            p_contrib = contrib[pr0:pr1, pc0:pc1]

            # Distance grid from deepest point
            yy, xx = np.mgrid[pr0:pr1, pc0:pc1]
            dist_m = np.hypot((yy - pr) * res_m, (xx - pc) * res_m)

            # Annular rim background: [1.5*R, 3.0*R] (at least [60m, 180m])
            r_in = max(1.4 * eq_rad_m, 50.0)
            r_out = max(2.8 * eq_rad_m, 140.0)
            ann_mask = (dist_m >= r_in) & (dist_m <= r_out) & p_valid
            if ann_mask.sum() < 20:
                continue

            ann_elev = p_elev[ann_mask]
            rim_depth_m = float(np.median(ann_elev))
            bg_std_m = float(np.std(ann_elev))
            depth_drop_m = rim_depth_m - z_min
            if depth_drop_m < min_drop_m:
                continue

            # Check rim closure in 36 radial sectors (every 10 degrees)
            ang = np.degrees(np.arctan2(yy - pr, xx - pc)) % 360.0
            closed_sectors = 0
            valid_sectors = 0
            sector_rim_z = []
            for s in range(36):
                a0, a1 = s * 10.0, (s + 1) * 10.0
                sm = (ang >= a0) & (ang < a1) & (dist_m >= 0.6 * eq_rad_m) & (dist_m <= r_out) & p_valid
                if sm.sum() >= 3:
                    valid_sectors += 1
                    smax = float(np.percentile(p_elev[sm], 90))
                    sector_rim_z.append(smax)
                    # Sector is closed if it rises back at least 65% of depth_drop from z_min
                    if (smax - z_min) >= 0.65 * depth_drop_m:
                        closed_sectors += 1
            rim_closure_frac = closed_sectors / 36.0
            valid_sector_frac = valid_sectors / 36.0
            if rim_closure_frac < 0.72 or valid_sector_frac < 0.85:
                continue

            # Recompute half-max contour shape (circularity & aspect ratio)
            half_z = rim_depth_m - 0.5 * depth_drop_m
            hm_mask = (p_elev <= half_z) & p_valid & (dist_m <= max(2.2 * eq_rad_m, 120.0))
            # Keep only connected component containing (pr - pr0, pc - pc0)
            hm_lab, _ = ndimage.label(hm_mask)
            center_lab = hm_lab[pr - pr0, pc - pc0]
            if center_lab == 0:
                continue
            pit_mask = (hm_lab == center_lab)
            pit_pix = int(pit_mask.sum())
            pit_area_m2 = pit_pix * (res_m ** 2)
            pit_diam_m = 2.0 * math.sqrt(pit_area_m2 / math.pi)

            # Perimeter via binary erosion
            eroded = ndimage.binary_erosion(pit_mask)
            perim_pix = int((pit_mask & ~eroded).sum())
            circularity = (4.0 * math.pi * pit_pix) / max(1.0, (perim_pix ** 2))
            circularity = min(circularity, 1.0)

            # Aspect ratio from covariance eigenvalues of pit pixel coordinates
            py_idx, px_idx = np.where(pit_mask)
            if len(py_idx) >= 5:
                cov = np.cov(np.vstack([py_idx, px_idx]))
                evals = np.sort(np.linalg.eigvalsh(cov))
                aspect_ratio = math.sqrt(max(evals[1], 1e-6) / max(evals[0], 1e-6))
            else:
                aspect_ratio = 1.0

            # Wall slope inside [0, 1.5*R]
            gy, gx = np.gradient(np.where(p_valid, p_elev, rim_depth_m), res_m)
            slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
            inner_mask = (dist_m <= max(1.3 * (pit_diam_m / 2.0), 30.0)) & p_valid
            max_slope_deg = float(np.percentile(slope_deg[inner_mask], 98)) if inner_mask.any() else 0.0
            mean_slope_deg = float(np.mean(slope_deg[pit_mask])) if pit_mask.any() else 0.0

            # Uncertainty & SNR
            pit_unc_vals = p_unc[pit_mask]
            pit_unc_vals = pit_unc_vals[np.isfinite(pit_unc_vals) & (pit_unc_vals > 0) & (pit_unc_vals < 100)]
            mean_unc_m = float(np.mean(pit_unc_vals)) if len(pit_unc_vals) > 0 else float("nan")
            snr = depth_drop_m / mean_unc_m if (np.isfinite(mean_unc_m) and mean_unc_m > 0) else float("nan")

            # Provenance / Contributor RAT check (Band 3)
            pit_contribs = p_contrib[pit_mask]
            c_counts = Counter(int(x) for x in pit_contribs)
            n_real = sum(cnt for cid, cnt in c_counts.items() if not is_interpolated_contrib(cid, rat))
            real_survey_frac = n_real / max(1, pit_pix)

            # Check if multiple real surveys cross the pit (seam artifact risk)
            real_surveys = {}
            for cid, cnt in c_counts.most_common(5):
                if not is_interpolated_contrib(cid, rat):
                    info = rat.get(cid, {})
                    sid = info.get("survey_id", f"id_{cid}")
                    real_surveys[sid] = real_surveys.get(sid, 0) + cnt
            seam_risk = (len(real_surveys) > 1) and (min(real_surveys.values()) / max(1, n_real) > 0.15)

            # Valid pixel fraction in inner circle
            full_circle = (dist_m <= r_out)
            valid_frac = float(p_valid[full_circle].mean()) if full_circle.any() else 0.0

            # Convert deepest pixel to WGS84 lat/lon
            x_utm, y_utm = src.xy(pr, pc)
            lon, lat = transformer.transform(x_utm, y_utm)

            # Top survey metadata
            top_cid = c_counts.most_common(1)[0][0]
            top_rat = rat.get(top_cid, {})

            candidates.append({
                "tile": tile,
                "res_m": round(res_m, 2),
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "rim_depth_m": round(rim_depth_m, 2),
                "bottom_depth_m": round(z_min, 2),
                "depth_drop_m": round(depth_drop_m, 2),
                "halfmax_diam_m": round(pit_diam_m, 1),
                "seed_diam_m": round(eq_diam_m, 1),
                "circularity": round(circularity, 3),
                "aspect_ratio": round(aspect_ratio, 2),
                "rim_closure_frac": round(rim_closure_frac, 3),
                "bg_std_m": round(bg_std_m, 2),
                "max_slope_deg": round(max_slope_deg, 1),
                "mean_slope_deg": round(mean_slope_deg, 1),
                "mean_unc_m": round(mean_unc_m, 2) if np.isfinite(mean_unc_m) else None,
                "snr": round(snr, 1) if np.isfinite(snr) else None,
                "valid_frac": round(valid_frac, 3),
                "real_survey_frac": round(real_survey_frac, 3),
                "seam_risk": seam_risk,
                "surveys": list(real_surveys.keys()),
                "top_survey_id": top_rat.get("survey_id", ""),
                "top_institution": top_rat.get("institution", ""),
                "top_date": top_rat.get("date_start", ""),
            })

    return tile, res_m, len(candidates), candidates


def main():
    tifs = sorted(glob.glob(os.path.join(TILES_DIR, "*.tiff")))
    print(f"Scanning {len(tifs)} NOAA BlueTopo tiles...")
    all_cands = []
    for tif in tifs:
        tile, res_m, n, cands = analyze_tile(tif, min_drop_m=8.0, seed_drop_m=4.0)
        if n > 0:
            real_n = sum(1 for c in cands if c["real_survey_frac"] >= 0.8)
            print(f"  {tile:10s} ({res_m:4.1f}m): {n:3d} closed depressions ({real_n:3d} real-survey)")
        all_cands.extend(cands)

    # Sort by depth_drop_m descending
    all_cands.sort(key=lambda c: c["depth_drop_m"], reverse=True)
    out_path = os.path.join(RESULTS_DIR, "raw_candidates.json")
    with open(out_path, "w") as f:
        json.dump(all_cands, f, indent=2)

    print(f"\nTotal closed depressions (>=8m drop, >=72% rim closure): {len(all_cands)}")
    real_cands = [
        c for c in all_cands
        if c["real_survey_frac"] >= 0.80
        and c["aspect_ratio"] <= 2.2
        and c["valid_frac"] >= 0.90
        and c["depth_drop_m"] >= 10.0
    ]
    print(f"High-confidence circular karst candidates (drop>=10m, real>=80%, aspect<=2.2, valid>=90%): {len(real_cands)}")
    print("\nTop 25 candidates:")
    hdr = f"{'Tile':10s} {'Lat':>9s} {'Lon':>10s} {'Rim':>6s} {'Bot':>7s} {'Drop':>6s} {'Diam':>6s} {'Asp':>4s} {'Clos':>5s} {'Slp':>5s} {'BgSD':>5s} {'Real':>5s} {'Seam':>5s} {'Survey'}"
    print(hdr)
    for c in real_cands[:25]:
        print(
            f"{c['tile']:10s} {c['lat']:9.5f} {c['lon']:10.5f} "
            f"{c['rim_depth_m']:6.1f} {c['bottom_depth_m']:7.1f} {c['depth_drop_m']:6.1f} "
            f"{c['halfmax_diam_m']:6.0f} {c['aspect_ratio']:4.2f} {c['rim_closure_frac']:5.2f} "
            f"{c['max_slope_deg']:5.1f} {c['bg_std_m']:5.1f} {c['real_survey_frac']:5.2f} "
            f"{str(c['seam_risk']):>5s} {c['top_survey_id'][:24]}"
        )


if __name__ == "__main__":
    main()
