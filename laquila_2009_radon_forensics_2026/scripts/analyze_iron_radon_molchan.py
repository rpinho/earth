#!/usr/bin/env python3
"""Track 1: Retrospective causal Molchan error-diagram audit of INGV IRON radon stations (2009-2021).
Fixes all adversarial court findings:
  - Filters INGV catalog strictly to EventType == 'earthquake'
  - Exact Molchan Area Skill Score identity: ASS = (1 - pi) * (AUROC - 0.5)
  - Calendar-day circular time-shift permutations on the FULL contiguous daily grid (no gap compression!)
  - Strictly causal predictor selection (station temp included ONLY if >=50% present in initial 180d)
  - Evaluates raw radon on BOTH full raw mask AND exact matched detrended mask for apples-to-apples comparison
  - Keeps zero-valued radon readings (rn >= 0, since log1p supports zero)
"""
import json
import pathlib
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.linear_model import Ridge

ROOT = pathlib.Path(__file__).resolve().parent.parent
IRON_DIR = ROOT / "data/iron"
ERA5_DIR = ROOT / "data/era5"

eq_raw = pd.read_csv(ROOT / "data/ingv_apennines_2005_2026.txt", sep="|")
eq = eq_raw[eq_raw["EventType"] == "earthquake"].copy()
eq["Time"] = pd.to_datetime(eq["Time"], format="mixed", utc=True)
eq["date"] = eq["Time"].dt.floor("D")

st_meta = pd.read_csv(IRON_DIR / "stations.csv", sep=";", encoding="utf-8-sig")
st_meta["Latitude"] = pd.to_numeric(st_meta["Latitude"], errors="coerce")
st_meta["Longitude"] = pd.to_numeric(st_meta["Longitude"], errors="coerce")
st_coords = {r["Station_Code"]: (float(r["Latitude"]), float(r["Longitude"]), str(r["Installation_Type"]))
             for _, r in st_meta.iterrows()}

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

def build_win_max(score, lead_days=14):
    n = len(score)
    win_max = np.full(n, np.nan)
    for u in range(lead_days, n):
        seg = score[u - lead_days:u]
        if np.any(np.isfinite(seg)):
            win_max[u] = np.nanmax(seg)
    return win_max

def exact_molchan_ass(s_valid, y_valid):
    """Exact full-threshold trapezoidal Molchan ASS = (1 - pi) * (AUROC - 0.5)."""
    m = len(s_valid)
    k = int(np.sum(y_valid))
    if k == 0 or k == m:
        return None, None
    ranks = rankdata(s_valid)
    auroc = (float(np.sum(ranks[y_valid])) - k * (k + 1) / 2.0) / (k * (m - k))
    pi = k / m
    ass = (1.0 - pi) * (auroc - 0.5)
    return ass, auroc

def molchan_curve(win_max, y_target):
    mask = np.isfinite(win_max)
    s_use = win_max[mask]
    y_use = y_target[mask].astype(bool)
    if np.sum(y_use) == 0 or len(s_use) < 60:
        return None, None
    qs = np.unique(np.quantile(s_use, np.linspace(1.0, 0.0, 101)))[::-1]
    taus, nus = [0.0], [1.0]
    for thr in qs:
        alarm = s_use >= thr
        taus.append(float(np.mean(alarm)))
        nus.append(1.0 - float(np.mean(alarm[y_use])))
    taus.append(1.0); nus.append(0.0)
    taus, nus = np.array(taus), np.array(nus)
    order = np.argsort(taus)
    return taus[order], nus[order]

