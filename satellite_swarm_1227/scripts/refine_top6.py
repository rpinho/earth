#!/usr/bin/env python3
"""
Algorithmic precision mask refinement for the Top 6 Sentinel-2 L2A discoveries.
Uses strictly physical spectral criteria + connected-component area filtering
(no manual polygons) to eliminate seasonal agricultural/snow speckles while
preserving 100% reproducibility from raw Sentinel-2 reflectance stacks.
"""
import json
import pathlib
import numpy as np
from scipy import ndimage

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "results"
RAW_DIR = BASE_DIR / "raw_sources"


def filter_components(mask: np.ndarray, px_area_km2: float, min_cluster_km2: float, top_k: int = None) -> np.ndarray:
    lbl, n = ndimage.label(mask)
    if n == 0:
        return mask
    counts = np.bincount(lbl.ravel())
    counts[0] = 0
    min_px = int(round(min_cluster_km2 / px_area_km2))
    valid_labels = np.where(counts >= min_px)[0]
    if top_k is not None and len(valid_labels) > top_k:
        order = np.argsort(counts[valid_labels])[::-1][:top_k]
        valid_labels = valid_labels[order]
    return np.isin(lbl, valid_labels)


def indices(npz, prefix):
    eps = 1e-6
    r, g, b, nir, swir = npz[f"{prefix}_red"], npz[f"{prefix}_green"], npz[f"{prefix}_blue"], npz[f"{prefix}_nir"], npz[f"{prefix}_swir16"]
    return {
        "ndvi": (nir - r) / (nir + r + eps),
        "ndwi": (g - nir) / (g + nir + eps),
        "mndwi": (g - swir) / (g + swir + eps),
        "ndbi": (swir - nir) / (swir + nir + eps),
        "bsi": ((swir + r) - (nir + b)) / ((swir + r) + (nir + b) + eps),
        "albedo": (r + g + b) / 3.0,
        "scl": npz[f"{prefix}_scl"],
    }


