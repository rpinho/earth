#!/usr/bin/env python3
"""Download IRON radon & meteo CSVs for all Central Apennines stations (lat 41.5-43.6, lon 12.2-14.2)."""
import json
import pathlib
import urllib.request
import pandas as pd

IRON_DIR = pathlib.Path(__file__).resolve().parent.parent / "data/iron")
meta = json.loads((IRON_DIR / "figshare_article_27292554.json").read_text())
files_by_name = {f["name"]: f for f in meta["files"]}

st = pd.read_csv(IRON_DIR / "stations.csv", sep=";", encoding="utf-8-sig")
st["Latitude"] = pd.to_numeric(st["Latitude"], errors="coerce")
st["Longitude"] = pd.to_numeric(st["Longitude"], errors="coerce")

# Select long-running Central Apennines stations
cand = st[(st["Latitude"].between(41.5, 43.6)) & (st["Longitude"].between(12.2, 14.2))].copy()
print(f"Found {len(cand)} IRON stations in Central Apennines box:")
print(cand[["Station_Code", "Start", "Stop", "Latitude", "Longitude", "Installation_Type"]].to_string(index=False))

# Priority stations with >= 2 years of data
priority = ["CTTR", "CMPL", "FRME", "MURB", "PTRL", "NRCA", "MSDA", "SSFR", "CDCA", "AQU", "GALL", "BADI", "PTQR", "SANB"]
for code in priority:
    for prefix in ["Radon_Time_Serie_of_", "Meteo_Time_Serie_of_"]:
        fname = f"{prefix}{code}.csv"
        if fname in files_by_name:
            dest = IRON_DIR / fname
            if not dest.exists() or dest.stat().st_size == 0:
                req = urllib.request.Request(files_by_name[fname]["download_url"], headers={"User-Agent": "laquila-forensics-2026/1.0"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    dest.write_bytes(r.read())
            print(f"  OK {fname} ({dest.stat().st_size/1e6:.2f} MB)", flush=True)
