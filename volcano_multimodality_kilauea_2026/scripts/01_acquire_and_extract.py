#!/usr/bin/env python3
"""
Acquire and extract 5 real public sensor modalities for Kilauea Episodes 40-59
(Jan-Dec 2026, including Episode 59 on Dec 28, 2026) + 20 matched quiet negative
controls, plus Mount Etna (June 2, 2025) cross-volcano generalization test.

All downloads are strictly primary open-science sources:
  1. Seismology: EarthScope FDSN (HV.RIMD..HHZ, fallback HV.BYL..HHZ; Etna IV.ECPN..HHZ)
  2. Infrasound: EarthScope FDSN (HV.AHUD.01.HDF, 100 Hz pressure in Pa)
  3. Geodesy:    UNR Nevada Geodetic Lab IGS20 PA-fixed GPS (UWEV, BYRL, CRIM, OUTL)
  4. Thermal:    NOAA GOES-18 ABI-L2-FDCF on AWS S3 (10-min Fire Radiative Power MW)
  5. Radar:      NOAA NEXRAD Level II PHWA on AWS S3 (Episode 59 + quiet control)
"""

import os
import re
import io
import json
import time
import math
import glob
import warnings
import concurrent.futures as cf
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests
import h5py
from scipy.signal import butter, sosfiltfilt
from obspy import read as obspy_read
from metpy.io import Level2File

warnings.filterwarnings("ignore")

import os as _os
BASE = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
RAW = f"{BASE}/raw_sources"
RES = f"{BASE}/results"
os.makedirs(f"{RAW}/seismic_ep59", exist_ok=True)
os.makedirs(f"{RAW}/infrasound_ep59", exist_ok=True)
os.makedirs(f"{RAW}/goes18_cache", exist_ok=True)
os.makedirs(f"{RAW}/nexrad_ep59", exist_ok=True)
os.makedirs(f"{RAW}/etna_ingv", exist_ok=True)
os.makedirs(RES, exist_ok=True)

KILAUEA_LAT = 19.4069
KILAUEA_LON = -155.2834

# Station sensitivities from EarthScope FDSN metadata
SEIS_SCALE = 4.81e8       # counts / (m/s) for HV.RIMD / HV.BYL HHZ
INFRA_SCALE = 11000.0     # counts / Pa for HV.AHUD.01.HDF


def parse_hst_dt(s: str, fallback_year: int = 2025) -> datetime:
    """Parse USGS table HST timestamp like 'December 28, 2026 - 6:15 a.m.' -> UTC datetime."""
    s = str(s).strip().replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"\s+", " ", s)
    s_norm = s.replace("a.m.", "AM").replace("p.m.", "PM").replace("noon", "12:00 PM").replace("midnight", "12:00 AM")
    s_norm = re.sub(r"-\s*(\d{1,2})\s*(AM|PM)", r"- \1:00 \2", s_norm)
    # Remove any parenthetical notes
    s_norm = re.sub(r"\([^)]*\)", "", s_norm).strip()
    for fmt in ("%B %d, %Y - %I:%M %p", "%B %d %Y - %I:%M %p", "%B %d, %Y %I:%M %p"):
        try:
            dt_hst = datetime.strptime(s_norm, fmt)
            return (dt_hst + timedelta(hours=10)).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    # Missing year case like 'July 9 - 1:20 PM'
    dt_hst = datetime.strptime(s_norm, "%B %d - %I:%M %p").replace(year=fallback_year)
    return (dt_hst + timedelta(hours=10)).replace(tzinfo=timezone.utc)