def refine_all():
    struct3 = np.ones((3, 3), dtype=bool)
    refined_summary = []

    configs = [
        "la_pampa_peru",
        "merian_suriname",
        "stargate_abilene_tx",
        "llullaillaco_lithium_ar",
        "marmara_golu_turkey",
        "lake_abijatta_ethiopia",
    ]

    for cid in configs:
        mpath = RES_DIR / f"{cid}_metrics.json"
        m = json.loads(mpath.read_text())
        npz = dict(np.load(m["npz_path"]))
        res_m = float(npz["pixel_res_m"][0])
        px_area_km2 = (res_m * res_m) / 1e6
        valid = npz["valid"].astype(bool)
        bi = indices(npz, "b")
        ai = indices(npz, "a")
        h, w = valid.shape

        extra = {}
        if cid in ("la_pampa_peru", "merian_suriname"):
            raw = valid & (bi["ndvi"] >= 0.45) & ((bi["ndvi"] - ai["ndvi"]) >= 0.25)
            opened = ndimage.binary_opening(raw, structure=struct3)
            mask = filter_components(opened, px_area_km2, min_cluster_km2=0.05)
            idx_name = "NDVI"
            delta_mean = float((ai["ndvi"][mask] - bi["ndvi"][mask]).mean()) if mask.any() else 0.0
            rule_desc = "NDVI_before >= 0.45 and (NDVI_before - NDVI_after) >= 0.25; 3x3 opening; clusters >= 0.05 km2"

        elif cid == "stargate_abilene_tx":
            # High-reflectance engineered construction (white roofs, concrete pads, graded caliche)
            # Exclude distant unrelated road/town changes by restricting to central 4.5 km radius around campus
            yy, xx = np.ogrid[:h, :w]
            dist_km = np.sqrt(((yy - h/2)*res_m/1000.0)**2 + ((xx - w/2)*res_m/1000.0)**2)
            raw = (
                valid
                & (dist_km <= 3.0)
                & (ai["albedo"] >= 0.18)
                & ((ai["albedo"] - bi["albedo"]) >= 0.06)
                & (ai["ndvi"] < 0.22)
            )
            opened = ndimage.binary_opening(raw, structure=struct3)
            closed = ndimage.binary_closing(opened, structure=struct3)
            mask = filter_components(closed, px_area_km2, min_cluster_km2=0.05)
            idx_name = "NDBI/Albedo"
            delta_mean = float((ai["ndbi"][mask] - bi["ndbi"][mask]).mean()) if mask.any() else 0.0
            extra["delta_albedo_mean"] = round(float((ai["albedo"][mask] - bi["albedo"][mask]).mean()), 4) if mask.any() else 0.0
            rule_desc = "Central 3.0 km radius; albedo_after >= 0.18, dAlbedo >= +0.06, NDVI_after < 0.22; 3x3 open/close; clusters >= 0.05 km2"

        elif cid == "llullaillaco_lithium_ar":
            # Brine evaporation ponds (strong MNDWI/NDWI increase) + white salt-crust ponds (albedo jump on flat salar)
            # Exclude mountain snow/ice (SCL_after == 11) and small high-elevation ridge snow patches via min cluster 0.15 km2
            not_snow = (ai["scl"] != 11) & (bi["scl"] != 11)
            brine = valid & not_snow & ((ai["mndwi"] - bi["mndwi"]) >= 0.18) & (ai["mndwi"] > -0.05)
            salt_pond = valid & not_snow & ((ai["ndwi"] - bi["ndwi"]) >= 0.18) & (ai["ndwi"] > -0.05)
            raw = brine | salt_pond
            opened = ndimage.binary_opening(raw, structure=struct3)
            closed = ndimage.binary_closing(opened, structure=struct3)
            mask = filter_components(closed, px_area_km2, min_cluster_km2=0.15)
            idx_name = "MNDWI/NDWI"
            delta_mean = float((ai["mndwi"][mask] - bi["mndwi"][mask]).mean()) if mask.any() else 0.0
            rule_desc = "SCL != 11 (no snow); dMNDWI >= +0.18 (MNDWI_after > -0.05) OR dNDWI >= +0.18 (NDWI_after > -0.05); 3x3 open/close; clusters >= 0.15 km2"

        elif cid == "marmara_golu_turkey":
            # Lake Marmara 2017 was shallow eutrophic green water (SCL==6 or MNDWI > -0.05); 2026 is dry/cropped bed
            w_before = valid & ((bi["scl"] == 6) | (bi["mndwi"] > -0.02) | (bi["ndwi"] > 0.02))
            w_after = valid & ((ai["scl"] == 6) | (ai["mndwi"] > 0.0) | (ai["ndwi"] > 0.05))
            # Isolate the contiguous lake body in 2017 first (removes surrounding farm/canal speckles)
            lake_2017 = filter_components(ndimage.binary_opening(w_before, structure=struct3), px_area_km2, min_cluster_km2=2.0, top_k=1)
            lake_2026 = lake_2017 & w_after
            mask = ndimage.binary_opening(lake_2017 & (~w_after), structure=struct3)
            idx_name = "MNDWI"
            delta_mean = float((ai["mndwi"][mask] - bi["mndwi"][mask]).mean()) if mask.any() else 0.0
            wb_km2 = float(lake_2017.sum() * px_area_km2)
            wa_km2 = float(lake_2026.sum() * px_area_km2)
            extra["water_before_km2"] = round(wb_km2, 3)
            extra["water_after_km2"] = round(wa_km2, 3)
            extra["water_pct_change"] = round(((wa_km2 - wb_km2) / max(wb_km2, 1e-6)) * 100.0, 2)
            rule_desc = "Contiguous 2017 lake basin (SCL==6 or MNDWI>-0.02 or NDWI>0.02, >=2 km2) minus 2026 water (SCL==6 or MNDWI>0 or NDWI>0.05); 3x3 opening"

        elif cid == "lake_abijatta_ethiopia":
            w_before = valid & ((bi["mndwi"] > 0.05) | (bi["ndwi"] > 0.08))
            w_after = valid & ((ai["mndwi"] > 0.05) | (ai["ndwi"] > 0.08))
            lake_2017 = filter_components(ndimage.binary_opening(w_before, structure=struct3), px_area_km2, min_cluster_km2=5.0, top_k=1)
            lake_2026 = filter_components(ndimage.binary_opening(w_after, structure=struct3), px_area_km2, min_cluster_km2=5.0, top_k=1)
            mask = ndimage.binary_opening(lake_2026 & (~lake_2017), structure=struct3)
            idx_name = "NDWI"
            delta_mean = float((ai["ndwi"][mask] - bi["ndwi"][mask]).mean()) if mask.any() else 0.0
            wb_km2 = float(lake_2017.sum() * px_area_km2)
            wa_km2 = float(lake_2026.sum() * px_area_km2)
            extra["water_before_km2"] = round(wb_km2, 3)
            extra["water_after_km2"] = round(wa_km2, 3)
            extra["water_pct_change"] = round(((wa_km2 - wb_km2) / max(wb_km2, 1e-6)) * 100.0, 2)
            rule_desc = "Contiguous 2026 lake (MNDWI>0.05 or NDWI>0.08, >=5 km2) minus contiguous 2017 lake; 3x3 opening"

        changed_km2 = float(mask.sum() * px_area_km2)
        m["changed_km2"] = round(changed_km2, 3)
        m["changed_acres"] = round(changed_km2 * 247.105, 1)
        m["changed_football_fields"] = round(changed_km2 * 186.88, 1)
        m["primary_index"] = idx_name
        m["delta_index_mean_in_mask"] = round(delta_mean, 4)
        m["mask_rule"] = rule_desc
        m.update(extra)

        # Save refined mask back into npz and metrics json
        npz["change_mask"] = mask
        np.savez_compressed(m["npz_path"], **npz)
        mpath.write_text(json.dumps(m, indent=2))
        refined_summary.append(m)
        print(f"[{cid:26s}] {m['changed_km2']:7.3f} km2 ({m['changed_acres']:8.1f} ac) | {idx_name} delta={delta_mean:+.3f} | {extra}")

    (RES_DIR / "top6_refined.json").write_text(json.dumps(refined_summary, indent=2))


if __name__ == "__main__":
    refine_all()
