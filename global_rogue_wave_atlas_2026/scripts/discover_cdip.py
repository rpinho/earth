#!/usr/bin/env python3
"""
Step 1: Discover open CDIP deep/intermediate-water deployments with raw 1.28 Hz XYZ
heave displacement and 30-min waveEnergyDensity spectra across ALL ocean basins.
Saves inventory to data/cdip_inventory.json.
"""
import concurrent.futures
import json
import os
import re
import subprocess
import numpy as np

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(OUT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def fetch_text(url, timeout=15):
    return subprocess.check_output(
        ["curl", "-g", "-sSL", "--max-time", str(timeout), url],
        stderr=subprocess.DEVNULL,
    ).decode("utf-8", errors="ignore")


def parse_1d(txt, var):
    sep = txt.find("---------------------------------------------")
    body = txt[sep:] if sep != -1 else txt
    lines = body.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith(var + "[") and i + 1 < len(lines):
            vals = [float(x.strip()) for x in lines[i + 1].split(",") if x.strip()]
            return np.array(vals, dtype=np.float64)
        elif s.startswith(var + ","):
            parts = s.split(",", 1)
            if len(parts) == 2 and parts[1].strip():
                vals = [float(x.strip()) for x in parts[1].split(",") if x.strip()]
                return np.array(vals, dtype=np.float64)
    return None


def parse_str(txt, var):
    sep = txt.find("---------------------------------------------")
    body = txt[sep:] if sep != -1 else txt
    for line in body.splitlines():
        if line.strip().startswith(var + ","):
            return line.split(",", 1)[1].strip().strip('"')
    return ""


def classify_basin(lat, lon, name):
    nl = name.lower()
    if lon > 100 or "guam" in nl or "saipan" in nl or "majuro" in nl or "american samoa" in nl or "au" in nl:
        return "Western/South Pacific"
    if -162 <= lon <= -150 and 18 <= lat <= 24:
        return "Hawaii"
    if lat >= 52:
        return "Alaska / Bering"
    if 47 <= lat < 52 and lon <= -135:
        return "North Pacific (Papa)"
    if -130 <= lon <= -116 and 42 <= lat < 50:
        return "Oregon / Washington"
    if -126 <= lon <= -116 and 30 <= lat < 42:
        return "California"
    if lon > -85 and lat >= 25:
        return "US Atlantic"
    if -98 <= lon <= -80 and 17 <= lat < 31:
        return "Gulf / Caribbean"
    return "Other"


def probe_station(stn):
    results = []
    # Check archive deployments (latest 2 deployments per station to get broad geographic diversity)
    try:
        html = fetch_text(f"https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/archive/{stn}/catalog.html", timeout=12)
        deps = sorted(set(re.findall(rf"{stn}_d\d+\.nc", html)))
    except Exception:
        deps = []

    for dep in deps[-2:]:
        base = f"https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/archive/{stn}/{dep}"
        try:
            dds = fetch_text(base + ".dds", timeout=10)
            if "waveTime" not in dds or "xyzZDisplacement" not in dds or "waveEnergyDensity" not in dds:
                continue
            m_wt = re.search(r"waveTime\s*=\s*(\d+)", dds)
            m_xc = re.search(r"xyzCount\s*=\s*(\d+)", dds)
            m_wf = re.search(r"waveFrequency\s*=\s*(\d+)", dds)
            if not (m_wt and m_xc and m_wf):
                continue
            n_wt, n_xc, n_wf = int(m_wt.group(1)), int(m_xc.group(1)), int(m_wf.group(1))
            if n_wt < 200 or n_xc < 100000:
                continue
            meta = fetch_text(
                f"{base}.ascii?waveTime[{n_wt-1}:1:{n_wt-1}],metaWaterDepth,metaDeployLatitude,metaDeployLongitude,metaStationName",
                timeout=12,
            )
            depth_a = parse_1d(meta, "metaWaterDepth")
            lat_a = parse_1d(meta, "metaDeployLatitude")
            lon_a = parse_1d(meta, "metaDeployLongitude")
            name = parse_str(meta, "metaStationName")
            depth = float(depth_a[0]) if depth_a is not None else -1.0
            lat = float(lat_a[0]) if lat_a is not None else np.nan
            lon = float(lon_a[0]) if lon_a is not None else np.nan
            if depth < 30.0 or not np.isfinite(lat):
                continue
            results.append({
                "source": "CDIP",
                "station": stn,
                "deployment": dep.replace(".nc", ""),
                "base_url": base,
                "n_wt": n_wt,
                "n_xc": n_xc,
                "n_wf": n_wf,
                "depth_m": depth,
                "lat": lat,
                "lon": lon,
                "name": name,
                "basin": classify_basin(lat, lon, name),
            })
        except Exception:
            continue
    return results


def main():
    html = fetch_text("https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/archive/catalog.html", timeout=20)
    stns = sorted(set(re.findall(r"(\d{3}p1)/catalog\.html", html)))
    print(f"Probing {len(stns)} CDIP stations...")
    inv = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
        for res in ex.map(probe_station, stns):
            inv.extend(res)
    inv.sort(key=lambda r: (r["basin"], -r["depth_m"], r["deployment"]))
    by_basin = {}
    for r in inv:
        by_basin[r["basin"]] = by_basin.get(r["basin"], 0) + 1
    out_path = os.path.join(DATA_DIR, "cdip_inventory.json")
    with open(out_path, "w") as f:
        json.dump({"n_deployments": len(inv), "by_basin": by_basin, "deployments": inv}, f, indent=2)
    print(f"Found {len(inv)} qualifying CDIP deployments (depth >= 30 m) with XYZ + 1D spectra.")
    for b, c in sorted(by_basin.items(), key=lambda x: -x[1]):
        print(f"  {b}: {c}")


if __name__ == "__main__":
    main()
