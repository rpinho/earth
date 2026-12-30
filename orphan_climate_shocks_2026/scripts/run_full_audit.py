#!/usr/bin/env python3
"""
Final v4 reproducible audit: Northern Hemisphere Tree-Ring Chronologies
(NTREND2015, Schneider 2015 Pure MXD, Guillet 2017, Buntgen 2021, PAGES 2k SH)
vs. eVolv2k v4 (Sigl & Toohey 2024).

All statistical, methodological, provenance, figure, and reporting items
verified against dual cross-lab adversarial referee reviews.
"""
import os, glob, re, json
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = f"{BASE}/raw_sources"
RES = f"{BASE}/results"
FIG = f"{BASE}/figures"
os.makedirs(RES, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

YR_MIN, YR_MAX = 750, 1898
FULL_YEARS = pd.Index(range(YR_MIN, YR_MAX + 1), name="year")

# ---------------------------------------------------------------------
# 1. Strict Data Loaders
# ---------------------------------------------------------------------
def load_evolv2k():
    rows, skipped = [], 0
    with open(f"{RAW}/evolv2k_v4_pangaea.tab", encoding="latin-1") as f:
        in_data, header = False, None
        for line in f:
            if line.strip().startswith("*/"):
                in_data = True
                continue
            if not in_data or not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            if header is None:
                header = parts
                continue
            if len(parts) < 11:
                skipped += 1
                continue
            rows.append({
                "year": int(float(parts[0])),
                "year_iso": int(float(parts[1])),
                "lat": float(parts[4]) if parts[4].strip() else np.nan,
                "so4_greenland": float(parts[5]) if parts[5].strip() else 0.0,
                "so4_antarctica": float(parts[6]) if parts[6].strip() else 0.0,
                "vssi_tgs": float(parts[7]) if parts[7].strip() else 0.0,
                "vssi_sd": float(parts[8]) if parts[8].strip() else np.nan,
                "location": parts[10].strip(),
            })
    assert skipped == 0, f"Unexpected skipped rows in eVolv2k: {skipped}"
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)

def load_ntrend():
    meta_rows = []
    with open(f"{RAW}/ntrend/ntrend2015-RecordsUsed_Metadata.txt", encoding="latin-1") as f:
        header = None
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            if header is None:
                header = parts
                continue
            if len(parts) >= 10:
                meta_rows.append(dict(zip(header, parts)))
    meta = pd.DataFrame(meta_rows)

    with open(f"{RAW}/ntrend/ntrend2015tr-noaa.txt", encoding="latin-1") as f:
        lines = [l for l in f if not l.startswith("#") and l.strip()]
    cols = lines[0].rstrip("\n").split("\t")
    data = []
    for l in lines[1:]:
        parts = l.rstrip("\n").split("\t")
        if len(parts) < len(cols):
            parts += [""] * (len(cols) - len(parts))
        data.append([float(p) if p.strip() != "" else np.nan for p in parts[:len(cols)]])
    df = pd.DataFrame(data, columns=cols)
    df["age_CE"] = df["age_CE"].astype(int)
    df = df.set_index("age_CE").sort_index()
    df = df.reindex(range(df.index.min(), df.index.max() + 1))

    with open(f"{RAW}/ntrend/ntrend2015-noaa.txt", encoding="latin-1") as f:
        nlines = [l for l in f if not l.startswith("#") and l.strip()]
    ncols = nlines[0].strip().split("\t")
    nrows = []
    for l in nlines[1:]:
        p = l.rstrip("\n").split("\t")
        if len(p) < len(ncols):
            p += [""] * (len(ncols) - len(p))
        nrows.append([float(x) if x.strip() != "" else np.nan for x in p[:len(ncols)]])
    nh = pd.DataFrame(nrows, columns=ncols)
    nh[ncols[0]] = nh[ncols[0]].astype(int)
    nh = nh.set_index(ncols[0]).sort_index()
    nh = nh.reindex(range(nh.index.min(), nh.index.max() + 1))
    return df, meta, nh

def load_schneider():
    with open(f"{RAW}/schneider2015mxd.txt", encoding="latin-1") as f:
        lines = [l for l in f if not l.startswith("#") and l.strip()]
    cols = lines[0].strip().split()
    rows = []
    for l in lines[1:]:
        parts = l.strip().split()
        if len(parts) == len(cols):
            rows.append([np.nan if float(p) <= -999 else float(p) for p in parts])
    df = pd.DataFrame(rows, columns=cols)
    df["age_AD"] = df["age_AD"].astype(int)
    df = df.set_index("age_AD").sort_index()
    return df.reindex(range(df.index.min(), df.index.max() + 1))

def load_buentgen():
    with open(f"{RAW}/buentgen2021recon.txt", encoding="latin-1") as f:
        lines = [l for l in f if not l.startswith("#") and l.strip()]
    cols = lines[0].rstrip("\n").split("\t")
    rows = []
    for l in lines[1:]:
        parts = l.rstrip("\n").split("\t")
        if len(parts) < len(cols):
            parts += [""] * (len(cols) - len(parts))
        rows.append([float(p) if p.strip() != "" else np.nan for p in parts[:len(cols)]])
    df = pd.DataFrame(rows, columns=cols)
    df["YearCE"] = df["YearCE"].astype(int)
    df = df.set_index("YearCE").sort_index()
    return df.reindex(range(df.index.min(), df.index.max() + 1))

def load_guillet():
    with open(f"{RAW}/guillet2017nhtemp.txt", encoding="latin-1") as f:
        glines = [l for l in f if not l.startswith("#") and l.strip()]
    gstart = 0
    for i, l in enumerate(glines):
        if l.strip().lower().startswith("age") or l.strip().lower().startswith("year"):
            gstart = i
            break
    gcols = glines[gstart].strip().split()
    grows = []
    for l in glines[gstart + 1:]:
        p = l.strip().split()
        if len(p) >= len(gcols):
            try:
                grows.append([float(x) if x != "NA" else np.nan for x in p[:len(gcols)]])
            except ValueError:
                pass
    gdf = pd.DataFrame(grows, columns=gcols)
    gdf[gcols[0]] = gdf[gcols[0]].astype(int)
    gdf = gdf.set_index(gcols[0]).sort_index()
    return gdf.reindex(range(gdf.index.min(), gdf.index.max() + 1))

def load_pages2k_sh():
    sh = {}
    for p in sorted(glob.glob(f"{RAW}/pages2k_sh/*.txt")):
        bn = os.path.basename(p).replace(".txt", "")
        if bn == "Aus-BuckleysChance.Buckley.1997":
            continue
        with open(p, encoding="latin-1") as f:
            txt = f.read()
        if not re.search(r"Archive:\s*tree", txt):
            continue
        lines = [l for l in txt.splitlines() if not l.startswith("#") and l.strip()]
        hdr_idx = 0
        for idx, l in enumerate(lines):
            if re.match(r"^[\-\d]", l.strip()):
                hdr_idx = max(0, idx - 1)
                break
        rows = []
        for l in lines[hdr_idx + 1:]:
            parts = l.strip().split()
            if len(parts) >= 2:
                try:
                    y = int(round(float(parts[0])))
                    v = float(parts[1])
                    if v > -900:
                        rows.append((y, v))
                except ValueError:
                    pass
        if rows:
            s = pd.Series(dict(rows)).sort_index()
            s = s.reindex(range(s.index.min(), s.index.max() + 1))
            sh[bn] = s
    return sh

# ---------------------------------------------------------------------
# 2. High-Pass Filter & Covariance-Adjusted Regional Aggregation
# ---------------------------------------------------------------------
def highpass_residuals(series, method="M1", eval_years=FULL_YEARS):
    idx = series.index.values
    assert np.all(np.diff(idx) == 1), "Index must be consecutive calendar years"
    vals = series.values.astype(float)
    n = len(vals)
    hp = np.full(n, np.nan)
    for i in range(n):
        if np.isnan(vals[i]):
            continue
        if method == "M1":
            left = vals[max(0, i - 10):max(0, i - 1)]
            right = vals[min(n, i + 2):min(n, i + 11)]
            l_ok, r_ok = left[~np.isnan(left)], right[~np.isnan(right)]
            if len(l_ok) >= 4 and len(r_ok) >= 4:
                hp[i] = vals[i] - np.median(np.concatenate([l_ok, r_ok]))
        elif method == "M2":
            bg = vals[max(0, i - 10):i]
            bg = bg[~np.isnan(bg)]
            if len(bg) >= 6:
                hp[i] = vals[i] - np.mean(bg)
        elif method == "M3":
            left = vals[max(0, i - 15):max(0, i - 2)]
            right = vals[min(n, i + 3):min(n, i + 16)]
            l_ok, r_ok = left[~np.isnan(left)], right[~np.isnan(right)]
            if len(l_ok) >= 5 and len(r_ok) >= 5:
                hp[i] = vals[i] - np.median(np.concatenate([l_ok, r_ok]))
    return pd.Series(hp, index=series.index).reindex(eval_years)

def highpass_shock_z(series, method="M1", eval_years=FULL_YEARS):
    hp_s = highpass_residuals(series, method, eval_years)
    sd = hp_s.std(ddof=1)
    if sd == 0 or np.isnan(sd):
        return pd.Series(np.nan, index=eval_years)
    return hp_s / sd

NTREND_5REG = {
    "WNA": ["GOA", "ICE", "FIRT", "IDA", "THE", "COP", "WRAx", "IBC", "YUN", "YUS", "NTR"],
    "ENA": ["QUEw", "QUEx", "NQU", "LAB"],
    "EUR": ["Efmean", "SFIN", "JAEM", "KOL", "FORF", "TAA", "ALPS", "TAT", "TYR", "SCOT", "PYR", "MOG"],
    "WSIB": ["YAM", "POLx", "MANx", "TAY"],
    "EASIA": ["ALT", "OZN", "KYR", "NJAP", "YAK"],
}
NTREND_6REG = {
    "WNA": NTREND_5REG["WNA"],
    "ENA": NTREND_5REG["ENA"],
    "EUR_N": ["Efmean", "SFIN", "JAEM", "KOL", "FORF", "TAA"],
    "EUR_SC": ["ALPS", "TAT", "TYR", "SCOT", "PYR", "MOG"],
    "WSIB": NTREND_5REG["WSIB"],
    "EASIA": NTREND_5REG["EASIA"],
}
SCH_5REG = {
    "WNA": ["AlaMXD", "AthMXD", "CamMXD"],
    "ENA": ["QueMXD"],
    "EUR_ALP": ["LauMXD", "LoeMXD", "PyrMXD", "TyrMXD"],
    "EUR_FEN": ["JaeMXD", "NscMXD", "TorMXD"],
    "SIB_ASIA": ["PolMXD", "ManMXD", "AltMXD", "ZhaMXD"],
}

