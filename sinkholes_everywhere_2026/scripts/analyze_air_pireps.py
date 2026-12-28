import os, csv, json, re, math, sys
from collections import Counter
from datetime import datetime
import numpy as np
csv.field_size_limit(min(sys.maxsize, 10_000_000))

RAW = "./raw_sources/air"
RES = "./results"
os.makedirs(RES, exist_ok=True)

with open(os.path.join(RAW, "pirep_fetch_stats_v2.json")) as f:
    fetch_stats = json.load(f)

extrm_pat = re.compile(r"\b(EXTM|EXTRM|EXTREME)\b", re.I)
sev_pat = re.compile(r"\b(SEV|SEVR|SEVERE)\b", re.I)
icing_leak_pat = re.compile(r"\b(ICE|ICG|ICING|RIME|RHIME|MXD)\b", re.I)
neg_sev_pat = re.compile(r"\b(NEG|NO|NONE)\s+(SEV|SEVR|SEVERE|EXTM|EXTRM|EXTREME)\b", re.I)
range_mod_sev_pat = re.compile(r"\b(MOD|MODERATE|MDT)\s*[-/]?\s*(TO\s+)?(SEV|SEVR|SEVERE|EXTM|EXTRM|EXTREME)\b", re.I)
lower_tok_pat = re.compile(r"\b(MOD|MODERATE|MDT|LGT|LIGHT|LT)\b", re.I)
mtw_pat = re.compile(r"\b(MTW|MTN\s*WAVE|MOUNTAIN\s*WAVE|ROTOR)\b", re.I)
cat_pat = re.compile(r"\b(CAT|CLEAR\s*AIR)\b", re.I)

raw_rows = 0
bad_coords = 0
quarantined_icing = 0
quarantined_neg = 0
seen_exact = set()
dedup_all = []

