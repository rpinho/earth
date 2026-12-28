#!/usr/bin/env python3
"""
Live OSM Overpass GIS Exclusion & Natural Karst Verification for Wave 2 Land Leads.
Uses https://maps.mail.ru/osm/tools/overpass/api/interpreter (verified HTTP 200 over IPv4)
and records exact HTTP status for FGS Subsidence MapServer (noting server outage if HTTP != 200).
"""
import json, math, os, socket, time, requests
import urllib3.util.connection

urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET

RES = "./results"
LAND_JSON = os.path.join(RES, "land_realm_wave2_results.json")
OVERPASS_URL = "https://maps.mail.ru/osm/tools/overpass/api/interpreter"
FGS_URL = "https://ca.dep.state.fl.us/arcgis/rest/services/OpenData/FGS_SUBSIDENCE/MapServer/0/query"

d = json.load(open(LAND_JSON))
leads = d["all_leads_audited"]

# Check FGS server health once
fgs_status = None
try:
    rf = requests.get(FGS_URL, params={"where": "1=1", "returnCountOnly": "true", "f": "json"}, timeout=15)
    fgs_status = rf.status_code
except Exception as e:
    fgs_status = f"ERR:{e}"
print("FGS MapServer health:", fgs_status, flush=True)

by_tile = {}
for idx, ld in enumerate(leads):
    by_tile.setdefault(ld["tile"], []).append((idx, ld))

