#!/usr/bin/env python3
"""Extract strictly causal GOES-16 ABI-L2-RRQPEF convective rainfall features for each TC fix."""
import csv
import datetime
import hashlib
import json
import math
import tempfile
import threading
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import netCDF4 as nc
import numpy as np
import pandas as pd

NC_LOCK = threading.Lock()

ROOT = Path(__file__).resolve().parent.parent
COHORT_CSV = ROOT / "data" / "cohort_hurdat2_2020_2024.csv"
OUT_CSV = ROOT / "data" / "features_abi_rrqpe.csv"
MANIFEST = ROOT / "raw_sources" / "manifest_abi_rrqpe.jsonl"

S3_BASE = "https://noaa-goes16.s3.amazonaws.com"
NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}


def list_s3_keys(prefix):
    url = f"{S3_BASE}/?list-type=2&prefix={prefix}"
    req = urllib.request.Request(url, headers={"User-Agent": "rpinho-open-science/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_txt = resp.read()
    root = ET.fromstring(xml_txt)
    return [el.text for el in root.findall(".//s3:Key", NS)]


def latlon_to_abi_xy(lat_deg, lon_deg, lon0_deg, H, r_eq, r_pol):
    """Exact GOES-R ABI PUG forward projection from geodetic lat/lon to scanning angles (x, y) rad."""
    phi = np.radians(lat_deg)
    lam = np.radians(lon_deg)
    lam0 = math.radians(lon0_deg)
    e2 = 1.0 - (r_pol / r_eq) ** 2
    phi_c = np.arctan((r_pol / r_eq) ** 2 * np.tan(phi))
    r_c = r_pol / np.sqrt(1.0 - e2 * np.cos(phi_c) ** 2)
    sx = H - r_c * np.cos(phi_c) * np.cos(lam - lam0)
    sy = -r_c * np.cos(phi_c) * np.sin(lam - lam0)
    sz = r_c * np.sin(phi_c)
    x = np.arcsin(-sy / np.sqrt(sx * sx + sy * sy + sz * sz))
    y = np.arctan(sz / sx)
    return x, y


def process_timestamp(ts_str, fix_records):
    dt = datetime.datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ")
    # Strictly causal: look in the hour ending at dt (i.e. dt - 1 hour, take last scan <= dt)
    prev_hr = dt - datetime.timedelta(hours=1)
    prefix = f"ABI-L2-RRQPEF/{prev_hr.year}/{prev_hr.timetuple().tm_yday:03d}/{prev_hr.hour:02d}/"
    keys = list_s3_keys(prefix)
    if not keys:
        return None, [
            {"fix_idx": r["fix_idx"], "storm_id": r["storm_id"], "timestamp_utc": ts_str, "abi_key": ""}
            for r in fix_records
        ]
    # Pick latest scan in [t-1h, t] (typically t-10m to t)
    key = sorted(keys)[-1]
    url = f"{S3_BASE}/{key}"
    req = urllib.request.Request(url, headers={"User-Agent": "rpinho-open-science/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    mrec = {"modality": "GOES16_ABI_RRQPEF", "timestamp_utc": ts_str, "key": key, "bytes": len(raw), "sha256": sha}

    with tempfile.NamedTemporaryFile(suffix=".nc") as tf:
        tf.write(raw)
        tf.flush()
        with NC_LOCK:
            ds = nc.Dataset(tf.name)
            proj = ds.variables["goes_imager_projection"]
            lon0 = float(proj.longitude_of_projection_origin)
            H = float(proj.perspective_point_height) + float(proj.semi_major_axis)
            r_eq = float(proj.semi_major_axis)
            r_pol = float(proj.semi_minor_axis)
            xs = np.asarray(ds.variables["x"][:], dtype=np.float64)
            ys = np.asarray(ds.variables["y"][:], dtype=np.float64)
            rr_var = ds.variables["RRQPE"]
            dqf_var = ds.variables["DQF"]

            results = []
            for rec in fix_records:
                lat0, lon0_s = rec["lat"], rec["lon"]
                # Build 300 km bounding box in lat/lon -> ABI x, y indices
                dlat_deg = 3.1
                dlon_deg = 3.1 / max(0.2, math.cos(math.radians(lat0)))
                corners_lat = np.array([lat0 - dlat_deg, lat0 - dlat_deg, lat0 + dlat_deg, lat0 + dlat_deg])
                corners_lon = np.array([lon0_s - dlon_deg, lon0_s + dlon_deg, lon0_s - dlon_deg, lon0_s + dlon_deg])
                cx, cy = latlon_to_abi_xy(corners_lat, corners_lon, lon0, H, r_eq, r_pol)

                ix0 = max(0, int(np.searchsorted(xs, np.min(cx)) - 2))
                ix1 = min(len(xs), int(np.searchsorted(xs, np.max(cx)) + 2))
                y_asc = ys[::-1]
                iy0_asc = max(0, int(np.searchsorted(y_asc, np.min(cy)) - 2))
                iy1_asc = min(len(ys), int(np.searchsorted(y_asc, np.max(cy)) + 2))
                iy0 = len(ys) - iy1_asc
                iy1 = len(ys) - iy0_asc

                if ix1 <= ix0 or iy1 <= iy0:
                    results.append({"fix_idx": rec["fix_idx"], "storm_id": rec["storm_id"], "timestamp_utc": ts_str, "abi_key": key})
                    continue

                sub_rr = rr_var[iy0:iy1, ix0:ix1]
                sub_dqf = dqf_var[iy0:iy1, ix0:ix1]
                sub_x = xs[ix0:ix1]
                sub_y = ys[iy0:iy1]
                GX, GY = np.meshgrid(sub_x, sub_y)

                cosx, sinx = np.cos(GX), np.sin(GX)
                cosy, siny = np.cos(GY), np.sin(GY)
                a_coef = sinx ** 2 + cosx ** 2 * (cosy ** 2 + (r_eq / r_pol) ** 2 * siny ** 2)
                b_coef = -2.0 * H * cosx * cosy
                c_coef = H ** 2 - r_eq ** 2
                disc = b_coef ** 2 - 4.0 * a_coef * c_coef
                valid_geo = disc > 0
                r_s = np.where(valid_geo, (-b_coef - np.sqrt(np.maximum(disc, 0.0))) / (2.0 * a_coef), np.nan)
                sx = r_s * cosx * cosy
                sy = -r_s * sinx
                sz = r_s * cosx * siny
                plat = np.degrees(np.arctan((r_eq / r_pol) ** 2 * sz / np.sqrt((H - sx) ** 2 + sy ** 2)))
                plon = lon0 - np.degrees(np.arctan2(sy, H - sx))

                dlat_km = (plat - lat0) * 111.195
                dlon_km = (plon - lon0_s) * 111.195 * math.cos(math.radians(lat0))
                dist_km = np.hypot(dlat_km, dlon_km)
                az = np.arctan2(dlon_km, dlat_km)

                valid_pix = valid_geo & (~np.ma.getmaskarray(sub_rr)) & (np.asarray(sub_dqf) == 0)
                rr_arr = np.asarray(sub_rr.filled(np.nan), dtype=np.float64)

                in100 = (dist_km <= 100.0) & valid_geo
                in100_v = in100 & valid_pix
                out300_v = (dist_km > 100.0) & (dist_km <= 300.0) & valid_pix

                n100_tot = int(np.sum(in100))
                n100_val = int(np.sum(in100_v))
                val_frac = n100_val / n100_tot if n100_tot > 0 else 0.0

                if n100_val >= 20:
                    v_in = rr_arr[in100_v]
                    rr_mean_in = float(np.mean(v_in))
                    rr_p95_in = float(np.percentile(v_in, 95))
                    rr_max_in = float(np.max(v_in))
                    rr_frac2_in = float(np.mean(v_in >= 2.0))
                    rr_frac5_in = float(np.mean(v_in >= 5.0))
                    az_in = az[in100_v]
                    oct_edges = np.linspace(-math.pi, math.pi, 9)
                    oct_active = 0
                    for k in range(8):
                        m_oct = (az_in >= oct_edges[k]) & (az_in < oct_edges[k + 1])
                        if np.any(m_oct) and float(np.mean(v_in[m_oct])) >= 2.0:
                            oct_active += 1
                    oct_sym = oct_active / 8.0
                else:
                    rr_mean_in = rr_p95_in = rr_max_in = rr_frac2_in = rr_frac5_in = oct_sym = float("nan")

                if int(np.sum(out300_v)) >= 20:
                    rr_mean_out = float(np.mean(rr_arr[out300_v]))
                else:
                    rr_mean_out = float("nan")

                def fmt(v):
                    return "" if math.isnan(v) else round(v, 4)

                results.append({
                    "fix_idx": rec["fix_idx"],
                    "storm_id": rec["storm_id"],
                    "timestamp_utc": ts_str,
                    "abi_key": key,
                    "abi_valid_frac_inner": round(val_frac, 4),
                    "abi_rr_mean_inner": fmt(rr_mean_in),
                    "abi_rr_p95_inner": fmt(rr_p95_in),
                    "abi_rr_max_inner": fmt(rr_max_in),
                    "abi_rr_frac2_inner": fmt(rr_frac2_in),
                    "abi_rr_frac5_inner": fmt(rr_frac5_in),
                    "abi_rr_octant_sym": fmt(oct_sym),
                    "abi_rr_mean_outer": fmt(rr_mean_out),
                })
            ds.close()
    return mrec, results


def main():
    df = pd.read_csv(COHORT_CSV)
    df["fix_idx"] = np.arange(len(df))
    by_ts = {}
    for rec in df.to_dict("records"):
        by_ts.setdefault(rec["timestamp_utc"], []).append(rec)

    all_rows = []
    manifest_rows = []
    errors = []
    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = {ex.submit(process_timestamp, ts, recs): ts for ts, recs in sorted(by_ts.items())}
        for i, fut in enumerate(as_completed(futs), 1):
            ts = futs[fut]
            try:
                mrec, rows = fut.result()
                if mrec:
                    manifest_rows.append(mrec)
                all_rows.extend(rows)
            except Exception as e:
                errors.append((ts, str(e)))
                for r in by_ts[ts]:
                    all_rows.append({"fix_idx": r["fix_idx"], "storm_id": r["storm_id"], "timestamp_utc": ts, "abi_key": ""})
            if i % 100 == 0 or i == len(futs):
                print(f"[ABI-RRQPEF] {i}/{len(futs)} timestamps done (errors={len(errors)})", flush=True)

    all_rows.sort(key=lambda r: r["fix_idx"])
    fields = [
        "fix_idx", "storm_id", "timestamp_utc", "abi_key", "abi_valid_frac_inner",
        "abi_rr_mean_inner", "abi_rr_p95_inner", "abi_rr_max_inner",
        "abi_rr_frac2_inner", "abi_rr_frac5_inner", "abi_rr_octant_sym", "abi_rr_mean_outer",
    ]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(all_rows)
    manifest_rows.sort(key=lambda r: r["timestamp_utc"])
    with open(MANIFEST, "w", encoding="utf-8") as f:
        for r in manifest_rows:
            f.write(json.dumps(r) + "\n")
    print(f"[ABI-RRQPEF] DONE: {len(all_rows)} rows, {len(manifest_rows)} files, {len(errors)} errors")
    if errors:
        print("Errors sample:", errors[:5])


if __name__ == "__main__":
    main()
