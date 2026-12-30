#!/usr/bin/env python3
"""Strictly causal, storm-clustered multi-modality evaluation of 24h Hurricane Rapid Intensification (v2)."""
import json
import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RES_DIR = ROOT / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)


def bh_fdr(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order]
    q = np.empty(n, dtype=float)
    prev = 1.0
    for i in range(n - 1, -1, -1):
        val = min(prev, ranked[i] * n / (i + 1))
        q[order[i]] = val
        prev = val
    return [round(float(x), 4) for x in q]


def recall_at_fpr(y_true, y_score, target_fpr=0.10):
    fpr, tpr, thr = roc_curve(y_true, y_score)
    idx = np.where(fpr <= target_fpr)[0]
    if len(idx) == 0:
        return 0.0, float("inf")
    best = idx[-1]
    return float(tpr[best]), float(thr[best])


def storm_cluster_bootstrap(df, score_a, score_b=None, y_col="ri_30kt", n_boot=10000, seed=20261230):
    """Resample entire storms with replacement (fixed out-of-fold predictions)."""
    rng = np.random.default_rng(seed)
    storms = df["storm_id"].unique()
    storm_indices = {s: np.where(df["storm_id"].values == s)[0] for s in storms}
    y_all = df[y_col].values

    auc_a = roc_auc_score(y_all, score_a)
    ap_a = average_precision_score(y_all, score_a)
    brier_a = brier_score_loss(y_all, score_a)
    rec10_a, thr10_a = recall_at_fpr(y_all, score_a, 0.10)

    aucs_a, aps_a, recs_a = [], [], []
    d_aucs, d_aps = [], []

    for _ in range(n_boot):
        sampled = rng.choice(storms, size=len(storms), replace=True)
        idx = np.concatenate([storm_indices[s] for s in sampled])
        yb = y_all[idx]
        if yb.sum() == 0 or yb.sum() == len(yb):
            continue
        sa = score_a[idx]
        aa = roc_auc_score(yb, sa)
        pa = average_precision_score(yb, sa)
        ra, _ = recall_at_fpr(yb, sa, 0.10)
        aucs_a.append(aa)
        aps_a.append(pa)
        recs_a.append(ra)
        if score_b is not None:
            sb = score_b[idx]
            d_aucs.append(aa - roc_auc_score(yb, sb))
            d_aps.append(pa - average_precision_score(yb, sb))

    out = {
        "auroc": round(float(auc_a), 4),
        "auroc_ci95": [round(float(np.percentile(aucs_a, 2.5)), 4), round(float(np.percentile(aucs_a, 97.5)), 4)],
        "pr_auc": round(float(ap_a), 4),
        "pr_auc_ci95": [round(float(np.percentile(aps_a, 2.5)), 4), round(float(np.percentile(aps_a, 97.5)), 4)],
        "brier": round(float(brier_a), 4),
        "recall_at_10pct_fpr": round(float(rec10_a), 4),
        "recall_at_10pct_fpr_ci95": [round(float(np.percentile(recs_a, 2.5)), 4), round(float(np.percentile(recs_a, 97.5)), 4)],
        "n_boot_valid": len(aucs_a),
    }
    if score_b is not None:
        d_aucs = np.asarray(d_aucs)
        d_aps = np.asarray(d_aps)
        auc_diff = float(auc_a - roc_auc_score(y_all, score_b))
        ap_diff = float(ap_a - average_precision_score(y_all, score_b))
        n_v = len(d_aucs)
        # Exact +1 smoothed two-sided bootstrap p-value
        p_auc = 2.0 * (min(int(np.sum(d_aucs <= 0)), int(np.sum(d_aucs >= 0))) + 1) / (n_v + 1)
        p_ap = 2.0 * (min(int(np.sum(d_aps <= 0)), int(np.sum(d_aps >= 0))) + 1) / (n_v + 1)
        out["delta_auroc_vs_b0"] = round(auc_diff, 4)
        out["delta_auroc_ci95"] = [round(float(np.percentile(d_aucs, 2.5)), 4), round(float(np.percentile(d_aucs, 97.5)), 4)]
        out["delta_auroc_p"] = round(float(min(1.0, p_auc)), 4)
        out["delta_pr_auc_vs_b0"] = round(ap_diff, 4)
        out["delta_pr_auc_ci95"] = [round(float(np.percentile(d_aps, 2.5)), 4), round(float(np.percentile(d_aps, 97.5)), 4)]
        out["delta_pr_auc_p"] = round(float(min(1.0, p_ap)), 4)
    return out


