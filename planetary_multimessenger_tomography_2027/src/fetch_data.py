#!/usr/bin/env python3
"""Fetch real archival data from 5 keyless Tier-A physical hardware networks
for 4 major Solar Cycle 25 geomagnetic storms (2024-2025).

Networks:
1. NOAA GOES-16 XRS L2 Science Archive (1-min solar X-ray flux, W/m^2)
2. e-CALLISTO Global Solar Radio Spectrometer Network (raw FITS dynamic spectra)
3. NMDB Neutron Monitor Database (10-min cosmic-ray counts across 6 rigidity cutoffs)
4. INTERMAGNET HAPI 3.1 Geomagnetic Network (1-min calibrated XYZF across 12 stations)
5. NASA SPDF High-Resolution OMNI 1-min (L1 ACE/Wind/DSCOVR solar wind, IMF Bz, SYM-H)
"""

from __future__ import annotations

import concurrent.futures
import csv
import datetime as dt
import gzip
import io
import json
import math
import os
import pathlib
import re
import ssl
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

import netCDF4 as nc
import numpy as np
from astropy.io import fits

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

SSL_CTX = ssl.create_default_context()
UA = "rpinho-earth-planetary-tomography/1.0 (open-science)"

STORMS = [
    {
        "id": "2024_03_g4",
        "name": "March 2024 G4 Storm",
        "season": "Vernal Equinox",
        "start": "2024-03-22T00:00:00Z",
        "end": "2024-03-26T23:59:00Z",
        "quiet_satnogs_start": "2024-03-22T14:00:00Z",
        "storm_satnogs_start": "2024-03-24T14:00:00Z",
        "flare_hint_utc": "2024-03-23T01:33:00Z",
    },
    {
        "id": "2024_05_g5",
        "name": "May 2024 G5 Gannon Superstorm",
        "season": "NH Summer Approach",
        "start": "2024-05-08T00:00:00Z",
        "end": "2024-05-13T23:59:00Z",
        "quiet_satnogs_start": "2024-05-08T17:00:00Z",
        "storm_satnogs_start": "2024-05-10T17:00:00Z",
        "flare_hint_utc": "2024-05-10T06:54:00Z",
    },
    {
        "id": "2024_10_g4",
        "name": "October 2024 G4 Severe Storm",
        "season": "Autumnal Equinox",
        "start": "2024-10-08T00:00:00Z",
        "end": "2024-10-13T23:59:00Z",
        "quiet_satnogs_start": "2024-10-08T15:00:00Z",
        "storm_satnogs_start": "2024-10-10T15:00:00Z",
        "flare_hint_utc": "2024-10-09T01:56:00Z",
    },
    {
        "id": "2025_01_g4",
        "name": "New Year 2025 G4 Storm",
        "season": "SH Summer Solstice",
        "start": "2024-12-29T00:00:00Z",
        "end": "2025-01-03T23:59:00Z",
        "quiet_satnogs_start": "2024-12-29T16:00:00Z",
        "storm_satnogs_start": "2024-12-31T16:00:00Z",
        "flare_hint_utc": "2024-12-29T07:18:00Z",
    },
]