def calendar_circular_shift_test(win_max, y_target, n_perm=2000, seed=42):
    """Calendar-day circular time-shift test: shifts y_target on the FULL contiguous calendar grid
    (preserving calendar gaps & seasonal alignment), then restricts to valid (non-NaN) days!
    Only keeps shifts where at least 1 shifted target lands on a valid day."""
    mask = np.isfinite(win_max)
    n_cal = len(win_max)
    s_valid = win_max[mask]
    y_obs = y_target[mask].astype(bool)
    n_eq_obs = int(np.sum(y_obs))
    m_valid = len(s_valid)
    if n_eq_obs == 0 or m_valid < 60:
        return None

    obs_ass, obs_auroc = exact_molchan_ass(s_valid, y_obs)
    ranks = rankdata(s_valid)

    rng = np.random.default_rng(seed)
    valid_shifts = np.arange(30, n_cal - 30)
    if len(valid_shifts) == 0:
        return None
    shifts = valid_shifts if len(valid_shifts) <= n_perm else rng.choice(valid_shifts, size=n_perm, replace=False)

    null_ass = []
    null_ass_fixed_k = []
    for sh in shifts:
        y_sh_full = np.roll(y_target, int(sh))
        yb = y_sh_full[mask].astype(bool)
        k = int(np.sum(yb))
        if k == 0 or k == m_valid:
            continue
        auroc = (float(np.sum(ranks[yb])) - k * (k + 1) / 2.0) / (k * (m_valid - k))
        val = (1.0 - k / m_valid) * (auroc - 0.5)
        null_ass.append(val)
        if k == n_eq_obs:
            null_ass_fixed_k.append(val)

    if len(null_ass) < 50:
        return None
    null_arr = np.asarray(null_ass)
    p_1sided = float((np.sum(null_arr >= obs_ass - 1e-12) + 1) / (len(null_arr) + 1))
    p_fixed_k = None
    if len(null_ass_fixed_k) >= 30:
        arr_fk = np.asarray(null_ass_fixed_k)
        p_fixed_k = round(float((np.sum(arr_fk >= obs_ass - 1e-12) + 1) / (len(arr_fk) + 1)), 5)
    return {
        "obs_ass": round(obs_ass, 4),
        "auroc": round(obs_auroc, 4),
        "null_mean_ass": round(float(np.mean(null_arr)), 4),
        "null_sd_ass": round(float(np.std(null_arr)), 4),
        "p_circ_1sided": round(p_1sided, 5),
        "p_circ_fixed_k_1sided": p_fixed_k,
        "n_shifts_fixed_k": int(len(null_ass_fixed_k)),
        "n_shifts_used": int(len(null_arr)),
        "n_eq_days": n_eq_obs,
        "n_valid_days": m_valid,
    }

STATIONS = ["CTTR", "CMPL", "FRME", "MURB", "PTRL", "NRCA", "SSFR"]
station_results = []
molchan_curves_out = {}