def run_loso(df, feat_cols, y_col="ri_30kt", model_type="logreg"):
    preds = np.zeros(len(df), dtype=np.float64)
    fold_thr10 = np.zeros(len(df), dtype=np.float64)
    years = sorted(df["year"].unique())
    coefs = []
    for yr in years:
        tr = df["year"].values != yr
        te = df["year"].values == yr
        X_tr, y_tr = df.loc[tr, feat_cols].values, df.loc[tr, y_col].values
        X_te = df.loc[te, feat_cols].values
        if model_type == "logreg":
            pipe = Pipeline([
                ("imp", SimpleImputer(strategy="median")),
                ("sc", StandardScaler()),
                ("clf", LogisticRegression(C=0.5, max_iter=1000)),
            ])
        elif model_type == "hgb":
            pipe = Pipeline([
                ("imp", SimpleImputer(strategy="median")),
                ("clf", HistGradientBoostingClassifier(max_depth=3, min_samples_leaf=25, max_iter=100, learning_rate=0.05, random_state=42)),
            ])
        pipe.fit(X_tr, y_tr)
        preds[te] = pipe.predict_proba(X_te)[:, 1]
        # Strictly out-of-sample training-fold 10%-FPR threshold (zero test-label leakage)
        tr_probs = pipe.predict_proba(X_tr)[:, 1]
        _, thr_tr = recall_at_fpr(y_tr, tr_probs, 0.10)
        fold_thr10[te] = thr_tr
        if model_type == "logreg":
            coefs.append(pipe.named_steps["clf"].coef_[0])
    mean_coef = np.mean(coefs, axis=0).tolist() if coefs else None
    return preds, fold_thr10, mean_coef


def run_temporal_split(df, feat_cols, y_col="ri_30kt"):
    tr = df["year"].values <= 2022
    te = df["year"].values >= 2023
    pipe = Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("clf", LogisticRegression(C=0.5, max_iter=1000)),
    ])
    X_tr, y_tr = df.loc[tr, feat_cols].values, df.loc[tr, y_col].values
    pipe.fit(X_tr, y_tr)
    tr_probs = pipe.predict_proba(X_tr)[:, 1]
    _, thr_tr10 = recall_at_fpr(y_tr, tr_probs, 0.10)
    preds = pipe.predict_proba(df.loc[te, feat_cols].values)[:, 1]
    return df.loc[te].reset_index(drop=True), preds, float(thr_tr10)


