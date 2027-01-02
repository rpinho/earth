#!/usr/bin/env python3
"""Planetary Multi-Messenger Solar-Ionosphere-Ground Tomography Analysis.

Analyzes real archival data from 5 keyless Tier-A physical hardware networks
across 4 major Solar Cycle 25 geomagnetic storms (2024-2025):
  1. NOAA GOES-16 XRS L2 (1-min solar X-ray irradiance)
  2. e-CALLISTO Global Solar Radio Network (raw FITS solar radio bursts)
  3. NASA SPDF High-Res OMNI 1-min (L1 solar wind, IMF Bz, SYM-H)
  4. NMDB Neutron Monitor Database (10-min cosmic rays across 6 rigidity cutoffs)
  5. INTERMAGNET HAPI 3.1 (1-min vector magnetometers across 12 global stations)

Outputs:
  data/tomography_results.json  (complete structured statistical results)
"""

from __future__ import annotations

import json
import math
import pathlib

import numpy as np
import pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

AU_KM = 149_597_870.7
# IGRF-13/14 centered dipole north pole (2024-2025): 80.7N, 72.7W (-72.7E)
DIPOLE_LAT_DEG = 80.7
DIPOLE_LON_DEG = -72.7


def dipole_mlat(lat_deg: float, lon_deg: float) -> float:
    """Compute centered geomagnetic dipole latitude (MLAT) in degrees."""
    lat_r = math.radians(lat_deg)
    lon_r = math.radians(lon_deg)
    p_lat = math.radians(DIPOLE_LAT_DEG)
    p_lon = math.radians(DIPOLE_LON_DEG)
    sin_m = (
        math.sin(lat_r) * math.sin(p_lat)
        + math.cos(lat_r) * math.cos(p_lat) * math.cos(lon_r - p_lon)
    )
    sin_m = max(-1.0, min(1.0, sin_m))
    return round(math.degrees(math.asin(sin_m)), 2)


def load_metadata() -> dict:
    return json.loads((DATA_DIR / "metadata.json").read_text())


def resample_10m(df: pd.DataFrame, ts_col: str = "timestamp_utc") -> pd.DataFrame:
    out = df.copy()
    out[ts_col] = pd.to_datetime(out[ts_col], utc=True)
    out = out.set_index(ts_col).resample("10min").mean(numeric_only=True)
    return out


def _xcorr_curve(a: np.ndarray, b: np.ndarray, lags: np.ndarray) -> np.ndarray:
    n = len(a)
    corrs = np.full(len(lags), np.nan, dtype=float)
    for i, k in enumerate(lags):
        if k >= 0:
            a_s, b_s = a[: n - k], b[k:]
        else:
            a_s, b_s = a[-k:], b[: n + k]
        if len(a_s) < 20:
            continue
        am = a_s - np.mean(a_s)
        bm = b_s - np.mean(b_s)
        denom = math.sqrt(float(np.dot(am, am) * np.dot(bm, bm)))
        if denom <= 1e-12:
            continue
        corrs[i] = float(np.dot(am, bm) / denom)
    return corrs


def _shift_series(x: np.ndarray, k: int) -> np.ndarray:
    """Shift x by +k bins so y[t] aligns with x[t - k] (edge-padded)."""
    n = len(x)
    out = np.empty(n, dtype=float)
    if k == 0:
        return x.copy()
    if k > 0:
        out[:k] = x[0]
        out[k:] = x[: n - k]
    else:
        kk = -k
        out[: n - kk] = x[kk:]
        out[n - kk :] = x[-1]
    return out


def _sim_ar1_matrix(rng: np.random.Generator, n_boot: int, n: int, phi: float, sigma_innov: float) -> np.ndarray:
    sigma_stat = sigma_innov / math.sqrt(max(1.0 - phi ** 2, 1e-4))
    z = rng.normal(0.0, sigma_innov, size=(n_boot, n))
    z[:, 0] = rng.normal(0.0, sigma_stat, size=n_boot)
    out = np.empty_like(z)
    out[:, 0] = z[:, 0]
    for t in range(1, n):
        out[:, t] = phi * out[:, t - 1] + z[:, t]
    return out


def _fit_ar1(resid: np.ndarray) -> tuple[float, float]:
    r0 = resid[:-1] - np.mean(resid[:-1])
    r1 = resid[1:] - np.mean(resid[1:])
    denom = math.sqrt(float(np.dot(r0, r0) * np.dot(r1, r1)))
    phi = float(np.dot(r0, r1) / denom) if denom > 1e-12 else 0.0
    phi = max(0.0, min(0.98, phi))
    innov = resid[1:] - phi * resid[:-1]
    return phi, float(np.std(innov))