def compute_zcov_from_mask(rz, non_volc_mask):
    """Computes covariance-adjusted Z_cov given a boolean non-volcanic mask over rz.index."""
    corr_nv = rz.loc[non_volc_mask].corr().fillna(0.0)
    c_arr = corr_nv.to_numpy(copy=True)
    np.fill_diagonal(c_arr, 1.0)
    corr_nv = pd.DataFrame(c_arr, index=corr_nv.index, columns=corr_nv.columns)

    mat = rz.to_numpy(dtype=float)
    ok = ~np.isnan(mat)
    avail = np.sum(ok, axis=1)
    ok_f = ok.astype(float)
    denom = np.sqrt(np.maximum(np.sum((ok_f @ c_arr) * ok_f, axis=1), 1e-12))
    sums = np.sum(np.where(ok, mat, 0.0), axis=1)
    zc = np.where(avail >= 3, sums / denom, np.nan)
    return pd.Series(zc, index=rz.index), corr_nv

def build_regional(df, reg_map, ev_years, method="M1", eval_years=FULL_YEARS):
    sz = pd.DataFrame({c: highpass_shock_z(df[c], method, eval_years) for c in df.columns}, index=eval_years)
    rz, r_counts = {}, {}
    for r, cols in reg_map.items():
        vc = [c for c in cols if c in sz.columns]
        rm = sz[vc].mean(axis=1, skipna=True)
        rz[r] = (rm - rm.mean()) / rm.std(ddof=1)
        r_counts[r] = sz[vc].notna().sum(axis=1)
    rz = pd.DataFrame(rz, index=eval_years)
    r_counts = pd.DataFrame(r_counts, index=eval_years)
    avail = rz.notna().sum(axis=1)
    stouf = rz.sum(axis=1) / np.sqrt(avail.clip(lower=1))
    stouf[avail < 3] = np.nan
    non_volc = np.array([not np.any((ev_years >= y - 3) & (ev_years <= y + 2)) for y in eval_years])
    z_cov, corr_nv = compute_zcov_from_mask(rz, non_volc)
    return rz, sz, r_counts, stouf, z_cov, avail, corr_nv

# ---------------------------------------------------------------------
# 3. Heteroscedastic & Homoscedastic Multivariate VAR(1) Null
# ---------------------------------------------------------------------
def run_var1_fwer(reg_z, r_counts, corr_nv, ev_all, n_perm=20000, seed=2026):
    rng = np.random.default_rng(seed)
    yrs = FULL_YEARS.values
    mat = reg_z.loc[FULL_YEARS].values
    cnt_mat = r_counts.loc[FULL_YEARS].values
    T, R = mat.shape
    mask_nan = np.isnan(mat)
    avail = np.sum(~mask_nan, axis=1)
    eligible = avail >= 3

    C = corr_nv.values.copy()
    denoms = np.ones(T)
    for t in range(T):
        if eligible[t]:
            ok = ~mask_nan[t]
            denoms[t] = np.sqrt(np.sum(C[np.ix_(ok, ok)]))

    is_volc_m3p2 = np.array([np.any((ev_all >= y - 3) & (ev_all <= y + 2)) for y in yrs])
    orph_m3p2 = (~is_volc_m3p2) & eligible
    nv_mask = ~is_volc_m3p2

    phi = np.zeros(R)
    for j in range(R):
        x0, x1 = mat[:-1, j], mat[1:, j]
        ok_pair = nv_mask[:-1] & nv_mask[1:] & (~np.isnan(x0)) & (~np.isnan(x1))
        if np.sum(ok_pair) >= 20:
            r1 = np.corrcoef(x0[ok_pair], x1[ok_pair])[0, 1]
            phi[j] = float(np.clip(r1 if np.isfinite(r1) else 0.0, -0.5, 0.8))

    scale_mat = np.ones((T, R))
    for j in range(R):
        nv_valid = nv_mask & (~mask_nan[:, j])
        global_nv_sd = float(np.std(mat[nv_valid, j], ddof=1)) if np.sum(nv_valid) >= 20 else 1.0
        bins = np.minimum(cnt_mat[:, j], 3)
        for b in (1, 2, 3):
            b_nv = nv_valid & (bins == b)
            if np.sum(b_nv) >= 30 and global_nv_sd > 0:
                sd_b = float(np.std(mat[b_nv, j], ddof=1))
                scale_mat[bins == b, j] = sd_b / global_nv_sd

    Sigma_eps = C * (1.0 - np.outer(phi, phi))
    eigvals, eigvecs = np.linalg.eigh(Sigma_eps)
    eigvals = np.maximum(eigvals, 1e-6)
    L_chol = np.linalg.cholesky(eigvecs @ np.diag(eigvals) @ eigvecs.T)
    L_init = np.linalg.cholesky(C)

    het_all = np.empty(n_perm)
    het_orph = np.empty(n_perm)
    hom_all = np.empty(n_perm)
    hom_orph = np.empty(n_perm)

    for p in range(n_perm):
        eps = rng.standard_normal((T, R)) @ L_chol.T
        X = np.empty((T, R))
        X[0] = rng.standard_normal(R) @ L_init.T
        for t in range(1, T):
            X[t] = phi * X[t - 1] + eps[t]
        X_hom = np.where(mask_nan, 0.0, X)
        X_het = np.where(mask_nan, 0.0, X * scale_mat)

        z_hom = np.sum(X_hom, axis=1) / denoms
        z_hom[~eligible] = 0.0
        hom_all[p] = np.min(z_hom)
        hom_orph[p] = np.min(z_hom[orph_m3p2])

        z_het = np.sum(X_het, axis=1) / denoms
        z_het[~eligible] = 0.0
        het_all[p] = np.min(z_het)
        het_orph[p] = np.min(z_het[orph_m3p2])

    return {
        "phi_nv": [round(float(x), 3) for x in phi],
        "hom_all": hom_all, "hom_orph": hom_orph,
        "het_all": het_all, "het_orph": het_orph,
        "eligible": eligible, "is_volc_m3p2": is_volc_m3p2,
    }

def p_se(null_arr, obs_val):
    p = float(np.mean(null_arr <= obs_val))
    se = float(np.sqrt(p * (1.0 - p) / len(null_arr)))
    return round(p, 4), round(se, 4)

# ---------------------------------------------------------------------
# 4. Run Full Pipeline
# ---------------------------------------------------------------------
evolv = load_evolv2k()
ev_all = evolv["year"].values
ev_ge3 = evolv[evolv["vssi_tgs"] >= 3.0]["year"].values

ntrend_df, ntrend_meta, ntrend_nh = load_ntrend()
sch_df = load_schneider()
buent_df = load_buentgen()
guillet_df = load_guillet()
sh_dict = load_pages2k_sh()

# Compute dynamic first-difference correlations for crosswalk pairs
def fd_corr(s1, s2):
    df_p = pd.concat([s1.reindex(FULL_YEARS).diff(), s2.reindex(FULL_YEARS).diff()], axis=1).dropna()
    return round(float(df_p.iloc[:, 0].corr(df_p.iloc[:, 1])), 3)

NTREND_SCHNEIDER_OVERLAP = [
    {"ntrend": "ALPS", "schneider": "LoeMXD", "first_diff_r": fd_corr(ntrend_df["ALPS"], sch_df["LoeMXD"]), "relation": "shared MXD site (Western Alps / Lotschental)"},
    {"ntrend": "TYR", "schneider": "TyrMXD", "first_diff_r": fd_corr(ntrend_df["TYR"], sch_df["TyrMXD"]), "relation": "shared Schneider 2015 MXD chronology (Tyrol)"},
    {"ntrend": "PYR", "schneider": "PyrMXD", "first_diff_r": fd_corr(ntrend_df["PYR"], sch_df["PyrMXD"]), "relation": "shared MXD site (Pyrenees)"},
    {"ntrend": "JAEM", "schneider": "JaeMXD", "first_diff_r": fd_corr(ntrend_df["JAEM"], sch_df["JaeMXD"]), "relation": "shared MXD site (Jamtland)"},
    {"ntrend": "Efmean", "schneider": "NscMXD", "first_diff_r": fd_corr(ntrend_df["Efmean"], sch_df["NscMXD"]), "relation": "overlapping Northern Fennoscandia MXD (also TorMXD)"},
    {"ntrend": "POLx", "schneider": "PolMXD", "first_diff_r": fd_corr(ntrend_df["POLx"], sch_df["PolMXD"]), "relation": "shared Schneider 2015 MXD chronology (Polar Urals)"},
    {"ntrend": "MANx", "schneider": "ManMXD", "first_diff_r": fd_corr(ntrend_df["MANx"], sch_df["ManMXD"]), "relation": "shared/closely related Mangazeja MXD chronology"},
    {"ntrend": "ALT", "schneider": "AltMXD", "first_diff_r": fd_corr(ntrend_df["ALT"], sch_df["AltMXD"]), "relation": "shared Schneider 2015 MXD chronology (Altai)"},
    {"ntrend": "QUEx", "schneider": "QueMXD", "first_diff_r": fd_corr(ntrend_df["QUEx"], sch_df["QueMXD"]), "relation": "shared Schneider 2015 MXD chronology (Quebec)"},
    {"ntrend": "FIRT", "schneider": "AlaMXD", "first_diff_r": fd_corr(ntrend_df["FIRT"], sch_df["AlaMXD"]), "relation": "probable shared measurements / geographic pair (Alaska/Firth)"},
    {"ntrend": "ICE", "schneider": "AthMXD", "first_diff_r": fd_corr(ntrend_df["ICE"], sch_df["AthMXD"]), "relation": "probable shared MXD component / geographic pair (Icefields/Athabasca)"},
]

nt_rz, nt_sz, nt_cnt, nt_stouf, nt_zcov, nt_avail, nt_corr = build_regional(ntrend_df, NTREND_5REG, ev_all, "M1")
nt6_rz, _, nt6_cnt, nt6_stouf, nt6_zcov, _, nt6_corr = build_regional(ntrend_df, NTREND_6REG, ev_all, "M1")
nt_m2_rz, _, nt_m2_cnt, nt_m2_stouf, nt_m2_zcov, _, nt_m2_corr = build_regional(ntrend_df, NTREND_5REG, ev_all, "M2")
nt_m3_rz, _, nt_m3_cnt, nt_m3_stouf, nt_m3_zcov, _, nt_m3_corr = build_regional(ntrend_df, NTREND_5REG, ev_all, "M3")
sch_rz, sch_sz, sch_cnt, sch_stouf, sch_zcov, sch_avail, sch_corr = build_regional(sch_df, SCH_5REG, ev_all, "M1")

raw_sites = [c for cols in NTREND_5REG.values() for c in cols]
meta_map = dict(zip(ntrend_meta["dataID"], ntrend_meta["parameterUsed"]))
meta_map["MANx"] = "MXD"
meta_map["Efmean"] = "MXD"
mxd_sites = [c for c in raw_sites if meta_map.get(c, "") == "MXD"]

