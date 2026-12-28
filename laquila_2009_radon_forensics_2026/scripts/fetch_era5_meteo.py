#!/usr/bin/env python3
"""Fetch Open-Meteo ERA5 historical daily mean surface pressure, temperature, and precipitation
for Central Apennines IRON radon stations (2009-2021) for meteorological detrending."""
import json
import pathlib
import time
import urllib.request

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "data/era5")
OUT_DIR.mkdir(parents=True, exist_ok=True)

STATIONS = {
    "CTTR": (42.617, 13.159, "2010-05-01", "2021-12-31"),
    "CMPL": (41.738, 13.679, "2009-10-01", "2019-12-31"),
    "FRME": (42.111, 13.442, "2013-06-01", "2021-12-31"),
    "MURB": (43.263, 12.525, "2013-07-01", "2021-12-31"),
    "PTRL": (43.443, 12.439, "2010-04-01", "2016-12-31"),
    "NRCA": (42.834, 13.114, "2016-08-01", "2021-12-31"),
    "SSFR": (43.436, 12.782, "2013-10-01", "2021-12-31"),
    "CDCA": (43.458, 12.234, "2014-01-01", "2021-12-31"),
    "MSDA": (42.111, 13.394, "2009-10-01", "2012-12-31"),
    "AQU":  (42.383, 13.316, "2019-06-01", "2021-12-31"),
}

for code, (lat, lon, start, end) in STATIONS.items():
    dest = OUT_DIR / f"era5_daily_{code}.json"
    if dest.exists() and dest.stat().st_size > 100:
        print(f"  cached {code}")
        continue
    url = (
        f"https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={lat}&longitude={lon}&start_date={start}&end_date={end}"
        f"&daily=temperature_2m_mean,precipitation_sum,surface_pressure_mean,wind_speed_10m_max"
        f"&timezone=UTC"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "laquila-forensics-2026/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    d = json.loads(data)
    print(f"  OK {code}: {len(d.get('daily', {}).get('time', []))} days", flush=True)
    time.sleep(0.3)
