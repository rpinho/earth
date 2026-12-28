#!/usr/bin/env python3
"""Track 2A: Retrospective epicenter-conditioned L'Aquila 2009 foreshock forensics on
official INGV ISIDe catalog (2008-10-01 to 2009-05-01, EventType == 'earthquake').
Includes:
  - Strict pre-mainshock (< 2009-04-06T01:32:40.400Z) and pre-Commission-meeting (< 2009-03-31T18:00:00Z) snapshots
  - Exact discrete geometric MLE b-value with Shi-Bolt SE + Fisher SE
  - Full sensitivity table: M_c = 1.5, 1.6, 1.8, 2.0; including vs excluding Mar 30 Mw 4.0; ML-only scale
  - Completeness-restricted (M >= 1.5) and all-magnitude spatial/depth tests
"""
import json
import pathlib
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, levene

ROOT = pathlib.Path(__file__).resolve().parent.parent
df_raw = pd.read_csv(ROOT / "data/ingv_laquila_2008_2009.txt", sep="|")
df = df_raw[df_raw["EventType"] == "earthquake"].copy()
df["Time"] = pd.to_datetime(df["Time"], format="mixed", utc=True)
df["mag_r"] = df["Magnitude"].round(1)
df = df.sort_values("Time").reset_index(drop=True)

ms_row = df[df["#EventID"] == 1895389].iloc[0]
T_MAIN = ms_row["Time"]
LAT_M, LON_M, DEP_M = float(ms_row["Latitude"]), float(ms_row["Longitude"]), float(ms_row["Depth/Km"])
MAG_M = float(ms_row["Magnitude"])

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

df["dist_ms_km"] = haversine_km(df["Latitude"].values, df["Longitude"].values, LAT_M, LON_M)
pre = df[df["Time"] < T_MAIN].copy()
assert pre["Time"].max() < T_MAIN
pre_local = pre[pre["dist_ms_km"] <= 25.0].copy()

def b_discrete_mle(mags, mc, dm=0.1):
    x = np.round(np.asarray(mags, dtype=float), 1)
    x = x[x >= round(mc, 1) - 1e-9]
    n = len(x)
    if n < 5:
        return None, None, None, n
    m_bar = float(np.mean(x))
    denom = m_bar - mc + dm
    if denom <= dm:
        return None, None, None, n
    p = dm / denom
    b = float(-np.log10(1.0 - p) / dm)
    se_sb = float(2.302585 * (b ** 2) * np.sqrt(np.sum((x - m_bar) ** 2) / (n * (n - 1)))) if n > 1 else None
    # Asymptotic inverse Fisher SE for discrete geometric b
    se_fisher = float(b / np.sqrt(n))
    return b, se_sb, se_fisher, int(n)

def maxc_mc(mags):
    x = np.round(np.asarray(mags, dtype=float), 1)
    vals, cnts = np.unique(x, return_counts=True)
    return float(vals[np.argmax(cnts)])

def perm_b_drop(m_early, m_late, mc, n_perm=10000, seed=42):
    me = np.round(np.asarray(m_early, dtype=float), 1)
    ml = np.round(np.asarray(m_late, dtype=float), 1)
    me = me[me >= round(mc, 1) - 1e-9]
    ml = ml[ml >= round(mc, 1) - 1e-9]
    be, se_e, _, ne = b_discrete_mle(me, mc)
    bl, se_l, _, nl = b_discrete_mle(ml, mc)
    if be is None or bl is None:
        return None
    obs = be - bl
    pooled = np.concatenate([me, ml])
    rng = np.random.default_rng(seed)
    ge = 0
    for _ in range(n_perm):
        perm = rng.permutation(pooled)
        b1, _, _, _ = b_discrete_mle(perm[:ne], mc)
        b2, _, _, _ = b_discrete_mle(perm[ne:], mc)
        if b1 is not None and b2 is not None and (b1 - b2) >= obs - 1e-12:
            ge += 1
    return {
        "mc": mc, "n_early": ne, "n_late": nl,
        "b_early": round(be, 4), "se_early_sb": round(se_e, 4),
        "b_late": round(bl, 4), "se_late_sb": round(se_l, 4),
        "b_drop": round(obs, 4),
        "mc_perm_p_1sided": round((ge + 1) / (n_perm + 1), 5),
    }