with open(os.path.join(RAW, "pireps_sev_extrm_2024_2026_v2.csv")) as f:
    reader = csv.DictReader(f)
    for row in reader:
        raw_rows += 1
        valid = (row.get("VALID") or "").strip()
        acft = (row.get("AIRCRAFT") or "").strip().upper()
        rep = (row.get("REPORT") or "").strip()
        tb = (row.get("TURBULENCE") or "").strip()
        fl_s = (row.get("FL") or "").strip()
        lat_s = (row.get("LAT") or "").strip()
        lon_s = (row.get("LON") or "").strip()

        try:
            lat = float(lat_s)
            lon = float(lon_s)
        except ValueError:
            bad_coords += 1
            continue

        fl = None
        if fl_s and fl_s.lower() != "none":
            try:
                fl = int(float(fl_s))
            except ValueError:
                fl = None

        tb_text = tb if (tb and tb.lower() != "none") else ""
        if "/TB " in rep:
            tb_seg = rep.split("/TB ", 1)[1].split("/")[0]
            tb_text = (tb_text + " " + tb_seg).strip()

        if icing_leak_pat.search(tb_text):
            quarantined_icing += 1
            continue
        if neg_sev_pat.search(tb_text):
            quarantined_neg += 1
            continue

        has_extrm = bool(extrm_pat.search(tb_text))
        has_sev = bool(sev_pat.search(tb_text))
        if not (has_extrm or has_sev):
            continue

        sev_class = "EXTRM_INCLUSIVE" if has_extrm else "SEV_ONLY"
        key = (valid[:12], acft, round(lat, 2), round(lon, 2), fl, sev_class)
        if key in seen_exact:
            continue
        seen_exact.add(key)

        try:
            ts_min = int((datetime.strptime(valid[:12], "%Y%m%d%H%M") - datetime(2024, 1, 1)).total_seconds() // 60)
        except ValueError:
            continue

        dedup_all.append({
            "valid": valid,
            "ts_min": ts_min,
            "year": valid[:4],
            "month": valid[4:6],
            "acft": acft,
            "fl": fl,
            "lat": lat,
            "lon": lon,
            "has_sev": has_sev,
            "has_extrm": has_extrm,
            "is_mod_sev_range": bool(range_mod_sev_pat.search(tb_text)),
            "has_lower_token": bool(lower_tok_pat.search(tb_text)),
            "has_mtw": bool(mtw_pat.search(rep)),
            "has_cat": bool(cat_pat.search(rep)),
            "atrcc": (row.get("ATRCC") or "").strip()
        })

# Sort chronologically and compute Test A (5-min + 0.1 deg sliding window, matched acft/fl/class) sensitivity
dedup_all.sort(key=lambda r: r["ts_min"])
kept_A = []
for r in dedup_all:
    dup = False
    for prev in reversed(kept_A):
        if r["ts_min"] - prev["ts_min"] > 5:
            break
        if (abs(r["lat"] - prev["lat"]) <= 0.1 and abs(r["lon"] - prev["lon"]) <= 0.1
                and r["acft"] == prev["acft"] and r["fl"] == prev["fl"] and r["has_extrm"] == prev["has_extrm"]):
            dup = True
            break
    if not dup:
        kept_A.append(r)

def in_box(r):
    return 24.0 <= r["lat"] <= 50.0 and -126.0 <= r["lon"] <= -66.0

conus = [r for r in dedup_all if in_box(r)]
conus_A = [r for r in kept_A if in_box(r)]
conus_no_lower = [r for r in conus if not r["has_lower_token"]]

# 1x1 deg CONUS grid
grid_counts = Counter()
grid_extrm = Counter()
grid_artcc = {}
for r in conus:
    cell = (int(math.floor(r["lat"])), int(math.floor(r["lon"])))
    grid_counts[cell] += 1
    if r["has_extrm"]:
        grid_extrm[cell] += 1
    if r["atrcc"]:
        grid_artcc.setdefault(cell, Counter())[r["atrcc"]] += 1

top_cells = []
for (glat, glon), cnt in grid_counts.most_common(12):
    lead_artcc = grid_artcc[(glat, glon)].most_common(1)[0][0] if (glat, glon) in grid_artcc else "UNK"
    top_cells.append({
        "cell_bounds": f"{glat}N to {glat+1}N, {glon}E to {glon+1}E",
        "lat_center": glat + 0.5,
        "lon_center": glon + 0.5,
        "leading_artcc": lead_artcc,
        "sev_extrm_count": cnt,
        "extrm_inclusive_count": grid_extrm[(glat, glon)]
    })

alt_bands = Counter()
fl_vals = []
for r in conus:
    fl = r["fl"]
    if fl is None or fl < 0 or fl > 60000:
        alt_bands["Missing or invalid (>60,000 ft)"] += 1
    else:
        fl_vals.append(fl)
        if fl < 10000: alt_bands["0-9,999 ft"] += 1
        elif fl < 20000: alt_bands["10,000-19,999 ft"] += 1
        elif fl < 30000: alt_bands["20,000-29,999 ft"] += 1
        elif fl < 40000: alt_bands["30,000-39,999 ft"] += 1
        else: alt_bands["40,000-60,000 ft"] += 1

seasons = Counter()
for r in conus:
    m = r["month"]
    if m in ("12", "01", "02"): seasons["Winter (DJF)"] += 1
    elif m in ("03", "04", "05"): seasons["Spring (MAM)"] += 1
    elif m in ("06", "07", "08"): seasons["Summer (JJA)"] += 1
    elif m in ("09", "10", "11"): seasons["Fall (SON)"] += 1

years = Counter(r["year"] for r in conus)
atrcc_top = Counter(r["atrcc"] for r in conus if r["atrcc"]).most_common(10)

lats = np.array([r["lat"] for r in conus])
lons = np.array([r["lon"] for r in conus])
is_ex = np.array([1 if r["has_extrm"] else 0 for r in conus])
np.savez_compressed(os.path.join(RES, "air_conus_points_v2.npz"), lats=lats, lons=lons, is_extrm=is_ex)

summary = {
    "source": fetch_stats["source"],
    "url": fetch_stats["url"],
    "date_range": fetch_stats["range"],
    "months_ok": fetch_stats["months_ok"],
    "months_failed": fetch_stats["months_failed"],
    "total_valid_pireps": fetch_stats["total_valid_pireps"],
    "total_malformed_quarantined": fetch_stats["total_malformed_quarantined"],
    "total_turb_field_mentions": fetch_stats["total_turb_field_mentions"],
    "raw_sev_extrm_rows": raw_rows,
    "quarantined_bad_coords": bad_coords,
    "quarantined_icing_in_tb": quarantined_icing,
    "quarantined_negated_sev_extrm": quarantined_neg,
    "dedup_global_sev_extrm": len(dedup_all),
    "dedup_conus_box_sev_extrm": len(conus),
    "dedup_conus_box_extrm_inclusive": sum(1 for r in conus if r["has_extrm"]),
    "dedup_conus_box_extrm_exclusive": sum(1 for r in conus if r["has_extrm"] and not r["has_sev"]),
    "dedup_conus_box_both_sev_and_extrm": sum(1 for r in conus if r["has_extrm"] and r["has_sev"]),
    "dedup_conus_box_sev_without_extrm": sum(1 for r in conus if r["has_sev"] and not r["has_extrm"]),
    "conus_mod_sev_range_count": sum(1 for r in conus if r["is_mod_sev_range"]),
    "conus_no_lower_token_sensitivity_count": len(conus_no_lower),
    "sliding_5min_0_1deg_matched_conus_count": len(conus_A),
    "conus_box_definition": "24.0 to 50.0 N, -126.0 to -66.0 E (inclusive bounding box)",
    "median_altitude_ft": int(np.median(fl_vals)) if fl_vals else None,
    "valid_altitude_count": len(fl_vals),
    "altitude_bands": dict(alt_bands),
    "years": dict(sorted(years.items())),
    "seasons": dict(seasons),
    "top_artcc": atrcc_top,
    "top_1deg_conus_cells": top_cells,
    "reporting_bias_caveat": "FAA PIREPs are voluntary pilot reports, not uniform meteorological sensors. Spatial counts reflect report concentration (traffic density x atmospheric hazard x solicitation/avoidance/aircraft-response effects), not hazard rate per flight-hour or unique physical events."
}

with open(os.path.join(RES, "air_realm_results.json"), "w") as f:
    json.dump(summary, f, indent=2)

print("=== AIR REALM v2 SUMMARY (36/36 MONTHS, LINE-SAFE PARSER) ===")
print(json.dumps({k: v for k, v in summary.items() if k != "top_1deg_conus_cells"}, indent=2))
print("\nTop 8 CONUS 1x1 deg cells:")
for c in top_cells[:8]:
    print(f"  center=({c['lat_center']}, {c['lon_center']}) [{c['leading_artcc']}] total={c['sev_extrm_count']} (extrm_incl={c['extrm_inclusive_count']})")