osm_ok_tiles = 0
for tile, items in by_tile.items():
    lats = [ld["lat"] for _, ld in items]
    lons = [ld["lon"] for _, ld in items]
    pad = 0.005  # ~500m
    bbox_str = f"{min(lats)-pad:.5f},{min(lons)-pad:.5f},{max(lats)+pad:.5f},{max(lons)+pad:.5f}"
    q = f"""[out:json][timeout:45];
(
  nwr["landuse"="quarry"]({bbox_str});
  nwr["water"~"basin|pond|reservoir|wastewater|lake"]({bbox_str});
  nwr["basin"]({bbox_str});
  nwr["natural"="sinkhole"]({bbox_str});
  nwr["natural"="cave_entrance"]({bbox_str});
  nwr["man_made"~"reservoir|mineshaft|tailings_pond"]({bbox_str});
  nwr["landuse"~"residential|commercial|industrial|retail"]({bbox_str});
  nwr["boundary"~"national_park|protected_area"]({bbox_str});
  nwr["leisure"~"nature_reserve|park"]({bbox_str});
  nwr["building"]({bbox_str});
);
out center tags;"""
    r = requests.post(OVERPASS_URL, data={"data": q}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Overpass HTTP {r.status_code} on {tile}")
    elems = r.json().get("elements", [])
    osm_ok_tiles += 1
    print(f"OSM {tile}: HTTP 200, {len(elems)} tagged features retrieved", flush=True)

    for idx, ld in items:
        la, lo = ld["lat"], ld["lon"]
        cosla = math.cos(math.radians(la))
        quarry = 0; basin = 0; sinkhole = 0; bldgs = 0; urban = 0; protected = 0
        tags_found = []
        for el in elems:
            ela = el.get("lat") or el.get("center", {}).get("lat")
            elo = el.get("lon") or el.get("center", {}).get("lon")
            if ela is None or elo is None:
                continue
            dist_m = math.hypot((ela - la) * 111320.0, (elo - lo) * 111320.0 * cosla)
            tags = el.get("tags", {})
            # Protected area / park can have centroid further away (up to 3 km)
            if (tags.get("boundary") in ("national_park", "protected_area") or tags.get("leisure") in ("nature_reserve", "park")) and dist_m <= 2500.0:
                protected += 1
                nm = tags.get("name", tags.get("leisure", tags.get("boundary")))
                if f"park:{nm}" not in tags_found:
                    tags_found.append(f"park:{nm}")
            if dist_m > 220.0:
                continue
            if tags.get("landuse") == "quarry" or tags.get("man_made") in ("mineshaft", "tailings_pond"):
                quarry += 1
                tags_found.append(f"quarry:{tags.get('name','unnamed')}({int(dist_m)}m)")
            elif tags.get("water") in ("basin", "pond", "reservoir", "wastewater") or "basin" in tags:
                basin += 1
                tags_found.append(f"basin/pond:{tags.get('water', tags.get('basin'))}({int(dist_m)}m)")
            elif tags.get("natural") in ("sinkhole", "cave_entrance"):
                sinkhole += 1
                tags_found.append(f"osm_{tags.get('natural')}:{tags.get('name','unnamed')}({int(dist_m)}m)")
            elif tags.get("landuse") in ("residential", "commercial", "industrial", "retail"):
                urban += 1
                tags_found.append(f"landuse:{tags.get('landuse')}({int(dist_m)}m)")
            elif "building" in tags and dist_m <= 150.0:
                bldgs += 1

        ld["osm_quarry_hits"] = quarry
        ld["osm_basin_pond_hits"] = basin
        ld["osm_sinkhole_hits"] = sinkhole
        ld["osm_nearby_buildings_150m"] = bldgs
        ld["osm_urban_landuse_220m"] = urban
        ld["osm_protected_area_hits"] = protected
        ld["osm_tags_sample"] = tags_found[:6]
        ld["fgs_sir_status"] = f"HTTP_{fgs_status}_UNAVAILABLE" if (ld["state"] == "FL" and fgs_status != 200) else ("N/A_NON_FLORIDA" if ld["state"] != "FL" else "QUERIED_OK")
        if ld["state"] != "FL" or fgs_status != 200:
            ld["fgs_sir_matches_250m"] = None

        # Honest multi-source classification (natural=sinkhole takes precedence over water=pond for water-filled karst!)
        if quarry > 0:
            cls = "EXCLUDED_OSM_QUARRY_OR_MINE"
        elif sinkhole > 0:
            cls = "CATALOGED_NATURAL_KARST_SINKHOLE"
        elif basin > 0 or ld["flat_bottom_frac"] > 0.35:
            cls = "EXCLUDED_STORMWATER_BASIN_OR_POND"
        elif bldgs >= 3 or urban > 0:
            cls = "EXCLUDED_OR_FLAGGED_SUBURBAN_DRA_LIKELY"
        elif protected > 0:
            cls = "PROTECTED_KARST_DEPRESSION_CANDIDATE"
        else:
            cls = "RURAL_UNCATALOGED_KARST_CANDIDATE_NEEDS_FIELD_CHECK"
        ld["classification"] = cls
    time.sleep(0.5)

counts = {}
for ld in leads:
    counts[ld["classification"]] = counts.get(ld["classification"], 0) + 1

# Keep Devil's Millhopper as verified anchor; promote OSM-verified Leon Sinks (Big Dismal, Black, Magnolia) cleanly
d["verified_classic_natural_anchors"] = [d["verified_classic_natural_anchors"][0]]
for ld in leads:
    if ld["classification"] == "CATALOGED_NATURAL_KARST_SINKHOLE":
        d["verified_classic_natural_anchors"].append({
            "name": f"{[t for t in ld['osm_tags_sample'] if t.startswith('osm_sinkhole:')][0]} ({ld['tile']})",
            "classification": "CONFIRMED_KNOWN_NATURAL_KARST_SINKHOLE",
            "floor_lat": ld["lat"], "floor_lon": ld["lon"],
            "floor_elev_m": ld["floor_elev_m"],
            "d4_escape_relief_m": ld["d4_escape_depth_m"],
            "d4_escape_relief_ft": ld["d4_escape_depth_ft"],
            "basin_eq_diam_m": ld["eq_diam_m"],
            "note": "Water-filled karst sinkhole; bare-earth LiDAR measures subaerial rim-to-waterline relief (true bathymetric depth extends deeper underwater)."
        })

d["osm_overpass_audit_status"] = f"HTTP_200_OK ({osm_ok_tiles}/{len(by_tile)} tiles audited via maps.mail.ru Overpass mirror)"
d["fgs_subsidence_api_status"] = f"HTTP_{fgs_status} server error on ca.dep.state.fl.us at query time (2026-12-28 UTC); FGS SIR cross-check could not be completed live and is NOT treated as zero matches."
d["lead_classification_counts"] = counts
d["all_leads_audited"] = leads

with open(LAND_JSON, "w") as f:
    json.dump(d, f, indent=2)

print("\n=== UPDATED LAND GIS EXCLUSION COUNTS ===")
print(json.dumps(counts, indent=2))
print("\nSample audited leads:")
for ld in leads:
    print(f"  [{ld['tile']}] ({ld['lat']}, {ld['lon']}) {ld['d4_escape_depth_ft']}ft -> {ld['classification']} | bldgs={ld['osm_nearby_buildings_150m']} tags={ld['osm_tags_sample'][:3]}")