print("Running 20,000-draw heteroscedastic & homoscedastic VAR(1) nulls across all 5 specifications...")
specs = {
    "NTREND_M1_5reg": (nt_rz, nt_cnt, nt_corr, nt_zcov, 2026),
    "NTREND_M2_5reg": (nt_m2_rz, nt_m2_cnt, nt_m2_corr, nt_m2_zcov, 2028),
    "NTREND_M3_5reg": (nt_m3_rz, nt_m3_cnt, nt_m3_corr, nt_m3_zcov, 2029),
    "NTREND_M1_6reg": (nt6_rz, nt6_cnt, nt6_corr, nt6_zcov, 2030),
    "Schneider_M1_5reg": (sch_rz, sch_cnt, sch_corr, sch_zcov, 2027),
}
spec_results = {}
null_cache = {}
for name, (rz, cnt, corr, zc, sd) in specs.items():
    res_n = run_var1_fwer(rz, cnt, corr, ev_all, n_perm=20000, seed=sd)
    null_cache[name] = res_n
    z1699 = float(zc.loc[1699])
    rank1699 = int((zc.dropna() < z1699).sum()) + 1
    # Verify strongest narrow-window orphan in this specification
    orph_series = zc[~res_n["is_volc_m3p2"]].dropna()
    top_orph_yr = int(orph_series.idxmin())
    top_orph_z = float(orph_series.min())
    pa_hom, sea_hom = p_se(res_n["hom_all"], z1699)
    po_hom, seo_hom = p_se(res_n["hom_orph"], z1699)
    pa_het, sea_het = p_se(res_n["het_all"], z1699)
    po_het, seo_het = p_se(res_n["het_orph"], z1699)
    min_orph_het_p, _ = p_se(res_n["het_orph"], top_orph_z)
    spec_results[name] = {
        "z_cov_1699": round(z1699, 3),
        "rank_1699": rank1699,
        "top_orphan_year": top_orph_yr,
        "top_orphan_z_cov": round(top_orph_z, 3),
        "min_orphan_het_p": min_orph_het_p,
        "hom_p_all": pa_hom, "hom_se_all": sea_hom, "hom_p_orph": po_hom, "hom_se_orph": seo_hom,
        "het_p_all": pa_het, "het_se_all": sea_het, "het_p_orph": po_het, "het_se_orph": seo_het,
        "phi_nv": res_n["phi_nv"],
    }

nt_null = null_cache["NTREND_M1_5reg"]
sch_null = null_cache["Schneider_M1_5reg"]

# ---------------------------------------------------------------------
# 5. Event-Excluded Pre-1693 Baseline (1680-1692 CE)
# ---------------------------------------------------------------------
pre_yrs = list(range(1680, 1693))
nh_base_mean = float(ntrend_nh.loc[pre_yrs].iloc[:, 0].mean())
mxd_hp_sd = {c: float(highpass_residuals(ntrend_df[c], "M1", FULL_YEARS).std(ddof=1)) for c in mxd_sites}

pre_rows = []
for y in range(1693, 1703):
    raw_diffs, sd_diffs = [], []
    for c in mxd_sites:
        base = ntrend_df.loc[pre_yrs, c].dropna()
        val = ntrend_df.loc[y, c]
        if len(base) >= 8 and pd.notna(val) and mxd_hp_sd[c] > 0:
            d = float(val - base.mean())
            raw_diffs.append(d)
            sd_diffs.append(d / mxd_hp_sd[c])
    nh_c = float(ntrend_nh.loc[y].iloc[0])
    pre_rows.append({
        "year": y,
        "ntrend_nh_c": round(nh_c, 3),
        "ntrend_nh_vs_1680_1692_c": round(nh_c - nh_base_mean, 3),
        "mxd_neg": int(np.sum(np.array(sd_diffs) < 0)),
        "mxd_tot": len(sd_diffs),
        "mxd_median_raw_diff": round(float(np.median(raw_diffs)), 3),
        "mxd_median_sd_norm": round(float(np.median(sd_diffs)), 3),
    })
pre_df = pd.DataFrame(pre_rows)
pre_df.to_csv(f"{RES}/pre1693_baseline_1693_1702.csv", index=False)

# ---------------------------------------------------------------------
# 6. Exact Re-Estimated Circular Volcanic-Calendar Displacement Enrichment Test + Holm
# ---------------------------------------------------------------------
def completeness_audit_reestimated(rz, z_obs, name):
    """
    Re-estimates the non-volcanic inter-regional correlation matrix and Z_cov
    at EVERY circular displacement k in [0, T-1] of the volcanic mask on the full
    calendar grid (then evaluates exceedance counts on eligible years) so that
    the observed volcanic calendar does NOT leak into the displaced null statistics!
    """
    yrs = FULL_YEARS.values
    T_full = len(yrs)
    elig = z_obs.notna().values
    v_m3p2_full = np.array([np.any((ev_all >= y - 3) & (ev_all <= y + 2)) for y in yrs])
    v_m5p2_full = np.array([np.any((ev_all >= y - 5) & (ev_all <= y + 2)) for y in yrs])
    v_m5p2_ge3_full = np.array([np.any((ev_ge3 >= y - 5) & (ev_ge3 <= y + 2)) for y in yrs])

    # Precompute re-estimated AND fixed-Z_cov exceedance counts for all T_full circular shifts
    thresholds = [-2.5, -3.0, -3.5]
    circ_counts_reest = {th: np.empty(T_full, dtype=int) for th in thresholds}
    circ_totals_reest = {th: np.empty(T_full, dtype=int) for th in thresholds}
    circ_counts_fixed = {th: np.empty(T_full, dtype=int) for th in thresholds}
    z_obs_vals = z_obs.values
    for k in range(T_full):
        v_shift = np.roll(v_m3p2_full, k)
        zc_k, _ = compute_zcov_from_mask(rz, ~v_shift)
        zk_vals = zc_k.values
        for th in thresholds:
            hit_k = (zk_vals <= th) & elig
            circ_counts_reest[th][k] = int(np.sum(hit_k & v_shift))
            circ_totals_reest[th][k] = int(np.sum(hit_k))
            circ_counts_fixed[th][k] = int(np.sum((z_obs_vals <= th) & elig & v_shift))

    v_m3p2 = v_m3p2_full[elig]
    v_m5p2 = v_m5p2_full[elig]
    v_m5p2_ge3 = v_m5p2_ge3_full[elig]
    z_vals = z_obs.values[elig]
    yrs_el = yrs[elig]

    out = {
        "n_eligible_years": int(np.sum(elig)),
        "volc_base_rate_m3p2": round(float(np.mean(v_m3p2)), 4),
        "volc_base_rate_m5p2": round(float(np.mean(v_m5p2)), 4),
        "thresholds": {}
    }
    for th in thresholds:
        hit = z_vals <= th
        a = int(np.sum(hit & v_m3p2))
        b = int(np.sum(hit & (~v_m3p2)))
        c = int(np.sum((~hit) & v_m3p2))
        d = int(np.sum((~hit) & (~v_m3p2)))
        odds, p_fish = fisher_exact([[a, b], [c, d]], alternative="greater")
        p_circ_reest_raw = float(np.mean(circ_counts_reest[th] >= a))
        p_circ_fixed_raw = float(np.mean(circ_counts_fixed[th] >= a))
        tot_arr = circ_totals_reest[th]
        out["thresholds"][f"z_le_{th:.1f}"] = {
            "total": a + b, "volcanic_m3p2": a, "orphan_m3p2": b,
            "orphan_m5p2_all_vssi": int(np.sum(hit & (~v_m5p2))),
            "orphan_m5p2_vssi_ge3": int(np.sum(hit & (~v_m5p2_ge3))),
            "orphan_years_m5p2_vssi_ge3": [int(y) for y in yrs_el[hit & (~v_m5p2_ge3)]],
            "volcanic_frac_m3p2": round(a / max(a + b, 1), 4),
            "fisher_odds_ratio": round(float(odds), 2) if np.isfinite(odds) else "inf",
            "fisher_p_greater": round(float(p_fish), 5),
            "circular_reest_p_raw": p_circ_reest_raw,
            "circular_reest_p": round(p_circ_reest_raw, 5),
            "circular_fixed_p": round(p_circ_fixed_raw, 5),
            "reest_total_exceedances_med_iqr": [
                int(np.median(tot_arr)),
                int(np.percentile(tot_arr, 25)),
                int(np.percentile(tot_arr, 75)),
            ],
            "orphan_years_m3p2": [int(y) for y in yrs_el[hit & (~v_m3p2)]],
        }
    return out

print("Running exact re-estimated & fixed-Z_cov circular volcanic-calendar displacement tests (1,149 shifts x 2 networks)...")
nt_comp = completeness_audit_reestimated(nt_rz, nt_zcov, "NTREND2015")
sch_comp = completeness_audit_reestimated(sch_rz, sch_zcov, "Schneider2015")

# Holm-Bonferroni adjustment using FULL unrounded precision, rounded only at presentation
p_list = []
for net_k, comp in [("ntrend", nt_comp), ("schneider", sch_comp)]:
    for th_k in ("z_le_-2.5", "z_le_-3.0", "z_le_-3.5"):
        p_list.append((net_k, th_k, comp["thresholds"][th_k]["circular_reest_p_raw"]))
p_sorted = sorted(enumerate(p_list), key=lambda x: x[1][2])
m = len(p_list)
running_max = 0.0
for rank_i, (orig_i, (net_k, th_k, pv)) in enumerate(p_sorted):
    adj = min(1.0, max(running_max, pv * (m - rank_i)))
    running_max = adj
    target = nt_comp if net_k == "ntrend" else sch_comp
    target["thresholds"][th_k]["circular_reest_holm_p"] = round(adj, 5)
    del target["thresholds"][th_k]["circular_reest_p_raw"]

# ---------------------------------------------------------------------
# 7. Southern Hemisphere PAGES 2k (deduplicated Huon pine, N=10 sites)
# ---------------------------------------------------------------------
sh_z = pd.DataFrame({k: highpass_shock_z(s, "M1", FULL_YEARS) for k, s in sh_dict.items()}, index=FULL_YEARS)
sh_summary = {}
for y in [1695, 1696, 1698, 1699, 1700, 1816, 1601]:
    row = sh_z.loc[y].dropna()
    sh_summary[str(y)] = {
        "n_sites": int(len(row)),
        "mean_z": round(float(row.mean()), 3),
        "sites": {k: round(float(v), 3) for k, v in row.items()}
    }
sh_1699_sites = sh_summary["1699"]["sites"]
sam_1699_vals = [v for k, v in sh_1699_sites.items() if k.startswith("SAm-")]
aus_1699_vals = [v for k, v in sh_1699_sites.items() if k.startswith("Aus-")]

