#!/usr/bin/env python3
"""
Global Seismic Precursor & Matched-Control Foreshock / b-Value Audit (USGS ComCat, 2015-2026).

Upgraded v2 protocol addressing all cross-lab adversarial court findings:
1. Strictly historical Mc calibration on 2014-01-01..2014-12-31 (zero 2015-2026 look-ahead),
   explicit GFT90 pass/fail flag (no silent fallback), and consistent 0.1-bin rounding before
   filtering and discrete Aki-Utsu-Tinti-Gasperini b-value estimation.
2. Symmetric historical eligibility for cases and 1:2 matched controls: both arms require
   zero M >= 6.5 events within 300 km during [-365d, 0) (in addition to causal GK declustering
   for cases and zero M >= 6.5 within 300 km during [0, +30d] for controls).
3. Exact conditional within-triplet permutation p-values via dynamic programming over doubled
   midranks (no Monte Carlo resolution floor), BH-FDR on unrounded exact p-values, and
   200-draw control-resampling robustness check.
4. Fixed control timestamps preserved across radius sensitivities (R=100, 150, 250 km) with a
   constant 300 km exclusion radius.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 20261228
PRIMARY_RADIUS_KM = 150.0
EXCLUSION_RADIUS_KM = 300.0
PRE_WINDOW_DAYS = 30.0
BASE_WINDOW_DAYS = 365.0
DELTA_M = 0.1
N_BOOT = 10000
N_CONTROL_DRAWS = 200

REGION_LABELS = {
    "california_nevada": "California / Nevada",
    "alaska": "Alaska",
    "japan": "Japan",
    "chile": "Chile",
    "new_zealand": "New Zealand",
    "mediterranean": "Mediterranean",
    "iceland": "Iceland",
}


def haversine_km(lat1, lon1, lat2_arr, lon2_arr):
    """Vectorized epicentral Haversine distance in km."""
    r = 6371.0088
    p1 = np.radians(lat1)
    p2 = np.radians(lat2_arr)
    dp = np.radians(lat2_arr - lat1)
    dl = np.radians(lon2_arr - lon1)
    a = np.sin(dp / 2.0) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2.0) ** 2
    return 2.0 * r * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def discrete_b_mle(mags_rounded, mc, delta_m=DELTA_M):
    """
    Exact discrete geometric MLE for 0.1-binned magnitudes (Utsu 1966; Tinti & Gasperini 2024):
        b = (1 / delta_m) * log10(1 + delta_m / (mean(M) - mc))
    Also returns conventional Aki-Utsu half-bin approximation for comparison.
    """
    m = mags_rounded[mags_rounded >= mc - 1e-9]
    n = len(m)
    if n < 2:
        return np.nan, np.nan
    excess = float(np.mean(m) - mc)
    if excess <= 1e-6:
        return np.nan, np.nan
    b_exact = (1.0 / delta_m) * math.log10(1.0 + delta_m / excess)
    b_aki = math.log10(math.e) / (excess + delta_m / 2.0)
    return float(b_exact), float(b_aki)


def estimate_mc_strict(mags, delta_m=DELTA_M):
    """
    Estimate magnitude of completeness Mc on 0.1-rounded magnitudes:
    1) MAXC + 0.2 (Woessner & Wiemer 2005)
    2) Goodness-of-Fit Test at 90% (Wiemer & Wyss 2000), explicitly flagging gft90_passed.
    """
    m = np.round(mags[np.isfinite(mags)], 1)
    if len(m) < 50:
        return {
            "n_cal": int(len(m)),
            "mc_maxc_raw": None,
            "mc_maxc_corr": None,
            "mc_gft90": None,
            "gft90_passed": False,
            "mc_selected": None,
        }
    m_min, m_max = float(np.min(m)), float(np.max(m))
    bins = np.round(np.arange(m_min, m_max + delta_m / 2.0, delta_m), 1)
    counts, _ = np.histogram(m, bins=np.append(bins - delta_m / 2.0, bins[-1] + delta_m / 2.0))
    idx_max = int(np.argmax(counts))
    mc_maxc_raw = round(float(bins[idx_max]), 1)
    mc_maxc_corr = round(mc_maxc_raw + 0.2, 1)

    mc_gft90 = None
    gft90_passed = False
    for cand in bins[idx_max:]:
        sub = m[m >= cand - 1e-9]
        if len(sub) < 50:
            break
        b_hat, _ = discrete_b_mle(sub, float(cand), delta_m)
        if not np.isfinite(b_hat):
            continue
        c_bins = bins[bins >= cand - 1e-9]
        obs_cum = np.array([np.sum(sub >= cb - 1e-9) for cb in c_bins], dtype=float)
        a_hat = math.log10(obs_cum[0]) + b_hat * float(cand)
        syn_cum = 10.0 ** (a_hat - b_hat * c_bins)
        resid = float(np.sum(np.abs(obs_cum - syn_cum)) / np.sum(obs_cum))
        if resid <= 0.10:
            mc_gft90 = round(float(cand), 1)
            gft90_passed = True
            break

    mc_selected = round(max(mc_maxc_corr, mc_gft90), 1) if gft90_passed else mc_maxc_corr
    return {
        "n_cal": int(len(m)),
        "mc_maxc_raw": mc_maxc_raw,
        "mc_maxc_corr": mc_maxc_corr,
        "mc_gft90": mc_gft90,
        "gft90_passed": gft90_passed,
        "mc_selected": mc_selected,
    }


def gk_distance_km(mag):
    return 10.0 ** (0.1238 * mag + 0.983)


def gk_time_days(mag):
    if mag >= 6.5:
        return 10.0 ** (0.032 * mag + 2.7389)
    return 10.0 ** (0.5409 * mag - 0.547)


def decluster_m65_gk(df_m65):
    """
    Causal large-event-only Gardner-Knopoff (1974) variant on M >= 6.5 events (2014-2026).
    An event j is flagged as a GK aftershock if a strictly earlier M >= 6.5 event i with
    M_i >= M_j occurs within D(M_i) km and T(M_i) days.
    """
    df = df_m65.sort_values("epoch_s").reset_index(drop=True).copy()
    is_aftershock = np.zeros(len(df), dtype=bool)
    parent_id = [None] * len(df)
    for j in range(len(df)):
        tj = df.loc[j, "epoch_s"]
        latj = df.loc[j, "latitude"]
        lonj = df.loc[j, "longitude"]
        mj = df.loc[j, "mag_r"]
        for i in range(j):
            mi = df.loc[i, "mag_r"]
            if mi < mj - 1e-9:
                continue
            dt_days = (tj - df.loc[i, "epoch_s"]) / 86400.0
            if dt_days <= 0 or dt_days > gk_time_days(mi):
                continue
            dkm = float(haversine_km(latj, lonj, np.array([df.loc[i, "latitude"]]), np.array([df.loc[i, "longitude"]]))[0])
            if dkm <= gk_distance_km(mi):
                is_aftershock[j] = True
                parent_id[j] = df.loc[i, "id"]
                break
    df["is_gk_aftershock"] = is_aftershock
    df["gk_parent_id"] = parent_id
    return df


def median_pairwise_dist_km(lats, lons, max_sample=250, rng=None):
    n = len(lats)
    if n < 2:
        return np.nan
    if n > max_sample:
        idx = rng.choice(n, size=max_sample, replace=False)
        lats, lons = lats[idx], lons[idx]
        n = max_sample
    r = 6371.0088
    p = np.radians(lats)
    l = np.radians(lons)
    dp = p[:, None] - p[None, :]
    dl = l[:, None] - l[None, :]
    a = np.sin(dp / 2.0) ** 2 + np.cos(p[:, None]) * np.cos(p[None, :]) * np.sin(dl / 2.0) ** 2
    dmat = 2.0 * r * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    return float(np.median(dmat[np.triu_indices(n, k=1)]))


def extract_window_features(df_cat, lat0, lon0, t0_s, mc, radius_km, exclude_id=None, rng=None, include_clustering=True):
    """
    Retrospective epicenter-conditioned feature extraction on strictly pre-t0 windows:
    precursor [t0 - 30d, t0) vs. baseline [t0 - 365d, t0 - 30d).
    """
    t_pre_start = t0_s - PRE_WINDOW_DAYS * 86400.0
    t_7d_start = t0_s - 7.0 * 86400.0
    t_base_start = t0_s - BASE_WINDOW_DAYS * 86400.0

    mask_time = (df_cat["epoch_s"].values >= t_base_start) & (df_cat["epoch_s"].values < t0_s)
    sub = df_cat.iloc[np.where(mask_time)[0]]
    if exclude_id is not None and len(sub) > 0:
        sub = sub[sub["id"] != exclude_id]

    if len(sub) > 0:
        dists = haversine_km(lat0, lon0, sub["latitude"].values, sub["longitude"].values)
        keep = np.where(dists <= radius_km)[0]
        sub = sub.iloc[keep].copy()
        sub["dist_km"] = dists[keep]
    else:
        sub = sub.copy()
        sub["dist_km"] = np.array([], dtype=float)

    if len(sub) > 0:
        assert float(sub["epoch_s"].max()) < float(t0_s), "LEAKAGE DETECTED: event >= t0!"

    pre = sub[sub["epoch_s"] >= t_pre_start]
    pre_7d = sub[sub["epoch_s"] >= t_7d_start]
    base = sub[sub["epoch_s"] < t_pre_start]

    n_pre = int(len(pre))
    n_7d = int(len(pre_7d))
    n_base = int(len(base))

    # P1: Gutenberg-Richter b-value drop (exact discrete MLE on 0.1-rounded magnitudes >= mc)
    b_pre, _ = discrete_b_mle(pre["mag_r"].values, mc) if n_pre >= 10 else (np.nan, np.nan)
    b_pre_n5, _ = discrete_b_mle(pre["mag_r"].values, mc) if n_pre >= 5 else (np.nan, np.nan)
    b_base, _ = discrete_b_mle(base["mag_r"].values, mc) if n_base >= 20 else (np.nan, np.nan)
    b_drop = float(b_base - b_pre) if (np.isfinite(b_base) and np.isfinite(b_pre)) else np.nan
    b_drop_n5 = float(b_base - b_pre_n5) if (np.isfinite(b_base) and np.isfinite(b_pre_n5)) else np.nan

    # P2: Empirical count-rate ratio (30d vs 335d baseline with 0.5 Laplace pseudocount)
    rate_pre = n_pre / PRE_WINDOW_DAYS
    rate_7d = n_7d / 7.0
    rate_base = (n_base + 0.5) / (BASE_WINDOW_DAYS - PRE_WINDOW_DAYS)
    rate_ratio = float(rate_pre / rate_base)
    rate_ratio_7d = float(rate_7d / rate_base)
    expected_30d = rate_base * PRE_WINDOW_DAYS
    poisson_z = float((n_pre - expected_30d) / math.sqrt(max(expected_30d, 1e-6)))

    # P3: Epicentral migration toward eventual epicenter & inter-event compactness
    mean_dist_pre = float(pre["dist_km"].mean()) if n_pre >= 1 else np.nan
    mean_dist_base = float(base["dist_km"].mean()) if n_base >= 1 else np.nan
    migration_km = float(mean_dist_base - mean_dist_pre) if (np.isfinite(mean_dist_base) and np.isfinite(mean_dist_pre)) else np.nan

    if include_clustering:
        pair_pre = median_pairwise_dist_km(pre["latitude"].values, pre["longitude"].values, rng=rng) if n_pre >= 2 else np.nan
        pair_base = median_pairwise_dist_km(base["latitude"].values, base["longitude"].values, rng=rng) if n_base >= 2 else np.nan
        clustering_km = float(pair_base - pair_pre) if (np.isfinite(pair_base) and np.isfinite(pair_pre)) else np.nan
    else:
        clustering_km = np.nan

    return {
        "n_pre": n_pre,
        "n_7d": n_7d,
        "n_base": n_base,
        "b_pre": b_pre,
        "b_base": b_base,
        "b_drop": b_drop,
        "b_drop_n5": b_drop_n5,
        "neg_b_pre": -b_pre if np.isfinite(b_pre) else np.nan,
        "rate_ratio": rate_ratio,
        "rate_ratio_7d": rate_ratio_7d,
        "poisson_z": poisson_z,
        "mean_dist_pre": mean_dist_pre,
        "mean_dist_base": mean_dist_base,
        "migration_km": migration_km,
        "clustering_km": clustering_km,
    }


def fast_auroc(y, s):
    n1 = int(np.sum(y))
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    ranks = stats.rankdata(s)
    return float((np.sum(ranks[y == 1]) - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def exact_conditional_perm_p(triplet_groups):
    """
    EXACT conditional within-triplet permutation distribution via dynamic programming
    over doubled midranks (integers). Zero Monte Carlo error!
    Returns (p_exact_one_sided, expected_null_auroc).
    """
    y_all = np.concatenate([gy for gy, _, _ in triplet_groups])
    s_all = np.concatenate([gs for _, gs, _ in triplet_groups])
    n1 = int(np.sum(y_all))
    n0 = len(y_all) - n1
    # Doubled midranks are exact integers
    r2 = np.rint(2.0 * stats.rankdata(s_all)).astype(int)
    obs_sum = int(np.sum(r2[y_all == 1]))

    # DP over matched sets: dp[s] = exact probability mass for doubled rank-sum == s
    dp = {0: 1.0}
    pos = 0
    for gy, _, _ in triplet_groups:
        k = len(gy)
        vals = r2[pos:pos + k]
        pos += k
        w = 1.0 / k
        nxt = {}
        for prev_s, prob in dp.items():
            for v in vals:
                ns = prev_s + int(v)
                nxt[ns] = nxt.get(ns, 0.0) + prob * w
        dp = nxt

    p_one = sum(prob for s_val, prob in dp.items() if s_val >= obs_sum)
    exp_sum = sum(s_val * prob for s_val, prob in dp.items())
    exp_auroc = (exp_sum / 2.0 - n1 * (n1 + 1) / 2.0) / (n1 * n0)
    return float(min(max(p_one, 0.0), 1.0)), float(exp_auroc)


def bh_fdr(pvals):
    """Benjamini-Hochberg FDR q-values on unrounded p-values."""
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order]
    q = np.empty(m, dtype=float)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        val = min(prev, ranked[i] * m / (i + 1))
        q[order[i]] = val
        prev = val
    return q.tolist()


def evaluate_metric(df_eval, col, rng, do_bootstrap=True):
    sub = df_eval[np.isfinite(df_eval[col])].copy()
    valid_triplets = []
    n_complete_1_2 = 0
    n_partial_1_1 = 0
    for tid, grp in sub.groupby("triplet_id"):
        nc = int((grp["is_case"] == 1).sum())
        nk = int((grp["is_case"] == 0).sum())
        if nc == 1 and nk >= 1:
            valid_triplets.append(tid)
            if nk == 2:
                n_complete_1_2 += 1
            else:
                n_partial_1_1 += 1
    sub_matched = sub[sub["triplet_id"].isin(valid_triplets)].copy()

    y = sub_matched["is_case"].values.astype(int)
    s = sub_matched[col].values.astype(float)
    n_cases = int((y == 1).sum())
    n_ctrls = int((y == 0).sum())

    if n_cases < 3 or n_ctrls < 3 or len(np.unique(s)) < 2:
        return {"n_cases": n_cases, "n_controls": n_ctrls, "auroc": np.nan, "p_exact_one_sided": np.nan}

    auroc = float(roc_auc_score(y, s))
    auprc = float(average_precision_score(y, s))

    fprs, tprs, thresholds = roc_curve(y, s)
    low_idx = np.where(fprs <= 0.10 + 1e-12)[0]
    i10 = int(low_idx[-1]) if len(low_idx) > 0 else 0
    rec50_idx = np.where(tprs >= 0.50 - 1e-12)[0]
    i50 = int(rec50_idx[0]) if len(rec50_idx) > 0 else len(fprs) - 1

    triplet_groups = []
    region_to_triplets = {}
    for tid, grp in sub_matched.groupby("triplet_id", sort=False):
        gy = grp["is_case"].values.astype(int)
        gs = grp[col].values.astype(float)
        reg = grp["region"].iloc[0]
        triplet_groups.append((gy, gs, reg))
        region_to_triplets.setdefault(reg, []).append((gy, gs))

    p_exact_one, exp_null_auroc = exact_conditional_perm_p(triplet_groups)

    active_regs = list(region_to_triplets.keys())
    n_regs = len(active_regs)
    ci_trip = None
    ci_reg = None
    if do_bootstrap:
        n_trip = len(triplet_groups)
        boot_trip = np.empty(N_BOOT, dtype=float)
        for b in range(N_BOOT):
            idx = rng.integers(0, n_trip, size=n_trip)
            by = np.concatenate([triplet_groups[k][0] for k in idx])
            bs = np.concatenate([triplet_groups[k][1] for k in idx])
            boot_trip[b] = fast_auroc(by, bs)
        ci_trip = [round(float(np.percentile(boot_trip, 2.5)), 4), round(float(np.percentile(boot_trip, 97.5)), 4)]

        # Only compute region-clustered bootstrap when >= 3 active regions exist
        if n_regs >= 3:
            boot_reg = np.empty(N_BOOT, dtype=float)
            for b in range(N_BOOT):
                r_idx = rng.integers(0, n_regs, size=n_regs)
                by_l, bs_l = [], []
                for ri in r_idx:
                    for gy, gs in region_to_triplets[active_regs[ri]]:
                        by_l.append(gy)
                        bs_l.append(gs)
                boot_reg[b] = fast_auroc(np.concatenate(by_l), np.concatenate(bs_l))
            ci_reg = [round(float(np.percentile(boot_reg, 2.5)), 4), round(float(np.percentile(boot_reg, 97.5)), 4)]

    loro = {}
    for drop_reg in active_regs:
        loro_df = sub_matched[sub_matched["region"] != drop_reg]
        if (loro_df["is_case"] == 1).sum() >= 3:
            loro[drop_reg] = round(float(roc_auc_score(loro_df["is_case"], loro_df[col])), 4)

    return {
        "n_cases": n_cases,
        "n_controls": n_ctrls,
        "n_complete_1_2_sets": n_complete_1_2,
        "n_partial_1_1_sets": n_partial_1_1,
        "n_active_regions": n_regs,
        "median_case": round(float(np.median(s[y == 1])), 4),
        "median_control": round(float(np.median(s[y == 0])), 4),
        "auroc": round(auroc, 4),
        "expected_null_auroc": round(exp_null_auroc, 4),
        "auroc_ci95_triplet_boot": ci_trip,
        "auroc_ci95_region_boot": ci_reg,
        "auprc": round(auprc, 4),
        "auprc_baseline_prevalence": round(float(n_cases / (n_cases + n_ctrls)), 4),
        "p_exact_one_sided_raw": p_exact_one,
        "p_exact_one_sided": round(p_exact_one, 6),
        "low_fpr_10pct_point": {
            "recall": round(float(tprs[i10]), 4),
            "fpr": round(float(fprs[i10]), 4),
        },
        "fpr_at_50pct_recall": {
            "recall": round(float(tprs[i50]), 4),
            "fpr": round(float(fprs[i50]), 4),
        },
        "loro_auroc": loro,
        "loro_range": [min(loro.values()), max(loro.values())] if loro else None,
    }


def load_regional_catalogs():
    """Load all 7 regional catalogs, round magnitudes to 0.1, calibrate Mc strictly on 2014."""
    catalogs = {}
    region_stats = {}
    t_start_audit = pd.Timestamp("2015-01-01T00:00:00Z").timestamp()

    for rkey, rlabel in REGION_LABELS.items():
        path = DATA_DIR / f"usgs_{rkey}_2014_2026.csv.gz"
        df = pd.read_csv(path)
        df["epoch_s"] = (pd.to_datetime(df["time"], utc=True) - pd.Timestamp("1970-01-01", tz="UTC")) / pd.Timedelta("1s")
        df = df.dropna(subset=["epoch_s", "latitude", "longitude", "mag"]).sort_values("epoch_s").reset_index(drop=True)
        # Consistent 0.1-bin magnitude rounding BEFORE completeness and filtering
        df["mag_r"] = np.round(df["mag"].values, 1)

        # STRICTLY HISTORICAL Mc calibration on 2014-01-01..2014-12-31 (ZERO 2015-2026 look-ahead)
        df_cal = df[df["epoch_s"] < t_start_audit]
        mc_cal = estimate_mc_strict(df_cal["mag_r"].values)
        mc = mc_cal["mc_selected"]

        # Descriptive post-hoc stability check (never used for filtering)
        mc_audit_check = estimate_mc_strict(df[df["epoch_s"] >= t_start_audit]["mag_r"].values)["mc_selected"]

        df_mc = df[df["mag_r"] >= mc - 1e-9].reset_index(drop=True)
        df_m65_all = decluster_m65_gk(df[df["mag_r"] >= 6.5 - 1e-9].copy().reset_index(drop=True))
        df_m65_audit = df_m65_all[df_m65_all["epoch_s"] >= t_start_audit].copy().reset_index(drop=True)

        # Compute symmetric 365-day / 300-km prior M>=6.5 exposure flag for every 2015-2026 M>=6.5
        m65_lats = df_m65_all["latitude"].values
        m65_lons = df_m65_all["longitude"].values
        m65_times = df_m65_all["epoch_s"].values
        has_prior_365_300 = []
        for _, row in df_m65_audit.iterrows():
            d_near = haversine_km(row["latitude"], row["longitude"], m65_lats, m65_lons)
            dt_days = (row["epoch_s"] - m65_times) / 86400.0
            prior = np.any((d_near <= EXCLUSION_RADIUS_KM) & (dt_days > 0.0) & (dt_days <= 365.0))
            has_prior_365_300.append(bool(prior))
        df_m65_audit["has_prior_m65_365d_300km"] = has_prior_365_300

        catalogs[rkey] = {
            "df_mc": df_mc,
            "df_m65_all": df_m65_all,
            "df_m65_audit": df_m65_audit,
            "mc": mc,
        }
        n_gk = int((~df_m65_audit["is_gk_aftershock"]).sum())
        n_sym = int(((~df_m65_audit["is_gk_aftershock"]) & (~df_m65_audit["has_prior_m65_365d_300km"])).sum())
        region_stats[rkey] = {
            "label": rlabel,
            "total_events_raw": int(len(df)),
            "cal_2014_events": mc_cal["n_cal"],
            "mc_2014_maxc_raw": mc_cal["mc_maxc_raw"],
            "mc_2014_maxc_corr": mc_cal["mc_maxc_corr"],
            "mc_2014_gft90": mc_cal["mc_gft90"],
            "mc_2014_gft90_passed": mc_cal["gft90_passed"],
            "mc_selected_2014": mc,
            "mc_2015_2026_descriptive": mc_audit_check,
            "events_ge_mc_rounded": int(len(df_mc)),
            "raw_m65_2015_2026": int(len(df_m65_audit)),
            "gk_declustered_m65": n_gk,
            "symmetric_eligible_mainshocks": n_sym,
        }

    return catalogs, region_stats


def sample_matched_controls(catalogs, df_cases_by_region, seed):
    """
    Sample 2 matched controls per case at exact same (lat, lon) and Mc, enforcing
    the EXACT SAME historical eligibility rule as cases:
      - zero M >= 6.5 within 300 km during [-365d, 0)
      - zero M >= 6.5 within 300 km during [0, +30d] (non-mainshock control)
      - >= 90d separation between sibling controls
    """
    rng = np.random.default_rng(seed)
    t_start_audit = pd.Timestamp("2015-01-01T00:00:00Z").timestamp()
    t_end_ctrl = pd.Timestamp("2026-11-28T00:00:00Z").timestamp()
    ctrl_map = {}

    for rkey, df_ms in df_cases_by_region.items():
        df_m65_all = catalogs[rkey]["df_m65_all"]
        m65_lats = df_m65_all["latitude"].values
        m65_lons = df_m65_all["longitude"].values
        m65_times = df_m65_all["epoch_s"].values

        for _, row in df_ms.iterrows():
            tid = f"{rkey}_{row['id']}"
            lat0, lon0 = float(row["latitude"]), float(row["longitude"])
            d_near = haversine_km(lat0, lon0, m65_lats, m65_lons) if len(m65_lats) > 0 else np.array([])
            near_times = m65_times[d_near <= EXCLUSION_RADIUS_KM] if len(m65_lats) > 0 else np.array([])

            ctrl_times = []
            attempts = 0
            while len(ctrl_times) < 2 and attempts < 10000:
                attempts += 1
                tc = float(rng.uniform(t_start_audit, t_end_ctrl))
                ok = True
                for tm in near_times:
                    dt = (tc - tm) / 86400.0
                    # Exclude if M>=6.5 occurred in preceding 365d (dt in [0, 365]) or upcoming 30d (dt in [-30, 0])
                    if -30.0 <= dt <= 365.0:
                        ok = False
                        break
                if not ok:
                    continue
                if any(abs(tc - prev) < 90.0 * 86400.0 for prev in ctrl_times):
                    continue
                ctrl_times.append(tc)
            assert len(ctrl_times) == 2, f"Failed to sample 2 controls for {tid}"
            ctrl_map[tid] = ctrl_times
    return ctrl_map


def build_eval_table(catalogs, df_cases_by_region, ctrl_map, radius_km, seed=SEED, include_clustering=True):
    rng = np.random.default_rng(seed + 77)
    rows = []
    for rkey, df_ms in df_cases_by_region.items():
        df_mc = catalogs[rkey]["df_mc"]
        mc = catalogs[rkey]["mc"]
        for _, row in df_ms.iterrows():
            tid = f"{rkey}_{row['id']}"
            lat0, lon0, t0 = float(row["latitude"]), float(row["longitude"]), float(row["epoch_s"])
            fc = extract_window_features(df_mc, lat0, lon0, t0, mc, radius_km, exclude_id=row["id"], rng=rng, include_clustering=include_clustering)
            rows.append({
                "triplet_id": tid, "region": rkey, "event_id": row["id"], "time_utc": row["time"],
                "mag": float(row["mag_r"]), "depth_km": float(row["depth"]),
                "latitude": lat0, "longitude": lon0, "mc": mc, "is_case": 1, **fc
            })
            for ci, tc in enumerate(ctrl_map[tid]):
                fk = extract_window_features(df_mc, lat0, lon0, tc, mc, radius_km, exclude_id=None, rng=rng, include_clustering=include_clustering)
                rows.append({
                    "triplet_id": tid, "region": rkey, "event_id": f"{row['id']}_ctrl{ci+1}",
                    "time_utc": pd.to_datetime(tc, unit="s", utc=True).isoformat(),
                    "mag": np.nan, "depth_km": float(row["depth"]),
                    "latitude": lat0, "longitude": lon0, "mc": mc, "is_case": 0, **fk
                })
    return pd.DataFrame(rows)


def score_table(df_eval, seed=SEED, do_bootstrap=True, primary_only=False):
    rng = np.random.default_rng(seed + 999)
    primary_specs = [
        ("b_value_drop", "b_drop", "Gutenberg-Richter b-value drop (exact discrete MLE, N_pre>=10)"),
        ("foreshock_rate_ratio", "rate_ratio", "Empirical foreshock rate ratio (30d/335d)"),
        ("epicentral_migration", "migration_km", "Epicentral migration toward eventual epicenter (mean_dist_base - mean_dist_pre)"),
    ]
    primary_res = {}
    raw_pvals, keys = [], []
    for pk, col, desc in primary_specs:
        r = evaluate_metric(df_eval, col, rng, do_bootstrap=do_bootstrap)
        r["description"] = desc
        primary_res[pk] = r
        raw_pvals.append(r["p_exact_one_sided_raw"])
        keys.append(pk)

    qvals = bh_fdr(raw_pvals)
    for k, q in zip(keys, qvals):
        primary_res[k]["q_bh_fdr"] = round(float(q), 6)
        primary_res[k]["survives_fdr_05"] = bool(q < 0.05)

    if primary_only:
        return primary_res, {}

    diag_specs = [
        ("b_value_drop_n5", "b_drop_n5", "b-value drop with relaxed N_pre >= 5"),
        ("neg_b_pre", "neg_b_pre", "Raw low b-value (-b_pre, N_pre >= 10)"),
        ("rate_ratio_7d", "rate_ratio_7d", "7-day empirical foreshock rate ratio (7d/335d)"),
        ("poisson_z_30d", "poisson_z", "30-day Poisson foreshock rate Z-score"),
        ("interevent_clustering", "clustering_km", "Epicenter-disk inter-event clustering (median pairwise dist drop, N_pre>=2)"),
    ]
    diag_res = {}
    for dk, col, desc in diag_specs:
        r = evaluate_metric(df_eval, col, rng, do_bootstrap=do_bootstrap)
        r["description"] = desc
        diag_res[dk] = r

    return primary_res, diag_res


def main():
    print("Loading 7 USGS ComCat catalogs with strict 2014-only Mc calibration...")
    catalogs, region_stats = load_regional_catalogs()

    # Primary cases: GK declustered AND symmetric 365d/300km prior-M>=6.5 exclusion
    cases_primary = {}
    cases_gk_only = {}
    cases_undecl = {}
    for rkey in REGION_LABELS:
        df_a = catalogs[rkey]["df_m65_audit"]
        cases_primary[rkey] = df_a[(~df_a["is_gk_aftershock"]) & (~df_a["has_prior_m65_365d_300km"])].reset_index(drop=True)
        cases_gk_only[rkey] = df_a[~df_a["is_gk_aftershock"]].reset_index(drop=True)
        cases_undecl[rkey] = df_a.reset_index(drop=True)

    # Sample primary 1:2 matched controls ONCE and preserve them across radius/subgroup sensitivities!
    ctrl_primary = sample_matched_controls(catalogs, cases_primary, seed=SEED)
    print("Evaluating PRIMARY (R=150 km, symmetric 365d/300km + GK declustered)...")
    df_primary = build_eval_table(catalogs, cases_primary, ctrl_primary, radius_km=150.0, seed=SEED)
    prim_res, diag_res = score_table(df_primary, seed=SEED, do_bootstrap=True)

    # Exact b-value attrition counts on primary cases
    case_rows = df_primary[df_primary["is_case"] == 1]
    b_attrition = {
        "total_primary_mainshocks": int(len(case_rows)),
        "cases_n_pre_ge_10": int((case_rows["n_pre"] >= 10).sum()),
        "cases_n_pre_ge_10_and_n_base_ge_20": int(((case_rows["n_pre"] >= 10) & (case_rows["n_base"] >= 20)).sum()),
        "cases_with_finite_b_drop_and_matched_control": int(prim_res["b_value_drop"]["n_cases"]),
    }

    # 200-draw control-resampling robustness check (exact DP p-values on every draw!)
    print(f"Running {N_CONTROL_DRAWS}-draw control-resampling robustness check...")
    multi_draw = {k: {"aurocs": [], "p_exacts": [], "q_bhs": []} for k in ["b_value_drop", "foreshock_rate_ratio", "epicentral_migration"]}
    for d_i in range(N_CONTROL_DRAWS):
        cmap_i = sample_matched_controls(catalogs, cases_primary, seed=SEED + 10000 + d_i)
        df_i = build_eval_table(catalogs, cases_primary, cmap_i, radius_km=150.0, seed=SEED + d_i, include_clustering=False)
        p_i, _ = score_table(df_i, seed=SEED + d_i, do_bootstrap=False, primary_only=True)
        for k in multi_draw:
            multi_draw[k]["aurocs"].append(p_i[k]["auroc"])
            multi_draw[k]["p_exacts"].append(p_i[k]["p_exact_one_sided_raw"])
            multi_draw[k]["q_bhs"].append(p_i[k]["q_bh_fdr"])

    multi_draw_summary = {}
    for k, vals in multi_draw.items():
        aucs = np.array(vals["aurocs"])
        ps = np.array(vals["p_exacts"])
        qs = np.array(vals["q_bhs"])
        multi_draw_summary[k] = {
            "n_draws": N_CONTROL_DRAWS,
            "auroc_median": round(float(np.median(aucs)), 4),
            "auroc_p025_p975": [round(float(np.percentile(aucs, 2.5)), 4), round(float(np.percentile(aucs, 97.5)), 4)],
            "p_exact_median": round(float(np.median(ps)), 6),
            "q_bh_median": round(float(np.median(qs)), 6),
            "frac_draws_q_lt_05": round(float(np.mean(qs < 0.05)), 4),
        }

    # Sensitivities (preserving ctrl_primary wherever cases are identical!)
    print("Running sensitivities (fixed controls for R=100, R=250, Shallow, Dense CA/NV+AK)...")
    df_r100 = build_eval_table(catalogs, cases_primary, ctrl_primary, radius_km=100.0, seed=SEED)
    p_r100, _ = score_table(df_r100, seed=SEED, do_bootstrap=True)

    df_r250 = build_eval_table(catalogs, cases_primary, ctrl_primary, radius_km=250.0, seed=SEED)
    p_r250, _ = score_table(df_r250, seed=SEED, do_bootstrap=True)

    df_shallow = df_primary[df_primary["depth_km"] <= 70.0].copy()
    p_shallow, _ = score_table(df_shallow, seed=SEED, do_bootstrap=True)

    df_dense = df_primary[df_primary["region"].isin(["california_nevada", "alaska"])].copy()
    p_dense, _ = score_table(df_dense, seed=SEED, do_bootstrap=True)

    # GK-only (without symmetric 365d/300km case filter) and Undeclustered sensitivities
    ctrl_gk = sample_matched_controls(catalogs, cases_gk_only, seed=SEED + 1)
    # Preserve exact primary controls for the overlapping symmetric cases!
    for tid, times in ctrl_primary.items():
        if tid in ctrl_gk:
            ctrl_gk[tid] = times
    df_gk_only = build_eval_table(catalogs, cases_gk_only, ctrl_gk, radius_km=150.0, seed=SEED)
    p_gk_only, _ = score_table(df_gk_only, seed=SEED, do_bootstrap=True)

    ctrl_undecl = sample_matched_controls(catalogs, cases_undecl, seed=SEED + 2)
    for tid, times in ctrl_gk.items():
        if tid in ctrl_undecl:
            ctrl_undecl[tid] = times
    df_undecl = build_eval_table(catalogs, cases_undecl, ctrl_undecl, radius_km=150.0, seed=SEED)
    p_undecl, _ = score_table(df_undecl, seed=SEED, do_bootstrap=True)

    output = {
        "protocol_version": "v2_symmetric_strict_2014_mc_exact_dp",
        "config": {
            "radius_km": PRIMARY_RADIUS_KM,
            "exclusion_radius_km": EXCLUSION_RADIUS_KM,
            "pre_window_days": PRE_WINDOW_DAYS,
            "base_window_days": BASE_WINDOW_DAYS,
            "mc_calibration_period": "2014-01-01 to 2014-12-31 (strictly historical)",
            "audit_period": "2015-01-01 to 2026-12-28",
            "magnitude_rounding": "0.1 before completeness & filtering",
            "b_estimator": "exact discrete geometric MLE (Utsu 1966; Tinti & Gasperini 2024)",
            "permutation_method": "exact conditional DP over doubled midranks",
            "seed": SEED,
            "n_boot": N_BOOT,
            "n_control_draws": N_CONTROL_DRAWS,
        },
        "summary_counts": {
            "raw_events_2014_2026": int(sum(v["total_events_raw"] for v in region_stats.values())),
            "events_ge_mc_rounded": int(sum(v["events_ge_mc_rounded"] for v in region_stats.values())),
            "raw_m65_2015_2026": int(sum(v["raw_m65_2015_2026"] for v in region_stats.values())),
            "gk_declustered_m65": int(sum(v["gk_declustered_m65"] for v in region_stats.values())),
            "primary_symmetric_mainshocks": int((df_primary["is_case"] == 1).sum()),
            "primary_matched_controls": int((df_primary["is_case"] == 0).sum()),
        },
        "b_value_attrition": b_attrition,
        "regions": region_stats,
        "primary_precursors": prim_res,
        "diagnostic_metrics": diag_res,
        "multi_draw_control_robustness": multi_draw_summary,
        "sensitivities": {
            "radius_100km": {"n_cases": int((df_r100["is_case"] == 1).sum()), "n_controls": int((df_r100["is_case"] == 0).sum()), "primary_precursors": p_r100},
            "radius_250km": {"n_cases": int((df_r250["is_case"] == 1).sum()), "n_controls": int((df_r250["is_case"] == 0).sum()), "primary_precursors": p_r250},
            "shallow_le_70km": {"n_cases": int((df_shallow["is_case"] == 1).sum()), "n_controls": int((df_shallow["is_case"] == 0).sum()), "primary_precursors": p_shallow},
            "dense_local_catalogs_ca_ak": {"n_cases": int((df_dense["is_case"] == 1).sum()), "n_controls": int((df_dense["is_case"] == 0).sum()), "primary_precursors": p_dense},
            "gk_declustered_asymmetric_62": {"n_cases": int((df_gk_only["is_case"] == 1).sum()), "n_controls": int((df_gk_only["is_case"] == 0).sum()), "primary_precursors": p_gk_only},
            "undeclustered_all_m65": {"n_cases": int((df_undecl["is_case"] == 1).sum()), "n_controls": int((df_undecl["is_case"] == 0).sum()), "primary_precursors": p_undecl},
        },
    }

    out_json = RESULTS_DIR / "audit_results.json"
    with open(out_json, "w") as f:
        json.dump(output, f, indent=2)
    df_primary.to_csv(RESULTS_DIR / "matched_windows_table.csv", index=False)

    print("\n=== V2 PRIMARY AUDIT SUMMARY (SYMMETRIC + STRICT 2014 Mc + EXACT DP) ===")
    sc = output["summary_counts"]
    print(f"Raw M>=6.5: {sc['raw_m65_2015_2026']} -> GK declustered: {sc['gk_declustered_m65']} -> Symmetric primary: {sc['primary_symmetric_mainshocks']} (1:2 controls: {sc['primary_matched_controls']})")
    print("\nPrimary Precursors (single seeded draw):")
    for pk, pv in prim_res.items():
        print(f"  {pk:22s}: N={pv['n_cases']}/{pv['n_controls']} | AUROC={pv['auroc']:.4f} | tripCI={pv['auroc_ci95_triplet_boot']} | regCI={pv['auroc_ci95_region_boot']} | p_exact={pv['p_exact_one_sided']:.6f} | q_BH={pv['q_bh_fdr']:.6f} | PASS={pv['survives_fdr_05']}")
    print(f"\n{N_CONTROL_DRAWS}-Draw Control Robustness:")
    for pk, mv in multi_draw_summary.items():
        print(f"  {pk:22s}: med_AUROC={mv['auroc_median']:.4f} (2.5-97.5% {mv['auroc_p025_p975']}) | med_p={mv['p_exact_median']:.6f} | med_q={mv['q_bh_median']:.6f} | frac(q<0.05)={mv['frac_draws_q_lt_05']*100:.1f}%")
    print("\nDense CA/NV+AK sensitivity:")
    for pk, pv in p_dense.items():
        print(f"  {pk:22s}: N={pv['n_cases']}/{pv['n_controls']} | AUROC={pv['auroc']:.4f} | p_exact={pv['p_exact_one_sided']:.6f}")


if __name__ == "__main__":
    main()