t_oct = pd.Timestamp("2008-10-01T00:00:00Z")
t_jan = pd.Timestamp("2009-01-01T00:00:00Z")
t_mar30 = pd.Timestamp("2009-03-30T13:38:38.960000Z")
t_comm = pd.Timestamp("2009-03-31T16:30:00Z")  # Major Risks Commission meeting start (18:30 CEST = 16:30 UTC)
t_72h = T_MAIN - pd.Timedelta(hours=72)

periods = {
    "oct_dec_2008": (pre_local[(pre_local["Time"] >= t_oct) & (pre_local["Time"] < t_jan)], 92.0),
    "jan1_mar30_pre_m4": (pre_local[(pre_local["Time"] >= t_jan) & (pre_local["Time"] < t_mar30)], (t_mar30 - t_jan).total_seconds()/86400.0),
    "mar30_to_comm_mar31_1630utc": (pre_local[(pre_local["Time"] >= t_mar30) & (pre_local["Time"] < t_comm)], (t_comm - t_mar30).total_seconds()/86400.0),
    "mar30_apr3_pre72h": (pre_local[(pre_local["Time"] >= t_mar30) & (pre_local["Time"] < t_72h)], (t_72h - t_mar30).total_seconds()/86400.0),
    "mar30_apr6_post_m4": (pre_local[(pre_local["Time"] >= t_mar30) & (pre_local["Time"] < T_MAIN)], (T_MAIN - t_mar30).total_seconds()/86400.0),
    "final_72h": (pre_local[(pre_local["Time"] >= t_72h) & (pre_local["Time"] < T_MAIN)], 3.0),
    "all_jan1_apr6": (pre_local[(pre_local["Time"] >= t_jan) & (pre_local["Time"] < T_MAIN)], (T_MAIN - t_jan).total_seconds()/86400.0),
}

mc_pooled = round(maxc_mc(pre_local["mag_r"]) + 0.2, 1)
mc_early = round(maxc_mc(periods["jan1_mar30_pre_m4"][0]["mag_r"]) + 0.2, 1)
mc_late = round(maxc_mc(periods["mar30_apr6_post_m4"][0]["mag_r"]) + 0.2, 1)

summary = {
    "mainshock": {
        "event_id": int(ms_row["#EventID"]), "time_utc": T_MAIN.isoformat(),
        "lat": LAT_M, "lon": LON_M, "depth_km": DEP_M,
        "ingv_mag_type": str(ms_row["MagType"]), "ingv_mag": MAG_M, "usgs_gcmt_mw": 6.3,
    },
    "counts": {
        "box_raw_total": int(len(df_raw)),
        "box_earthquakes_total": int(len(df)),
        "box_non_earthquakes_excluded": int(len(df_raw) - len(df)),
        "box_pre_mainshock": int(len(pre)),
        "local_25km_pre_mainshock": int(len(pre_local)),
        "mc_pooled_pre": mc_pooled,
        "mc_early_jan_mar30": mc_early,
        "mc_late_mar30_apr6": mc_late,
    },
    "periods": {},
    "b_value_sensitivity_mar30_apr6": {},
    "commission_meeting_mar31_1630utc_snapshot": {},
}

for name, (sub, dur_days) in periods.items():
    b15, se15, sf15, n15 = b_discrete_mle(sub["mag_r"], 1.5)
    summary["periods"][name] = {
        "n_all": int(len(sub)), "n_ge_15": int(n15), "duration_days": round(dur_days, 3),
        "rate_per_day_all": round(len(sub) / dur_days, 3),
        "rate_per_day_ge_15": round(n15 / dur_days, 3),
        "max_mag": float(sub["Magnitude"].max()) if len(sub) else None,
        "median_dist_ms_km": round(float(sub["dist_ms_km"].median()), 2) if len(sub) else None,
        "iqr_dist_ms_km": round(float(sub["dist_ms_km"].quantile(0.75) - sub["dist_ms_km"].quantile(0.25)), 2) if len(sub) else None,
        "median_depth_km": round(float(sub["Depth/Km"].median()), 2) if len(sub) else None,
        "iqr_depth_km": round(float(sub["Depth/Km"].quantile(0.75) - sub["Depth/Km"].quantile(0.25)), 2) if len(sub) else None,
        "b_mc15": round(b15, 4) if b15 else None,
        "se_mc15_sb": round(se15, 4) if se15 else None,
        "se_mc15_fisher": round(sf15, 4) if sf15 else None,
    }

