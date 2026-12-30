#!/usr/bin/env python3
"""Referee rigor checks (v3): RI-onset AUROC, pre-t+24h counts, sub-second & staleness audit,
realized holdout FPRs, 5 major 2024 storms (incl. Rafael), B0+GLM coefs, and matched dV12 balance."""
import datetime
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "results"
RAW_DIR = ROOT / "raw_sources"
DATA_DIR = ROOT / "data"


def parse_goes_dt(key, tag="_e"):
    m = re.search(rf"{tag}(\d{{4}})(\d{{3}})(\d{{2}})(\d{{2}})(\d{{2}})(\d)", key)
    if not m:
        return None
    yr, doy, hh, mm, ss, tenth = map(int, m.groups())
    return datetime.datetime(yr, 1, 1) + datetime.timedelta(
        days=doy - 1, hours=hh, minutes=mm, seconds=ss, milliseconds=tenth * 100
    )


def recall_at_fpr(y_true, y_score, target_fpr=0.10):
    fpr, tpr, thr = roc_curve(y_true, y_score)
    idx = np.where(fpr <= target_fpr)[0]
    return (float(tpr[idx[-1]]), float(thr[idx[-1]])) if len(idx) else (0.0, float("inf"))


def main():
    df_pred = pd.read_csv(RES_DIR / "loso_predictions.csv")
    df_clean = pd.read_csv(DATA_DIR / "merged_clean_2020_2024.csv")

    # 1. Pre-t+24h HURDAT2 eligibility breakdown (1,698 -> 1,406)
    storms = {}
    cur = None
    with open(RAW_DIR / "hurdat2-1851-2024-040425.txt", "r", encoding="utf-8") as f:
        for line in f:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) <= 4 and parts[0].startswith("AL"):
                cur = parts[0] if 2020 <= int(parts[0][4:8]) <= 2024 else None
                if cur:
                    storms[cur] = []
            elif cur is not None:
                dt = datetime.datetime.strptime(parts[0] + parts[1], "%Y%m%d%H%M")
                if dt.hour not in (0, 6, 12, 18) or dt.minute != 0:
                    continue
                st = parts[3]
                lat = float(parts[4][:-1]) * (1.0 if parts[4][-1] == "N" else -1.0)
                lon = float(parts[5][:-1]) * (1.0 if parts[5][-1] == "E" else -1.0)
                vmax = int(parts[6])
                storms[cur].append((dt, st, lat, lon, vmax))

    pre_t24_total = 0
    excl_no_t24 = 0
    excl_nontrop_t24 = 0
    kept_t24 = 0
    for sid, fixes in storms.items():
        fmap = {f[0]: f for f in fixes}
        for dt, st, lat, lon, vmax in fixes:
            if st in ("TD", "TS", "HU") and vmax >= 34 and -115.0 <= lon <= -20.0 and 5.0 <= lat <= 45.0:
                pre_t24_total += 1
                dt24 = dt + datetime.timedelta(hours=24)
                if dt24 not in fmap:
                    excl_no_t24 += 1
                elif fmap[dt24][1] not in ("TD", "TS", "HU"):
                    excl_nontrop_t24 += 1
                else:
                    kept_t24 += 1

    # 2. RI Onset Only
    df_s = df_pred.sort_values(["storm_id", "timestamp_utc"]).reset_index(drop=True)
    seen_ri = set()
    keep_onset = []
    for _, r in df_s.iterrows():
        if r["ri_30kt"] == 1:
            if r["storm_id"] not in seen_ri:
                seen_ri.add(r["storm_id"])
                keep_onset.append(True)
            else:
                keep_onset.append(False)
        else:
            keep_onset.append(True)
    df_onset = df_s[keep_onset].copy()
    onset_res = {"n_fixes": int(len(df_onset)), "n_onset_ri": int(df_onset["ri_30kt"].sum())}
    for m in ["B0_Track", "M1_GLM_only", "M2_ABI_only", "M3_OISST_only", "Sensors_3mod_only", "B0_plus_GLM", "B0_plus_ABI", "B0_plus_OISST", "FULL_Fusion"]:
        onset_res[m] = round(float(roc_auc_score(df_onset["ri_30kt"], df_onset[f"pred_{m}"])), 4)

    # 3. Exact sub-second overshoot AND staleness audit
    oisst_m = [json.loads(l) for l in open(RAW_DIR / "manifest_oisst.jsonl")]
    abi_m = [json.loads(l) for l in open(RAW_DIR / "manifest_abi_rrqpe.jsonl")]
    glm_m = [json.loads(l) for l in open(RAW_DIR / "manifest_glm.jsonl")]

    abi_gt0, abi_gt05, abi_max_over, abi_stale_gt20m = 0, 0, 0.0, 0
    for rec in abi_m:
        ts = datetime.datetime.strptime(rec["timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ")
        end_dt = parse_goes_dt(rec["key"], "_e")
        if end_dt is not None:
            over = (end_dt - ts).total_seconds()
            if over > 0:
                abi_gt0 += 1
                abi_max_over = max(abi_max_over, over)
            if over > 0.5:
                abi_gt05 += 1
            if (ts - end_dt).total_seconds() > 1200:
                abi_stale_gt20m += 1

    glm_gt0, glm_gt05, glm_max_over = 0, 0, 0.0
    glm_stale_files = 0
    glm_stale_ts = set()
    for rec in glm_m:
        ts = datetime.datetime.strptime(rec["timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ")
        start_dt = parse_goes_dt(rec["key"], "_s")
        end_dt = parse_goes_dt(rec["key"], "_e")
        if end_dt is not None:
            over = (end_dt - ts).total_seconds()
            if over > 0:
                glm_gt0 += 1
                glm_max_over = max(glm_max_over, over)
            if over > 0.5:
                glm_gt05 += 1
        if start_dt is not None and (ts - start_dt).total_seconds() > 305:
            glm_stale_files += 1
            glm_stale_ts.add(rec["timestamp_utc"])

    stale_clean_mask = df_clean["timestamp_utc"].isin(glm_stale_ts)
    glm_stale_clean_fixes = int(stale_clean_mask.sum())
    glm_stale_clean_ri = int(df_clean.loc[stale_clean_mask, "ri_30kt"].sum())
    oisst_leaks = int((df_clean["oisst_prev_date"] >= df_clean["date_utc"]).sum())

    # 4. Headline B0_plus_GLM LOSO mean coefficients
    B0 = ["vmax_kt", "dv12_kt", "lat", "lon", "trans_spd_kt", "doy_sin", "doy_cos"]
    M1_GLM = ["glm_log_rate_inner", "glm_log_rate_outer", "glm_log_io_ratio", "glm_log_energy_inner", "glm_mean_area_inner_km2"]
    M2_ABI = ["abi_rr_mean_inner", "abi_rr_p95_inner", "abi_rr_frac2_inner", "abi_rr_frac5_inner", "abi_rr_octant_sym", "abi_rr_mean_outer"]
    M3_OISST = ["oisst_sst_mean_c", "oisst_anom_mean_c", "oisst_excess_265_c"]

    b0_glm_coefs = []
    for yr in sorted(df_clean["year"].unique()):
        tr = df_clean["year"].values != yr
        pipe = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("clf", LogisticRegression(C=0.5, max_iter=1000))])
        pipe.fit(df_clean.loc[tr, B0 + M1_GLM].values, df_clean.loc[tr, "ri_30kt"].values)
        b0_glm_coefs.append(pipe.named_steps["clf"].coef_[0])
    b0_glm_coef_map = dict(zip(B0 + M1_GLM, [round(float(x), 4) for x in np.mean(b0_glm_coefs, axis=0)]))

    # 5. Chronological 2023-2024 holdout: realized FPRs + ALL 5 major 2024 RI hurricanes (incl. Rafael)
    tr = df_clean["year"].values <= 2022
    te = df_clean["year"].values >= 2023
    df_te = df_clean.loc[te].reset_index(drop=True)
    holdout_models = {"B0_Track": B0, "B0_plus_GLM": B0 + M1_GLM, "FULL_Fusion": B0 + M1_GLM + M2_ABI + M3_OISST}
    realized_fpr = {}
    te_preds = {}
    tr_thrs = {}
    for mname, cols in holdout_models.items():
        pipe = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("clf", LogisticRegression(C=0.5, max_iter=1000))])
        pipe.fit(df_clean.loc[tr, cols].values, df_clean.loc[tr, "ri_30kt"].values)
        _, thr10 = recall_at_fpr(df_clean.loc[tr, "ri_30kt"].values, pipe.predict_proba(df_clean.loc[tr, cols].values)[:, 1], 0.10)
        p_te = pipe.predict_proba(df_te[cols].values)[:, 1]
        y_te = df_te["ri_30kt"].values
        fpr_real = float(np.mean(p_te[y_te == 0] >= thr10))
        realized_fpr[mname] = round(fpr_real, 4)
        te_preds[mname] = p_te
        tr_thrs[mname] = thr10

    major5 = ["BERYL", "HELENE", "KIRK", "MILTON", "RAFAEL"]
    major5_res = {}
    tot_ri, tot_b0, tot_glm, tot_full = 0, 0, 0, 0
    for sname in major5:
        m = (df_te["storm_name"] == sname) & (df_te["ri_30kt"] == 1)
        idx = np.where(m.values)[0]
        n_ri = len(idx)
        h_b0 = int(np.sum(te_preds["B0_Track"][idx] >= tr_thrs["B0_Track"]))
        h_glm = int(np.sum(te_preds["B0_plus_GLM"][idx] >= tr_thrs["B0_plus_GLM"]))
        h_full = int(np.sum(te_preds["FULL_Fusion"][idx] >= tr_thrs["FULL_Fusion"]))
        major5_res[f"{sname}_2024"] = {"n_ri_fixes": n_ri, "B0_Track": h_b0, "B0_plus_GLM": h_glm, "FULL_Fusion": h_full}
        tot_ri += n_ri; tot_b0 += h_b0; tot_glm += h_glm; tot_full += h_full
    major5_res["TOTAL_5_MAJOR_2024"] = {"n_ri_fixes": tot_ri, "B0_Track": tot_b0, "B0_plus_GLM": tot_glm, "FULL_Fusion": tot_full}

    # 6. Matched control dV_12h balance check
    ri_df = df_clean[df_clean["ri_30kt"] == 1]
    non_df = df_clean[df_clean["ri_30kt"] == 0]
    used_ctrl, m_ri_i, m_ct_i = set(), [], []
    for idx_r, r in ri_df.iterrows():
        cand = non_df[
            (non_df["storm_id"] != r["storm_id"])
            & (np.abs(non_df["vmax_kt"] - r["vmax_kt"]) <= 10.0)
            & (np.abs(non_df["lat"] - r["lat"]) <= 5.0)
            & (np.abs(non_df["doy"] - r["doy"]) <= 35.0)
            & (~non_df.index.isin(used_ctrl))
        ]
        if len(cand) < 2:
            continue
        dist = np.sqrt(((cand["vmax_kt"] - r["vmax_kt"]) / 10.0) ** 2 + ((cand["lat"] - r["lat"]) / 5.0) ** 2 + ((cand["doy"] - r["doy"]) / 35.0) ** 2)
        top2 = dist.nsmallest(2).index.tolist()
        used_ctrl.update(top2)
        m_ri_i.append(idx_r)
        m_ct_i.extend(top2)
    dv12_balance = {
        "dv12_ri_mean_kt": round(float(df_clean.loc[m_ri_i, "dv12_kt"].mean()), 2),
        "dv12_ctrl_mean_kt": round(float(df_clean.loc[m_ct_i, "dv12_kt"].mean()), 2),
    }

    hurdat_bytes = (RAW_DIR / "hurdat2-1851-2024-040425.txt").stat().st_size
    tot_bytes = hurdat_bytes + sum(r["bytes"] for r in oisst_m) + sum(r["bytes"] for r in abi_m) + sum(r["bytes"] for r in glm_m)

    rigor = {
        "pre_t24_selection": {
            "pre_t24_fov_fixes": pre_t24_total,
            "excluded_no_t24_record": excl_no_t24,
            "excluded_nontropical_t24": excl_nontrop_t24,
            "kept_tropical_t24": kept_t24,
        },
        "ri_onset_only": onset_res,
        "b0_plus_glm_loso_coefs": b0_glm_coef_map,
        "holdout_2023_2024_realized_fpr_at_train10pct": realized_fpr,
        "major_5_hurricanes_2024_holdout": major5_res,
        "matched_control_dv12_imbalance": dv12_balance,
        "manifest_summary": {
            "hurdat2_files": 1,
            "hurdat2_bytes": hurdat_bytes,
            "oisst_files": len(oisst_m),
            "oisst_total_bytes": sum(r["bytes"] for r in oisst_m),
            "abi_rrqpe_files": len(abi_m),
            "abi_rrqpe_total_bytes": sum(r["bytes"] for r in abi_m),
            "glm_lcfa_files": len(glm_m),
            "glm_lcfa_total_bytes": sum(r["bytes"] for r in glm_m),
            "total_primary_files": 1 + len(oisst_m) + len(abi_m) + len(glm_m),
            "total_bytes": tot_bytes,
            "total_gb_decimal": round(tot_bytes / 1e9, 2),
            "causality_and_staleness_audit": {
                "oisst_obs_date_ge_fix_date": oisst_leaks,
                "abi_end_gt_0s_after_t": abi_gt0,
                "abi_end_gt_0p5s_after_t": abi_gt05,
                "abi_max_overshoot_sec": round(abi_max_over, 2),
                "abi_stale_gt20m_before_t": abi_stale_gt20m,
                "glm_end_gt_0s_after_t": glm_gt0,
                "glm_end_gt_0p5s_after_t": glm_gt05,
                "glm_max_overshoot_sec": round(glm_max_over, 2),
                "glm_stale_files_start_gt5m_before_t": glm_stale_files,
                "glm_stale_timestamps": len(glm_stale_ts),
                "glm_stale_analyzed_fixes": glm_stale_clean_fixes,
                "glm_stale_analyzed_ri_fixes": glm_stale_clean_ri,
            },
        },
    }
    (RES_DIR / "rigor_checks.json").write_text(json.dumps(rigor, indent=2))
    print(json.dumps(rigor, indent=2))


if __name__ == "__main__":
    main()