# ---------------------------------------------------------------------
# 8. Export CSVs & Summary JSON
# ---------------------------------------------------------------------
is_volc_m5p2_full = np.array([np.any((ev_all >= y - 5) & (ev_all <= y + 2)) for y in FULL_YEARS.values])
annual_df = pd.DataFrame({
    "year": FULL_YEARS.values,
    "ntrend_eligible": nt_null["eligible"],
    "ntrend_n_regions": nt_avail.values,
    "ntrend_stouffer_z": nt_stouf.round(4).values,
    "ntrend_z_cov": nt_zcov.round(4).values,
    "schneider_eligible": sch_null["eligible"],
    "schneider_n_regions": sch_avail.values,
    "schneider_stouffer_z": sch_stouf.round(4).values,
    "schneider_z_cov": sch_zcov.round(4).values,
    "volcanic_m3p2": nt_null["is_volc_m3p2"],
    "volcanic_m5p2": is_volc_m5p2_full,
})
annual_df.to_csv(f"{RES}/annual_scores_750_1898.csv", index=False)

pos_controls = {}
for label, yr in [("1258_Samalas_p1", 1258), ("1259_Samalas_p2", 1259), ("1453_Unknown", 1453),
                  ("1601_Huaynaputina", 1601), ("1783_Laki", 1783), ("1816_Tambora", 1816)]:
    s_raw = nt_sz.loc[yr, raw_sites].dropna()
    zc_y = float(nt_zcov.loc[yr])
    ph, _ = p_se(nt_null["hom_all"], zc_y)
    pt, _ = p_se(nt_null["het_all"], zc_y)
    pos_controls[label] = {
        "year": yr,
        "ntrend_z_cov": round(zc_y, 3),
        "ntrend_stouffer_z": round(float(nt_stouf.loc[yr]), 3),
        "ntrend_hom_p_all": ph,
        "ntrend_het_p_all": pt,
        "schneider_z_cov": round(float(sch_zcov.loc[yr]), 3),
        "schneider_stouffer_z": round(float(sch_stouf.loc[yr]), 3),
        "ntrend_raw_sites_neg": int((s_raw < 0).sum()),
        "ntrend_raw_sites_tot": int(len(s_raw)),
    }

cat_rows = []
for y in FULL_YEARS:
    zc = nt_zcov.loc[y]
    if pd.notna(zc) and zc <= -2.5:
        diffs = ev_all - y
        idx = int(np.argmin(np.abs(diffs)))
        win_ev = evolv[(evolv["year"] >= y - 3) & (evolv["year"] <= y + 2)]
        max_vssi_win = round(float(win_ev["vssi_tgs"].max()), 2) if len(win_ev) > 0 else 0.0
        max_vssi_yr = int(win_ev.loc[win_ev["vssi_tgs"].idxmax(), "year"]) if len(win_ev) > 0 else -9999
        s_raw = nt_sz.loc[y, raw_sites].dropna()
        s_mxd = nt_sz.loc[y, mxd_sites].dropna()
        pa_hom, _ = p_se(nt_null["hom_all"], float(zc))
        po_hom, _ = p_se(nt_null["hom_orph"], float(zc))
        pa_het, _ = p_se(nt_null["het_all"], float(zc))
        po_het, _ = p_se(nt_null["het_orph"], float(zc))
        cat_rows.append({
            "year": int(y),
            "ntrend_z_cov": round(float(zc), 3),
            "ntrend_stouffer_z": round(float(nt_stouf.loc[y]), 3),
            "schneider_z_cov": round(float(sch_zcov.loc[y]), 3) if pd.notna(sch_zcov.loc[y]) else np.nan,
            "raw_sites_neg": int((s_raw < 0).sum()),
            "raw_sites_tot": int(len(s_raw)),
            "mxd_sites_neg": int((s_mxd < 0).sum()),
            "mxd_sites_tot": int(len(s_mxd)),
            "nearest_evolv2k_yr": int(ev_all[idx]),
            "dt_years": int(diffs[idx]),
            "nearest_vssi_tgs": round(float(evolv.iloc[idx]["vssi_tgs"]), 2),
            "max_vssi_in_m3p2_tgs": max_vssi_win,
            "max_vssi_in_m3p2_yr": max_vssi_yr,
            "volcanic_m3p2": bool(len(win_ev) > 0),
            "volcanic_m5p2": bool(np.any((ev_all >= y - 5) & (ev_all <= y + 2))),
            "var1_hom_p_all": pa_hom, "var1_hom_p_orph": po_hom,
            "var1_het_p_all": pa_het, "var1_het_p_orph": po_het,
        })
cat_df = pd.DataFrame(cat_rows).sort_values("ntrend_z_cov")
cat_df.to_csv(f"{RES}/orphan_shock_catalog.csv", index=False)

traj_rows = []
for y in range(1690, 1705):
    sm = nt_sz.loc[y, mxd_sites].dropna()
    sall = nt_sz.loc[y, raw_sites].dropna()
    ev = float(evolv[evolv["year"] == y]["vssi_tgs"].sum())
    traj_rows.append({
        "year": y,
        "ntrend_nh_temp_c": round(float(ntrend_nh.loc[y].iloc[0]), 3),
        "ntrend_z_cov": round(float(nt_zcov.loc[y]), 3),
        "ntrend_stouffer_z": round(float(nt_stouf.loc[y]), 3),
        "schneider_z_cov": round(float(sch_zcov.loc[y]), 3),
        "schneider_stouffer_z": round(float(sch_stouf.loc[y]), 3),
        "buentgen2021_temp_c": round(float(buent_df.loc[y, "Rmean"]), 3),
        "guillet2017_temp_c": round(float(guillet_df.loc[y].iloc[0]), 3),
        "ntrend_mxd_median_z": round(float(sm.median()), 3),
        "ntrend_mxd_neg": int((sm < 0).sum()),
        "ntrend_mxd_tot": int(len(sm)),
        "ntrend_raw_neg": int((sall < 0).sum()),
        "ntrend_raw_tot": int(len(sall)),
        "evolv2k_vssi_tgs": round(ev, 2),
    })
traj_df = pd.DataFrame(traj_rows)
traj_df.to_csv(f"{RES}/trajectory_1690_1704.csv", index=False)
traj_df[["year", "ntrend_z_cov", "schneider_z_cov"]].to_csv(f"{RES}/earthdex_chart_data.csv", index=False)

big_ev = evolv[(evolv["year"] >= 750) & (evolv["year"] <= 1890) & (evolv["vssi_tgs"] >= 10.0)]
lag_rows = []
for _, r in big_ev.iterrows():
    y = int(r["year"])
    next_ev = evolv[(evolv["year"] > y) & (evolv["year"] <= y + 4) & (evolv["vssi_tgs"] >= 3.0)]
    if len(next_ev) > 0:
        continue
    row = {"eruption_year": y, "vssi_tgs": round(float(r["vssi_tgs"]), 2), "lat": float(r["lat"]), "location": r["location"]}
    for k in range(5):
        row[f"nt_zcov_lag{k}"] = round(float(nt_zcov.loc[y + k]), 3) if (y + k) in nt_zcov.index else np.nan
        row[f"sch_zcov_lag{k}"] = round(float(sch_zcov.loc[y + k]), 3) if (y + k) in sch_zcov.index else np.nan
    lag_rows.append(row)
lag_df = pd.DataFrame(lag_rows)
lag_df.to_csv(f"{RES}/major_eruption_lags.csv", index=False)

off_diag = nt_corr.values[np.triu_indices(len(nt_corr), k=1)]
mxd_sub = nt_sz[mxd_sites]
mxd_100pct_yrs = [int(y) for y in mxd_sub.index[(mxd_sub.notna().sum(axis=1) >= 10) & ((mxd_sub < 0).sum(axis=1) == mxd_sub.notna().sum(axis=1))]]

summary = {
    "common_window": f"{YR_MIN}-{YR_MAX} CE",
    "datasets": {
        "evolv2k_v4": {"n_eruptions": int(len(evolv)), "year_min_ad_bce": int(evolv["year"].min()), "year_min_iso": int(evolv["year_iso"].min()), "year_max": int(evolv["year"].max()), "doi": "10.1594/PANGAEA.971968"},
        "ntrend2015": {"n_sites_total": int(ntrend_df.shape[1]), "n_raw_sites_used": len(raw_sites), "n_pure_mxd_sites": len(mxd_sites), "doi": "10.25921/kztr-jd59"},
        "schneider2015_mxd": {"n_sites": int(sch_df.shape[1]), "noaa_study_id": 18875, "note": "Shares 9-11 MXD chronologies/pairs with NTREND2015; pure-MXD sensitivity check"},
    },
    "ntrend_schneider_overlap": NTREND_SCHNEIDER_OVERLAP,
    "ntrend_non_volcanic_interregional_mean_r": round(float(np.mean(off_diag)), 3),
    "positive_controls": pos_controls,
    "completeness_750_1898": {"ntrend_zcov": nt_comp, "schneider_zcov": sch_comp},
    "specification_fwer_1699": spec_results,
    "anomaly_1699_extra": {
        "ntrend_raw_sites_neg": int((nt_sz.loc[1699, raw_sites].dropna() < 0).sum()),
        "ntrend_raw_sites_tot": int(nt_sz.loc[1699, raw_sites].dropna().shape[0]),
        "ntrend_pure_mxd_neg_m1": int((nt_sz.loc[1699, mxd_sites].dropna() < 0).sum()),
        "ntrend_pure_mxd_tot": int(nt_sz.loc[1699, mxd_sites].dropna().shape[0]),
        "ntrend_pure_mxd_neg_pre1693": int(pre_df.loc[pre_df["year"] == 1699, "mxd_neg"].iloc[0]),
        "mxd_100pct_negative_years_ge10sites": mxd_100pct_yrs,
        "guillet2017_shock_z": round(float(highpass_shock_z(guillet_df.iloc[:, 0], "M1", FULL_YEARS).loc[1699]), 3),
        "buentgen2021_shock_z": round(float(highpass_shock_z(buent_df["Rmean"], "M1", FULL_YEARS).loc[1699]), 3),
        "prev_evolv2k_eruption_yr": int(ev_all[ev_all <= 1699].max()),
        "next_evolv2k_eruption_yr": int(ev_all[ev_all > 1699].min()),
        "pre1693_nh_mean_c": round(nh_base_mean, 3),
        "pre1693_1699_mxd_sd_norm_med": float(pre_df.loc[pre_df["year"] == 1699, "mxd_median_sd_norm"].iloc[0]),
    },
    "major_eruptions_no_subsequent_ge3tgs_n": int(len(lag_df)),
    "major_eruptions_mean_ntrend_zcov_lags": [round(float(lag_df[f"nt_zcov_lag{k}"].mean()), 3) for k in range(5)],
    "major_eruptions_mean_schneider_zcov_lags": [round(float(lag_df[f"sch_zcov_lag{k}"].mean()), 3) for k in range(5)],
    "pages2k_sh_dedup_check": sh_summary,
}
with open(f"{RES}/summary_metrics.json", "w") as f:
    json.dump(summary, f, indent=2)

