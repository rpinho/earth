#!/usr/bin/env python3
"""Download real public NOAA BlueTopo GeoTIFF + RAT (.aux.xml) tiles from AWS S3."""
import concurrent.futures
import json
import os
import sqlite3
import sys
import requests
from shapely import wkb

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPKG_PATH = os.path.join(BASE_DIR, "data", "BlueTopo_Tile_Scheme.gpkg")
TILES_DIR = os.path.join(BASE_DIR, "data", "tiles")
os.makedirs(TILES_DIR, exist_ok=True)


def parse_gpkg_geom(blob):
    flags = blob[3]
    env_type = (flags >> 1) & 0x07
    env_sizes = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
    return wkb.loads(blob[8 + env_sizes[env_type]:])


def select_tiles():
    con = sqlite3.connect(GPKG_PATH)
    cur = con.cursor()
    tname = "BlueTopo_Tile_Scheme_20261224_125714"
    selected = []
    for tile, tif, rat, res, utm, ddate, sha, blob in cur.execute(
        f"SELECT tile, GeoTIFF_Link, RAT_Link, Resolution, UTM, Delivered_Date, GeoTIFF_SHA256_Checksum, geom FROM {tname} WHERE Resolution IS NOT NULL AND GeoTIFF_Link IS NOT NULL"
    ):
        minx, miny, maxx, maxy = parse_gpkg_geom(blob).bounds
        region = None
        # 1. Core West Florida Shelf (Sarasota - Tampa - Venice - Ft Myers offshore, 8m tiles)
        if res == "8m" and maxx >= -83.7 and minx <= -82.5 and maxy >= 26.1 and miny <= 28.2:
            region = "WFS_8m"
        # 2. Jewfish Sink 4m calibration tile
        elif tile == "BH4S457J":
            region = "WFS_4m_calib"
        # 3. Pourtales Terrace / Florida Keys offshore 8m tiles (known submarine karst belt!)
        elif res == "8m" and maxx >= -81.9 and minx <= -80.1 and maxy >= 24.3 and miny <= 25.2:
            region = "Keys_Pourtales_8m"
        # 4. Outer WFS 16m tile covering Green Banana prompt coords (-84.0 to -83.4, 26.4-27.6)
        elif tile == "BC25Z26M":
            region = "WFS_16m_outer"

        if region:
            selected.append({
                "tile": tile,
                "region": region,
                "resolution": res,
                "utm": utm,
                "delivered_date": ddate,
                "sha256": sha,
                "bounds": [round(minx, 4), round(miny, 4), round(maxx, 4), round(maxy, 4)],
                "geotiff_url": tif,
                "rat_url": rat,
            })
    return selected


def download_one(item):
    tile = item["tile"]
    tif_path = os.path.join(TILES_DIR, f"{tile}.tiff")
    rat_path = os.path.join(TILES_DIR, f"{tile}.tiff.aux.xml")

    if not os.path.exists(tif_path):
        r = requests.get(item["geotiff_url"], stream=True, timeout=60)
        r.raise_for_status()
        with open(tif_path + ".tmp", "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
        os.replace(tif_path + ".tmp", tif_path)

    if item["rat_url"] and not os.path.exists(rat_path):
        r = requests.get(item["rat_url"], timeout=30)
        if r.status_code == 200:
            with open(rat_path, "wb") as f:
                f.write(r.content)

    sz = os.path.getsize(tif_path) / 1e6
    return tile, item["region"], item["resolution"], sz


def main():
    tiles = select_tiles()
    print(f"Selected {len(tiles)} NOAA BlueTopo tiles across WFS and Keys/Pourtales:")
    from collections import Counter
    print("  By region:", dict(Counter(t["region"] for t in tiles)))

    with open(os.path.join(BASE_DIR, "data", "tile_manifest.json"), "w") as f:
        json.dump(tiles, f, indent=2)

    total_mb = 0.0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for tile, region, res, sz in ex.map(download_one, tiles):
            total_mb += sz
            print(f"  [OK] {tile:10s} {region:18s} {res:4s} {sz:6.1f} MB")
    print(f"Done! Downloaded {len(tiles)} tiles ({total_mb:.1f} MB total).")


if __name__ == "__main__":
    main()