def build_cohort() -> pd.DataFrame:
    df = pd.read_csv(f"{RAW}/usgs_hvo/kilauea_episodes_1_59.csv")
    df["ep"] = df["Episode Number"].astype(int)
    t0s, tends = [], []
    for _, r in df.iterrows():
        t0 = parse_hst_dt(r["Start Date/Time (HST)"], fallback_year=2025)
        te = parse_hst_dt(r["Pause Date/Time (HST)"], fallback_year=t0.year)
        if te < t0:
            te = te.replace(year=t0.year + 1)
        t0s.append(t0)
        tends.append(te)
    df["t0_utc"] = t0s
    df["t_end_utc"] = tends

    rows = []
    sub = df[df["ep"] >= 40].reset_index(drop=True)
    for _, r in sub.iterrows():
        ep = int(r["ep"])
        t0 = r["t0_utc"]
        t_end = r["t_end_utc"]
        # Find previous episode end time
        prev_row = df[df["ep"] == ep - 1].iloc[0]
        prev_end = prev_row["t_end_utc"]
        rows.append({
            "window_id": f"EP{ep:02d}",
            "ep": ep,
            "label": 1,
            "t0_utc": t0.isoformat(),
            "t_end_utc": t_end.isoformat(),
            "duration_hr": round((t_end - t0).total_seconds() / 3600.0, 2),
        })
        # Matched quiet negative control: midpoint of pause, matched to same UTC hour/min
        pause_sec = (t0 - prev_end).total_seconds()
        mid = prev_end + timedelta(seconds=pause_sec * 0.5)
        # Snap to exact same UTC hour & minute as t0 (within +/- 12h of midpoint)
        ctrl_t0 = mid.replace(hour=t0.hour, minute=t0.minute, second=0, microsecond=0)
        # Ensure >= 72h after prev_end and >= 72h before t0
        if (ctrl_t0 - prev_end).total_seconds() < 72 * 3600:
            ctrl_t0 += timedelta(days=1)
        if (t0 - ctrl_t0).total_seconds() < 72 * 3600:
            ctrl_t0 -= timedelta(days=1)
        gap_prev_hr = (ctrl_t0 - prev_end).total_seconds() / 3600.0
        gap_next_hr = (t0 - ctrl_t0).total_seconds() / 3600.0
        rows.append({
            "window_id": f"CTRL{ep:02d}",
            "ep": ep,
            "label": 0,
            "t0_utc": ctrl_t0.isoformat(),
            "t_end_utc": (ctrl_t0 + timedelta(hours=2)).isoformat(),
            "duration_hr": 0.0,
            "gap_prev_hr": round(gap_prev_hr, 1),
            "gap_next_hr": round(gap_next_hr, 1),
        })
    cdf = pd.DataFrame(rows)
    cdf.to_csv(f"{RES}/cohort_40_windows.csv", index=False)
    print(f"[COHORT] Built {len(cdf)} windows (20 episodes EP40-EP59 + 20 matched quiet controls).")
    return cdf


def bandpass_rms(data: np.ndarray, fs: float, f1: float, f2: float) -> float:
    if len(data) < int(fs * 5):
        return np.nan
    sos = butter(4, [f1, f2], btype="bandpass", fs=fs, output="sos")
    x = data.astype(np.float64) - np.mean(data)
    y = sosfiltfilt(sos, x)
    return float(np.sqrt(np.mean(y ** 2)))


def fetch_earthscope_mseed(net, sta, loc, cha, t_start: datetime, t_end: datetime, save_path=None):
    url = "https://service.earthscope.org/fdsnws/dataselect/1/query"
    params = {
        "net": net, "sta": sta, "loc": loc, "cha": cha,
        "starttime": t_start.strftime("%Y-%m-%dT%H:%M:%S"),
        "endtime": t_end.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, timeout=45)
            if r.status_code == 200 and len(r.content) > 512:
                if save_path:
                    with open(save_path, "wb") as f:
                        f.write(r.content)
                st = obspy_read(io.BytesIO(r.content))
                st.merge(method=1, fill_value="interpolate")
                return st[0]
            if r.status_code == 204:
                return None
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None


