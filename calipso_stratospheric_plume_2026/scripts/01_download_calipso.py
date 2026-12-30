#!/usr/bin/env python3
"""
Download NASA CALIPSO Space LiDAR datasets via NASA Earthdata CMR + OPeNDAP DAP4:
1. CAL_LID_L3_Stratospheric_APro-Standard-V2-00 (2015-01 through 2023-06, 100 available monthly NetCDF-4
   granules out of 102 calendar months; 2016-02 and 2022-11 absent in archive)
   DOI: 10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00
2. CAL_LID_L2_05kmAPro-Standard-V5-00 (193 variable-subsetted nighttime ZN orbits:
   Jan 10-14 2022 control [74], Jan 16-19 2022 transit [43], Jan 26-31 2022 post-outage [76])
   DOI: 10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00

All requests enforce strict 30s per-request timeouts.
"""
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
L3_DIR = BASE_DIR / "raw_sources" / "l3_strat"
L2_DIR = BASE_DIR / "raw_sources" / "l2_orbits"
L3_DIR.mkdir(parents=True, exist_ok=True)
L2_DIR.mkdir(parents=True, exist_ok=True)

TOKEN = (Path.home() / ".config" / "earthdata" / "token").read_text().strip()
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

L2_CE = (
    "Lidar_Data_Altitudes;Latitude;Longitude;Profile_UTC_Time;Tropopause_Height;"
    "Column_Optical_Depth_Stratospheric_Aerosols_532;"
    "Total_Backscatter_Coefficient_532;"
    "Particulate_Depolarization_Ratio_Profile_532;"
    "Extinction_Coefficient_532;"
    "Backscatter_Coefficient_1064"
)


def query_cmr_granules(short_name: str, temporal: str):
    granules, page = [], 1
    while True:
        r = requests.get(
            "https://cmr.earthdata.nasa.gov/search/granules.json",
            params={"short_name": short_name, "temporal": temporal, "page_size": 200, "page_num": page},
            timeout=30,
        )
        r.raise_for_status()
        entries = r.json().get("feed", {}).get("entry", [])
        if not entries:
            break
        granules.extend(entries)
        if len(entries) < 200:
            break
        page += 1
    return granules


def get_opendap_url(entry: dict) -> str | None:
    for link in entry.get("links", []):
        href = link.get("href", "")
        if "opendap.earthdata.nasa.gov" in href:
            return href
    return None


def download_one(url: str, dest: Path, retries: int = 3) -> tuple[str, bool, str]:
    if dest.exists() and dest.stat().st_size > 10_000:
        return (dest.name, True, "cached")
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, headers=HEADERS, timeout=30, stream=True) as r:
                if r.status_code != 200:
                    if attempt < retries:
                        time.sleep(1.5 * attempt)
                        continue
                    return (dest.name, False, f"HTTP {r.status_code}")
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(chunk_size=131072):
                        if chunk:
                            f.write(chunk)
            if tmp.stat().st_size < 10_000:
                tmp.unlink(missing_ok=True)
                return (dest.name, False, "tiny file")
            tmp.rename(dest)
            return (dest.name, True, f"{dest.stat().st_size // 1024} KB")
        except Exception as e:
            tmp.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(1.5 * attempt)
            else:
                return (dest.name, False, str(e))
    return (dest.name, False, "failed")


def main():
    t0 = time.time()
    l3_entries = query_cmr_granules(
        "CAL_LID_L3_Stratospheric_APro-Standard-V2-00",
        "2015-01-01T00:00:00Z,2023-07-01T00:00:00Z",
    )
    l3_tasks = []
    for e in l3_entries:
        title = e["title"]
        if not any(f".{yr}-" in title for yr in range(2015, 2024)):
            continue
        odap = get_opendap_url(e)
        if odap:
            l3_tasks.append((f"{odap}.dap.nc4", L3_DIR / f"{title}.nc4", title))

    l3_ok, l3_fail = 0, []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for fut in as_completed([ex.submit(download_one, u, d) for u, d, _ in l3_tasks]):
            name, ok, msg = fut.result()
            if ok:
                l3_ok += 1
            else:
                l3_fail.append((name, msg))

    l2_windows = [
        ("control", "2022-01-10T00:00:00Z,2022-01-14T23:59:59Z"),
        ("plume", "2022-01-16T00:00:00Z,2022-01-19T23:59:59Z"),
        ("circumnav", "2022-01-26T00:00:00Z,2022-01-31T23:59:59Z"),
    ]
    l2_tasks, seen = [], set()
    window_counts = {}
    for tag, temporal in l2_windows:
        entries = query_cmr_granules("CAL_LID_L2_05kmAPro-Standard-V5-00", temporal)
        cnt = 0
        for e in entries:
            title = e["title"]
            if not title.endswith("ZN.hdf") or title in seen:
                continue
            seen.add(title)
            odap = get_opendap_url(e)
            if odap:
                l2_tasks.append((f"{odap}.dap.nc4?dap4.ce={L2_CE}", L2_DIR / f"{tag}__{title}.nc4", title))
                cnt += 1
        window_counts[tag] = cnt

    l2_ok, l2_fail = 0, []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for fut in as_completed([ex.submit(download_one, u, d) for u, d, _ in l2_tasks]):
            name, ok, msg = fut.result()
            if ok:
                l2_ok += 1
            else:
                l2_fail.append((name, msg))

    def file_records(tasks):
        recs = []
        for url, dest, title in tasks:
            if dest.exists():
                h = hashlib.sha256(dest.read_bytes()).hexdigest()
                recs.append({"file": dest.name, "granule": title, "bytes": dest.stat().st_size, "sha256": h, "url": url})
        return recs

    manifest = {
        "l3_collection": "CAL_LID_L3_Stratospheric_APro-Standard-V2-00",
        "l3_doi": "10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00",
        "l3_requested": len(l3_tasks),
        "l3_downloaded": l3_ok,
        "l3_failed": l3_fail,
        "l2_collection": "CAL_LID_L2_05kmAPro-Standard-V5-00",
        "l2_doi": "10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00",
        "l2_window_counts": window_counts,
        "l2_requested": len(l2_tasks),
        "l2_downloaded": l2_ok,
        "l2_failed": l2_fail,
        "elapsed_sec": round(time.time() - t0, 1),
        "l3_files": file_records(l3_tasks),
        "l2_files": file_records(l2_tasks),
    }
    (BASE_DIR / "raw_sources" / "download_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Manifest updated in {manifest['elapsed_sec']}s: L3={l3_ok}/{len(l3_tasks)}, L2={l2_ok}/{len(l2_tasks)} ({window_counts})")


if __name__ == "__main__":
    main()
