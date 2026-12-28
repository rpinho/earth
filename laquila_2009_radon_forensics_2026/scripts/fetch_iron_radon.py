#!/usr/bin/env python3
"""Download INGV IRON (Italian Radon Monitoring Network) 2009-2021 soil radon + meteo
time series from Figshare DOI 10.6084/m9.figshare.27292554.v1 (Nature Scientific Data 2025).
Downloads metadata + all stations located in the Central Apennines seismic box (lat 41.5-43.5, lon 12.5-14.2).
"""
import json
import pathlib
import urllib.request
import pandas as pd

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "data/iron")
OUT_DIR.mkdir(parents=True, exist_ok=True)

def dl(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return
    req = urllib.request.Request(url, headers={"User-Agent": "laquila-forensics-2026/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        dest.write_bytes(r.read())

meta = json.loads(urllib.request.urlopen("https://api.figshare.com/v2/articles/27292554", timeout=30).read())
files_by_name = {f["name"]: f for f in meta["files"]}
(OUT_DIR / "figshare_article_27292554.json").write_text(json.dumps(meta, indent=2))

for fname in ["stations.csv", "Instruments_installation_details.csv", "ReadME.txt"]:
    if fname in files_by_name:
        dl(files_by_name[fname]["download_url"], OUT_DIR / fname)
        print(f"Downloaded {fname}")

print("\n=== ReadME.txt ===")
print((OUT_DIR / "ReadME.txt").read_text(errors="replace")[:1500])

print("\n=== stations.csv ===")
st_txt = (OUT_DIR / "stations.csv").read_text(errors="replace")
print(st_txt[:2500])