def xcorr_lag_and_ar1_bootstrap(
    x: np.ndarray,
    y: np.ndarray,
    dt_min: float,
    max_lag_bins: int,
    n_boot: int = 1000,
    seed: int = 42,
) -> dict:
    """Compute Pearson cross-correlation lag tau where positive tau means y lags x:
    corr(x[t], y[t + k]) maximized over k in [-max_lag_bins, +max_lag_bins].

    Estimates 95% CIs via a symmetric bivariate AR(1) residual bootstrap around the
    aligned common-signal model (perturbing both x and y with their respective AR(1)
    residual processes so driver noise is not ignored).
    """
    valid = np.isfinite(x) & np.isfinite(y)
    n_val = int(np.sum(valid))
    if n_val < 30:
        return {
            "lag_min": None,
            "r_peak": None,
            "ci95_low_min": None,
            "ci95_high_min": None,
            "r_ci95_low": None,
            "r_ci95_high": None,
            "resid_phi1": None,
            "n_valid": n_val,
        }

    idx = np.arange(len(x))
    xv = np.interp(idx, idx[valid], x[valid])
    yv = np.interp(idx, idx[valid], y[valid])
    n = len(xv)
    lags = np.arange(-max_lag_bins, max_lag_bins + 1)

    curve = _xcorr_curve(xv, yv, lags)
    best_i = int(np.nanargmax(curve))
    best_k = int(lags[best_i])
    best_lag_min = float(best_k * dt_min)
    best_r = float(curve[best_i])

    # Symmetric aligned regressions: y on shifted x, and x on inversely shifted y
    x_al = _shift_series(xv, best_k)
    y_al = _shift_series(yv, -best_k)

    def lin_hat(src: np.ndarray, tgt: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        sm = src - np.mean(src)
        tm = tgt - np.mean(tgt)
        v = float(np.dot(sm, sm))
        b = float(np.dot(sm, tm) / v) if v > 1e-12 else 0.0
        a = float(np.mean(tgt) - b * np.mean(src))
        hat = a + b * src
        return hat, tgt - hat

    y_hat, res_y = lin_hat(x_al, yv)
    x_hat, res_x = lin_hat(y_al, xv)

    phi_y, sig_y = _fit_ar1(res_y)
    phi_x, sig_x = _fit_ar1(res_x)

    # Split total residual variance across both channels (1/sqrt(2) each) so total pair variance matches data
    scale = 1.0 / math.sqrt(2.0)
    rng = np.random.default_rng(seed)
    eps_y = _sim_ar1_matrix(rng, n_boot, n, phi_y, sig_y * scale)
    eps_x = _sim_ar1_matrix(rng, n_boot, n, phi_x, sig_x * scale)

    boot_lags = np.empty(n_boot, dtype=float)
    boot_rs = np.empty(n_boot, dtype=float)
    for b_idx in range(n_boot):
        xb = x_hat + eps_x[b_idx]
        yb = y_hat + eps_y[b_idx]
        c_b = _xcorr_curve(xb, yb, lags)
        bi = int(np.nanargmax(c_b))
        boot_lags[b_idx] = float(lags[bi] * dt_min)
        boot_rs[b_idx] = float(c_b[bi])

    return {
        "lag_min": round(best_lag_min, 1),
        "r_peak": round(best_r, 4),
        "ci95_low_min": round(float(np.percentile(boot_lags, 2.5)), 1),
        "ci95_high_min": round(float(np.percentile(boot_lags, 97.5)), 1),
        "r_ci95_low": round(float(np.percentile(boot_rs, 2.5)), 4),
        "r_ci95_high": round(float(np.percentile(boot_rs, 97.5)), 4),
        "resid_phi1": round(phi_y, 3),
        "n_valid": n_val,
    }


def detect_storm_shock(omni_df: pd.DataFrame, sym_h_min_ts: pd.Timestamp) -> pd.Timestamp:
    """Objectively locate the storm-driving ICME shock arrival within
    [SYM_H_min - 25h, SYM_H_min - 30m] as the sharpest interplanetary shock jump
    maximizing a composite 30-min step score in dynamic pressure (P_dyn) and
    solar wind speed (V_sw) / IMF magnitude (B_mag).
    """
    win = omni_df[
        (omni_df["timestamp_utc"] >= sym_h_min_ts - pd.Timedelta(hours=25))
        & (omni_df["timestamp_utc"] <= sym_h_min_ts - pd.Timedelta(minutes=30))
    ].copy().reset_index(drop=True)
    if len(win) < 120:
        return sym_h_min_ts - pd.Timedelta(hours=8)

    # Trailing 60-min median before candidate minute vs leading 20-min median after
    p_pre = win["P_dyn_nPa"].rolling(60, min_periods=15).median().shift(5)
    p_post = win["P_dyn_nPa"].iloc[::-1].rolling(20, min_periods=5).median().iloc[::-1]
    v_pre = win["V_sw_kms"].rolling(60, min_periods=15).median().shift(5)
    v_post = win["V_sw_kms"].iloc[::-1].rolling(20, min_periods=5).median().iloc[::-1]
    b_pre = win["B_mag_nT"].rolling(60, min_periods=15).median().shift(5)
    b_post = win["B_mag_nT"].iloc[::-1].rolling(20, min_periods=5).median().iloc[::-1]

    dp = (p_post - p_pre).clip(lower=0.0).fillna(0.0)
    dv = (v_post - v_pre).clip(lower=0.0).fillna(0.0)
    db = (b_post - b_pre).clip(lower=0.0).fillna(0.0)

    # Standardized shock-front score (physical ICME fast-forward shock jumps P_dyn, V_sw, B_mag simultaneously)
    score = (dp / 8.0) + (dv / 100.0) + (db / 8.0)
    # Require genuine compressed sheath/shock amplitude
    valid_shock = (p_post >= 8.0) | (b_post >= 15.0)
    score = score.where(valid_shock, 0.0)
    best_idx = int(score.idxmax())
    return win.loc[best_idx, "timestamp_utc"]


def analyze_storm(storm: dict, im_stations: list[dict], nmdb_stations: list[dict]) -> dict:
    sid = storm["id"]
    goes_df = pd.read_csv(DATA_DIR / f"{sid}_goes16_xrs.csv")
    omni_df = pd.read_csv(DATA_DIR / f"{sid}_omni_1m.csv")
    nmdb_df = pd.read_csv(DATA_DIR / f"{sid}_nmdb_10m.csv")
    im_df = pd.read_csv(DATA_DIR / f"{sid}_intermagnet_1m.csv")
    ecall = json.loads((DATA_DIR / f"{sid}_ecallisto_bursts.json").read_text())

    goes_df["timestamp_utc"] = pd.to_datetime(goes_df["timestamp_utc"], utc=True)
    omni_df["timestamp_utc"] = pd.to_datetime(omni_df["timestamp_utc"], utc=True)
    nmdb_df["timestamp_utc"] = pd.to_datetime(nmdb_df["timestamp_utc"], utc=True)
    im_df["timestamp_utc"] = pd.to_datetime(im_df["timestamp_utc"], utc=True)

    # 1. Peak geomagnetic storm (SYM-H minimum) and objective ICME shock arrival
    sym_h_min = float(omni_df["SYM_H_nT"].min())
    sym_h_min_ts = omni_df.loc[omni_df["SYM_H_nT"].idxmin(), "timestamp_utc"]
    shock_ts = detect_storm_shock(omni_df, sym_h_min_ts)

    # Clean pre-shock quiet baseline: 18 hours immediately preceding [shock - 2h]
    # (avoids earlier unrelated disturbances on day 1 such as Oct 8 SYM-H -155 nT)
    base_start = max(omni_df["timestamp_utc"].min(), shock_ts - pd.Timedelta(hours=20))
    base_end = shock_ts - pd.Timedelta(hours=2)
    base_symh_min = float(
        omni_df[(omni_df["timestamp_utc"] >= base_start) & (omni_df["timestamp_utc"] <= base_end)]["SYM_H_nT"].min()
    )

    # 2. Objective causal parent solar flare in [shock_ts - 72h, shock_ts - 18h]
    g_parent = goes_df[
        (goes_df["timestamp_utc"] >= shock_ts - pd.Timedelta(hours=72))
        & (goes_df["timestamp_utc"] <= shock_ts - pd.Timedelta(hours=18))
    ]
    if len(g_parent) > 0:
        gp_idx = g_parent["xrsb_flux_wm2"].idxmax()
        parent_flare_ts = g_parent.loc[gp_idx, "timestamp_utc"]
        parent_flare_flux = float(g_parent.loc[gp_idx, "xrsb_flux_wm2"])
    else:
        gp_idx = goes_df["xrsb_flux_wm2"].idxmax()
        parent_flare_ts = goes_df.loc[gp_idx, "timestamp_utc"]
        parent_flare_flux = float(goes_df.loc[gp_idx, "xrsb_flux_wm2"])

    flare_hint = pd.Timestamp(storm["flare_hint_utc"])
    g_sync = goes_df[
        (goes_df["timestamp_utc"] >= flare_hint - pd.Timedelta(hours=3))
        & (goes_df["timestamp_utc"] <= flare_hint + pd.Timedelta(hours=3))
    ]
    gs_idx = g_sync["xrsb_flux_wm2"].idxmax()
    sync_flare_ts = g_sync.loc[gs_idx, "timestamp_utc"]
    sync_flare_flux = float(g_sync.loc[gs_idx, "xrsb_flux_wm2"])

    top_radio = ecall["detections"][0] if ecall.get("detections") else None
    radio_offset_min = None
    if top_radio is not None:
        radio_ts = pd.Timestamp(top_radio["peak_utc"])
        radio_offset_min = round((radio_ts - sync_flare_ts).total_seconds() / 60.0, 2)

    transit_hr = (shock_ts - parent_flare_ts).total_seconds() / 3600.0
    ballistic_v_kms = AU_KM / (transit_hr * 3600.0) if transit_hr > 0 else float("nan")

    omni_storm = omni_df[
        (omni_df["timestamp_utc"] >= shock_ts - pd.Timedelta(hours=1))
        & (omni_df["timestamp_utc"] <= shock_ts + pd.Timedelta(hours=48))
    ]
    v_sw_max = float(omni_storm["V_sw_kms"].max()) if omni_storm["V_sw_kms"].notna().any() else float("nan")
    b_mag_max = float(omni_storm["B_mag_nT"].max()) if omni_storm["B_mag_nT"].notna().any() else float("nan")
    bz_min = float(omni_storm["Bz_gsm_nT"].min()) if omni_storm["Bz_gsm_nT"].notna().any() else float("nan")
    drag_ratio = ballistic_v_kms / v_sw_max if (math.isfinite(ballistic_v_kms) and math.isfinite(v_sw_max) and v_sw_max > 0) else float("nan")

    # 3. NMDB Forbush Decrease & Rigidity Scaling (using pre-shock quiet baseline [base_start, base_end])
    nmdb_idx = nmdb_df.set_index("timestamp_utc").sort_index()
    rc_map = {s["code"]: s["rc_gv"] for s in nmdb_stations}
    fd_series_by_st = {}
    fd_summary_by_st = {}
    for st_code, rc_gv in rc_map.items():
        if st_code not in nmdb_idx.columns:
            continue
        s = pd.to_numeric(nmdb_idx[st_code], errors="coerce")
        q_base = s[(s.index >= base_start) & (s.index <= base_end)].median()
        if not math.isfinite(q_base) or q_base <= 0:
            continue
        fd_pct = -100.0 * (s - q_base) / q_base
        fd_smooth = fd_pct.rolling(3, center=True, min_periods=2).median()
        post_fd = fd_smooth[fd_smooth.index >= shock_ts - pd.Timedelta(hours=2)]
        if len(post_fd.dropna()) == 0:
            continue
        peak_fd = float(post_fd.max())
        peak_fd_ts = post_fd.idxmax()
        fd_series_by_st[st_code] = fd_pct
        fd_summary_by_st[st_code] = {
            "rc_gv": rc_gv,
            "baseline_cps": round(float(q_base), 2),
            "peak_fd_pct": round(peak_fd, 2),
            "peak_fd_utc": peak_fd_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    rc_fit_pts = [(v["rc_gv"], v["peak_fd_pct"]) for v in fd_summary_by_st.values() if v["rc_gv"] >= 0.80 and v["peak_fd_pct"] > 0.2]
    rigidity_fit = {}
    if len(rc_fit_pts) >= 3:
        xs = np.log10([p[0] for p in rc_fit_pts])
        ys = np.log10([p[1] for p in rc_fit_pts])
        res = stats.linregress(xs, ys)
        rigidity_fit = {
            "gamma_apparent": round(float(-res.slope), 3),
            "r_squared": round(float(res.rvalue ** 2), 4),
            "p_value": round(float(res.pvalue), 5),
            "n_stations_ge_0p8gv": len(rc_fit_pts),
            "sopo_0p10gv_fd_pct": fd_summary_by_st.get("SOPO", {}).get("peak_fd_pct"),
            "oulu_0p81gv_fd_pct": fd_summary_by_st.get("OULU", {}).get("peak_fd_pct"),
        }

    low_rc_cols = [c for c in ["SOPO", "OULU", "KERG"] if c in fd_series_by_st]
    fd_low_rc = pd.concat([fd_series_by_st[c] for c in low_rc_cols], axis=1, sort=True).mean(axis=1)

    # 4. INTERMAGNET 1-min global geomagnetic tomography across 5 latitude bands & both hemispheres
    # Exact 36-hour post-shock storm window: [shock_ts, shock_ts + 36h] (2,160 possible 1-min steps)
    st_meta = {s["code"]: s for s in im_stations}
    storm_win_start = shock_ts
    storm_win_end = shock_ts + pd.Timedelta(hours=36)
    expected_minutes = 36 * 60

    station_metrics = {}
    station_dhdt_series: dict[str, pd.Series] = {}
    band_dh_10m: dict[str, list[pd.Series]] = {}
    band_abs_dh_10m: dict[str, list[pd.Series]] = {}

    for code, grp in im_df.groupby("station"):
        if code not in st_meta:
            continue
        g = grp.sort_values("timestamp_utc").drop_duplicates("timestamp_utc").set_index("timestamp_utc")
        h = g["H_nT"].astype(float)
        q_h = h[(h.index >= base_start) & (h.index <= base_end)].median()
        if not math.isfinite(q_h):
            continue
        dh = h - q_h
        dt_sec = g.index.to_series().diff().dt.total_seconds()
        dh_dt = dh.diff().where(dt_sec == 60.0)

        win_dh = dh[(dh.index >= storm_win_start) & (dh.index <= storm_win_end)]
        win_dhdt = dh_dt[(dh_dt.index >= storm_win_start) & (dh_dt.index <= storm_win_end)].dropna()
        cov_frac = len(win_dhdt) / float(expected_minutes)
        complete_cov = cov_frac >= 0.75

        band = st_meta[code]["band"]
        mlat = dipole_mlat(st_meta[code]["lat"], st_meta[code]["lon"])
        station_metrics[code] = {
            "name": st_meta[code]["name"],
            "lat": st_meta[code]["lat"],
            "lon": st_meta[code]["lon"],
            "mlat_dipole": mlat,
            "band": band,
            "hemi": st_meta[code]["hemi"],
            "coverage_frac": round(cov_frac, 3),
            "complete_coverage": complete_cov,
            "min_dH_nT": round(float(win_dh.min()), 1) if len(win_dh) else None,
            "max_abs_dH_nT": round(float(win_dh.abs().max()), 1) if len(win_dh) else None,
            "rms_dHdt_nT_min": round(float(np.sqrt(np.mean(win_dhdt.to_numpy() ** 2))), 2) if len(win_dhdt) else None,
            "p99_abs_dHdt_nT_min": round(float(np.percentile(np.abs(win_dhdt.to_numpy()), 99)), 2) if len(win_dhdt) else None,
            "max_abs_dHdt_nT_min": round(float(np.max(np.abs(win_dhdt.to_numpy()))), 2) if len(win_dhdt) else None,
        }
        station_dhdt_series[code] = win_dhdt
        # Only include >=75% complete stations in band means and cross-correlations
        if complete_cov:
            band_dh_10m.setdefault(band, []).append(dh.resample("10min").mean())
            band_abs_dh_10m.setdefault(band, []).append(dh.abs().resample("10min").mean())

    band_dh_mean = {b: pd.concat(slist, axis=1, sort=True).mean(axis=1) for b, slist in band_dh_10m.items()}
    band_abs_mean = {b: pd.concat(slist, axis=1, sort=True).mean(axis=1) for b, slist in band_abs_dh_10m.items()}

    band_summary = {}
    for b in ["high_north", "mid_north", "equatorial", "mid_south", "high_south"]:
        sts = [v for v in station_metrics.values() if v["band"] == b and v["complete_coverage"]]
        if not sts:
            continue
        band_summary[b] = {
            "n_complete_stations": len(sts),
            "mean_abs_mlat": round(float(np.mean([abs(s["mlat_dipole"]) for s in sts])), 1),
            "mean_min_dH_nT": round(float(np.mean([s["min_dH_nT"] for s in sts])), 1),
            "mean_max_abs_dH_nT": round(float(np.mean([s["max_abs_dH_nT"] for s in sts])), 1),
            "mean_rms_dHdt_nT_min": round(float(np.mean([s["rms_dHdt_nT_min"] for s in sts])), 2),
            "mean_p99_dHdt_nT_min": round(float(np.mean([s["p99_abs_dHdt_nT_min"] for s in sts])), 2),
        }

    # Matched-timestamp hemispheric asymmetry audit (strictly intersecting timestamps)
    hemi_asymmetry: dict = {}
    if "high_north" in band_summary and "high_south" in band_summary:
        hn = band_summary["high_north"]
        hs = band_summary["high_south"]
        hemi_asymmetry["high_lat_complete_N_over_S_rms_dHdt"] = round(
            hn["mean_rms_dHdt_nT_min"] / max(hs["mean_rms_dHdt_nT_min"], 1e-6), 3
        )
        hemi_asymmetry["high_lat_complete_N_over_S_max_abs_dH"] = round(
            hn["mean_max_abs_dH_nT"] / max(hs["mean_max_abs_dH_nT"], 1e-6), 3
        )
    # Exact common-minute matched check across all 4 high-lat stations (hrn, abk, maw, sba)
    hl_codes = ["hrn", "abk", "maw", "sba"]
    if all(c in station_dhdt_series for c in hl_codes):
        hl_df = pd.concat({c: station_dhdt_series[c] for c in hl_codes}, axis=1).dropna()
        if len(hl_df) >= 60:
            n_rms = float(np.mean([np.sqrt(np.mean(hl_df["hrn"] ** 2)), np.sqrt(np.mean(hl_df["abk"] ** 2))]))
            s_rms = float(np.mean([np.sqrt(np.mean(hl_df["maw"] ** 2)), np.sqrt(np.mean(hl_df["sba"] ** 2))]))
            hemi_asymmetry["high_lat_4st_common_minutes"] = int(len(hl_df))
            hemi_asymmetry["high_lat_4st_common_N_over_S_rms_dHdt"] = round(n_rms / max(s_rms, 1e-6), 3)
            abk_r = float(np.sqrt(np.mean(hl_df["abk"] ** 2)))
            maw_r = float(np.sqrt(np.mean(hl_df["maw"] ** 2)))
            hemi_asymmetry["auroral_pair_ABK_over_MAW_common_rms_dHdt"] = round(abk_r / max(maw_r, 1e-6), 3)

    # 5. Cross-Correlation Propagation Lags on unified 10-minute grid
    omni_10 = resample_10m(omni_df)
    omni_10["Ey_south"] = np.maximum(0.0, -omni_10["Bz_gsm_nT"]) * omni_10["V_sw_kms"] * 1e-3
    omni_10["neg_SYMH"] = -omni_10["SYM_H_nT"]

    common_idx = omni_10.index.intersection(fd_low_rc.index)
    if "equatorial" in band_dh_mean:
        common_idx = common_idx.intersection(band_dh_mean["equatorial"].index)

    cc_start = max(common_idx.min(), shock_ts - pd.Timedelta(hours=12))
    cc_end = min(common_idx.max(), shock_ts + pd.Timedelta(hours=60))
    cc_idx = common_idx[(common_idx >= cc_start) & (common_idx <= cc_end)]

    ey_arr = omni_10.loc[cc_idx, "Ey_south"].to_numpy(dtype=float)
    bmag_arr = omni_10.loc[cc_idx, "B_mag_nT"].to_numpy(dtype=float)
    symh_dep = omni_10.loc[cc_idx, "neg_SYMH"].to_numpy(dtype=float)
    eq_dep = (-band_dh_mean["equatorial"].reindex(cc_idx)).to_numpy(dtype=float)
    fd_arr = fd_low_rc.reindex(cc_idx).to_numpy(dtype=float)

    lags = {
        "Ey_south_to_SYMH_min": xcorr_lag_and_ar1_bootstrap(ey_arr, symh_dep, dt_min=10.0, max_lag_bins=36, seed=101),
        "Ey_south_to_Eq_dH_min": xcorr_lag_and_ar1_bootstrap(ey_arr, eq_dep, dt_min=10.0, max_lag_bins=36, seed=102),
        "Bmag_to_FD_lowRc_min": xcorr_lag_and_ar1_bootstrap(bmag_arr, fd_arr, dt_min=10.0, max_lag_bins=72, seed=103),
        "SYMH_to_FD_lowRc_min": xcorr_lag_and_ar1_bootstrap(symh_dep, fd_arr, dt_min=10.0, max_lag_bins=72, seed=104),
        "Eq_dH_to_FD_lowRc_min": xcorr_lag_and_ar1_bootstrap(eq_dep, fd_arr, dt_min=10.0, max_lag_bins=72, seed=105),
    }

    for bname, s_seed in [("high_north", 106), ("high_south", 107), ("mid_north", 108), ("mid_south", 109)]:
        if bname in band_abs_mean:
            b_arr = band_abs_mean[bname].reindex(cc_idx).to_numpy(dtype=float)
            lags[f"Eq_dH_to_{bname}_absdH_min"] = xcorr_lag_and_ar1_bootstrap(
                eq_dep, b_arr, dt_min=10.0, max_lag_bins=36, seed=s_seed
            )
    if "high_north" in band_abs_mean and "high_south" in band_abs_mean:
        hn_arr = band_abs_mean["high_north"].reindex(cc_idx).to_numpy(dtype=float)
        hs_arr = band_abs_mean["high_south"].reindex(cc_idx).to_numpy(dtype=float)
        lags["HighNorth_to_HighSouth_absdH_min"] = xcorr_lag_and_ar1_bootstrap(
            hn_arr, hs_arr, dt_min=10.0, max_lag_bins=36, seed=110
        )

    def fmt_flare(flux: float) -> str:
        return f"X{flux * 1e4:.1f}" if flux >= 1e-4 else f"M{flux * 1e5:.1f}"

    return {
        "storm_id": sid,
        "name": storm["name"],
        "season": storm["season"],
        "baseline_window_utc": [base_start.strftime("%Y-%m-%dT%H:%M:%SZ"), base_end.strftime("%Y-%m-%dT%H:%M:%SZ")],
        "baseline_min_symh_nT": round(base_symh_min, 1),
        "parent_flare_utc": parent_flare_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "parent_flare_xrsb_wm2": float(f"{parent_flare_flux:.3e}"),
        "parent_flare_class": fmt_flare(parent_flare_flux),
        "photon_sync_flare_utc": sync_flare_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "photon_sync_flare_class": fmt_flare(sync_flare_flux),
        "ecallisto_top_station": top_radio["instrument"] if top_radio else None,
        "ecallisto_top_snr_sigma": top_radio["peak_snr_sigma"] if top_radio else None,
        "ecallisto_peak_utc": top_radio["peak_utc"] if top_radio else None,
        "ecallisto_minus_goes_min": radio_offset_min,
        "l1_shock_utc": shock_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "icme_transit_hours": round(transit_hr, 2),
        "ballistic_transit_speed_kms": round(ballistic_v_kms, 1),
        "l1_peak_vsw_kms": round(v_sw_max, 1),
        "icme_drag_ratio_vtransit_over_v1au": round(drag_ratio, 3),
        "l1_peak_bmag_nT": round(b_mag_max, 1),
        "l1_min_bz_gsm_nT": round(bz_min, 1),
        "sym_h_min_nT": round(sym_h_min, 1),
        "sym_h_min_utc": sym_h_min_ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "nmdb_fd_by_station": fd_summary_by_st,
        "nmdb_rigidity_fit": rigidity_fit,
        "intermagnet_band_summary": band_summary,
        "hemispheric_asymmetry": hemi_asymmetry,
        "station_metrics": station_metrics,
        "cross_correlation_lags": lags,
    }


def run_synthetic_injection_recovery(seed: int = 2027) -> dict:
    """200-trial Monte Carlo synthetic injection-recovery + 500-trial AR(1) null calibration
    using colored AR(1) noise (phi=0.90) matching empirical 10-minute geomagnetic and
    cosmic-ray residuals.
    """
    rng = np.random.default_rng(seed)
    n = 432
    dt_min = 10.0
    phi = 0.90
    true_lags_min = [-180.0, -90.0, 0.0, 90.0, 180.0]
    trials_per_lag = 40

    def gen_ar1(length: int) -> np.ndarray:
        eps = rng.normal(0.0, 1.0, size=length)
        out = np.empty(length, dtype=float)
        out[0] = eps[0] / math.sqrt(1.0 - phi ** 2)
        for i in range(1, length):
            out[i] = phi * out[i - 1] + eps[i]
        return out / np.std(out)

    t_bins = np.arange(n, dtype=float)
    def storm_pulse(t0_bin: float) -> np.ndarray:
        u = np.maximum(0.0, t_bins - t0_bin)
        raw = (1.0 - np.exp(-u / 12.0)) * np.exp(-u / 96.0)
        return raw / np.max(raw)

    errors = []
    covered = 0
    total = 0
    per_lag_stats = {}

    for lag_min in true_lags_min:
        lag_bins = lag_min / dt_min
        lag_errs = []
        lag_cov = 0
        for tr in range(trials_per_lag):
            x_sig = 5.0 * storm_pulse(120.0) + 0.5 * gen_ar1(n)
            y_sig = 5.0 * storm_pulse(120.0 + lag_bins) + gen_ar1(n)
            res = xcorr_lag_and_ar1_bootstrap(
                x_sig, y_sig, dt_min=dt_min, max_lag_bins=36, n_boot=300,
                seed=int(seed + total * 17 + tr),
            )
            err = res["lag_min"] - lag_min
            errors.append(err)
            lag_errs.append(err)
            if res["ci95_low_min"] <= lag_min <= res["ci95_high_min"]:
                covered += 1
                lag_cov += 1
            total += 1
        per_lag_stats[f"{int(lag_min):+d}m"] = {
            "mean_bias_min": round(float(np.mean(lag_errs)), 2),
            "rmse_min": round(float(np.sqrt(np.mean(np.square(lag_errs)))), 2),
            "ci95_coverage": round(lag_cov / trials_per_lag, 3),
        }

    # Null calibration: 500 independent AR(1) pairs with zero shared signal
    lags_grid = np.arange(-36, 37)
    null_rs = []
    for _ in range(500):
        a = gen_ar1(n)
        b = gen_ar1(n)
        c = _xcorr_curve(a, b, lags_grid)
        null_rs.append(float(np.nanmax(c)))

    n_exceed = int(np.sum(np.asarray(null_rs) >= 0.65))
    return {
        "n_injection_trials": total,
        "ar1_phi": phi,
        "overall_mean_bias_min": round(float(np.mean(errors)), 2),
        "overall_rmse_min": round(float(np.sqrt(np.mean(np.square(errors)))), 2),
        "overall_ci95_coverage": round(covered / total, 3),
        "per_lag_recovery": per_lag_stats,
        "null_n_trials": 500,
        "null_p95_max_r": round(float(np.percentile(null_rs, 95)), 4),
        "null_p99_max_r": round(float(np.percentile(null_rs, 99)), 4),
        "null_count_exceeding_0p65": n_exceed,
        "null_frac_exceeding_0p65": round(n_exceed / 500.0, 4),
    }


def main() -> None:
    meta = load_metadata()
    storm_results = []
    for storm in meta["storms"]:
        print(f"Analyzing {storm['id']} ({storm['name']})...")
        res = analyze_storm(storm, meta["intermagnet_stations"], meta["nmdb_stations"])
        storm_results.append(res)

    print("Running 200-trial synthetic injection-recovery & 500-trial AR(1) null calibration...")
    sim_res = run_synthetic_injection_recovery()

    ey_symh_lags = [r["cross_correlation_lags"]["Ey_south_to_SYMH_min"]["lag_min"] for r in storm_results]
    symh_fd_lags = [r["cross_correlation_lags"]["SYMH_to_FD_lowRc_min"]["lag_min"] for r in storm_results]
    eq_fd_lags = [r["cross_correlation_lags"]["Eq_dH_to_FD_lowRc_min"]["lag_min"] for r in storm_results]
    gammas = [r["nmdb_rigidity_fit"]["gamma_apparent"] for r in storm_results if "gamma_apparent" in r["nmdb_rigidity_fit"]]
    drag_ratios = [r["icme_drag_ratio_vtransit_over_v1au"] for r in storm_results]

    out = {
        "study": "Planetary Multi-Messenger Solar-Ionosphere-Ground Tomography (2024-2025)",
        "networks": [
            "NOAA GOES-16 XRS L2 (1-min solar X-ray irradiance)",
            "e-CALLISTO Global Solar Radio Spectrometer Network (raw FITS)",
            "NASA SPDF High-Resolution OMNI 1-min (L1 solar wind, IMF Bz, SYM-H)",
            "NMDB Neutron Monitor Database (10-min cosmic rays, 6 rigidity stations)",
            "INTERMAGNET HAPI 3.1 (1-min vector magnetometers, 12 global observatories)",
        ],
        "n_storms": len(storm_results),
        "cross_storm_summary": {
            "median_Ey_to_SYMH_lag_min": round(float(np.median(ey_symh_lags)), 1),
            "median_SYMH_to_FD_lag_min": round(float(np.median(symh_fd_lags)), 1),
            "median_Eq_dH_to_FD_lag_min": round(float(np.median(eq_fd_lags)), 1),
            "mean_apparent_rigidity_gamma": round(float(np.mean(gammas)), 3) if gammas else None,
            "mean_icme_drag_ratio": round(float(np.mean(drag_ratios)), 3),
        },
        "storms": storm_results,
        "synthetic_injection_recovery": sim_res,
    }

    out_path = DATA_DIR / "tomography_results.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"Saved {out_path}\n")
    for r in storm_results:
        cc = r["cross_correlation_lags"]
        ha = r["hemispheric_asymmetry"]
        rf = r["nmdb_rigidity_fit"]
        print(
            f"{r['storm_id']} ({r['season']}): parent={r['parent_flare_class']} ({r['parent_flare_utc']}) -> shock={r['l1_shock_utc']} | "
            f"transit={r['icme_transit_hours']}h (v_bar={r['ballistic_transit_speed_kms']} vs V1AU={r['l1_peak_vsw_kms']}, drag={r['icme_drag_ratio_vtransit_over_v1au']}) | "
            f"base_SYMH_min={r['baseline_min_symh_nT']} | SYMH={r['sym_h_min_nT']}nT | "
            f"Ey->SYMH={cc['Ey_south_to_SYMH_min']['lag_min']}m [{cc['Ey_south_to_SYMH_min']['ci95_low_min']},{cc['Ey_south_to_SYMH_min']['ci95_high_min']}] (r={cc['Ey_south_to_SYMH_min']['r_peak']}) | "
            f"SYMH->FD={cc['SYMH_to_FD_lowRc_min']['lag_min']}m [{cc['SYMH_to_FD_lowRc_min']['ci95_low_min']},{cc['SYMH_to_FD_lowRc_min']['ci95_high_min']}] (r={cc['SYMH_to_FD_lowRc_min']['r_peak']}) | "
            f"HN->HS={cc['HighNorth_to_HighSouth_absdH_min']['lag_min']}m (r={cc['HighNorth_to_HighSouth_absdH_min']['r_peak']}) | "
            f"gamma={rf.get('gamma_apparent')} (R2={rf.get('r_squared')}) | "
            f"complete N/S={ha.get('high_lat_complete_N_over_S_rms_dHdt')} | 4st_common N/S={ha.get('high_lat_4st_common_N_over_S_rms_dHdt')} (n={ha.get('high_lat_4st_common_minutes')}m)"
        )
    print("\n=== INJECTION-RECOVERY & NULL ===")
    print(json.dumps(sim_res, indent=2))


if __name__ == "__main__":
    main()