def extract_waveform_window(row: dict):
    """Fetch 15h [T0-12h, T0+3h] of seismic (HV.RIMD..HHZ) and infrasound (HV.AHUD.01.HDF) in 5-min causal bins."""
    wid = row["window_id"]
    t0 = datetime.fromisoformat(row["t0_utc"])
    t_start = t0 - timedelta(hours=12)
    t_end = t0 + timedelta(hours=3)
    save_s = f"{RAW}/seismic_ep59/{wid}_HV_RIMD_HHZ.mseed" if wid in ("EP59", "CTRL59") else None
    save_i = f"{RAW}/infrasound_ep59/{wid}_HV_AHUD_HDF.mseed" if wid in ("EP59", "CTRL59") else None

    # 1. Seismic (primary HV.RIMD..HHZ, fallback HV.BYL..HHZ)
    tr_s = fetch_earthscope_mseed("HV", "RIMD", "--", "HHZ", t_start, t_end, save_path=save_s)
    sta_used = "RIMD"
    if tr_s is None:
        tr_s = fetch_earthscope_mseed("HV", "BYL", "--", "HHZ", t_start, t_end, save_path=save_s)
        sta_used = "BYL"

    # 2. Infrasound (HV.AHUD.01.HDF, fallback loc 03)
    tr_i = fetch_earthscope_mseed("HV", "AHUD", "01", "HDF", t_start, t_end, save_path=save_i)
    if tr_i is None:
        tr_i = fetch_earthscope_mseed("HV", "AHUD", "03", "HDF", t_start, t_end, save_path=save_i)

    # Bin into 5-minute causal windows from -720 min to +180 min (180 bins)
    bins = []
    for m in range(-720, 180, 5):
        b_start = t0 + timedelta(minutes=m)
        b_end = b_start + timedelta(minutes=5)
        rec = {
            "window_id": wid,
            "ep": row["ep"],
            "label": row["label"],
            "rel_min": m + 5,  # Causal timestamp at END of 5-min bin (zero lookahead!)
            "utc_end": b_end.isoformat(),
            "seis_sta": sta_used,
            "seis_rsam_1_5_um_s": np.nan,
            "seis_rsam_5_15_um_s": np.nan,
            "seis_dsar": np.nan,
            "infra_rms_pa": np.nan,
            "infra_p95_pa": np.nan,
        }
        if tr_s is not None:
            try:
                seg = tr_s.slice(starttime=tr_s.stats.starttime + (b_start - datetime.fromtimestamp(tr_s.stats.starttime.timestamp, tz=timezone.utc)).total_seconds(),
                                 endtime=tr_s.stats.starttime + (b_end - datetime.fromtimestamp(tr_s.stats.starttime.timestamp, tz=timezone.utc)).total_seconds())
                if seg.stats.npts >= 500:
                    fs = seg.stats.sampling_rate
                    vel_um_s = seg.data.astype(np.float64) * (1e6 / SEIS_SCALE)
                    r15 = bandpass_rms(vel_um_s, fs, 1.0, 5.0)
                    r515 = bandpass_rms(vel_um_s, fs, 5.0, 15.0)
                    rec["seis_rsam_1_5_um_s"] = r15
                    rec["seis_rsam_5_15_um_s"] = r515
                    rec["seis_dsar"] = r15 / (r515 + 1e-6)
            except Exception:
                pass
        if tr_i is not None:
            try:
                seg = tr_i.slice(starttime=tr_i.stats.starttime + (b_start - datetime.fromtimestamp(tr_i.stats.starttime.timestamp, tz=timezone.utc)).total_seconds(),
                                 endtime=tr_i.stats.starttime + (b_end - datetime.fromtimestamp(tr_i.stats.starttime.timestamp, tz=timezone.utc)).total_seconds())
                if seg.stats.npts >= 500:
                    fs = seg.stats.sampling_rate
                    pa = seg.data.astype(np.float64) / INFRA_SCALE
                    sos = butter(4, [0.5, 10.0], btype="bandpass", fs=fs, output="sos")
                    pa_f = sosfiltfilt(sos, pa - np.mean(pa))
                    rec["infra_rms_pa"] = float(np.sqrt(np.mean(pa_f ** 2)))
                    rec["infra_p95_pa"] = float(np.percentile(np.abs(pa_f), 95))
            except Exception:
                pass
        bins.append(rec)
    print(f"  [WAVE] {wid:6s} ({sta_used}): seis_ok={sum(not np.isnan(b['seis_rsam_1_5_um_s']) for b in bins)}/180, infra_ok={sum(not np.isnan(b['infra_rms_pa']) for b in bins)}/180")
    return bins