# ---------------------------------------------------------------------
# 9. Polished Figure (Het-VAR(1) cutoff 100% visible inside y-limits!)
# ---------------------------------------------------------------------
z1699_nt = float(nt_zcov.loc[1699])
vssi_1695 = float(evolv.loc[evolv["year"] == 1695, "vssi_tgs"].sum())
mxd_neg_1699 = summary["anomaly_1699_extra"]["ntrend_pure_mxd_neg_m1"]
mxd_tot_1699 = summary["anomaly_1699_extra"]["ntrend_pure_mxd_tot"]
var1_het_q95 = float(np.percentile(nt_null["het_all"], 5))
var1_hom_q95 = float(np.percentile(nt_null["hom_all"], 5))
n_other_maj = int(len(lag_df[lag_df["eruption_year"] != 1695]))

plt.rcParams["font.family"] = "DejaVu Sans"
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 6.0), dpi=150)
fig.patch.set_facecolor("#FBF8F1")

ax1.set_facecolor("#FBF8F1")
yrs = traj_df["year"].values
ax1.axhline(0, color="#999999", lw=0.8, ls="--")
ax1.axhline(var1_hom_q95, color="#D97706", lw=1.0, ls=":", alpha=0.85, label=f"95% Hom-VAR(1) FWER ({var1_hom_q95:.2f})")
ax1.axhline(var1_het_q95, color="#B23A2E", lw=1.2, ls="-.", alpha=0.85, label=f"95% Het-VAR(1) FWER ({var1_het_q95:.2f})")
ax1.axvline(1695, color="#D97706", lw=1.8, ls="--", alpha=0.85)
ax1.text(1695.18, 2.05, f"1695 CE eruption\n(eVolv2k v4: {vssi_1695:.1f} TgS)", fontsize=8.5, color="#B45309", fontweight="bold")
ax1.plot(yrs, traj_df["ntrend_z_cov"], "-o", color="#1E3A5F", lw=2.3, ms=5.5, label="NTREND2015 (5 NH regions, Z_cov)")
ax1.plot(yrs, traj_df["schneider_z_cov"], "--s", color="#0F766E", lw=1.8, ms=4.8, label="Schneider 2015 Pure MXD (Z_cov)")
ax1.scatter([1699], [z1699_nt], color="#B23A2E", s=95, zorder=6)
ax1.annotate(f"1699 CE peak shock\nZ_cov = {z1699_nt:.2f} ({mxd_neg_1699}/{mxd_tot_1699} M1 MXD)\n+4 yr post-1695",
             xy=(1699, z1699_nt), xytext=(1700.15, -3.75),
             fontsize=8.2, fontweight="bold", color="#B23A2E",
             arrowprops=dict(arrowstyle="->", color="#B23A2E", lw=1.2))
ax1.annotate("1696 partial rebound", xy=(1696, float(traj_df.loc[traj_df["year"] == 1696, "schneider_z_cov"].iloc[0])),
             xytext=(1696.25, 0.72), fontsize=8, color="#0F766E",
             arrowprops=dict(arrowstyle="->", color="#0F766E", lw=1.0))
ax1.set_title("A. The 1695 -> 1699 CE Delayed Cooling Shock", fontsize=11.5, fontweight="bold", color="#1F2937", pad=10)
ax1.set_xlabel("Calendar Year (CE)", fontsize=9.5, color="#374151")
ax1.set_ylabel("Covariance-Adjusted Cooling Shock (Z_cov)", fontsize=9.5, color="#374151")
ax1.set_xlim(1689.5, 1704.5)
ax1.set_ylim(min(-5.4, var1_het_q95 - 0.35), 2.7)
ax1.grid(True, alpha=0.22, color="#9CA3AF")
ax1.legend(loc="lower left", fontsize=7.4, frameon=True, facecolor="#FBF8F1", edgecolor="#D1D5DB")

ax2.set_facecolor("#FBF8F1")
lags = np.arange(5)
other_lags = lag_df[lag_df["eruption_year"] != 1695]
for _, r in other_lags.iterrows():
    ax2.plot(lags, [r[f"nt_zcov_lag{k}"] for k in range(5)], color="#9CA3AF", lw=0.9, alpha=0.45)
ax2.plot(lags, [other_lags[f"nt_zcov_lag{k}"].mean() for k in range(5)], "-o", color="#374151", lw=2.4, ms=6,
         label=f"Mean of {n_other_maj} other VSSI>=10 TgS eruptions")
r1695 = lag_df[lag_df["eruption_year"] == 1695].iloc[0]
ax2.plot(lags, [r1695[f"nt_zcov_lag{k}"] for k in range(5)], "-D", color="#B23A2E", lw=2.6, ms=6.5,
         label="1695 CE eruption -> 1699 CE (+4 yr)")
ax2.axhline(0, color="#999999", lw=0.8, ls="--")
ax2.set_xticks(lags)
ax2.set_xticklabels(["+0 yr", "+1 yr", "+2 yr", "+3 yr", "+4 yr"])
ax2.set_title("B. Lagged Response: 1695 CE vs. Other Major Eruptions", fontsize=11.5, fontweight="bold", color="#1F2937", pad=10)
ax2.set_xlabel("Years After eVolv2k v4 Eruption", fontsize=9.5, color="#374151")
ax2.set_ylabel("NTREND2015 Covariance-Adjusted Z_cov", fontsize=9.5, color="#374151")
ax2.set_ylim(min(-5.4, var1_het_q95 - 0.35), 2.7)
ax2.grid(True, alpha=0.22, color="#9CA3AF")
ax2.legend(loc="upper right", fontsize=8, frameon=True, facecolor="#FBF8F1", edgecolor="#D1D5DB")

fig.suptitle(f"Northern Hemisphere Tree-Ring vs. eVolv2k v4 Orphan Shock Audit ({YR_MIN}-{YR_MAX} CE)",
             fontsize=13, fontweight="bold", color="#111827", y=0.98)
fig.text(0.99, 0.012, "@rpinho_sci  |  Data: NTREND2015 (NOAA 19743), Schneider 2015 MXD, eVolv2k v4 (PANGAEA 971968)",
         ha="right", va="bottom", fontsize=7.8, color="#6B7280")
plt.tight_layout(rect=[0, 0.03, 1, 0.94])
plt.savefig(f"{FIG}/orphan_shocks_summary.png", dpi=150)
plt.close()

# ---------------------------------------------------------------------
# 10. Programmatic REPORT.md Generation (with explicit narrative assertions)
# ---------------------------------------------------------------------
s_m1 = spec_results["NTREND_M1_5reg"]
s_m2 = spec_results["NTREND_M2_5reg"]
s_m3 = spec_results["NTREND_M3_5reg"]
s_6r = spec_results["NTREND_M1_6reg"]
s_sc = spec_results["Schneider_M1_5reg"]
nt25, nt30, nt35 = nt_comp["thresholds"]["z_le_-2.5"], nt_comp["thresholds"]["z_le_-3.0"], nt_comp["thresholds"]["z_le_-3.5"]
sc25, sc30, sc35 = sch_comp["thresholds"]["z_le_-2.5"], sch_comp["thresholds"]["z_le_-3.0"], sch_comp["thresholds"]["z_le_-3.5"]
p884_rows = cat_df[(cat_df["year"] == 884) & (~cat_df["volcanic_m3p2"])]
if len(p884_rows):
    p884_clause = f" Secondary narrow-window orphan candidate `884 CE` yields orphan FWER $p = {float(p884_rows['var1_hom_p_orph'].iloc[0]):.4f}$ (homoscedastic) / `{float(p884_rows['var1_het_p_orph'].iloc[0]):.4f}` (heteroscedastic)."
else:
    p884_clause = ""
raw_neg_1699 = summary["anomaly_1699_extra"]["ntrend_raw_sites_neg"]
raw_tot_1699 = summary["anomaly_1699_extra"]["ntrend_raw_sites_tot"]
raw_pct_1699 = 100.0 * raw_neg_1699 / raw_tot_1699
mxd_pct_1699 = 100.0 * mxd_neg_1699 / mxd_tot_1699
pre1693_neg_1699 = int(pre_df.loc[pre_df["year"] == 1699, "mxd_neg"].iloc[0])
pre1693_tot_1699 = int(pre_df.loc[pre_df["year"] == 1699, "mxd_tot"].iloc[0])
pre1693_neg_1695 = int(pre_df.loc[pre_df["year"] == 1695, "mxd_neg"].iloc[0])
pre1693_tot_1695 = int(pre_df.loc[pre_df["year"] == 1695, "mxd_tot"].iloc[0])
min_het_spec_name, min_het_spec = min(spec_results.items(), key=lambda kv: kv[1]["min_orphan_het_p"])
n_hom_ctrl_fail = sum(1 for v in pos_controls.values() if v["ntrend_hom_p_all"] >= 0.05)
n_het_ctrl_fail = sum(1 for v in pos_controls.values() if v["ntrend_het_p_all"] >= 0.05)
n_overlap_pairs = len(NTREND_SCHNEIDER_OVERLAP)
ev_min_bce = abs(int(summary["datasets"]["evolv2k_v4"]["year_min_ad_bce"]))
# Compute fixed-Z_cov pooled 6-test Holm pass list dynamically
fixed_p_items = [
    ("NTREND <= -2.5", nt25["circular_fixed_p"]), ("NTREND <= -3.0", nt30["circular_fixed_p"]), ("NTREND <= -3.5", nt35["circular_fixed_p"]),
    ("Schneider <= -2.5", sc25["circular_fixed_p"]), ("Schneider <= -3.0", sc30["circular_fixed_p"]), ("Schneider <= -3.5", sc35["circular_fixed_p"]),
]
fixed_sorted = sorted(fixed_p_items, key=lambda x: x[1])
fixed_holm_pass = []
rmax = 0.0
for idx_f, (lbl_f, pv_f) in enumerate(fixed_sorted):
    rmax = min(1.0, max(rmax, pv_f * (len(fixed_sorted) - idx_f)))
    if rmax < 0.05:
        fixed_holm_pass.append(lbl_f)
