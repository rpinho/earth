#!/usr/bin/env python3
"""Extract strictly causal GOES-16 GLM-L2-LCFA lightning features ([t - 5 min, t]) for each TC fix."""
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
OUT_CSV = ROOT / "data" / "features_glm.csv"
MANIFEST = ROOT / "raw_sources" / "manifest_glm.jsonl"

S3_BASE = "https://noaa-goes16.s3.amazonaws.com"
NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
N_FRAMES = 15  # 15 x 20s = 5.0 minutes strictly causal [t-5m, t]


def list_s3_keys(prefix):
    url = f"{S3_BASE}/?list-type=2&prefix={prefix}"
    req = urllib.request.Request(url, headers={"User-Agent": "rpinho-open-science/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_txt = resp.read()
    root = ET.fromstring(xml_txt)
    return [el.text for el in root.findall(".//s3:Key", NS)]


def process_timestamp(ts_str, fix_records):
    dt = datetime.datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ")
    prev_hr = dt - datetime.timedelta(hours=1)
    prefix = f"GLM-L2-LCFA/{prev_hr.year}/{prev_hr.timetuple().tm_yday:03d}/{prev_hr.hour:02d}/"
    keys = sorted(list_s3_keys(prefix))
    sel_keys = keys[-N_FRAMES:] if keys else []

    if not sel_keys:
        return [], [
            {"fix_idx": r["fix_idx"], "storm_id": r["storm_id"], "timestamp_utc": ts_str, "glm_n_frames": 0}
            for r in fix_records
        ]

    # Accumulate flashes per fix across the 15 x 20s frames
    acc = {
        r["fix_idx"]: {"n_in": 0, "n_out": 0, "e_in": 0.0, "e_out": 0.0, "a_in": 0.0, "n_frames": 0}
        for r in fix_records
    }
    mrecs = []
    for key in sel_keys:
        url = f"{S3_BASE}/{key}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "rpinho-open-science/1.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
            sha = hashlib.sha256(raw).hexdigest()
            mrecs.append({"modality": "GOES16_GLM_LCFA", "timestamp_utc": ts_str, "key": key, "bytes": len(raw), "sha256": sha})
            with tempfile.NamedTemporaryFile(suffix=".nc") as tf:
                tf.write(raw)
                tf.flush()
                with NC_LOCK:
                    ds = nc.Dataset(tf.name)
                    flat = np.asarray(ds.variables["flash_lat"][:], dtype=np.float64)
                    flon = np.asarray(ds.variables["flash_lon"][:], dtype=np.float64)
                    feng = np.asarray(ds.variables["flash_energy"][:], dtype=np.float64)
                    farea = np.asarray(ds.variables["flash_area"][:], dtype=np.float64)
                    ds.close()
        except Exception:
            continue

        for r in fix_records:
            st = acc[r["fix_idx"]]
            st["n_frames"] += 1
            if len(flat) == 0:
                continue
            lat0, lon0 = r["lat"], r["lon"]
            dlat = (flat - lat0) * 111.195
            dlon = (flon - lon0) * 111.195 * math.cos(math.radians(lat0))
            dist = np.hypot(dlat, dlon)
            m_in = dist <= 100.0
            m_out = (dist > 100.0) & (dist <= 300.0)
            if np.any(m_in):
                st["n_in"] += int(np.sum(m_in))
                st["e_in"] += float(np.sum(feng[m_in]))
                st["a_in"] += float(np.sum(farea[m_in]))
            if np.any(m_out):
                st["n_out"] += int(np.sum(m_out))
                st["e_out"] += float(np.sum(feng[m_out]))

    results = []
    for r in fix_records:
        st = acc[r["fix_idx"]]
        nf = st["n_frames"]
        dur_min = nf / 3.0  # 3 frames per minute
        if dur_min > 0:
            rate_in = st["n_in"] / dur_min
            rate_out = st["n_out"] / dur_min
            ratio = (rate_in + 0.1) / (rate_out + 0.1)
            log_e_in = math.log10(1.0 + st["e_in"] * 1e12)
            mean_area_in = (st["a_in"] / st["n_in"]) if st["n_in"] > 0 else 0.0
            results.append({
                "fix_idx": r["fix_idx"],
                "storm_id": r["storm_id"],
                "timestamp_utc": ts_str,
                "glm_n_frames": nf,
                "glm_flashes_inner_5m": st["n_in"],
                "glm_flashes_outer_5m": st["n_out"],
                "glm_rate_inner_per_min": round(rate_in, 4),
                "glm_rate_outer_per_min": round(rate_out, 4),
                "glm_inner_outer_ratio": round(ratio, 4),
                "glm_log_energy_inner": round(log_e_in, 4),
                "glm_mean_area_inner_km2": round(mean_area_in, 3),
            })
        else:
            results.append({
                "fix_idx": r["fix_idx"], "storm_id": r["storm_id"], "timestamp_utc": ts_str, "glm_n_frames": 0
            })
    return mrecs, results


def main():
    df = pd.read_csv(COHORT_CSV)
    df["fix_idx"] = np.arange(len(df))
    by_ts = {}
    for rec in df.to_dict("records"):
        by_ts.setdefault(rec["timestamp_utc"], []).append(rec)

    all_rows = []
    manifest_rows = []
    errors = []
    with ThreadPoolExecutor(max_workers=20) as ex:
        futs = {ex.submit(process_timestamp, ts, recs): ts for ts, recs in sorted(by_ts.items())}
        for i, fut in enumerate(as_completed(futs), 1):
            ts = futs[fut]
            try:
                mrecs, rows = fut.result()
                manifest_rows.extend(mrecs)
                all_rows.extend(rows)
            except Exception as e:
                errors.append((ts, str(e)))
                for r in by_ts[ts]:
                    all_rows.append({"fix_idx": r["fix_idx"], "storm_id": r["storm_id"], "timestamp_utc": ts, "glm_n_frames": 0})
            if i % 100 == 0 or i == len(futs):
                print(f"[GLM] {i}/{len(futs)} timestamps done (files={len(manifest_rows)}, errors={len(errors)})", flush=True)

    all_rows.sort(key=lambda r: r["fix_idx"])
    fields = [
        "fix_idx", "storm_id", "timestamp_utc", "glm_n_frames",
        "glm_flashes_inner_5m", "glm_flashes_outer_5m",
        "glm_rate_inner_per_min", "glm_rate_outer_per_min",
        "glm_inner_outer_ratio", "glm_log_energy_inner", "glm_mean_area_inner_km2",
    ]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(all_rows)
    manifest_rows.sort(key=lambda r: (r["timestamp_utc"], r["key"]))
    with open(MANIFEST, "w", encoding="utf-8") as f:
        for r in manifest_rows:
            f.write(json.dumps(r) + "\n")
    print(f"[GLM] DONE: {len(all_rows)} rows, {len(manifest_rows)} files, {len(errors)} errors")
    if errors:
        print("Errors sample:", errors[:5])


if __name__ == "__main__":
    main()