def parse_unr_gps():
    """Merge UNR full + rapid PA-fixed daily GPS for UWEV, BYRL, CRIM, OUTL and compute radial inflation."""
    stations = {
        "UWEV": (19.4209, -155.2911),
        "BYRL": (19.4120, -155.2601),
        "CRIM": (19.3953, -155.2738),
        "OUTL": (19.3865, -155.2817),
    }
    all_dfs = []
    for sta, (slat, slon) in stations.items():
        # Unit radial outward vector (East, North) from Halemaumau
        de = (slon - KILAUEA_LON) * math.cos(math.radians(KILAUEA_LAT))
        dn = (slat - KILAUEA_LAT)
        norm = math.hypot(de, dn)
        ue, un = de / norm, dn / norm

        recs = {}
        for suffix in ["_full.PA.tenv3", ".PA.tenv3"]:
            path = f"{RAW}/unr_gps/{sta}{suffix}"
            if not os.path.exists(path):
                continue
            with open(path) as f:
                for line in f:
                    parts = line.split()
                    if len(parts) < 13 or parts[0] == "site":
                        continue
                    try:
                        dt = datetime.strptime(parts[1], "%y%b%d").date()
                        if dt.year < 2024:
                            continue
                        east = float(parts[7]) + float(parts[8])
                        north = float(parts[9]) + float(parts[10])
                        up = float(parts[11]) + float(parts[12])
                        radial_mm = (east * ue + north * un) * 1000.0
                        up_mm = up * 1000.0
                        recs[dt] = (radial_mm, up_mm)
                    except Exception:
                        continue
        sdf = pd.DataFrame(
            [{"date": d, f"{sta}_rad_mm": v[0], f"{sta}_up_mm": v[1]} for d, v in sorted(recs.items())]
        )
        all_dfs.append(sdf)

    merged = all_dfs[0]
    for sdf in all_dfs[1:]:
        merged = pd.merge(merged, sdf, on="date", how="outer")
    merged = merged.sort_values("date").reset_index(drop=True)
    # Compute 10-day causal radial inflation (mm) averaged across available stations
    rad_cols = [f"{s}_rad_mm" for s in stations]
    up_cols = [f"{s}_up_mm" for s in stations]
    for c in rad_cols + up_cols:
        merged[c + "_d10"] = merged[c] - merged[c].shift(10)
        merged[c + "_d5"] = merged[c] - merged[c].shift(5)
    merged["radial_d10_mm"] = merged[[c + "_d10" for c in rad_cols]].mean(axis=1)
    merged["radial_d5_mm"] = merged[[c + "_d5" for c in rad_cols]].mean(axis=1)
    merged["up_d10_mm"] = merged[[c + "_d10" for c in up_cols]].mean(axis=1)
    merged.to_csv(f"{RES}/gps_daily_radial.csv", index=False)
    print(f"[GPS] Merged {len(merged)} daily rows ({merged['date'].min()} to {merged['date'].max()}).")
    return merged


def goes_scalar(v):
    return float(np.asarray(v).ravel()[0])