fixed_holm_clause = f"only {', '.join(fixed_holm_pass)} would pass a 6-test Holm correction" if fixed_holm_pass else "no test would pass a 6-test Holm correction"
vssi_1693 = float(evolv.loc[evolv["year"] == 1693, "vssi_tgs"].sum())
vssi_1453 = float(evolv.loc[evolv["year"] == 1453, "vssi_tgs"].sum())
vssi_1541 = float(evolv.loc[evolv["year"] == 1541, "vssi_tgs"].sum())
vssi_1230 = float(evolv.loc[evolv["year"] == 1230, "vssi_tgs"].sum())
firt_r = [x["first_diff_r"] for x in NTREND_SCHNEIDER_OVERLAP if x["ntrend"] == "FIRT"][0]
ice_r = [x["first_diff_r"] for x in NTREND_SCHNEIDER_OVERLAP if x["ntrend"] == "ICE"][0]
man_r = [x["first_diff_r"] for x in NTREND_SCHNEIDER_OVERLAP if x["ntrend"] == "MANx"][0]
mxd_1695_sd = float(pre_df.loc[pre_df["year"] == 1695, "mxd_median_sd_norm"].iloc[0])
mxd_1696_sd = float(pre_df.loc[pre_df["year"] == 1696, "mxd_median_sd_norm"].iloc[0])
mxd_1699_sd = float(pre_df.loc[pre_df["year"] == 1699, "mxd_median_sd_norm"].iloc[0])
mxd_1700_sd = float(pre_df.loc[pre_df["year"] == 1700, "mxd_median_sd_norm"].iloc[0])
mxd_1701_sd = float(pre_df.loc[pre_df["year"] == 1701, "mxd_median_sd_norm"].iloc[0])
nh_1699_c = float(pre_df.loc[pre_df["year"] == 1699, "ntrend_nh_c"].iloc[0])
nh_1699_diff = float(pre_df.loc[pre_df["year"] == 1699, "ntrend_nh_vs_1680_1692_c"].iloc[0])

# Dynamic empirical summaries (with validated narrative invariants)
n_het_sig_specs = sum(1 for v in spec_results.values() if v["min_orphan_het_p"] < 0.05)
top_orph_years_set = sorted(set(v["top_orphan_year"] for v in spec_results.values()))
assert n_het_sig_specs == 0, f"Narrative assumes null result, but n_het_sig_specs={n_het_sig_specs}"
assert top_orph_years_set == [1699], f"Narrative assumes 1699 is top orphan in all specs, got {top_orph_years_set}"
top_orph_summary = ", ".join(str(y) for y in top_orph_years_set)
hom_all_pass_specs = [k for k, v in spec_results.items() if v["hom_p_all"] < 0.05]
hom_orph_pass_specs = [k for k, v in spec_results.items() if v["hom_p_orph"] < 0.05]
het_any_pass_specs = [k for k, v in spec_results.items() if v["het_p_all"] < 0.05 or v["het_p_orph"] < 0.05]
nt_ge3_unmatched_str = ", ".join(str(y) for y in nt30["orphan_years_m5p2_vssi_ge3"])
sc_ge3_unmatched_str = ", ".join(str(y) for y in sc30["orphan_years_m5p2_vssi_ge3"])
mxd_100_str = ", ".join(str(y) for y in mxd_100pct_yrs)
lag4_qualifying_yrs = [
    int(r["eruption_year"]) for _, r in lag_df.iterrows()
    if pd.notna(r["nt_zcov_lag4"]) and r["nt_zcov_lag4"] <= -3.0
    and r["nt_zcov_lag4"] < min(r["nt_zcov_lag0"], r["nt_zcov_lag1"])
]
lag4_qual_str = ", ".join(str(y) for y in lag4_qualifying_yrs)
nt_holm_pass = sum(1 for th in (nt25, nt30, nt35) if th["circular_reest_holm_p"] < 0.05)
sc_holm_pass = sum(1 for th in (sc25, sc30, sc35) if th["circular_reest_holm_p"] < 0.05)
hom_ctrl_p_min = min(v["ntrend_hom_p_all"] for v in pos_controls.values())
hom_ctrl_p_max = max(v["ntrend_hom_p_all"] for v in pos_controls.values())
het_ctrl_p_min = min(v["ntrend_het_p_all"] for v in pos_controls.values())
het_ctrl_p_max = max(v["ntrend_het_p_all"] for v in pos_controls.values())

pos_tbl = "\n".join([
    f"| {k} | {v['ntrend_z_cov']:+.3f} | {v['ntrend_stouffer_z']:+.3f} | {v['ntrend_hom_p_all']:.4f} | {v['ntrend_het_p_all']:.4f} | {v['schneider_z_cov']:+.3f} | {v['ntrend_raw_sites_neg']}/{v['ntrend_raw_sites_tot']} |"
    for k, v in pos_controls.items()
])

spec_tbl = "\n".join([
    f"| {k} | {v['z_cov_1699']:+.3f} | #{v['rank_1699']} | {v['top_orphan_year']} ({v['top_orphan_z_cov']:+.3f}) | {v['hom_p_all']:.4f} ± {v['hom_se_all']:.4f} | {v['hom_p_orph']:.4f} ± {v['hom_se_orph']:.4f} | {v['het_p_all']:.4f} ± {v['het_se_all']:.4f} | {v['het_p_orph']:.4f} ± {v['het_se_orph']:.4f} |"
    for k, v in spec_results.items()
])

traj_tbl_rows = []
for y in range(1694, 1702):
    tr = traj_df[traj_df["year"] == y].iloc[0]
    pr = pre_df[pre_df["year"] == y].iloc[0]
    ev_s = f"**{tr['evolv2k_vssi_tgs']:.2f} TgS**" if tr["evolv2k_vssi_tgs"] > 0 else "-"
    traj_tbl_rows.append(
        f"| {y} | {tr['ntrend_nh_temp_c']:+.3f} | {tr['ntrend_z_cov']:+.3f} | {tr['schneider_z_cov']:+.3f} | "
        f"{int(tr['ntrend_mxd_neg'])}/{int(tr['ntrend_mxd_tot'])} | {int(pr['mxd_neg'])}/{int(pr['mxd_tot'])} ({pr['mxd_median_sd_norm']:+.3f}) | {ev_s} |"
    )
traj_tbl = "\n".join(traj_tbl_rows)