def matched_control_audit(df, sensor_cols, n_boot=10000):
    """1:2 matched negative control audit on (vmax_kt, lat, doy) from DIFFERENT storms.
    Inference uses all-storm cluster bootstrap (resampling ALL storms in the matched pool,
    accounting for both RI-storm clustering AND control-storm reuse/overlap)."""
    ri_df = df[df["ri_30kt"] == 1].copy()
    non_df = df[df["ri_30kt"] == 0].copy()

    used_ctrl = set()
    matched_ri_idx = []
    matched_ctrl_idx = []
    pairs = []

    for idx_r, r in ri_df.iterrows():
        cand = non_df[
            (non_df["storm_id"] != r["storm_id"])
            & (np.abs(non_df["vmax_kt"] - r["vmax_kt"]) <= 10.0)
            & (np.abs(non_df["lat"] - r["lat"]) <= 5.0)
            & (np.abs(non_df["doy"] - r["doy"]) <= 35.0)
            & (~non_df.index.isin(used_ctrl))
        ].copy()
        if len(cand) < 2:
            continue
        dist = np.sqrt(
            ((cand["vmax_kt"] - r["vmax_kt"]) / 10.0) ** 2
            + ((cand["lat"] - r["lat"]) / 5.0) ** 2
            + ((cand["doy"] - r["doy"]) / 35.0) ** 2
        )
        top2 = dist.nsmallest(2).index.tolist()
        used_ctrl.update(top2)
        matched_ri_idx.append(idx_r)
        matched_ctrl_idx.extend(top2)
        pairs.append((idx_r, top2))

    m_ri = df.loc[matched_ri_idx]
    m_ctrl = df.loc[matched_ctrl_idx]

    # All-storm cluster bootstrap across the union of RI and control storms
    all_matched_idx = matched_ri_idx + matched_ctrl_idx
    df_sub = df.loc[all_matched_idx].copy()
    df_sub["is_matched_ri"] = [1] * len(matched_ri_idx) + [0] * len(matched_ctrl_idx)
    all_storms = df_sub["storm_id"].unique()
    storm_rows = {s: np.where(df_sub["storm_id"].values == s)[0] for s in all_storms}
    is_ri_arr = df_sub["is_matched_ri"].values

    rng = np.random.default_rng(20261230)
    # Pre-generate storm draws so all features share the exact same all-storm bootstrap design
    boot_indices = []
    for _ in range(n_boot):
        s_draw = rng.choice(all_storms, size=len(all_storms), replace=True)
        idx = np.concatenate([storm_rows[s] for s in s_draw])
        y_b = is_ri_arr[idx]
        if y_b.sum() > 0 and (len(y_b) - y_b.sum()) > 0:
            boot_indices.append(idx)

    feat_results = []
    for col in sensor_cols:
        vals_all = df_sub[col].values
        v_ri = m_ri[col].values
        v_ct = m_ctrl[col].values
        diff_obs = float(np.nanmean(v_ri) - np.nanmean(v_ct))
        med_ri = float(np.nanmedian(v_ri))
        med_ct = float(np.nanmedian(v_ct))

        boot_diffs = np.empty(len(boot_indices), dtype=np.float64)
        for bi, idx in enumerate(boot_indices):
            vb = vals_all[idx]
            yb = is_ri_arr[idx]
            boot_diffs[bi] = np.nanmean(vb[yb == 1]) - np.nanmean(vb[yb == 0])

        n_v = len(boot_diffs)
        p_boot = 2.0 * (min(int(np.sum(boot_diffs <= 0)), int(np.sum(boot_diffs >= 0))) + 1) / (n_v + 1)
        auc_1d = roc_auc_score(
            np.concatenate([np.ones(len(v_ri)), np.zeros(len(v_ct))]),
            np.concatenate([v_ri, v_ct]),
        )
        feat_results.append({
            "feature": col,
            "ri_mean": round(float(np.nanmean(v_ri)), 4),
            "ctrl_mean": round(float(np.nanmean(v_ct)), 4),
            "ri_median": round(med_ri, 4),
            "ctrl_median": round(med_ct, 4),
            "mean_diff": round(diff_obs, 4),
            "mean_diff_ci95": [round(float(np.percentile(boot_diffs, 2.5)), 4), round(float(np.percentile(boot_diffs, 97.5)), 4)],
            "all_storm_boot_p": round(float(min(1.0, p_boot)), 4),
            "matched_auroc": round(float(auc_1d), 4),
        })

    q_mc = bh_fdr([f["all_storm_boot_p"] for f in feat_results])
    for f, q in zip(feat_results, q_mc):
        f["bh_fdr_q"] = q

    ri_storms = set(m_ri["storm_id"].unique())
    ctrl_storms = set(m_ctrl["storm_id"].unique())
    balance = {
        "n_matched_ri": len(matched_ri_idx),
        "n_matched_ctrl": len(matched_ctrl_idx),
        "n_ri_storms": len(ri_storms),
        "n_ctrl_storms": len(ctrl_storms),
        "n_overlap_storms": len(ri_storms & ctrl_storms),
        "n_total_unique_storms": len(all_storms),
        "vmax_ri_mean": round(float(m_ri["vmax_kt"].mean()), 2),
        "vmax_ctrl_mean": round(float(m_ctrl["vmax_kt"].mean()), 2),
        "lat_ri_mean": round(float(m_ri["lat"].mean()), 2),
        "lat_ctrl_mean": round(float(m_ctrl["lat"].mean()), 2),
        "doy_ri_mean": round(float(m_ri["doy"].mean()), 2),
        "doy_ctrl_mean": round(float(m_ctrl["doy"].mean()), 2),
    }
    return {"balance": balance, "features": feat_results, "matched_indices": (matched_ri_idx, matched_ctrl_idx)}