def fetch_goes_fdcf_point(dt_utc: datetime):
    """Fetch nearest GOES-18 ABI-L2-FDCF file for dt_utc and extract 7x7 FRP (MW) & Temp (K) around Kilauea."""
    doy = dt_utc.timetuple().tm_yday
    prefix = f"ABI-L2-FDCF/{dt_utc.year}/{doy:03d}/{dt_utc.hour:02d}/"
    try:
        r = requests.get(f"https://noaa-goes18.s3.amazonaws.com/?list-type=2&prefix={prefix}", timeout=20)
        keys = [el.text for el in ET.fromstring(r.text).iter() if el.tag.endswith("Key")]
        if not keys:
            return None
        # Match closest 10-min slot
        target_min = dt_utc.minute
        best_k = None
        best_diff = 999
        for k in keys:
            m = re.search(r"_s\d{7}(\d{2})(\d{2})\d{3}_", k)
            if m:
                kmin = int(m.group(2))
                diff = abs(kmin - target_min)
                if diff < best_diff:
                    best_diff = diff
                    best_k = k
        if not best_k:
            return None
        cache_fn = f"{RAW}/goes18_cache/{os.path.basename(best_k)}"
        if not os.path.exists(cache_fn):
            resp = requests.get(f"https://noaa-goes18.s3.amazonaws.com/{best_k}", timeout=30)
            if resp.status_code != 200:
                return None
            with open(cache_fn, "wb") as f:
                f.write(resp.content)
        with h5py.File(cache_fn, "r") as ds:
            proj = ds["goes_imager_projection"]
            r_eq = goes_scalar(proj.attrs["semi_major_axis"])
            r_pol = goes_scalar(proj.attrs["semi_minor_axis"])
            H = goes_scalar(proj.attrs["perspective_point_height"]) + r_eq
            lon0 = np.deg2rad(goes_scalar(proj.attrs["longitude_of_projection_origin"]))
            lat = np.deg2rad(KILAUEA_LAT)
            lon = np.deg2rad(KILAUEA_LON)
            phi_c = np.arctan((r_pol**2 / r_eq**2) * np.tan(lat))
            e2 = 1.0 - (r_pol**2 / r_eq**2)
            r_c = r_pol / np.sqrt(1.0 - e2 * np.cos(phi_c)**2)
            sx = H - r_c * np.cos(phi_c) * np.cos(lon - lon0)
            sy = -r_c * np.cos(phi_c) * np.sin(lon - lon0)
            sz = r_c * np.sin(phi_c)
            y_rad = np.arctan(sz / sx)
            x_rad = np.arcsin(-sy / np.sqrt(sx**2 + sy**2 + sz**2))
            xs = ds["x"][:] * goes_scalar(ds["x"].attrs["scale_factor"]) + goes_scalar(ds["x"].attrs["add_offset"])
            ys = ds["y"][:] * goes_scalar(ds["y"].attrs["scale_factor"]) + goes_scalar(ds["y"].attrs["add_offset"])
            ix = int(np.argmin(np.abs(xs - x_rad)))
            iy = int(np.argmin(np.abs(ys - y_rad)))

            def read_box(var):
                arr = ds[var][iy-3:iy+4, ix-3:ix+4].astype(float)
                fv = ds[var].attrs.get("_FillValue", None)
                if fv is not None:
                    arr[arr == goes_scalar(fv)] = np.nan
                sf = goes_scalar(ds[var].attrs.get("scale_factor", 1.0))
                ao = goes_scalar(ds[var].attrs.get("add_offset", 0.0))
                return arr * sf + ao

            pwr = read_box("Power")
            tmp = read_box("Temp")
            frp_sum = float(np.nansum(pwr)) if not np.all(np.isnan(pwr)) else 0.0
            frp_max = float(np.nanmax(pwr)) if not np.all(np.isnan(pwr)) else 0.0
            temp_max = float(np.nanmax(tmp)) if not np.all(np.isnan(tmp)) else np.nan
            n_hot = int(np.sum(~np.isnan(pwr)))
        # Delete non-EP59 cache file immediately to save disk space
        if "2026362" not in cache_fn:
            try:
                os.remove(cache_fn)
            except OSError:
                pass
        return {"frp_sum_mw": frp_sum, "frp_max_mw": frp_max, "temp_max_k": temp_max, "n_hot_px": n_hot}
    except Exception:
        return None


def extract_goes_window(row: dict):
    """Sample GOES-18 FDCF at causal pre-eruption (-120, -60, -30, -10 min) and co-eruptive (+10, +30, +60, +90 min)."""
    wid = row["window_id"]
    t0 = datetime.fromisoformat(row["t0_utc"])
    if wid in ("EP59", "CTRL59"):
        offsets = list(range(-180, 190, 10))  # Full 10-min timeline for Ep 59 and its control!
    else:
        offsets = [-120, -60, -30, -10, 10, 30, 60, 90]
    out = []
    for off in offsets:
        dt = t0 + timedelta(minutes=off)
        res = fetch_goes_fdcf_point(dt)
        if res is None:
            res = {"frp_sum_mw": np.nan, "frp_max_mw": np.nan, "temp_max_k": np.nan, "n_hot_px": 0}
        out.append({
            "window_id": wid,
            "ep": row["ep"],
            "label": row["label"],
            "rel_min": off,
            "utc": dt.isoformat(),
            **res,
        })
    max_pre = max([x["frp_sum_mw"] for x in out if x["rel_min"] < 0 and not np.isnan(x["frp_sum_mw"])], default=0.0)
    max_post = max([x["frp_sum_mw"] for x in out if x["rel_min"] >= 0 and not np.isnan(x["frp_sum_mw"])], default=0.0)
    print(f"  [GOES] {wid:6s}: pre_max_FRP={max_pre:7.1f} MW | post_max_FRP={max_post:8.1f} MW")
    return out