for code in STATIONS:
    lat, lon, inst_type = st_coords[code]
    rdf = pd.read_csv(IRON_DIR / f"Radon_Time_Serie_of_{code}.csv", sep=";", encoding="utf-8-sig")
    rdf["Date"] = pd.to_datetime(rdf["Date"], errors="coerce", utc=True)
    rdf = rdf.dropna(subset=["Date"])
    rn_col = [c for c in rdf.columns if "corrected" in c.lower()][0]
    rdf["rn"] = pd.to_numeric(rdf[rn_col], errors="coerce")
    rdf = rdf[rdf["rn"] >= 0].copy()  # keep zero readings (log1p supports 0)
    rdf["date"] = rdf["Date"].dt.floor("D")
    daily_rn = rdf.groupby("date")["rn"].median().rename("rn")

    mdf = pd.read_csv(IRON_DIR / f"Meteo_Time_Serie_of_{code}.csv", sep=";", encoding="utf-8-sig")
    mdf["Date"] = pd.to_datetime(mdf["Date"], errors="coerce", utc=True)
    mdf = mdf.dropna(subset=["Date"])
    t_col = [c for c in mdf.columns if "temp" in c.lower()][0]
    mdf["st_temp"] = pd.to_numeric(mdf[t_col], errors="coerce")
    mdf["date"] = mdf["Date"].dt.floor("D")
    daily_st = mdf.groupby("date")[["st_temp"]].mean()

    ej = json.loads((ERA5_DIR / f"era5_daily_{code}.json").read_text())["daily"]
    edf = pd.DataFrame({
        "date": pd.to_datetime(ej["time"], utc=True),
        "era_temp": ej["temperature_2m_mean"],
        "era_rain": ej["precipitation_sum"],
        "era_pres": ej["surface_pressure_mean"],
        "era_wind": ej["wind_speed_10m_max"],
    }).set_index("date")
    edf["era_dpres"] = edf["era_pres"].diff()
    edf["era_rain3d"] = edf["era_rain"].rolling(3, min_periods=1).sum()

    d_start, d_end = daily_rn.index.min(), daily_rn.index.max()
    idx = pd.date_range(d_start, d_end, freq="D", tz="UTC")
    df_s = pd.DataFrame(index=idx).join(daily_rn).join(daily_st).join(edf)
    df_s["log_rn"] = np.log1p(df_s["rn"])
    doy = df_s.index.dayofyear.values
    df_s["sin1"] = np.sin(2 * np.pi * doy / 365.25)
    df_s["cos1"] = np.cos(2 * np.pi * doy / 365.25)
    df_s["sin2"] = np.sin(4 * np.pi * doy / 365.25)
    df_s["cos2"] = np.cos(4 * np.pi * doy / 365.25)

    # Raw causal rolling z-score
    roll_m = df_s["log_rn"].shift(1).rolling(90, min_periods=30).mean()
    roll_s = df_s["log_rn"].shift(1).rolling(90, min_periods=30).std()
    df_s["z_raw"] = (df_s["log_rn"] - roll_m) / roll_s.replace(0, np.nan)

    # Strictly causal feature selection: use st_temp ONLY if >=50% available in first 180 days!
    feat_cols = ["sin1", "cos1", "sin2", "cos2", "era_temp", "era_pres", "era_dpres", "era_rain3d", "era_wind"]
    if df_s["st_temp"].iloc[:180].notna().mean() >= 0.50:
        feat_cols.append("st_temp")

    X_all = df_s[feat_cols].ffill(limit=3).values
    y_all = df_s["log_rn"].values
    valid_rows = np.isfinite(y_all) & np.all(np.isfinite(X_all), axis=1)
    n_days = len(df_s)
    resid = np.full(n_days, np.nan)
    model = mu_x = sd_x = None
    for t in range(180, n_days):
        if (t - 180) % 30 == 0:
            tr = valid_rows[:t]
            if np.sum(tr) >= 120:
                X_tr, y_tr = X_all[:t][tr], y_all[:t][tr]
                mu_x = X_tr.mean(axis=0)
                sd_x = X_tr.std(axis=0)
                sd_x[sd_x == 0] = 1.0
                model = Ridge(alpha=10.0)
                model.fit((X_tr - mu_x) / sd_x, y_tr)
        if model is not None and valid_rows[t]:
            resid[t] = y_all[t] - model.predict((X_all[t:t+1] - mu_x) / sd_x)[0]

    ok_res = np.isfinite(resid)
    r2_oos = float(1.0 - np.sum(resid[ok_res]**2) / np.sum((y_all[ok_res] - np.mean(y_all[ok_res]))**2)) if np.sum(ok_res) > 100 else None
    df_s["resid"] = resid
    res_m = df_s["resid"].shift(1).rolling(90, min_periods=30).mean()
    res_s = df_s["resid"].shift(1).rolling(90, min_periods=30).std()
    df_s["z_detrend"] = (df_s["resid"] - res_m) / res_s.replace(0, np.nan)

    d_eq = haversine_km(lat, lon, eq["Latitude"].values, eq["Longitude"].values)
    eq_100 = eq[(eq["Magnitude"] >= 4.0) & (d_eq <= 100.0) & (eq["date"] >= d_start) & (eq["date"] <= d_end)]
    eq_dob = eq[(eq["Magnitude"] >= 3.5) & (d_eq <= np.power(10.0, 0.43 * eq["Magnitude"].values)) & (eq["date"] >= d_start) & (eq["date"] <= d_end)]

    def make_target_vec(edf_sub, dec_days=14):
        days = sorted(edf_sub["date"].unique())
        kept = []
        for d in days:
            if not kept or (d - kept[-1]).days >= dec_days:
                kept.append(d)
        return df_s.index.isin(kept).astype(int), len(kept), len(days)

    y_100, n_100_dec, n_100_raw = make_target_vec(eq_100, 14)
    y_dob, n_dob_dec, n_dob_raw = make_target_vec(eq_dob, 14)

    wm_raw = build_win_max(df_s["z_raw"].values, 14)
    wm_det = build_win_max(df_s["z_detrend"].values, 14)
    # Matched raw: restrict wm_raw to the exact valid mask of wm_det for apples-to-apples comparison!
    wm_raw_matched = np.where(np.isfinite(wm_det), wm_raw, np.nan)

    res_raw = calendar_circular_shift_test(wm_raw, y_100, n_perm=2000, seed=42)
    res_raw_m = calendar_circular_shift_test(wm_raw_matched, y_100, n_perm=2000, seed=42)
    res_det = calendar_circular_shift_test(wm_det, y_100, n_perm=2000, seed=42)
    res_dob = calendar_circular_shift_test(wm_det, y_dob, n_perm=2000, seed=42)

    tr, nr = molchan_curve(wm_raw, y_100)
    td, nd = molchan_curve(wm_det, y_100)
    if td is not None:
        molchan_curves_out[code] = {
            "raw_tau": [round(float(x), 4) for x in tr], "raw_nu": [round(float(x), 4) for x in nr],
            "det_tau": [round(float(x), 4) for x in td], "det_nu": [round(float(x), 4) for x in nd],
        }

    rec = {
        "station": code, "lat": lat, "lon": lon, "installation_type": inst_type,
        "date_start": str(d_start.date()), "date_end": str(d_end.date()),
        "n_radon_days": int(df_s["rn"].notna().sum()),
        "used_st_temp": "st_temp" in feat_cols,
        "meteo_seasonal_r2_oos": round(r2_oos, 4) if r2_oos is not None else None,
        "n_eq_m4_100km_declustered_total": n_100_dec,
        "raw_m4_100km": res_raw,
        "raw_matched_m4_100km": res_raw_m,
        "detrend_m4_100km": res_det,
        "detrend_dobrovolsky_m35": res_dob,
    }
    station_results.append(rec)
    print(f"[{code}] ({rec['n_radon_days']}d, {inst_type}, st_T={rec['used_st_temp']}) R2={rec['meteo_seasonal_r2_oos']} | "
          f"RAW(n={res_raw['n_eq_days'] if res_raw else 0}) ASS={res_raw['obs_ass'] if res_raw else None} p={res_raw['p_circ_1sided'] if res_raw else None} | "
          f"RAW_MATCH(n={res_raw_m['n_eq_days'] if res_raw_m else 0}) ASS={res_raw_m['obs_ass'] if res_raw_m else None} | "
          f"DET(n={res_det['n_eq_days'] if res_det else 0}) ASS={res_det['obs_ass'] if res_det else None} p={res_det['p_circ_1sided'] if res_det else None}")