report_md = f"""# Northern Hemisphere Tree-Ring vs. Ice-Core Volcanic Catalog (`eVolv2k` v4) Orphan Cooling Shock Audit ({YR_MIN}-{YR_MAX} CE)

**Author:** Ricardo Pinho, PhD (ORCID: 0009-0006-2744-2599)  
**Date:** December 29, 2026  
**License:** CC-BY-4.0  
**AI Disclosure:** Data ingestion scripts, statistical audits, and report generation were assisted by AI coding agents under the author's supervision; all primary data were downloaded directly from NOAA NCEI and PANGAEA, and all quantitative tables, summary metrics, and figures are generated programmatically by `scripts/run_full_audit.py`.

---

## Executive Summary

We cross-audited Northern Hemisphere tree-ring summer temperature reconstructions (**NTREND2015**, {len(raw_sites)} non-gridded raw sites across 5 continental macro-regions, Wilson et al. 2016; **Schneider et al. 2015**, {sch_df.shape[1]} pure Maximum Latewood Density [MXD] sites, pure-MXD sensitivity check sharing {n_overlap_pairs} documented overlapping/high-correlation regional MXD chronologies/pairs with NTREND2015; **Guillet et al. 2017**; and **Buntgen et al. 2021**) plus deduplicated **PAGES 2k v2.0.0** Southern Hemisphere tree rings against the **eVolv2k v4** bipolar ice-core volcanic stratospheric sulfur injection (VSSI) catalog (Sigl & Toohey 2024, {len(evolv)} eruptions, {ev_min_bce} BCE [ISO {summary['datasets']['evolv2k_v4']['year_min_iso']}] to {summary['datasets']['evolv2k_v4']['year_max']} CE) over the common calendar window **{YR_MIN}-{YR_MAX} CE**.

Our audit establishes two complementary, conservatively scoped empirical results:

1. **Honest Null Result on Record-Wide Significant Orphan Shocks & Evidence for Volcanic Enrichment ({YR_MIN}-{YR_MAX} CE):** Using a covariance-adjusted multi-continental high-pass shock index ($Z_{{\\text{{cov}}}}$, accounting for the observed non-volcanic inter-regional correlation matrix, mean off-diagonal $r = {summary['ntrend_non_volcanic_interregional_mean_r']:.3f}$), **{n_het_sig_specs}/{len(spec_results)}** tested specifications yield a narrow-window unmatched ("orphan") year outside `[E-2, E+3]` that clears record-wide family-wise error control (FWER $p < 0.05$) under our replication-dependent heteroscedastic 20,000-draw multivariate VAR(1) null (the strongest narrow-window orphan across specifications is `{top_orph_summary}`, with minimum heteroscedastic orphan FWER in `{min_het_spec_name}`: $p_{{\\text{{orph}}}} = {min_het_spec['min_orphan_het_p']:.4f} \\pm {min_het_spec['het_se_orph']:.4f}$ and $p_{{\\text{{all}}}} = {min_het_spec['het_p_all']:.4f} \\pm {min_het_spec['het_se_all']:.4f}$). Note that this orphan null depends on adopting the heteroscedastic variance model over the homoscedastic model (see Finding 2). **NTREND detection-power caveat:** In the primary **NTREND M1 5-region** composite, `{n_hom_ctrl_fail}/{len(pos_controls)}` canonical volcanic positive controls fail to clear record-wide FWER under the homoscedastic null (`Hom p_all` = `{hom_ctrl_p_min:.4f}` to `{hom_ctrl_p_max:.4f}`) and `{n_het_ctrl_fail}/{len(pos_controls)}` fail under the heteroscedastic null (`Het p_all` = `{het_ctrl_p_min:.4f}` to `{het_ctrl_p_max:.4f}`; Table 1), with replication-dependent heteroscedasticity further degrading NTREND power as noisier early low-replication centuries dominate the record-wide extreme tail. (This power caveat applies specifically to the primary NTREND M1 5-region composite; Table 1 p-values are for NTREND only.) This null therefore bounds detectability within NTREND's composite power rather than proving no undocumented eruptions occurred.
   - **Evidence for volcanic enrichment (re-estimated & fixed-$Z_{{\\text{{cov}}}}$ circular calendar displacement; pooled 6-test Holm family):** Across the pooled 6-test Holm-Bonferroni family (`3` thresholds $\\times$ `2` networks), `{sc_holm_pass}/3` tests in the overlapping **Schneider 2015 Pure MXD** sensitivity network pass Holm at $\\alpha = 0.05$, versus `{nt_holm_pass}/3` tests in the primary **NTREND2015** network. Observed total exceedances exceed the circular-shift medians (Table 3), so re-estimated p-values reflect coherence as well as calendar alignment; under fixed-$Z_{{\\text{{cov}}}}$ alignment alone, {fixed_holm_clause}:
     - **NTREND2015** ($N = {nt_comp['n_eligible_years']}$, `[E-2, E+3]` base rate `{100*nt_comp['volc_base_rate_m3p2']:.1f}%`): $Z_{{\\text{{cov}}}} \\le -2.5$: `{nt25['volcanic_m3p2']}/{nt25['total']}` (`{100*nt25['volcanic_frac_m3p2']:.1f}%`, re-est $p = {nt25['circular_reest_p']:.5f}$, Holm $p = {nt25['circular_reest_holm_p']:.5f}$, fixed-$Z_{{\\text{{cov}}}}$ $p = {nt25['circular_fixed_p']:.5f}$); $\\le -3.0$: `{nt30['volcanic_m3p2']}/{nt30['total']}` (`{100*nt30['volcanic_frac_m3p2']:.1f}%`, re-est $p = {nt30['circular_reest_p']:.5f}$, Holm $p = {nt30['circular_reest_holm_p']:.5f}$, fixed $p = {nt30['circular_fixed_p']:.5f}$); $\\le -3.5$: `{nt35['volcanic_m3p2']}/{nt35['total']}` (`{100*nt35['volcanic_frac_m3p2']:.1f}%`, re-est $p = {nt35['circular_reest_p']:.5f}$, Holm $p = {nt35['circular_reest_holm_p']:.5f}$, fixed $p = {nt35['circular_fixed_p']:.5f}$).
     - **Schneider 2015 Pure MXD** (overlapping sensitivity network, $N = {sch_comp['n_eligible_years']}$, base rate `{100*sch_comp['volc_base_rate_m3p2']:.1f}%`): $Z_{{\\text{{cov}}}} \\le -2.5$: `{sc25['volcanic_m3p2']}/{sc25['total']}` (`{100*sc25['volcanic_frac_m3p2']:.1f}%`, re-est $p = {sc25['circular_reest_p']:.5f}$, Holm $p = {sc25['circular_reest_holm_p']:.5f}$, fixed $p = {sc25['circular_fixed_p']:.5f}$); $\\le -3.0$: `{sc30['volcanic_m3p2']}/{sc30['total']}` (`{100*sc30['volcanic_frac_m3p2']:.1f}%`, re-est $p = {sc30['circular_reest_p']:.5f}$, Holm $p = {sc30['circular_reest_holm_p']:.5f}$, fixed $p = {sc30['circular_fixed_p']:.5f}$); $\\le -3.5$: `{sc35['volcanic_m3p2']}/{sc35['total']}` (`{100*sc35['volcanic_frac_m3p2']:.1f}%`, re-est $p = {sc35['circular_reest_p']:.5f}$, Holm $p = {sc35['circular_reest_holm_p']:.5f}$, fixed $p = {sc35['circular_fixed_p']:.5f}$).
   - **Conditional catalog matching (`[E-2, E+5]`):** Under the wider `[E-2, E+5]` window (base rate `{100*nt_comp['volc_base_rate_m5p2']:.1f}%` NTREND, `{100*sch_comp['volc_base_rate_m5p2']:.1f}%` Schneider) including all `eVolv2k` v4 events, `{nt30['orphan_m5p2_all_vssi']}/{nt30['total']}` NTREND and `{sc30['orphan_m5p2_all_vssi']}/{sc30['total']}` Schneider shocks with $Z_{{\\text{{cov}}}} \\le -3.0$ remain unmatched; restricting matches to VSSI $\\ge 3$ TgS leaves `{nt30['orphan_m5p2_vssi_ge3']}` NTREND (`{nt_ge3_unmatched_str}`) and `{sc30['orphan_m5p2_vssi_ge3']}` Schneider (`{sc_ge3_unmatched_str}`) shocks unmatched. We present these wide-window unmatched counts strictly as a **conditional catalog-matching result**, noting both high background window coverage and `eVolv2k` v4's partial use of tree-ring evidence in constraining eruption dates.

2. **Top Descriptive Narrow-Window Candidate: The 1699 CE Delayed Cold Extreme (+4 yr Post-1695):** Building on prior studies of the late Maunder Minimum 1690s cold pulse (notably **D'Arrigo et al. 2020**, *Complexity in crisis*, which analyzed NTREND regional composites for 1698-1700 alongside the 1693/1695 eruptions; see also Schneider et al. 2015, Wilson et al. 2016, Guillet et al. 2017, Buntgen et al. 2020), our {YR_MIN}-{YR_MAX} CE ranking identifies **1699 CE** as rank `#{s_m1['rank_1699']}` in NTREND M1 5-region ($Z_{{\\text{{cov}}}} = {s_m1['z_cov_1699']:+.3f}$; rank `#{s_m3['rank_1699']}` in M3, `#{s_6r['rank_1699']}` in 6-reg, `#{s_sc['rank_1699']}` in Schneider MXD, `#{s_m2['rank_1699']}` in M2). Occurring **4 years after** the 1695 CE `eVolv2k` v4 eruption ({vssi_1695:.2f} TgS; preceded by 1693 at {vssi_1693:.2f} TgS, followed by a 12-year gap until 1707 Fujisan), 1699 CE is unmatched under `[E-2, E+3]` but **catalog-matched under the wider `[E-2, E+5]` window**. Descriptively, `{raw_neg_1699}/{raw_tot_1699}` (`{raw_pct_1699:.1f}%`) raw NTREND sites and `{mxd_neg_1699}/{mxd_tot_1699}` (`{mxd_pct_1699:.1f}%`) NTREND pure-MXD sites are negative under M1 (one of `{len(mxd_100pct_yrs)}` years in {YR_MIN}-{YR_MAX} CE with 100% NTREND pure-MXD unanimity at $\\ge 10$ sites: `{mxd_100_str}`, where `1230` matches `{vssi_1230:.1f}` TgS and `1542` matches a small `{vssi_1541:.2f}` TgS event in 1541). Relative to the **1680-1692 CE** pre-eruption baseline (which excludes the 1693/1695 eruption years themselves while retaining 1691-1692 from the `-2 yr` pre-eruption dating buffer; NH mean `{nh_base_mean:+.3f}°C`), the reconstructed NH anomaly reaches `{nh_1699_c:+.3f}°C` (a filter-independent contrast of `{nh_1699_diff:+.3f}°C` relative to baseline), and NTREND pure-MXD sites show **`{pre1693_neg_1699}/{pre1693_tot_1699}` negative** (versus `{pre1693_neg_1695}/{pre1693_tot_1695}` in 1695, showing that `{mxd_neg_1699}/{mxd_tot_1699}` unanimity is M1-filter-dependent) with M1-SD-normalized median anomaly `{mxd_1699_sd:+.3f}` (vs `{mxd_1695_sd:+.3f}` in 1695, `{mxd_1696_sd:+.3f}` in 1696, `{mxd_1700_sd:+.3f}` in 1700, and `{mxd_1701_sd:+.3f}` in 1701).
   - **Specification-specific FWER:** Under the homoscedastic VAR(1) null, 1699 clears all-year FWER (`p_all < 0.05`) in `{len(hom_all_pass_specs)}/{len(spec_results)}` specifications ({', '.join(hom_all_pass_specs)}) and orphan-restricted FWER (`p_orph < 0.05`) in `{len(hom_orph_pass_specs)}/{len(spec_results)}` specifications ({', '.join(hom_orph_pass_specs)}). `{len(het_any_pass_specs)}/{len(spec_results)}` specifications clear either heteroscedastic FWER criterion (Table 2).{p884_clause}
   - **Scope of Claim:** We restrict our claim to the **honest null result on record-wide significant orphan shocks under the heteroscedastic null** and the descriptive characterization of **1699 CE** as the strongest narrow-window delayed cooling extreme (and, in a **post hoc** lag-profile comparison across {len(lag_df)} major `eVolv2k` v4 eruptions with VSSI $\\ge 10.0$ TgS [excluding 1453 at {vssi_1453:.2f} TgS] and no subsequent $\\ge 3$ TgS eruption in years `+1..+4`, `{len(lag4_qualifying_yrs)}` qualifying case(s) [`{lag4_qual_str}`] whose lag `+4` cooling exceeds lag `0/+1` and reaches $Z_{{\\text{{cov}}}} \\le -3.0$). We do **not** claim 1699 CE proves an undocumented eruption; it remains consistent with (a) coupled ocean-sea-ice-circulation amplification following the 1693+1695 volcanic cluster, (b) a polar-ice-undersampled ~1698 CE eruption, or (c) an internal multi-continental circulation extreme.

---

## Methodology & Provenance Crosswalk

- **Filters & Regional Sets:** Every chronology is reindexed to consecutive integer calendar years and filtered over its full span prior to slicing to {YR_MIN}-{YR_MAX} CE. **M1** (primary): residual from the local median of `[t-10, t-2] U [t+2, t+10]` requiring $\\ge 4$ valid years per side; **M2**: residual from preceding 10-yr mean `[t-10, t-1]` ($\\ge 6$ yrs); **M3**: residual from `[t-15, t-3] U [t+3, t+15]` median ($\\ge 5$ yrs/side). Each site's residual is standardized by its {YR_MIN}-{YR_MAX} CE SD, averaged within macro-regions (NTREND `5-reg`: `WNA`, `ENA`, `EUR`, `WSIB`, `EASIA`; NTREND `6-reg` splits `EUR` into `EUR_N` and `EUR_SC`; Schneider `5-reg`: `WNA`, `ENA`, `EUR_ALP`, `EUR_FEN`, `SIB_ASIA`), and re-standardized to unit SD. The M1-SD-normalized pre-1693 MXD anomaly divides each site's difference from its 1680-1692 mean by its {YR_MIN}-{YR_MAX} CE M1 residual SD.
- **Composite Indices & Eligibility:** For years with $k \\ge 3$ available regions ($S_t$), naive Stouffer $Z(t) = \\sum_{{r \\in S_t}} z_r(t) / \\sqrt{{k}}$ and covariance-adjusted $Z_{{\\text{{cov}}}}(t) = \\sum_{{r \\in S_t}} z_r(t) / \\sqrt{{\\mathbf{{1}}^\\top \\hat{{\\Sigma}}_{{S_t}} \\mathbf{{1}}}}$, where $\\hat{{\\Sigma}}$ is the inter-regional correlation matrix over non-volcanic years (`[E-2, E+3]` excluded).
- **Multivariate VAR(1) Null & FWER Definitions:** Per-region AR(1) coefficients $\\phi_j$ are estimated strictly on consecutive non-volcanic year pairs. Stationary Gaussian VAR(1) realizations (20,000 draws; RNG seeds `2026..2030`) with innovation covariance $\\Sigma_{{\\varepsilon,ij}} = \\hat{{\\Sigma}}_{{ij}}(1 - \\phi_i \\phi_j)$ are masked to the exact observed calendar missingness pattern (`Hom-VAR(1)`). In `Het-VAR(1)`, each region's realizations are additionally scaled by empirical non-volcanic SD ratios across site-count bins ($n \\in \\{{1, 2, \\ge 3\\}}$ when bin $N \\ge 30$). Record-wide FWER `p_all` is the fraction of draws whose minimum across **all eligible years** is $\\le Z_{{\\text{{cov,obs}}}}$; `p_orph` is the fraction whose minimum across **eligible narrow-window non-volcanic years** is $\\le Z_{{\\text{{cov,obs}}}}$.
- **Circular Volcanic-Calendar Displacement:** Over all {len(FULL_YEARS)} circular shifts of the `[E-2, E+3]` volcanic mask on the full {YR_MIN}-{YR_MAX} CE grid, the test statistic is the **count of eligible volcanic-window years with $Z_{{\\text{{cov}}}} \\le$ threshold**. In the re-estimated test, $\\hat{{\\Sigma}}_{{\\text{{non-volc}}}}$ and $Z_{{\\text{{cov}}}}$ are recomputed at every shift (jointly testing coherence and alignment because observed totals exceed the shift medians); the companion fixed-$Z_{{\\text{{cov}}}}$ test holds $Z_{{\\text{{cov}}}}$ fixed to isolate pure calendar alignment. Holm-Bonferroni adjustment is applied across the pooled 6-test family (`3` thresholds $\\times$ `2` networks). Both tests assume circular-shift exchangeability.
- **NTREND2015 vs. Schneider 2015 Overlap:** {n_overlap_pairs} regional MXD chronologies/pairs overlap or share high-correlation geographic signals (`ALPS`/`LoeMXD`, `TYR`/`TyrMXD`, `PYR`/`PyrMXD`, `JAEM`/`JaeMXD`, `Efmean`/`NscMXD`+`TorMXD`, `POLx`/`PolMXD`, `MANx`/`ManMXD` [first-diff $r={man_r:.3f}$], `ALT`/`AltMXD`, `QUEx`/`QueMXD`, `FIRT`/`AlaMXD` [$r={firt_r:.3f}$], and `ICE`/`AthMXD` [$r={ice_r:.3f}$]). Schneider 2015 is therefore a pure-MXD sensitivity check, not an independent dataset.
- **Southern Hemisphere PAGES 2k Check:** After excluding `Aus-BuckleysChance.Buckley.1997` per raw metadata line 94 (retaining `Aus-MtRead.Cook.2006`; using first column `trsgi3` for Central Andes 6 & 9; noting PAGES 2k austral-summer chronologies are typically assigned to the calendar year in which growth begins, which can introduce a 0-1 yr offset relative to boreal summers), the {sh_summary['1699']['n_sites']} retained SH tree-ring records with data in 1699 CE show a mixed signal (mean $z = {sh_summary['1699']['mean_z']:+.3f}$: Central Andes `{min(sam_1699_vals):+.3f}` to `{max(sam_1699_vals):+.3f}`; Tasmania/NZ `{min(aus_1699_vals):+.3f}` to `{max(aus_1699_vals):+.3f}`).

---

## Programmatically Verified Tables

### 1. Positive Control Calibration & NTREND M1 5-Region Detection-Power Audit ({YR_MIN}-{YR_MAX} CE)
| Event | NTREND $Z_{{\\text{{cov}}}}$ | NTREND Stouffer $Z$ | NTREND Hom $p_{{\\text{{all}}}}$ | NTREND Het $p_{{\\text{{all}}}}$ | Schneider $Z_{{\\text{{cov}}}}$ | NTREND Raw Neg |
|---|---:|---:|---:|---:|---:|---:|
{pos_tbl}

### 2. Specification-Specific Record-Wide FWER for 1699 CE (20,000 VAR(1) Draws)
| Specification | 1699 $Z_{{\\text{{cov}}}}$ | Rank | Top Orphan (Z) | Hom $p_{{\\text{{all}}}}$ | Hom $p_{{\\text{{orph}}}}$ | Het $p_{{\\text{{all}}}}$ | Het $p_{{\\text{{orph}}}}$ |
|---|---:|---:|---|---:|---:|---:|---:|
{spec_tbl}

### 3. Conditional Catalog Matching & Circular Enrichment ({YR_MIN}-{YR_MAX} CE)
| Network & Threshold | Total | Volcanic `[E-2..E+3]` | Base Rate | Fisher $p$ | Circ. Re-est $p$ | Holm $p$ | Fixed-$Z_{{\\text{{cov}}}}$ Circ. $p$ | Re-est Tot Med [IQR] | Orph (`m5p2` all / $\\ge 3$ TgS) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| NTREND $Z_{{\\text{{cov}}}} \\le -2.5$ | {nt25['total']} | {nt25['volcanic_m3p2']} ({100*nt25['volcanic_frac_m3p2']:.1f}%) | {100*nt_comp['volc_base_rate_m3p2']:.1f}% | {nt25['fisher_p_greater']:.5f} | {nt25['circular_reest_p']:.5f} | {nt25['circular_reest_holm_p']:.5f} | {nt25['circular_fixed_p']:.5f} | {nt25['reest_total_exceedances_med_iqr'][0]} [{nt25['reest_total_exceedances_med_iqr'][1]}-{nt25['reest_total_exceedances_med_iqr'][2]}] | {nt25['orphan_m5p2_all_vssi']} / {nt25['orphan_m5p2_vssi_ge3']} |
| NTREND $Z_{{\\text{{cov}}}} \\le -3.0$ | {nt30['total']} | {nt30['volcanic_m3p2']} ({100*nt30['volcanic_frac_m3p2']:.1f}%) | {100*nt_comp['volc_base_rate_m3p2']:.1f}% | {nt30['fisher_p_greater']:.5f} | {nt30['circular_reest_p']:.5f} | {nt30['circular_reest_holm_p']:.5f} | {nt30['circular_fixed_p']:.5f} | {nt30['reest_total_exceedances_med_iqr'][0]} [{nt30['reest_total_exceedances_med_iqr'][1]}-{nt30['reest_total_exceedances_med_iqr'][2]}] | {nt30['orphan_m5p2_all_vssi']} / {nt30['orphan_m5p2_vssi_ge3']} |
| NTREND $Z_{{\\text{{cov}}}} \\le -3.5$ | {nt35['total']} | {nt35['volcanic_m3p2']} ({100*nt35['volcanic_frac_m3p2']:.1f}%) | {100*nt_comp['volc_base_rate_m3p2']:.1f}% | {nt35['fisher_p_greater']:.5f} | {nt35['circular_reest_p']:.5f} | {nt35['circular_reest_holm_p']:.5f} | {nt35['circular_fixed_p']:.5f} | {nt35['reest_total_exceedances_med_iqr'][0]} [{nt35['reest_total_exceedances_med_iqr'][1]}-{nt35['reest_total_exceedances_med_iqr'][2]}] | {nt35['orphan_m5p2_all_vssi']} / {nt35['orphan_m5p2_vssi_ge3']} |
| Schneider $Z_{{\\text{{cov}}}} \\le -2.5$ | {sc25['total']} | {sc25['volcanic_m3p2']} ({100*sc25['volcanic_frac_m3p2']:.1f}%) | {100*sch_comp['volc_base_rate_m3p2']:.1f}% | {sc25['fisher_p_greater']:.5f} | {sc25['circular_reest_p']:.5f} | {sc25['circular_reest_holm_p']:.5f} | {sc25['circular_fixed_p']:.5f} | {sc25['reest_total_exceedances_med_iqr'][0]} [{sc25['reest_total_exceedances_med_iqr'][1]}-{sc25['reest_total_exceedances_med_iqr'][2]}] | {sc25['orphan_m5p2_all_vssi']} / {sc25['orphan_m5p2_vssi_ge3']} |
| Schneider $Z_{{\\text{{cov}}}} \\le -3.0$ | {sc30['total']} | {sc30['volcanic_m3p2']} ({100*sc30['volcanic_frac_m3p2']:.1f}%) | {100*sch_comp['volc_base_rate_m3p2']:.1f}% | {sc30['fisher_p_greater']:.5f} | {sc30['circular_reest_p']:.5f} | {sc30['circular_reest_holm_p']:.5f} | {sc30['circular_fixed_p']:.5f} | {sc30['reest_total_exceedances_med_iqr'][0]} [{sc30['reest_total_exceedances_med_iqr'][1]}-{sc30['reest_total_exceedances_med_iqr'][2]}] | {sc30['orphan_m5p2_all_vssi']} / {sc30['orphan_m5p2_vssi_ge3']} |
| Schneider $Z_{{\\text{{cov}}}} \\le -3.5$ | {sc35['total']} | {sc35['volcanic_m3p2']} ({100*sc35['volcanic_frac_m3p2']:.1f}%) | {100*sch_comp['volc_base_rate_m3p2']:.1f}% | {sc35['fisher_p_greater']:.5f} | {sc35['circular_reest_p']:.5f} | {sc35['circular_reest_holm_p']:.5f} | {sc35['circular_fixed_p']:.5f} | {sc35['reest_total_exceedances_med_iqr'][0]} [{sc35['reest_total_exceedances_med_iqr'][1]}-{sc35['reest_total_exceedances_med_iqr'][2]}] | {sc35['orphan_m5p2_all_vssi']} / {sc35['orphan_m5p2_vssi_ge3']} |

### 4. The 1694-1701 CE Trajectory & Pre-1693 Event-Excluded Baseline
| Year | NTREND NH (°C) | NTREND $Z_{{\\text{{cov}}}}$ | Schneider $Z_{{\\text{{cov}}}}$ | NTREND MXD Neg (M1) | Pre-1693 MXD Neg (M1-SD Med) | `eVolv2k` v4 |
|---:|---:|---:|---:|---:|---:|---:|
{traj_tbl}

---

## Reproducibility & References

Run `scripts/run_full_audit.py` to regenerate `REPORT.md`, `results/summary_metrics.json`, `results/annual_scores_750_1898.csv`, `results/orphan_shock_catalog.csv`, `results/trajectory_1690_1704.csv`, `results/pre1693_baseline_1693_1702.csv`, `results/major_eruption_lags.csv`, `results/earthdex_chart_data.csv`, and `figures/orphan_shocks_summary.png`.

- Buntgen, U. et al. (2020). Prominent role of volcanism in Common Era climate variability and human history. *Dendrochronologia*, 64, 125757.
- Buntgen, U. et al. (2021). The influence of decision-making in tree ring-based climate reconstructions. *Nature Communications*, 12, 3411.
- D'Arrigo, R. et al. (2020). Complexity in crisis: The volcanic cold pulse of the 1690s and the consequences of Scotland's failure to cope. *Journal of Volcanology and Geothermal Research*, 389, 106746.
- Guillet, S. et al. (2017). Climate response to the Samalas volcanic eruption in 1257 revealed by proxy records. *Nature Geoscience*, 10, 123-128.
- PAGES 2k Consortium (2017). A global multiproxy database for temperature reconstructions of the Common Era. *Scientific Data*, 4, 170088.
- Schneider, L. et al. (2015). Revising midlatitude summer temperatures back to A.D. 600 based on a wood density network. *Geophysical Research Letters*, 42, 4556-4562.
- Sigl, M. & Toohey, M. (2024). Volcanic stratospheric sulfur injections from 500 BCE to 1900 CE, eVolv2k_version4. PANGAEA, doi:10.1594/PANGAEA.971968.
- Wilson, R. et al. (2016). Last millennium northern hemisphere summer temperatures from tree rings: Part I: The long term context. *Quaternary Science Reviews*, 134, 1-18.
"""

with open(f"{BASE}/REPORT.md", "w") as f:
    f.write(report_md)
print("v5 complete: REPORT.md, summary_metrics.json, all CSVs, and figure regenerated dynamically.")
