#!/usr/bin/env python3
"""
Download official USGS ComCat FDSNWS earthquake catalogs (2014-01-01 to 2026-12-28)
for seven well-instrumented tectonic regions.
Saves compressed CSVs and metadata manifest into data/.
"""
import gzip
import hashlib
import io
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

API_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

# Pre-registered bounding boxes and download magnitude floors
REGIONS = {
    "california_nevada": {
        "label": "California / Nevada",
        "minlat": 32.0, "maxlat": 42.5,
        "minlon": -125.5, "maxlon": -114.0,
        "minmag": 1.5,
        "chunk_years": 1,
    },
    "alaska": {
        "label": "Alaska",
        "minlat": 51.0, "maxlat": 72.0,
        "minlon": -179.9, "maxlon": -130.0,
        "minmag": 2.0,
        "chunk_years": 1,
    },
    "japan": {
        "label": "Japan",
        "minlat": 29.0, "maxlat": 46.0,
        "minlon": 128.0, "maxlon": 146.5,
        "minmag": 3.0,
        "chunk_years": 13,
    },
    "chile": {
        "label": "Chile",
        "minlat": -46.0, "maxlat": -17.5,
        "minlon": -76.5, "maxlon": -66.5,
        "minmag": 3.0,
        "chunk_years": 13,
    },
    "new_zealand": {
        "label": "New Zealand",
        "minlat": -48.0, "maxlat": -34.0,
        "minlon": 165.0, "maxlon": 179.9,
        "minmag": 3.0,
        "chunk_years": 13,
    },
    "mediterranean": {
        "label": "Mediterranean (Italy/Greece)",
        "minlat": 34.0, "maxlat": 47.0,
        "minlon": 6.0, "maxlon": 30.0,
        "minmag": 2.5,
        "chunk_years": 13,
    },
    "iceland": {
        "label": "Iceland",
        "minlat": 62.5, "maxlat": 67.5,
        "minlon": -25.5, "maxlon": -12.0,
        "minmag": 2.5,
        "chunk_years": 13,
    },
}

KEEP_COLS = ["time", "latitude", "longitude", "depth", "mag", "magType", "id", "net"]


from datetime import datetime, timezone


def fetch_range(params, t0_str, t1_str, retries=4):
    """Fetch USGS CSV for [t0_str, t1_str), automatically bisecting on HTTP 400 (>20k events)."""
    p = dict(params, starttime=t0_str, endtime=t1_str)
    for attempt in range(retries):
        try:
            r = requests.get(API_URL, params=p, timeout=60)
            if r.status_code == 200:
                return [r.text] if r.text.strip() else []
            if r.status_code == 204:
                return []
            if r.status_code == 400 and "20000" in r.text:
                dt0 = datetime.fromisoformat(t0_str)
                dt1 = datetime.fromisoformat(t1_str)
                mid = dt0 + (dt1 - dt0) / 2
                mid_str = mid.strftime("%Y-%m-%dT%H:%M:%S")
                print(f"  Bisecting {t0_str}..{t1_str} at {mid_str} (>20k events)")
                return fetch_range(params, t0_str, mid_str, retries) + fetch_range(params, mid_str, t1_str, retries)
            print(f"  HTTP {r.status_code} ({r.text[:120]}), retrying ({attempt+1}/{retries})...")
        except Exception as e:
            print(f"  Error {e}, retrying ({attempt+1}/{retries})...")
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Failed USGS query after {retries} attempts: {p}")


def main():
    manifest = {
        "source": API_URL,
        "starttime": "2014-01-01T00:00:00",
        "endtime": "2026-12-28T00:00:00",
        "regions": {},
    }

    for rkey, cfg in REGIONS.items():
        out_path = DATA_DIR / f"usgs_{rkey}_2014_2026.csv.gz"
        print(f"[{rkey}] Fetching USGS ComCat (M >= {cfg['minmag']})...")
        dfs = []
        if cfg["chunk_years"] == 1:
            for yr in range(2014, 2027):
                t0 = f"{yr}-01-01T00:00:00"
                t1 = f"{yr+1}-01-01T00:00:00" if yr < 2026 else "2026-12-28T00:00:00"
                params = {
                    "format": "csv",
                    "minmagnitude": cfg["minmag"],
                    "minlatitude": cfg["minlat"],
                    "maxlatitude": cfg["maxlat"],
                    "minlongitude": cfg["minlon"],
                    "maxlongitude": cfg["maxlon"],
                    "eventtype": "earthquake",
                    "orderby": "time-asc",
                }
                for txt in fetch_range(params, t0, t1):
                    df_yr = pd.read_csv(io.StringIO(txt), usecols=lambda c: c in KEEP_COLS)
                    dfs.append(df_yr)
                time.sleep(0.2)
        else:
            params = {
                "format": "csv",
                "minmagnitude": cfg["minmag"],
                "minlatitude": cfg["minlat"],
                "maxlatitude": cfg["maxlat"],
                "minlongitude": cfg["minlon"],
                "maxlongitude": cfg["maxlon"],
                "eventtype": "earthquake",
                "orderby": "time-asc",
            }
            for txt in fetch_range(params, "2014-01-01T00:00:00", "2026-12-28T00:00:00"):
                dfs.append(pd.read_csv(io.StringIO(txt), usecols=lambda c: c in KEEP_COLS))

        df = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame(columns=KEEP_COLS)
        df = df.drop_duplicates(subset=["id"]).sort_values("time").reset_index(drop=True)
        with gzip.open(out_path, "wt", encoding="utf-8") as f:
            df.to_csv(f, index=False)

        sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
        m65 = int(((df["mag"] >= 6.5) & (df["time"] >= "2015-01-01")).sum())
        print(f"  -> Saved {len(df):,} events ({m65} with M>=6.5 in 2015-2026) to {out_path.name}")
        manifest["regions"][rkey] = {
            **cfg,
            "file": out_path.name,
            "sha256": sha,
            "total_events_2014_2026": int(len(df)),
            "raw_m65_2015_2026": m65,
        }

    with open(DATA_DIR / "catalog_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    print("DONE. Manifest written to data/catalog_manifest.json")


if __name__ == "__main__":
    main()