early_df = periods["jan1_mar30_pre_m4"][0]
late_df = periods["mar30_apr6_post_m4"][0]
late_no_m4 = late_df[late_df["#EventID"] != 1892309]
comm_df = periods["mar30_to_comm_mar31_1630utc"][0]
comm_no_m4 = comm_df[comm_df["#EventID"] != 1892309]

for mc_v in [1.5, 1.6, 1.8, 2.0]:
    summary["b_value_sensitivity_mar30_apr6"][f"mc_{mc_v}_incl_m4"] = perm_b_drop(early_df["mag_r"], late_df["mag_r"], mc_v)
    summary["b_value_sensitivity_mar30_apr6"][f"mc_{mc_v}_excl_m4"] = perm_b_drop(early_df["mag_r"], late_no_m4["mag_r"], mc_v)

# ML-only scale sensitivity
early_ml = early_df[early_df["MagType"] == "ML"]
late_ml = late_df[late_df["MagType"] == "ML"]
summary["b_value_sensitivity_mar30_apr6"]["mc_1.5_ML_only"] = perm_b_drop(early_ml["mag_r"], late_ml["mag_r"], 1.5)

# Spatial & depth tests (both all-mag and completeness-restricted M >= 1.5)
early_15 = early_df[early_df["mag_r"] >= 1.5 - 1e-9]
late_15 = late_df[late_df["mag_r"] >= 1.5 - 1e-9]
summary["spatial_depth_tests_mar30_apr6"] = {
    "all_mag_dist_mwu_p_1sided": float(mannwhitneyu(late_df["dist_ms_km"], early_df["dist_ms_km"], alternative="less")[1]),
    "ge15_dist_mwu_p_1sided": float(mannwhitneyu(late_15["dist_ms_km"], early_15["dist_ms_km"], alternative="less")[1]),
    "all_mag_depth_levene_p": float(levene(early_df["Depth/Km"], late_df["Depth/Km"], center="median")[1]),
    "ge15_depth_levene_p": float(levene(early_15["Depth/Km"], late_15["Depth/Km"], center="median")[1]),
}

# Strict pre-Commission-meeting (Mar 31 16:30 UTC = 18:30 CEST) snapshot!
summary["commission_meeting_mar31_1630utc_snapshot"] = {
    "b_mc15_incl_m4": perm_b_drop(early_df["mag_r"], comm_df["mag_r"], 1.5),
    "b_mc15_excl_m4": perm_b_drop(early_df["mag_r"], comm_no_m4["mag_r"], 1.5),
    "all_mag_dist_mwu_p_1sided": float(mannwhitneyu(comm_df["dist_ms_km"], early_df["dist_ms_km"], alternative="less")[1]),
    "all_mag_depth_levene_p": float(levene(early_df["Depth/Km"], comm_df["Depth/Km"], center="median")[1]),
}

print(json.dumps(summary["counts"], indent=2))
print("\n=== B-VALUE SENSITIVITY ===")
for k, v in summary["b_value_sensitivity_mar30_apr6"].items():
    print(f"  {k}: b={v['b_early']}->{v['b_late']} (n={v['n_early']},{v['n_late']}), drop={v['b_drop']}, p={v['mc_perm_p_1sided']}")
print("\n=== SPATIAL/DEPTH TESTS ===")
print(json.dumps(summary["spatial_depth_tests_mar30_apr6"], indent=2))
print("\n=== MAR 31 16:30 UTC COMMISSION SNAPSHOT ===")
print(json.dumps(summary["commission_meeting_mar31_1630utc_snapshot"], indent=2))
print("\n=== PERIODS JSON ===")
print(json.dumps(summary["periods"], indent=2))
print("\n=== POST-M4 RATE DECAY CHECK ===")
print("  Mar 30 - Apr 3 (pre-72h):", summary["periods"]["mar30_apr3_pre72h"]["rate_per_day_all"], "/day")
print("  Apr 3 - Apr 6 (final 72h):", summary["periods"]["final_72h"]["rate_per_day_all"], "/day")

(ROOT / "results/laquila_2009_foreshocks.json").write_text(json.dumps(summary, indent=2))
