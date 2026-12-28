#!/usr/bin/env python3
"""
Compute the fully-covered interior subset sensitivity (cases >= 300 km from all four
regional bounding-box borders, ensuring unclipped 150 km feature disks and 300 km
exclusion neighborhoods) across both the primary seeded draw and all 200 control draws,
and store the result in results/audit_results.json.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import run_audit as ra

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"


def min_border_km(lat, lon, box):
    r = 6371.0088
    d_south = abs(lat - box["minlat"]) * math.pi / 180.0 * r
    d_north = abs(box["maxlat"] - lat) * math.pi / 180.0 * r
    cos_lat = math.cos(math.radians(lat))
    d_west = abs(lon - box["minlon"]) * math.pi / 180.0 * r * cos_lat
    d_east = abs(box["maxlon"] - lon) * math.pi / 180.0 * r * cos_lat
    return min(d_south, d_north, d_west, d_east)


def main():
    with open(DATA_DIR / "catalog_manifest.json") as f:
        man = json.load(f)["regions"]
    with open(RESULTS_DIR / "audit_results.json") as f:
        out = json.load(f)

    catalogs, _ = ra.load_regional_catalogs()
    cases_primary = {}
    for rkey in ra.REGION_LABELS:
        df_a = catalogs[rkey]["df_m65_audit"]
        cases_primary[rkey] = df_a[(~df_a["is_gk_aftershock"]) & (~df_a["has_prior_m65_365d_300km"])].reset_index(drop=True)

    # Identify interior triplets (>= 300 km from regional bounding box borders)
    interior_tids = set()
    for rkey, df_ms in cases_primary.items():
        box = man[rkey]
        for _, row in df_ms.iterrows():
            if min_border_km(float(row["latitude"]), float(row["longitude"]), box) >= ra.EXCLUSION_RADIUS_KM:
                interior_tids.add(f"{rkey}_{row['id']}")

    df_primary = pd.read_csv(RESULTS_DIR / "matched_windows_table.csv")
    df_int = df_primary[df_primary["triplet_id"].isin(interior_tids)].copy()
    p_int, _ = ra.score_table(df_int, seed=ra.SEED, do_bootstrap=True, primary_only=True)

    # 200-draw control-resampling check on the same 26 interior cases (replaying exact control seeds)
    md_int = {k: {"aurocs": [], "p_exacts": [], "q_bhs": []} for k in ["b_value_drop", "foreshock_rate_ratio", "epicentral_migration"]}
    for d_i in range(ra.N_CONTROL_DRAWS):
        cmap_i = ra.sample_matched_controls(catalogs, cases_primary, seed=ra.SEED + 10000 + d_i)
        # Filter cases_primary to interior only, using the exact same sampled control timestamps
        cases_int = {
            rk: df_ms[[f"{rk}_{eid}" in interior_tids for eid in df_ms["id"]]].reset_index(drop=True)
            for rk, df_ms in cases_primary.items()
        }
        df_i = ra.build_eval_table(catalogs, cases_int, cmap_i, radius_km=150.0, seed=ra.SEED + d_i, include_clustering=False)
        p_i, _ = ra.score_table(df_i, seed=ra.SEED + d_i, do_bootstrap=False, primary_only=True)
        for k in md_int:
            md_int[k]["aurocs"].append(p_i[k]["auroc"])
            md_int[k]["p_exacts"].append(p_i[k]["p_exact_one_sided_raw"])
            md_int[k]["q_bhs"].append(p_i[k]["q_bh_fdr"])

    md_summary = {}
    for k, vals in md_int.items():
        aucs = np.array(vals["aurocs"])
        ps = np.array(vals["p_exacts"])
        qs = np.array(vals["q_bhs"])
        md_summary[k] = {
            "n_draws": ra.N_CONTROL_DRAWS,
            "auroc_median": round(float(np.median(aucs)), 4),
            "auroc_p025_p975": [round(float(np.percentile(aucs, 2.5)), 4), round(float(np.percentile(aucs, 97.5)), 4)],
            "p_exact_median": round(float(np.median(ps)), 6),
            "q_bh_median": round(float(np.median(qs)), 6),
            "frac_draws_q_lt_05": round(float(np.mean(qs < 0.05)), 4),
        }

    out["sensitivities"]["fully_covered_interior_300km"] = {
        "n_cases": int((df_int["is_case"] == 1).sum()),
        "n_controls": int((df_int["is_case"] == 0).sum()),
        "primary_precursors": p_int,
        "multi_draw_control_robustness": md_summary,
    }
    with open(RESULTS_DIR / "audit_results.json", "w") as f:
        json.dump(out, f, indent=2)

    rr_p = p_int["foreshock_rate_ratio"]
    rr_m = md_summary["foreshock_rate_ratio"]
    print(f"Interior >=300km subset: N={int((df_int['is_case']==1).sum())}/{int((df_int['is_case']==0).sum())} | "
          f"primary AUROC={rr_p['auroc']:.4f} (q={rr_p['q_bh_fdr']:.6f}) | "
          f"200-draw med AUROC={rr_m['auroc_median']:.4f}, frac(q<0.05)={rr_m['frac_draws_q_lt_05']*100:.1f}%")


if __name__ == "__main__":
    main()