def extract_nexrad_ep59():
    """Download and decode NEXRAD PHWA Level II volume scans for Episode 59 (Dec 28) & quiet control (Dec 21)."""
    targets = [
        ("EP59", "2026/12/28", datetime(2026, 12, 28, 16, 15, tzinfo=timezone.utc), ["15", "16", "17", "18"]),
        ("CTRL59", "2026/12/21", datetime(2026, 12, 21, 16, 15, tzinfo=timezone.utc), ["15", "16", "17", "18"]),
    ]
    rows = []
    for wid, date_path, t0, hours in targets:
        for hh in hours:
            r = requests.get(f"https://unidata-nexrad-level2.s3.amazonaws.com/?list-type=2&prefix={date_path}/PHWA/PHWA{date_path.replace('/','')}_{hh}", timeout=20)
            keys = [el.text for el in ET.fromstring(r.text).iter() if el.tag.endswith("Key") and not el.text.endswith("_MDM")]
            for k in keys[::2]:  # Every ~9 min (~25 scans per window)
                fn = f"{RAW}/nexrad_ep59/{os.path.basename(k)}"
                if not os.path.exists(fn):
                    with open(fn, "wb") as f:
                        f.write(requests.get(f"https://unidata-nexrad-level2.s3.amazonaws.com/{k}", timeout=30).content)
                m = re.search(r"PHWA(\d{8})_(\d{6})_", os.path.basename(k))
                scan_dt = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
                rel_min = (scan_dt - t0).total_seconds() / 60.0
                try:
                    f_rad = Level2File(fn)
                    max_dbz = -999.0
                    echo_top_20dbz_ft = 0.0
                    echo_top_35dbz_ft = 0.0
                    for sw in f_rad.sweeps:
                        el = sw[0][0].el_angle
                        azs = np.array([ray[0].az_angle for ray in sw])
                        idx_az = np.where((azs >= 25) & (azs <= 58))[0]
                        for i in idx_az:
                            ray = sw[i]
                            if b"REF" not in ray[4]:
                                continue
                            hdr, data = ray[4][b"REF"]
                            rng_km = hdr.first_gate + np.arange(hdr.num_gates) * hdr.gate_width
                            rmask = (rng_km >= 35) & (rng_km <= 60)
                            vals = data[rmask]
                            valid = vals[~np.isnan(vals)]
                            if len(valid) == 0:
                                continue
                            mx = float(np.max(valid))
                            if mx > max_dbz:
                                max_dbz = mx
                            if mx >= 20.0:
                                r_hit = rng_km[rmask][np.nanargmax(vals)]
                                h_ft = (421.0 + r_hit * 1000.0 * math.sin(math.radians(el)) + (r_hit * 1000.0)**2 / (2 * 8495000.0)) * 3.28084
                                if h_ft > echo_top_20dbz_ft:
                                    echo_top_20dbz_ft = h_ft
                            if mx >= 35.0:
                                r_hit = rng_km[rmask][np.nanargmax(vals)]
                                h_ft = (421.0 + r_hit * 1000.0 * math.sin(math.radians(el)) + (r_hit * 1000.0)**2 / (2 * 8495000.0)) * 3.28084
                                if h_ft > echo_top_35dbz_ft:
                                    echo_top_35dbz_ft = h_ft
                    rows.append({
                        "window_id": wid,
                        "utc": scan_dt.isoformat(),
                        "rel_min": round(rel_min, 1),
                        "max_dbz": round(max_dbz, 1) if max_dbz > -900 else np.nan,
                        "echo_top_20dbz_ft": round(echo_top_20dbz_ft, 0),
                        "echo_top_35dbz_ft": round(echo_top_35dbz_ft, 0),
                    })
                except Exception as e:
                    print(f"  [NEXRAD] parse err {k}: {e}")
    ndf = pd.DataFrame(rows).sort_values(["window_id", "rel_min"])
    ndf.to_csv(f"{RES}/nexrad_phwa_ep59.csv", index=False)
    print(f"[NEXRAD] Extracted {len(ndf)} PHWA radar scans for EP59 + CTRL59.")
    return ndf


