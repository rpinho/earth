#!/usr/bin/env python3
"""Check Wikipedia (geosearch + title search) and OpenStreetMap Overpass documentation for each site."""
import json
import pathlib
import time
import requests

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "results"
UA = {"User-Agent": "OpenScienceSatelliteAudit/1.0 (https://github.com/rpinho/earth)"}


def wiki_geosearch(lat: float, lon: float, radius_m: int = 10000):
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "geosearch",
        "gscoord": f"{lat}|{lon}",
        "gsradius": min(radius_m, 10000),
        "gslimit": 10,
        "format": "json",
    }
    try:
        r = requests.get(url, params=params, headers=UA, timeout=15)
        r.raise_for_status()
        items = r.json().get("query", {}).get("geosearch", [])
        return [{"title": x["title"], "dist_m": round(x["dist"], 1)} for x in items]
    except Exception as e:
        return [{"error": str(e)}]


def wiki_text_search(query: str):
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": 5,
        "format": "json",
    }
    try:
        r = requests.get(url, params=params, headers=UA, timeout=15)
        r.raise_for_status()
        items = r.json().get("query", {}).get("search", [])
        return [{"title": x["title"], "wordcount": x.get("wordcount", 0)} for x in items]
    except Exception as e:
        return [{"error": str(e)}]


def osm_feature_count(lat: float, lon: float, delta_deg: float = 0.05):
    q = f"""
    [out:json][timeout:15];
    (
      way["landuse"~"quarry|industrial|construction|solar"]({lat-delta_deg},{lon-delta_deg},{lat+delta_deg},{lon+delta_deg});
      way["power"~"plant|generator"]({lat-delta_deg},{lon-delta_deg},{lat+delta_deg},{lon+delta_deg});
      way["natural"="water"]({lat-delta_deg},{lon-delta_deg},{lat+delta_deg},{lon+delta_deg});
      node["place"]({lat-delta_deg},{lon-delta_deg},{lat+delta_deg},{lon+delta_deg});
    );
    out tags 25;
    """
    try:
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, headers=UA, timeout=20)
        if r.status_code != 200:
            return {"status": r.status_code, "count": -1, "sample": []}
        elems = r.json().get("elements", [])
        sample = [e.get("tags", {}).get("name") or e.get("tags", {}).get("landuse") or e.get("tags", {}).get("power") for e in elems[:8]]
        return {"status": 200, "count": len(elems), "sample": [s for s in sample if s]}
    except Exception as e:
        return {"status": -1, "error": str(e)}


def check_sites(site_ids=None):
    summary = json.loads((RES_DIR / "sweep_summary.json").read_text())
    out = {}
    for rec in summary:
        if not rec.get("ok"):
            continue
        if site_ids and rec["id"] not in site_ids:
            continue
        lat, lon = rec["lat"], rec["lon"]
        name_short = rec["name"].split(",")[0].strip()
        w_geo = wiki_geosearch(lat, lon, 10000)
        w_txt = wiki_text_search(name_short)
        osm = osm_feature_count(lat, lon, 0.04)
        out[rec["id"]] = {
            "name": rec["name"],
            "lat": lat,
            "lon": lon,
            "wiki_geosearch_10km": w_geo,
            "wiki_title_search": w_txt,
            "osm_nearby": osm,
        }
        time.sleep(0.5)
    (RES_DIR / "novelty_check.json").write_text(json.dumps(out, indent=2))
    print(f"Checked novelty for {len(out)} sites.")


if __name__ == "__main__":
    import sys
    ids = sys.argv[1:] if len(sys.argv) > 1 else None
    check_sites(ids)