def bh_fdr(pvals):
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    q = np.empty(m)
    prev = 1.0
    for rank_idx in range(m - 1, -1, -1):
        i = order[rank_idx]
        val = min(prev, p[i] * m / (rank_idx + 1))
        q[i] = val
        prev = val
    return q

for key in ["raw_m4_100km", "raw_matched_m4_100km", "detrend_m4_100km", "detrend_dobrovolsky_m35"]:
    valid_recs = [r for r in station_results if r[key] is not None]
    if valid_recs:
        qs = bh_fdr([r[key]["p_circ_1sided"] for r in valid_recs])
        for r, q in zip(valid_recs, qs):
            r[key]["q_bh"] = round(float(q), 5)

eval6 = [r for r in station_results if r["detrend_m4_100km"] is not None]
summary = {
    "n_stations_total": len(station_results),
    "n_stations_primary_eval": len(eval6),
    "total_radon_days_7st": sum(r["n_radon_days"] for r in station_results),
    "mean_r2_7st": round(float(np.mean([r["meteo_seasonal_r2_oos"] for r in station_results])), 4),
    "mean_r2_6eval": round(float(np.mean([r["meteo_seasonal_r2_oos"] for r in eval6])), 4),
    "mean_raw_ass_6eval": round(float(np.mean([r["raw_m4_100km"]["obs_ass"] for r in eval6])), 4),
    "mean_raw_matched_ass_6eval": round(float(np.mean([r["raw_matched_m4_100km"]["obs_ass"] for r in eval6])), 4),
    "mean_detrend_ass_6eval": round(float(np.mean([r["detrend_m4_100km"]["obs_ass"] for r in eval6])), 4),
    "mean_dobrovolsky_ass_7st": round(float(np.mean([r["detrend_dobrovolsky_m35"]["obs_ass"] for r in station_results if r["detrend_dobrovolsky_m35"]])), 4),
    "stations_passing_bh_raw": sum(1 for r in eval6 if r["raw_m4_100km"]["q_bh"] < 0.05),
    "stations_passing_bh_detrend": sum(1 for r in eval6 if r["detrend_m4_100km"]["q_bh"] < 0.05),
    "stations_passing_bh_dobrovolsky": sum(1 for r in station_results if r["detrend_dobrovolsky_m35"] and r["detrend_dobrovolsky_m35"]["q_bh"] < 0.05),
    "stations": station_results,
    "molchan_curves": molchan_curves_out,
}
print("\n=== UPGRADED IRON RADON SUMMARY ===")
print(json.dumps({k: v for k, v in summary.items() if k not in ("stations", "molchan_curves")}, indent=2))
(ROOT / "results/iron_radon_molchan.json").write_text(json.dumps(summary, indent=2))