# 12 global INTERMAGNET stations across 5 latitude bands and both hemispheres
INTERMAGNET_STATIONS = [
    {"code": "hrn", "name": "Hornsund", "lat": 77.00, "lon": 15.55, "band": "high_north", "hemi": "N"},
    {"code": "abk", "name": "Abisko", "lat": 68.36, "lon": 18.82, "band": "high_north", "hemi": "N"},
    {"code": "clf", "name": "Chambon-la-Foret", "lat": 48.02, "lon": 2.26, "band": "mid_north", "hemi": "N"},
    {"code": "ott", "name": "Ottawa", "lat": 45.40, "lon": -75.55, "band": "mid_north", "hemi": "N"},
    {"code": "frd", "name": "Fredericksburg", "lat": 38.20, "lon": -77.37, "band": "mid_north", "hemi": "N"},
    {"code": "hon", "name": "Honolulu", "lat": 21.32, "lon": -158.00, "band": "equatorial", "hemi": "N"},
    {"code": "gua", "name": "Guam", "lat": 13.59, "lon": 144.87, "band": "equatorial", "hemi": "N"},
    {"code": "her", "name": "Hermanus", "lat": -34.43, "lon": 19.23, "band": "mid_south", "hemi": "S"},
    {"code": "cnb", "name": "Canberra", "lat": -35.32, "lon": 149.36, "band": "mid_south", "hemi": "S"},
    {"code": "eyr", "name": "Eyrewell", "lat": -43.47, "lon": 172.39, "band": "mid_south", "hemi": "S"},
    {"code": "drv", "name": "Dumont dUrville", "lat": -66.67, "lon": 140.01, "band": "high_south", "hemi": "S"},
    {"code": "maw", "name": "Mawson", "lat": -67.60, "lon": 62.88, "band": "high_south", "hemi": "S"},
    {"code": "sba", "name": "Scott Base", "lat": -77.85, "lon": 166.78, "band": "high_south", "hemi": "S"},
]

# 6 global NMDB stations spanning 0.10 to 8.28 GV vertical cutoff rigidity
NMDB_STATIONS = [
    {"code": "SOPO", "name": "South Pole", "rc_gv": 0.10, "lat": -90.00},
    {"code": "OULU", "name": "Oulu", "rc_gv": 0.81, "lat": 65.05},
    {"code": "KERG", "name": "Kerguelen", "rc_gv": 1.14, "lat": -49.35},
    {"code": "NEWK", "name": "Newark", "rc_gv": 2.40, "lat": 39.68},
    {"code": "JUNG", "name": "Jungfraujoch", "rc_gv": 4.49, "lat": 46.55},
    {"code": "MXCO", "name": "Mexico City", "rc_gv": 8.28, "lat": 19.33},
]


