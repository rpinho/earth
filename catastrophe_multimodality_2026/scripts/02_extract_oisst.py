#!/usr/bin/env python3
"""Extract strictly causal (t - 1 day) NOAA NCEI OISST v2.1 SST & anomaly for each TC fix."""
import csv
import hashlib
import json
import math
import tempfile
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import netCDF4 as nc
import numpy as np
import pandas as pd

NC_LOCK = threading.Lock()

ROOT = Path(__file__).resolve().parent.parent
COHORT_CSV = ROOT / "data" / "cohort_hurdat2_2020_2024.csv"
OUT_CSV = ROOT / "data" / "features_oisst.csv"
MANIFEST = ROOT / "raw_sources" / "manifest_oisst.jsonl"
CACHE_DIR = ROOT / "raw_sources" / "oisst_cache"


def fetch_and_extract_day(prev_date, fix_records):
    ym = prev_date[:4] + prev_date[5:7]
    ymd = prev_date.replace("-", "")
    fname = f"oisst-avhrr-v02r01.{ymd}.nc"
    url = f"https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/{ym}/{fname}"
    fpath = CACHE_DIR / fname
    if not fpath.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "rpinho-open-science/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        fpath.write_bytes(data)
    else:
        data = fpath.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    manifest_rec = {"modality": "OISST_v2.1", "date": prev_date, "url": url, "bytes": len(data), "sha256": sha}

    with NC_LOCK:
        ds = nc.Dataset(str(fpath))
        lats = np.asarray(ds.variables["lat"][:], dtype=np.float64)
        lons = np.asarray(ds.variables["lon"][:], dtype=np.float64)
        sst = ds.variables["sst"][0, 0, :, :]
        anom = ds.variables["anom"][0, 0, :, :]
        ds.close()

    results = []
    for rec in fix_records:
        lat0 = rec["lat"]
        lon0 = rec["lon"]
        lon360 = lon0 + 360.0 if lon0 < 0 else lon0
        # 100 km ~ 1.0 deg box
        lat_mask = np.abs(lats - lat0) <= 1.25
        lon_mask = np.abs(lons - lon360) <= 1.25 / max(0.2, math.cos(math.radians(lat0)))
        sub_lats = lats[lat_mask]
        sub_lons = lons[lon_mask]
        sub_sst = sst[np.ix_(lat_mask, lon_mask)]
        sub_anom = anom[np.ix_(lat_mask, lon_mask)]

        GLAT, GLON = np.meshgrid(sub_lats, sub_lons, indexing="ij")
        dlat = (GLAT - lat0) * 111.195
        dlon = (GLON - lon360) * 111.195 * math.cos(math.radians(lat0))
        dist = np.hypot(dlat, dlon)
        in_r = dist <= 100.0

        n_tot = int(np.sum(in_r))
        valid_mask = in_r & (~np.ma.getmaskarray(sub_sst))
        n_val = int(np.sum(valid_mask))
        ocean_frac = n_val / n_tot if n_tot > 0 else 0.0

        if n_val > 0:
            vals_sst = np.asarray(sub_sst[valid_mask], dtype=np.float64)
            vals_anom = np.asarray(sub_anom[valid_mask], dtype=np.float64)
            sst_mean = float(np.mean(vals_sst))
            sst_max = float(np.max(vals_sst))
            anom_mean = float(np.mean(vals_anom))
            sst_gt265 = max(0.0, sst_mean - 26.5)
        else:
            sst_mean = sst_max = anom_mean = sst_gt265 = float("nan")

        results.append({
            "fix_idx": rec["fix_idx"],
            "storm_id": rec["storm_id"],
            "timestamp_utc": rec["timestamp_utc"],
            "oisst_prev_date": prev_date,
            "oisst_ocean_frac_100km": round(ocean_frac, 4),
            "oisst_sst_mean_c": round(sst_mean, 4) if not math.isnan(sst_mean) else "",
            "oisst_sst_max_c": round(sst_max, 4) if not math.isnan(sst_max) else "",
            "oisst_anom_mean_c": round(anom_mean, 4) if not math.isnan(anom_mean) else "",
            "oisst_excess_265_c": round(sst_gt265, 4) if not math.isnan(sst_gt265) else "",
        })
    return manifest_rec, results


def main():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(COHORT_CSV)
    df["fix_idx"] = np.arange(len(df))
    by_date = {}
    for rec in df.to_dict("records"):
        by_date.setdefault(rec["prev_date_utc"], []).append(rec)

    all_rows = []
    manifest_rows = []
    errors = []
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(fetch_and_extract_day, d, recs): d for d, recs in sorted(by_date.items())}
        for i, fut in enumerate(as_completed(futs), 1):
            d = futs[fut]
            try:
                mrec, rows = fut.result()
                manifest_rows.append(mrec)
                all_rows.extend(rows)
            except Exception as e:
                errors.append((d, str(e)))
            if i % 50 == 0 or i == len(futs):
                print(f"[OISST] {i}/{len(futs)} days done (errors={len(errors)})", flush=True)

    all_rows.sort(key=lambda r: r["fix_idx"])
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    manifest_rows.sort(key=lambda r: r["date"])
    with open(MANIFEST, "w", encoding="utf-8") as f:
        for r in manifest_rows:
            f.write(json.dumps(r) + "\n")
    print(f"[OISST] DONE: {len(all_rows)} rows, {len(manifest_rows)} files, {len(errors)} errors")
    if errors:
        print("Errors sample:", errors[:5])


if __name__ == "__main__":
    main()