def main():
    coh = pd.read_csv(DATA_DIR / "cohort_hurdat2_2020_2024.csv")
    oisst = pd.read_csv(DATA_DIR / "features_oisst.csv")
    abi = pd.read_csv(DATA_DIR / "features_abi_rrqpe.csv")
    glm = pd.read_csv(DATA_DIR / "features_glm.csv")

    coh["fix_idx"] = np.arange(len(coh))
    df = coh.merge(oisst.drop(columns=["storm_id", "timestamp_utc"]), on="fix_idx")
    df = df.merge(abi.drop(columns=["storm_id", "timestamp_utc"]), on="fix_idx")
    df = df.merge(glm.drop(columns=["storm_id", "timestamp_utc"]), on="fix_idx")

    n_raw = len(df)
    m_ocean = (df["oisst_ocean_frac_100km"] >= 0.50) & df["oisst_sst_mean_c"].notna()
    m_abi = (df["abi_valid_frac_inner"] >= 0.50) & df["abi_rr_mean_inner"].notna()
    m_glm = (df["glm_n_frames"] >= 10) & df["glm_rate_inner_per_min"].notna()
    df_clean = df[m_ocean & m_abi & m_glm].copy().reset_index(drop=True)

    df_clean["glm_log_rate_inner"] = np.log1p(df_clean["glm_rate_inner_per_min"])
    df_clean["glm_log_rate_outer"] = np.log1p(df_clean["glm_rate_outer_per_min"])
    df_clean["glm_log_io_ratio"] = np.log1p(df_clean["glm_inner_outer_ratio"])
    df_clean.to_csv(DATA_DIR / "merged_clean_2020_2024.csv", index=False)

    attrition = {
        "n_raw_hurdat2_fov": int(n_raw),
        "n_over_water_oisst": int(m_ocean.sum()),
        "n_valid_abi_rrqpe": int((m_ocean & m_abi).sum()),
        "n_complete_3sensor": int(len(df_clean)),
        "n_glm_under_15_frames": int((df_clean["glm_n_frames"] < 15).sum()),
        "n_storms_clean": int(df_clean["storm_id"].nunique()),
        "n_ri30_clean": int(df_clean["ri_30kt"].sum()),
        "n_ri30_storms_clean": int(df_clean.loc[df_clean["ri_30kt"] == 1, "storm_id"].nunique()),
        "ri30_base_rate": round(float(df_clean["ri_30kt"].mean()), 4),
    }

    B0 = ["vmax_kt", "dv12_kt", "lat", "lon", "trans_spd_kt", "doy_sin", "doy_cos"]
    M1_GLM = ["glm_log_rate_inner", "glm_log_rate_outer", "glm_log_io_ratio", "glm_log_energy_inner", "glm_mean_area_inner_km2"]
    M2_ABI = ["abi_rr_mean_inner", "abi_rr_p95_inner", "abi_rr_frac2_inner", "abi_rr_frac5_inner", "abi_rr_octant_sym", "abi_rr_mean_outer"]
    M3_OISST = ["oisst_sst_mean_c", "oisst_anom_mean_c", "oisst_excess_265_c"]

    specs = {
        "B0_Track": B0,
        "M1_GLM_only": M1_GLM,
        "M2_ABI_only": M2_ABI,
        "M3_OISST_only": M3_OISST,
        "Sensors_3mod_only": M1_GLM + M2_ABI + M3_OISST,
        "B0_plus_GLM": B0 + M1_GLM,
        "B0_plus_ABI": B0 + M2_ABI,
        "B0_plus_OISST": B0 + M3_OISST,
        "B0_plus_ABI_OISST": B0 + M2_ABI + M3_OISST,
        "FULL_Fusion": B0 + M1_GLM + M2_ABI + M3_OISST,
    }

    # 1. Primary 5-Fold LOSO (L2 Logistic Regression, B=10,000 storm-clustered bootstraps)
    loso_preds, loso_thrs, loso_coefs = {}, {}, {}
    for name, cols in specs.items():
        p, thr, c = run_loso(df_clean, cols, y_col="ri_30kt", model_type="logreg")
        loso_preds[name] = p
        loso_thrs[name] = thr
        loso_coefs[name] = dict(zip(cols, [round(float(x), 4) for x in c]))

    loso_results = {}
    b0_p = loso_preds["B0_Track"]
    for name in specs:
        loso_results[name] = storm_cluster_bootstrap(
            df_clean, loso_preds[name], None if name == "B0_Track" else b0_p, y_col="ri_30kt", n_boot=10000
        )
    # BH-FDR across 9 LOSO comparisons
    loso_cmp = [k for k in specs if k != "B0_Track"]
    q_loso = bh_fdr([loso_results[k]["delta_auroc_p"] for k in loso_cmp])
    for k, q in zip(loso_cmp, q_loso):
        loso_results[k]["delta_auroc_q"] = q

    # 2. Nonlinear HGB check (B=2,000) including headline B0_plus_GLM
    hgb_results = {}
    p_hgb_b0, _, _ = run_loso(df_clean, B0, y_col="ri_30kt", model_type="hgb")
    hgb_results["B0_Track_HGB"] = storm_cluster_bootstrap(df_clean, p_hgb_b0, None, y_col="ri_30kt", n_boot=2000)
    for name in ["B0_plus_GLM", "B0_plus_ABI_OISST", "FULL_Fusion", "Sensors_3mod_only"]:
        p_hgb, _, _ = run_loso(df_clean, specs[name], y_col="ri_30kt", model_type="hgb")
        hgb_results[name + "_HGB"] = storm_cluster_bootstrap(df_clean, p_hgb, p_hgb_b0, y_col="ri_30kt", n_boot=2000)

    # 3. Secondary: Temporal Blind Holdout (train 2020-2022, test 2023-2024, B=10,000 + BH-FDR)
    temporal_results = {}
    df_te, p_te_b0, thr_te_b0 = run_temporal_split(df_clean, B0, y_col="ri_30kt")
    temporal_results["B0_Track"] = storm_cluster_bootstrap(df_te, p_te_b0, None, y_col="ri_30kt", n_boot=10000)
    temporal_preds = {"B0_Track": p_te_b0}
    temporal_thrs = {"B0_Track": thr_te_b0}
    for name in loso_cmp:
        _, p_te, thr_te = run_temporal_split(df_clean, specs[name], y_col="ri_30kt")
        temporal_results[name] = storm_cluster_bootstrap(df_te, p_te, p_te_b0, y_col="ri_30kt", n_boot=10000)
        temporal_preds[name] = p_te
        temporal_thrs[name] = thr_te
    q_temp = bh_fdr([temporal_results[k]["delta_auroc_p"] for k in loso_cmp])
    for k, q in zip(loso_cmp, q_temp):
        temporal_results[k]["delta_auroc_q"] = q

    # 4. Sensitivity targets (RI >= 25 kt, RI >= 35 kt)
    sens_results = {}
    for target in ["ri_25kt", "ri_35kt"]:
        p0, _, _ = run_loso(df_clean, B0, y_col=target, model_type="logreg")
        pg, _, _ = run_loso(df_clean, specs["B0_plus_GLM"], y_col=target, model_type="logreg")
        pf, _, _ = run_loso(df_clean, specs["FULL_Fusion"], y_col=target, model_type="logreg")
        sens_results[target] = {
            "n_pos": int(df_clean[target].sum()),
            "B0_Track": storm_cluster_bootstrap(df_clean, p0, None, y_col=target, n_boot=2000),
            "B0_plus_GLM": storm_cluster_bootstrap(df_clean, pg, p0, y_col=target, n_boot=2000),
            "FULL_Fusion": storm_cluster_bootstrap(df_clean, pf, p0, y_col=target, n_boot=2000),
        }

    # 5. 1:2 Matched Negative Control Audit (All-Storm Cluster Bootstrap, B=10,000)
    sensor_audit_cols = [
        "glm_rate_inner_per_min", "glm_rate_outer_per_min", "glm_inner_outer_ratio", "glm_log_energy_inner",
        "abi_rr_mean_inner", "abi_rr_p95_inner", "abi_rr_frac5_inner", "abi_rr_octant_sym", "abi_rr_mean_outer",
        "oisst_sst_mean_c", "oisst_anom_mean_c", "oisst_excess_265_c",
    ]
    mc_audit = matched_control_audit(df_clean, sensor_audit_cols, n_boot=10000)
    m_ri_i, m_ct_i = mc_audit.pop("matched_indices")
    m_idx = m_ri_i + m_ct_i
    df_m = df_clean.loc[m_idx].reset_index(drop=True)
    mc_model_auroc = {}
    for name in ["B0_Track", "M1_GLM_only", "M2_ABI_only", "M3_OISST_only", "Sensors_3mod_only", "B0_plus_GLM", "FULL_Fusion"]:
        mc_model_auroc[name] = round(float(roc_auc_score(df_m["ri_30kt"].values, loso_preds[name][m_idx])), 4)
    mc_audit["loso_auroc_on_matched_controls"] = mc_model_auroc

    # Save LOSO predictions
    df_pred = df_clean[["storm_id", "storm_name", "year", "timestamp_utc", "lat", "lon", "vmax_kt", "dv12_kt", "dv24_kt", "ri_30kt",
                        "glm_rate_inner_per_min", "abi_rr_mean_inner", "abi_rr_octant_sym", "oisst_sst_mean_c"]].copy()
    for name, p in loso_preds.items():
        df_pred[f"pred_{name}"] = np.round(p, 5)
    df_pred.to_csv(RES_DIR / "loso_predictions.csv", index=False)

    # Strictly causal 2023-2024 blind-holdout case studies (using ONLY 2020-2022 training-fold 10%-FPR thresholds!)
    df_te_cs = df_te.copy()
    df_te_cs["pred_B0"] = temporal_preds["B0_Track"]
    df_te_cs["pred_B0_GLM"] = temporal_preds["B0_plus_GLM"]
    df_te_cs["pred_FULL"] = temporal_preds["FULL_Fusion"]
    case_studies_holdout = {}
    for sname in ["MILTON", "BERYL", "HELENE", "KIRK"]:
        sub = df_te_cs[df_te_cs["storm_name"] == sname].sort_values("timestamp_utc")
        ri_rows = sub[sub["ri_30kt"] == 1]
        if len(ri_rows) == 0:
            continue
        first_ri = ri_rows.iloc[0]
        case_studies_holdout[f"{sname}_{int(first_ri['year'])}"] = {
            "storm_id": first_ri["storm_id"],
            "n_ri_fixes": int(len(ri_rows)),
            "max_dv24_kt": int(ri_rows["dv24_kt"].max()),
            "b0_holdout_alerts_at_train10pct_fpr": int((ri_rows["pred_B0"] >= temporal_thrs["B0_Track"]).sum()),
            "b0_glm_holdout_alerts_at_train10pct_fpr": int((ri_rows["pred_B0_GLM"] >= temporal_thrs["B0_plus_GLM"]).sum()),
            "full_holdout_alerts_at_train10pct_fpr": int((ri_rows["pred_FULL"] >= temporal_thrs["FULL_Fusion"]).sum()),
        }

    # Year-by-year LOSO AUROC breakdown
    yearly_loso = {}
    for yr, g in df_pred.groupby("year"):
        yearly_loso[str(int(yr))] = {
            "n_fixes": int(len(g)),
            "n_ri30": int(g["ri_30kt"].sum()),
            "B0_Track": round(float(roc_auc_score(g["ri_30kt"], g["pred_B0_Track"])), 4),
            "B0_plus_GLM": round(float(roc_auc_score(g["ri_30kt"], g["pred_B0_plus_GLM"])), 4),
            "B0_plus_ABI": round(float(roc_auc_score(g["ri_30kt"], g["pred_B0_plus_ABI"])), 4),
            "Sensors_3mod_only": round(float(roc_auc_score(g["ri_30kt"], g["pred_Sensors_3mod_only"])), 4),
            "FULL_Fusion": round(float(roc_auc_score(g["ri_30kt"], g["pred_FULL_Fusion"])), 4),
        }

    summary = {
        "attrition": attrition,
        "loso_logreg": loso_results,
        "loso_yearly": yearly_loso,
        "loso_hgb": hgb_results,
        "temporal_2023_2024": temporal_results,
        "sensitivity_targets": sens_results,
        "matched_control_1to2": mc_audit,
        "loso_coefs_full": loso_coefs["FULL_Fusion"],
        "case_studies_holdout_2023_2024": case_studies_holdout,
    }
    (RES_DIR / "analysis_summary.json").write_text(json.dumps(summary, indent=2))

    print("=== LOSO (B=10,000) ===")
    for name, r in loso_results.items():
        d_str = f"  dAUC={r['delta_auroc_vs_b0']:+.4f} p={r['delta_auroc_p']:.4f} q={r['delta_auroc_q']:.4f}" if "delta_auroc_vs_b0" in r else ""
        print(f"  {name:20s}: AUROC={r['auroc']:.4f} {r['auroc_ci95']} PR={r['pr_auc']:.4f} Rec10={r['recall_at_10pct_fpr']*100:.1f}%{d_str}")

    print("\n=== ALL-STORM MATCHED CONTROLS (B=10,000) ===")
    print("Balance:", mc_audit["balance"])
    for f in mc_audit["features"]:
        print(f"  {f['feature']:24s}: RI={f['ri_mean']:7.4f} Ctrl={f['ctrl_mean']:7.4f} diff={f['mean_diff']:+7.4f} {f['mean_diff_ci95']} p={f['all_storm_boot_p']:.4f} q={f['bh_fdr_q']:.4f}")

    print("\n=== BLIND HOLDOUT 2023-2024 (B=10,000) ===")
    for name, r in temporal_results.items():
        d_str = f"  dAUC={r['delta_auroc_vs_b0']:+.4f} p={r['delta_auroc_p']:.4f} q={r['delta_auroc_q']:.4f}" if "delta_auroc_vs_b0" in r else ""
        print(f"  {name:20s}: AUROC={r['auroc']:.4f} PR={r['pr_auc']:.4f}{d_str}")

    print("\n=== BLIND HOLDOUT CASE STUDIES (2020-2022 TRAIN THRESHOLD) ===")
    print(json.dumps(case_studies_holdout, indent=2))


if __name__ == "__main__":
    main()