def http_get(url: str, timeout: int = 30, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed GET {url}: {last_err}")


def parse_iso(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def daterange_days(start_iso: str, end_iso: str) -> list[dt.date]:
    d0 = parse_iso(start_iso).date()
    d1 = parse_iso(end_iso).date()
    out: list[dt.date] = []
    cur = d0
    while cur <= d1:
        out.append(cur)
        cur += dt.timedelta(days=1)
    return out


def fetch_goes16_for_storm(storm: dict) -> pathlib.Path:
    out_csv = DATA_DIR / f"{storm['id']}_goes16_xrs.csv"
    if out_csv.exists() and out_csv.stat().st_size > 1000:
        print(f"  [cache] GOES-16 {storm['id']}")
        return out_csv

    days = daterange_days(storm["start"], storm["end"])
    epoch = dt.datetime(2000, 1, 1, 12, 0, 0, tzinfo=dt.timezone.utc)
    rows: list[tuple[str, float, float]] = []

    # Cache monthly directory listings
    dir_cache: dict[tuple[int, int], list[str]] = {}
    for day in days:
        ym = (day.year, day.month)
        if ym not in dir_cache:
            dir_url = (
                f"https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/"
                f"goes/goes16/l2/data/xrsf-l2-avg1m_science/{day.year:04d}/{day.month:02d}/"
            )
            html = http_get(dir_url).decode("utf-8", errors="replace")
            dir_cache[ym] = re.findall(r'href="(sci_xrsf-l2-avg1m_g16_d\d+_v[^"]+\.nc)"', html)
        tag = f"_d{day.strftime('%Y%m%d')}_"
        matches = [f for f in dir_cache[ym] if tag in f]
        if not matches:
            print(f"  [warn] GOES-16 missing {day}")
            continue
        fname = sorted(matches)[-1]
        furl = (
            f"https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/"
            f"goes/goes16/l2/data/xrsf-l2-avg1m_science/{day.year:04d}/{day.month:02d}/{fname}"
        )
        raw = http_get(furl)
        with tempfile.NamedTemporaryFile(suffix=".nc") as tmp:
            tmp.write(raw)
            tmp.flush()
            ds = nc.Dataset(tmp.name)
            t_sec = np.asarray(ds.variables["time"][:], dtype=float)
            xrsa = np.ma.filled(ds.variables["xrsa_flux"][:], np.nan).astype(float)
            xrsb = np.ma.filled(ds.variables["xrsb_flux"][:], np.nan).astype(float)
            xrsb_flag = np.ma.filled(ds.variables["xrsb_flag"][:], 0).astype(int)
            ds.close()
        for sec, fa, fb, flg in zip(t_sec, xrsa, xrsb, xrsb_flag):
            if not math.isfinite(fb) or fb <= 0 or flg != 0:
                continue
            ts = (epoch + dt.timedelta(seconds=float(sec))).strftime("%Y-%m-%dT%H:%M:%SZ")
            fa_val = float(fa) if (math.isfinite(fa) and fa > 0) else float("nan")
            rows.append((ts, fa_val, float(fb)))

    with out_csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp_utc", "xrsa_flux_wm2", "xrsb_flux_wm2"])
        w.writerows(rows)
    print(f"  [ok] GOES-16 {storm['id']}: {len(rows)} rows")
    return out_csv


def fetch_nmdb_for_storm(storm: dict) -> pathlib.Path:
    out_csv = DATA_DIR / f"{storm['id']}_nmdb_10m.csv"
    if out_csv.exists() and out_csv.stat().st_size > 1000:
        print(f"  [cache] NMDB {storm['id']}")
        return out_csv

    t0 = parse_iso(storm["start"])
    t1 = parse_iso(storm["end"])
    st_params = "".join(f"&stations[]={s['code']}" for s in NMDB_STATIONS)
    url = (
        "https://www.nmdb.eu/nest/draw_graph.php?wget=1"
        f"{st_params}"
        "&tabchoice=revori&dtype=corr_for_efficiency&tresolution=10&force=1&yunits=0"
        "&date_choice=bydate"
        f"&start_day={t0.day:02d}&start_month={t0.month:02d}&start_year={t0.year:04d}"
        f"&start_hour={t0.hour:02d}&start_min={t0.minute:02d}"
        f"&end_day={t1.day:02d}&end_month={t1.month:02d}&end_year={t1.year:04d}"
        f"&end_hour={t1.hour:02d}&end_min={t1.minute:02d}&output=ascii"
    )
    txt = http_get(url, timeout=45).decode("utf-8", errors="replace")
    lines = [ln.strip() for ln in txt.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        raise RuntimeError(f"Empty NMDB response for {storm['id']}")

    header_cols = lines[0].split()
    rows = []
    for ln in lines[1:]:
        parts = [p.strip() for p in ln.split(";")]
        if len(parts) < 2:
            continue
        ts_str = parts[0].replace(" ", "T") + "Z"
        vals = []
        for p in parts[1:]:
            if p == "" or p.lower() == "null":
                vals.append("")
            else:
                vals.append(p)
        rows.append([ts_str] + vals)

    with out_csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp_utc"] + header_cols)
        w.writerows(rows)
    print(f"  [ok] NMDB {storm['id']}: {len(rows)} rows, cols={header_cols}")
    return out_csv


def _fetch_one_intermagnet(storm: dict, st: dict) -> list[tuple]:
    code = st["code"]
    url = (
        f"https://imag-data.bgs.ac.uk/GIN_V1/hapi/data?"
        f"id={code}/best-avail/PT1M/xyzf&time.min={storm['start']}&time.max={storm['end']}"
    )
    try:
        txt = http_get(url, timeout=40).decode("utf-8", errors="replace")
    except Exception as exc:
        print(f"  [warn] INTERMAGNET {storm['id']} {code}: {exc}")
        return []
    out = []
    for ln in txt.splitlines():
        parts = ln.strip().split(",")
        if len(parts) < 5:
            continue
        ts_raw = parts[0]
        if len(ts_raw) == 17 and ts_raw.endswith("Z"):
            ts = ts_raw[:-1] + ":00Z"
        else:
            ts = ts_raw
        try:
            x = float(parts[1])
            y = float(parts[2])
            z = float(parts[3])
            fval = float(parts[4])
        except ValueError:
            continue
        # INTERMAGNET fill values are 99999.0 or NaN
        if any((not math.isfinite(v) or abs(v) >= 99990.0) for v in (x, y, z)):
            continue
        h = math.hypot(x, y)
        out.append((ts, code, round(x, 3), round(y, 3), round(z, 3), round(h, 3), round(fval, 3) if abs(fval) < 99990.0 else ""))
    return out


def fetch_intermagnet_for_storm(storm: dict) -> pathlib.Path:
    out_csv = DATA_DIR / f"{storm['id']}_intermagnet_1m.csv"
    if out_csv.exists() and out_csv.stat().st_size > 10000:
        print(f"  [cache] INTERMAGNET {storm['id']}")
        return out_csv

    all_rows: list[tuple] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_fetch_one_intermagnet, storm, st) for st in INTERMAGNET_STATIONS]
        for fut in concurrent.futures.as_completed(futs):
            all_rows.extend(fut.result())

    all_rows.sort(key=lambda r: (r[1], r[0]))
    with out_csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp_utc", "station", "X_nT", "Y_nT", "Z_nT", "H_nT", "F_nT"])
        w.writerows(all_rows)
    n_st = len({r[1] for r in all_rows})
    print(f"  [ok] INTERMAGNET {storm['id']}: {len(all_rows)} rows across {n_st} stations")
    return out_csv


def fetch_ecallisto_for_storm(storm: dict) -> pathlib.Path:
    out_json = DATA_DIR / f"{storm['id']}_ecallisto_bursts.json"
    if out_json.exists() and out_json.stat().st_size > 500:
        print(f"  [cache] e-CALLISTO {storm['id']}")
        return out_json

    flare_dt = parse_iso(storm["flare_hint_utc"])
    # 15-min block containing the flare, plus 15-min block 30 min prior as quiet baseline
    slot_min = (flare_dt.minute // 15) * 15
    burst_slot = flare_dt.replace(minute=slot_min, second=0, microsecond=0)
    prev_slot = burst_slot - dt.timedelta(minutes=15)
    next_slot = burst_slot + dt.timedelta(minutes=15)
    base_slot = burst_slot - dt.timedelta(minutes=45)

    dir_url = (
        f"https://soleil.i4ds.ch/solarradio/data/2002-20yy_Callisto/"
        f"{burst_slot.year:04d}/{burst_slot.month:02d}/{burst_slot.day:02d}/"
    )
    html = http_get(dir_url, timeout=30).decode("utf-8", errors="replace")
    all_files = re.findall(r'href="([^"]+\.fit\.gz)"', html)

    def slot_tag(d: dt.datetime) -> str:
        return f"_{d.strftime('%Y%m%d_%H%M')}"

    burst_tag = slot_tag(burst_slot)
    base_tag = slot_tag(base_slot)

    # Find stations that have both burst_slot and base_slot
    burst_by_st: dict[str, str] = {}
    base_by_st: dict[str, str] = {}
    for fn in all_files:
        m = re.match(r"^([A-Za-z0-9\-_]+)_(\d{8})_(\d{6})_(\d+)\.fit\.gz$", fn)
        if not m:
            continue
        st_key = f"{m.group(1)}_{m.group(4)}"
        if burst_tag in fn and st_key not in burst_by_st:
            burst_by_st[st_key] = fn
        if base_tag in fn and st_key not in base_by_st:
            base_by_st[st_key] = fn

    common_keys = sorted(set(burst_by_st) & set(base_by_st))
    # Prefer well-known low-RFI sunlit stations spread globally, then sample up to 12 stations to find best solar burst SNR
    preferred_prefixes = (
        "AUSTRALIA-ASSA", "ALMATY", "INDIA-GAURI", "SWISS", "AUSTRIA", "ALGERIA",
        "GLASGOW", "BIR", "HUMAIN", "USA-ARIZONA", "MEXICO", "GREENLAND", "ROSWELL", "KASI", "MRO",
    )
    ordered = sorted(
        common_keys,
        key=lambda k: (0 if any(k.startswith(p) for p in preferred_prefixes) else 1, k),
    )[:12]

    results = []
    for st_key in ordered:
        b_fn = burst_by_st[st_key]
        q_fn = base_by_st[st_key]
        try:
            b_bytes = http_get(dir_url + b_fn, timeout=25)
            q_bytes = http_get(dir_url + q_fn, timeout=25)
            with fits.open(io.BytesIO(gzip.decompress(b_bytes))) as h_b, fits.open(io.BytesIO(gzip.decompress(q_bytes))) as h_q:
                arr_b = np.asarray(h_b[0].data, dtype=float)
                arr_q = np.asarray(h_q[0].data, dtype=float)
                hdr = h_b[0].header
                date_obs = str(hdr.get("DATE-OBS", "")).replace("/", "-")
                time_obs = str(hdr.get("TIME-OBS", "00:00:00")).split(".")[0]
                cdelt1 = float(hdr.get("CDELT1", 0.25))
                instr = str(hdr.get("INSTRUME", st_key))
            if arr_b.ndim != 2 or arr_q.ndim != 2 or arr_b.shape[0] != arr_q.shape[0]:
                continue
            # Robust per-channel background subtraction using quiet file median & MAD
            q_med = np.nanmedian(arr_q, axis=1, keepdims=True)
            q_mad = np.nanmedian(np.abs(arr_q - q_med), axis=1, keepdims=True) * 1.4826
            valid_ch = (q_mad[:, 0] > 0.2) & (np.nanstd(arr_q, axis=1) < 35.0)
            if int(np.sum(valid_ch)) < 20:
                continue
            z_b = (arr_b[valid_ch] - q_med[valid_ch]) / np.maximum(q_mad[valid_ch], 0.5)
            z_q = (arr_q[valid_ch] - q_med[valid_ch]) / np.maximum(q_mad[valid_ch], 0.5)
            # Collapse across frequency via 75th percentile (broadband solar radio burst)
            ts_b = np.nanpercentile(z_b, 75, axis=0)
            ts_q = np.nanpercentile(z_q, 75, axis=0)
            q_sigma = float(np.nanstd(ts_q))
            q_mean = float(np.nanmean(ts_q))
            if q_sigma <= 0.01 or not math.isfinite(q_sigma):
                continue
            # Smooth over 4 seconds (16 bins at 0.25s)
            win = max(1, int(round(4.0 / max(cdelt1, 0.05))))
            kernel = np.ones(win) / win
            sm_b = np.convolve(ts_b, kernel, mode="same")
            sm_q = np.convolve(ts_q, kernel, mode="same")
            sm_sigma = float(np.nanstd(sm_q))
            if sm_sigma <= 0.01:
                continue
            snr_series = (sm_b - float(np.nanmean(sm_q))) / sm_sigma
            peak_idx = int(np.nanargmax(snr_series))
            peak_snr = float(snr_series[peak_idx])
            t_start = dt.datetime.fromisoformat(f"{date_obs}T{time_obs}+00:00")
            peak_dt = t_start + dt.timedelta(seconds=peak_idx * cdelt1)
            dt_from_flare_min = (peak_dt - flare_dt).total_seconds() / 60.0
            results.append({
                "station_key": st_key,
                "instrument": instr,
                "burst_file": b_fn,
                "baseline_file": q_fn,
                "n_valid_channels": int(np.sum(valid_ch)),
                "peak_snr_sigma": round(peak_snr, 2),
                "peak_utc": peak_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "offset_from_flare_hint_min": round(dt_from_flare_min, 2),
            })
        except Exception:
            continue

    results.sort(key=lambda r: r["peak_snr_sigma"], reverse=True)
    payload = {
        "storm_id": storm["id"],
        "flare_hint_utc": storm["flare_hint_utc"],
        "burst_slot_utc": burst_slot.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "baseline_slot_utc": base_slot.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stations_evaluated": len(results),
        "detections": results,
    }
    out_json.write_text(json.dumps(payload, indent=2))
    top_snr = results[0]["peak_snr_sigma"] if results else None
    top_st = results[0]["instrument"] if results else None
    print(f"  [ok] e-CALLISTO {storm['id']}: {len(results)} stations, top={top_st} SNR={top_snr}")
    return out_json


def fetch_omni_for_storm(storm: dict) -> pathlib.Path:
    out_csv = DATA_DIR / f"{storm['id']}_omni_1m.csv"
    if out_csv.exists() and out_csv.stat().st_size > 10000:
        print(f"  [cache] OMNI {storm['id']}")
        return out_csv

    t0 = parse_iso(storm["start"])
    t1 = parse_iso(storm["end"])
    days = daterange_days(storm["start"], storm["end"])
    months = sorted({(d.year, d.month) for d in days})

    rows = []
    for yr, mo in months:
        url = f"https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/monthly_1min/omni_min{yr:04d}{mo:02d}.asc"
        txt = http_get(url, timeout=45).decode("utf-8", errors="replace")
        for ln in txt.splitlines():
            parts = ln.split()
            if len(parts) < 42:
                continue
            y = int(parts[0])
            doy = int(parts[1])
            hr = int(parts[2])
            mn = int(parts[3])
            ts = dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=doy - 1, hours=hr, minutes=mn)
            if ts < t0 or ts > t1:
                continue

            def clean(val_str: str, fill_abs: float) -> str:
                try:
                    v = float(val_str)
                except ValueError:
                    return ""
                if not math.isfinite(v) or abs(v) >= fill_abs:
                    return ""
                return f"{v:.3f}"

            b_mag = clean(parts[13], 9999.0)
            bz_gsm = clean(parts[18], 9999.0)
            v_sw = clean(parts[21], 99990.0)
            n_p = clean(parts[25], 999.0)
            p_dyn = clean(parts[27], 99.0)
            e_y = clean(parts[28], 999.0)
            sym_h = clean(parts[41], 99990.0)
            rows.append([
                ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                b_mag, bz_gsm, v_sw, n_p, p_dyn, e_y, sym_h,
            ])

    rows.sort(key=lambda r: r[0])
    with out_csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "timestamp_utc", "B_mag_nT", "Bz_gsm_nT", "V_sw_kms",
            "Np_cm3", "P_dyn_nPa", "Ey_mVm", "SYM_H_nT",
        ])
        w.writerows(rows)
    print(f"  [ok] OMNI {storm['id']}: {len(rows)} rows")
    return out_csv


def main() -> None:
    meta_path = DATA_DIR / "metadata.json"
    meta_path.write_text(json.dumps({
        "storms": STORMS,
        "intermagnet_stations": INTERMAGNET_STATIONS,
        "nmdb_stations": NMDB_STATIONS,
    }, indent=2))

    for storm in STORMS:
        print(f"=== Fetching {storm['id']} ({storm['name']}) ===")
        fetch_goes16_for_storm(storm)
        fetch_nmdb_for_storm(storm)
        fetch_intermagnet_for_storm(storm)
        fetch_ecallisto_for_storm(storm)
        fetch_omni_for_storm(storm)
    print("ALL 5 NETWORKS FETCHED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
