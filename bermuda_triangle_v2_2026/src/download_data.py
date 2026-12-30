#!/usr/bin/env python3
"""Download real primary datasets for Bermuda Triangle Multi-Modality Audit v2.

Sources:
1. NTSB Aviation Accident Database (avall.zip -> avall.mdb -> events.csv)
2. NOAA NCEI IGRF-14 (1900-2030) & WMM2025 (2025-2030) spherical harmonic coefficients
3. NOAA NDBC Historical Standard Meteorological Buoy Data (2015-2024)
4. NOAA AOML Global Drifter Program 6-hour QC trajectories (DOI: 10.25921/7ntx-z961, 2019-2024)
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_sources"
NDBC_DIR = RAW / "ndbc"
GDP_DIR = RAW / "gdp"
NDBC_DIR.mkdir(parents=True, exist_ok=True)
GDP_DIR.mkdir(parents=True, exist_ok=True)

# Stations: Bermuda Triangle (inside / apex / western boundary) vs Matched Controls
NDBC_STATIONS = {
    # Bermuda Triangle stations
    "41046": {"group": "triangle", "name": "East Bahamas", "lat": 23.822, "lon": -68.384},
    "41047": {"group": "triangle", "name": "NE Bahamas", "lat": 27.514, "lon": -71.494},
    "41048": {"group": "triangle", "name": "West Bermuda", "lat": 31.831, "lon": -69.573},
    "41049": {"group": "triangle", "name": "South Bermuda", "lat": 27.490, "lon": -62.938},
    "41010": {"group": "triangle", "name": "Canaveral East", "lat": 28.878, "lon": -78.485},
    "41043": {"group": "triangle", "name": "NE Puerto Rico", "lat": 21.028, "lon": -64.793},
    # Gulf of Mexico control stations (matched subtropical basin)
    "42001": {"group": "gulf_control", "name": "Mid Gulf", "lat": 25.926, "lon": -89.662},
    "42002": {"group": "gulf_control", "name": "West Gulf", "lat": 26.055, "lon": -93.646},
    "42003": {"group": "gulf_control", "name": "East Gulf", "lat": 25.925, "lon": -85.616},
    "42039": {"group": "gulf_control", "name": "Pensacola", "lat": 28.787, "lon": -86.007},
    # North Atlantic control stations (outside Triangle, US East Coast / Shelf / Slope)
    "41002": {"group": "natl_control", "name": "South Hatteras", "lat": 31.759, "lon": -74.936},
    "44008": {"group": "natl_control", "name": "Nantucket", "lat": 40.496, "lon": -69.250},
    "44011": {"group": "natl_control", "name": "Georges Bank", "lat": 41.093, "lon": -66.562},
    "44014": {"group": "natl_control", "name": "Virginia Beach", "lat": 36.609, "lon": -74.842},
}

YEARS = list(range(2015, 2025))


def fetch_url(url: str, dest: Path, timeout: int = 60) -> tuple[str, bool, str]:
    if dest.exists() and dest.stat().st_size > 100:
        return (str(dest.name), True, "cached")
    req = urllib.request.Request(url, headers={"User-Agent": "bermuda-audit-v2/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        if len(data) < 50:
            return (str(dest.name), False, f"too_small:{len(data)}")
        dest.write_bytes(data)
        return (str(dest.name), True, f"ok:{len(data)}")
    except Exception as exc:
        return (str(dest.name), False, f"err:{exc}")


def download_ndbc() -> dict:
    tasks = []
    for st in NDBC_STATIONS:
        for yr in YEARS:
            url = f"https://www.ndbc.noaa.gov/data/historical/stdmet/{st}h{yr}.txt.gz"
            dest = NDBC_DIR / f"{st}h{yr}.txt.gz"
            tasks.append((url, dest))
    ok = 0
    miss = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(fetch_url, u, d, 30) for u, d in tasks]
        for f in concurrent.futures.as_completed(futs):
            name, success, msg = f.result()
            if success:
                ok += 1
            else:
                miss.append((name, msg))
    print(f"[NDBC] downloaded/cached {ok}/{len(tasks)} station-years (missing: {len(miss)})")
    return {"downloaded": ok, "total_requested": len(tasks), "missing_count": len(miss)}


def download_gdp() -> dict:
    # Real NOAA AOML Global Drifter Program 6-hour QC trajectories (2019-2024)
    # 4 bounding boxes: Bermuda Triangle + Florida Straits, Gulf of Mexico, NE Atlantic, California Coast
    regions = {
        "bermuda_triangle_box": (18.0, 33.0, -81.0, -63.0),
        "gulf_of_mexico": (21.0, 30.0, -96.0, -82.0),
        "ne_atlantic": (35.0, 44.0, -75.0, -63.0),
        "california_coast": (30.0, 42.0, -127.0, -117.0),
    }
    gdp_years = [2019, 2020, 2021, 2022, 2023, 2024]
    tasks = []
    for reg, (lat0, lat1, lon0, lon1) in regions.items():
        for yr in gdp_years:
            t0 = f"{yr}-01-01T00:00:00Z"
            t1 = f"{yr}-12-31T23:59:59Z"
            qs = (
                f"ID,time,latitude,longitude,vn,ve,drogue_lost_date"
                f"&time%3E={t0}&time%3C={t1}"
                f"&latitude%3E={lat0}&latitude%3C={lat1}"
                f"&longitude%3E={lon0}&longitude%3C={lon1}"
            )
            url = f"https://erddap.aoml.noaa.gov/gdp/erddap/tabledap/drifter_6hour_qc.csv?{qs}"
            dest = GDP_DIR / f"gdp_{reg}_{yr}.csv"
            tasks.append((url, dest))
    ok = 0
    miss = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_url, u, d, 120) for u, d in tasks]
        for f in concurrent.futures.as_completed(futs):
            name, success, msg = f.result()
            if success:
                ok += 1
            else:
                miss.append((name, msg))
    print(f"[GDP] downloaded/cached {ok}/{len(tasks)} region-years (missing: {len(miss)})")
    if miss:
        print("  GDP missing:", miss[:5])
    return {"downloaded": ok, "total_requested": len(tasks), "missing": miss}


def extract_ntsb() -> dict:
    mdb = RAW / "avall.mdb"
    if not mdb.exists():
        subprocess.run(["unzip", "-o", str(RAW / "avall.zip"), "-d", str(RAW)], check=True)
    events_csv = RAW / "ntsb_events.csv"
    aircraft_csv = RAW / "ntsb_aircraft.csv"
    if not events_csv.exists() or events_csv.stat().st_size < 1000:
        print("[NTSB] exporting events table via mdb-export...")
        with events_csv.open("wb") as f:
            subprocess.run(["mdb-export", str(mdb), "events"], stdout=f, check=True)
    if not aircraft_csv.exists() or aircraft_csv.stat().st_size < 1000:
        print("[NTSB] exporting aircraft table via mdb-export...")
        with aircraft_csv.open("wb") as f:
            subprocess.run(["mdb-export", str(mdb), "aircraft"], stdout=f, check=True)
    print(f"[NTSB] events={events_csv.stat().st_size/1e6:.1f} MB, aircraft={aircraft_csv.stat().st_size/1e6:.1f} MB")
    return {
        "events_bytes": events_csv.stat().st_size,
        "aircraft_bytes": aircraft_csv.stat().st_size,
    }


def main() -> None:
    t0 = time.time()
    ntsb_info = extract_ntsb()
    ndbc_info = download_ndbc()
    gdp_info = download_gdp()
    manifest = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ntsb": ntsb_info,
        "ndbc": ndbc_info,
        "gdp": gdp_info,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    (RAW / "download_manifest.json").write_text(json.dumps(manifest, indent=2))
    print("DONE:", json.dumps(manifest))


if __name__ == "__main__":
    main()