def extract_etna_generalization():
    """Test causal seismic tremor + DSAR on Mount Etna June 2, 2025 paroxysm (09:40 UTC) + matched quiet control (May 26, 2025)."""
    events = [
        ("ETNA_20250602", 1, datetime(2025, 6, 2, 9, 40, tzinfo=timezone.utc)),
        ("ETNA_CTRL_20250526", 0, datetime(2025, 5, 26, 9, 40, tzinfo=timezone.utc)),
    ]
    rows = []
    for wid, lbl, t0 in events:
        t_start = t0 - timedelta(hours=12)
        t_end = t0 + timedelta(hours=3)
        url = "https://webservices.ingv.it/fdsnws/dataselect/1/query"
        params = {
            "net": "IV", "sta": "ECPN", "cha": "HHZ",
            "starttime": t_start.strftime("%Y-%m-%dT%H:%M:%S"),
            "endtime": t_end.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        r = requests.get(url, params=params, timeout=45)
        if r.status_code != 200 or len(r.content) < 512:
            print(f"[ETNA] {wid} fetch failed: {r.status_code}")
            continue
        save_fn = f"{RAW}/etna_ingv/{wid}_IV_ECPN_HHZ.mseed"
        with open(save_fn, "wb") as f:
            f.write(r.content)
        st = obspy_read(io.BytesIO(r.content))
        st.merge(method=1, fill_value="interpolate")
        tr = st[0]
        for m in range(-720, 180, 5):
            b_start = t0 + timedelta(minutes=m)
            b_end = b_start + timedelta(minutes=5)
            try:
                seg = tr.slice(
                    starttime=tr.stats.starttime + (b_start - datetime.fromtimestamp(tr.stats.starttime.timestamp, tz=timezone.utc)).total_seconds(),
                    endtime=tr.stats.starttime + (b_end - datetime.fromtimestamp(tr.stats.starttime.timestamp, tz=timezone.utc)).total_seconds(),
                )
                if seg.stats.npts >= 500:
                    fs = seg.stats.sampling_rate
                    # Raw counts scaled consistently (ECPN HHZ ~ 1.5e9 counts/(m/s))
                    vel_um_s = seg.data.astype(np.float64) * (1e6 / 1.5e9)
                    r15 = bandpass_rms(vel_um_s, fs, 1.0, 5.0)
                    r515 = bandpass_rms(vel_um_s, fs, 5.0, 15.0)
                    rows.append({
                        "window_id": wid, "label": lbl, "rel_min": m + 5,
                        "seis_rsam_1_5_um_s": r15, "seis_rsam_5_15_um_s": r515,
                        "seis_dsar": r15 / (r515 + 1e-6),
                    })
            except Exception:
                pass
    edf = pd.DataFrame(rows)
    edf.to_csv(f"{RES}/etna_generalization.csv", index=False)
    print(f"[ETNA] Extracted {len(edf)} 5-min bins for Mount Etna June 2, 2025 + quiet control.")
    return edf


def main():
    t_start = time.time()
    cdf = build_cohort()
    parse_unr_gps()

    # Parallel waveform extraction across 40 windows
    print("[STEP 1] Fetching EarthScope Seismic (HV.RIMD..HHZ) + Infrasound (HV.AHUD.01.HDF) across 40 windows...")
    wave_rows = []
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(extract_waveform_window, r) for r in cdf.to_dict("records")]
        for fut in cf.as_completed(futs):
            wave_rows.extend(fut.result())
    wdf = pd.DataFrame(wave_rows).sort_values(["window_id", "rel_min"])
    wdf.to_csv(f"{RES}/waveforms_5min_40windows.csv", index=False)
    print(f"[WAVE] Saved {len(wdf)} 5-min rows in {time.time()-t_start:.1f}s.")

    # Parallel GOES-18 FDCF extraction across 40 windows
    print("[STEP 2] Fetching NOAA GOES-18 ABI-L2-FDCF thermal FRP across 40 windows...")
    goes_rows = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(extract_goes_window, r) for r in cdf.to_dict("records")]
        for fut in cf.as_completed(futs):
            goes_rows.extend(fut.result())
    gdf = pd.DataFrame(goes_rows).sort_values(["window_id", "rel_min"])
    gdf.to_csv(f"{RES}/goes18_fdcf_40windows.csv", index=False)
    print(f"[GOES] Saved {len(gdf)} GOES-18 observations in {time.time()-t_start:.1f}s.")

    # NEXRAD PHWA Episode 59 + Control
    print("[STEP 3] Fetching NOAA NEXRAD PHWA Level II Doppler radar for EP59 + CTRL59...")
    extract_nexrad_ep59()

    # Mount Etna cross-volcano generalization
    print("[STEP 4] Fetching INGV Mount Etna seismic waveforms (June 2, 2025 paroxysm + control)...")
    extract_etna_generalization()

    print(f"[DONE] All 5 modalities + Etna acquired in {time.time()-t_start:.1f}s!")


if __name__ == "__main__":
    main()
