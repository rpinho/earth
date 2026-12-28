import os, csv, json, re, math, socket, sys, time, requests
import urllib3.util.connection
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import numpy as np

urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET
csv.field_size_limit(min(sys.maxsize, 10_000_000))

RAW = "./raw_sources/air"
DENOM_CACHE = os.path.join(RAW, "months_v2_denom")
RES = "./results"
os.makedirs(DENOM_CACHE, exist_ok=True)
os.makedirs(RES, exist_ok=True)

FIELDNAMES = ["VALID", "URGENT", "AIRCRAFT", "REPORT", "ICING", "TURBULENCE", "ATRCC", "PRODUCT_ID", "FL", "LAT", "LON"]
rec_start_pat = re.compile(r"^20\d{10},[TF],")

months = []
for yr in (2024, 2025, 2026):
    for mo in range(1, 13):
        s = datetime(yr, mo, 1)
        if yr == 2026 and mo == 12:
            e = datetime(2026, 12, 27)
        elif mo == 12:
            e = datetime(yr + 1, 1, 1)
        else:
            e = datetime(yr, mo + 1, 1)
        if s < datetime(2026, 12, 27):
            months.append((s, e))

def fetch_slice(sts, ets):
    url = "https://mesonet.agron.iastate.edu/cgi-bin/request/gis/pireps.py"
    for attempt in range(1, 6):
        try:
            r = requests.get(url, params={"sts": sts, "ets": ets, "fmt": "csv"}, timeout=90)
            if r.status_code == 200 and len(r.content) > 100 and r.text.startswith("VALID,"):
                return r.text
        except Exception:
            pass
        time.sleep(2.0 * attempt)
    return None

def aggregate_month_denominators(s, e):
    tag = s.strftime("%Y-%m")
    c_json = os.path.join(DENOM_CACHE, f"{tag}_denom.json")
    if os.path.exists(c_json):
        with open(c_json) as f:
            return tag, json.load(f)

    mid = (s + (e - s) / 2).replace(hour=0, minute=0, second=0, microsecond=0)
    slices = [(s, mid), (mid, e)] if (mid > s and mid < e) else [(s, e)]

    total_valid = 0
    total_turb = 0
    conus_valid = 0
    conus_turb = 0
    artcc_total = Counter()
    artcc_turb = Counter()
    cell_total = Counter()
    cell_turb = Counter()

    for a, b in slices:
        txt = fetch_slice(a.strftime("%Y-%m-%dT%H:%MZ"), b.strftime("%Y-%m-%dT%H:%MZ"))
        if txt is None:
            return tag, {"month": tag, "status": "FAILED"}
        for raw_line in txt.splitlines():
            if not rec_start_pat.match(raw_line):
                continue
            try:
                cols = next(csv.reader([raw_line]))
            except csv.Error:
                try:
                    cols = next(csv.reader([raw_line.replace('"', '')]))
                except csv.Error:
                    continue
            if len(cols) != 11:
                if '"' in raw_line:
                    cols2 = next(csv.reader([raw_line.replace('"', '')]))
                    if len(cols2) == 11:
                        cols = cols2
                    else:
                        continue
                else:
                    continue
            total_valid += 1
            tb = (cols[5] or "").strip()
            rep = (cols[3] or "").strip()
            has_tb = (tb != "" and tb.lower() != "none") or ("/TB " in rep)
            if has_tb:
                total_turb += 1
            try:
                lat = float(cols[9].strip())
                lon = float(cols[10].strip())
            except ValueError:
                continue
            if 24.0 <= lat <= 50.0 and -126.0 <= lon <= -66.0:
                conus_valid += 1
                if has_tb:
                    conus_turb += 1
                atrcc = (cols[6] or "").strip()
                if atrcc:
                    artcc_total[atrcc] += 1
                    if has_tb:
                        artcc_turb[atrcc] += 1
                # Standard half-open interior 1x1 deg cells: [24,50) x [-126,-66)
                if 24.0 <= lat < 50.0 and -126.0 <= lon < -66.0:
                    ckey = f"{int(math.floor(lat))},{int(math.floor(lon))}"
                    cell_total[ckey] += 1
                    if has_tb:
                        cell_turb[ckey] += 1

    st = {
        "month": tag,
        "status": "OK",
        "total_valid": total_valid,
        "total_turb": total_turb,
        "conus_valid": conus_valid,
        "conus_turb": conus_turb,
        "artcc_total": dict(artcc_total),
        "artcc_turb": dict(artcc_turb),
        "cell_total": dict(cell_total),
        "cell_turb": dict(cell_turb),
    }
    with open(c_json, "w") as f:
        json.dump(st, f)
    print(f"denom {tag}: total={total_valid}, conus={conus_valid}, conus_turb={conus_turb}", flush=True)
    return tag, st

def wilson_ci_per_1000(k, n, z=1.959963984540054):
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return [round(max(0.0, (center - half) * 1000.0), 3), round(min(1000.0, (center + half) * 1000.0), 3)]

# Fetch all 36 months denominators in parallel
denom_by_tag = {}
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(aggregate_month_denominators, s, e): s.strftime("%Y-%m") for s, e in months}
    for fut in as_completed(futs):
        tag, st = fut.result()
        denom_by_tag[tag] = st

# Retry any failed
for s, e in months:
    tag = s.strftime("%Y-%m")
    if denom_by_tag[tag].get("status") != "OK":
        print(f"Retrying {tag}...", flush=True)
        _, st = aggregate_month_denominators(s, e)
        denom_by_tag[tag] = st

failed = [t for t, st in denom_by_tag.items() if st.get("status") != "OK"]
if failed:
    raise RuntimeError(f"Failed denominator months: {failed}")

# Merge denominators
tot_valid = 0; tot_turb = 0; conus_valid = 0; conus_turb = 0
artcc_total = Counter(); artcc_turb = Counter()
cell_total = Counter(); cell_turb = Counter()

for tag in sorted(denom_by_tag.keys()):
    st = denom_by_tag[tag]
    tot_valid += st["total_valid"]
    tot_turb += st["total_turb"]
    conus_valid += st["conus_valid"]
    conus_turb += st["conus_turb"]
    artcc_total.update(st["artcc_total"])
    artcc_turb.update(st["artcc_turb"])
    cell_total.update(st["cell_total"])
    cell_turb.update(st["cell_turb"])

# Now recompute exact SEV/EXTRM numerators from pireps_sev_extrm_2024_2026_v2.csv
extrm_pat = re.compile(r"\b(EXTM|EXTRM|EXTREME)\b", re.I)
sev_pat = re.compile(r"\b(SEV|SEVR|SEVERE)\b", re.I)
icing_leak_pat = re.compile(r"\b(ICE|ICG|ICING|RIME|RHIME|MXD)\b", re.I)
neg_sev_pat = re.compile(r"\b(NEG|NO|NONE)\s+(SEV|SEVR|SEVERE|EXTM|EXTRM|EXTREME)\b", re.I)
range_mod_sev_pat = re.compile(r"\b(MOD|MODERATE|MDT)\s*[-/]?\s*(TO\s+)?(SEV|SEVR|SEVERE)\b", re.I)
range_mod_extrm_pat = re.compile(r"\b(MOD|MODERATE|MDT)\s*[-/]?\s*(TO\s+)?(EXTM|EXTRM|EXTREME)\b", re.I)
literal_mod_sev_pat = re.compile(r"\bMOD-SEV\b", re.I)
lower_tok_pat = re.compile(r"\b(MOD|MODERATE|MDT|LGT|LIGHT|LT)\b", re.I)

seen_exact = set()
dedup_all = []
with open(os.path.join(RAW, "pireps_sev_extrm_2024_2026_v2.csv")) as f:
    for row in csv.DictReader(f):
        valid = (row.get("VALID") or "").strip()
        acft = (row.get("AIRCRAFT") or "").strip().upper()
        rep = (row.get("REPORT") or "").strip()
        tb = (row.get("TURBULENCE") or "").strip()
        fl_s = (row.get("FL") or "").strip()
        try:
            lat = float((row.get("LAT") or "").strip())
            lon = float((row.get("LON") or "").strip())
        except ValueError:
            continue
        fl = None
        if fl_s and fl_s.lower() != "none":
            try: fl = int(float(fl_s))
            except ValueError: fl = None
        tb_col = tb if (tb and tb.lower() != "none") else ""
        tb_seg = rep.split("/TB ", 1)[1].split("/")[0] if "/TB " in rep else ""
        tb_text = (tb_col + " " + tb_seg).strip()
        if icing_leak_pat.search(tb_text) or neg_sev_pat.search(tb_text):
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
        dedup_all.append({
            "valid": valid, "acft": acft, "fl": fl, "lat": lat, "lon": lon,
            "has_sev": has_sev, "has_extrm": has_extrm,
            "has_lower_token": bool(lower_tok_pat.search(tb_text)),
            "sep_mod_sev": bool(range_mod_sev_pat.search(tb_col) or range_mod_sev_pat.search(tb_seg)),
            "sep_mod_extrm": bool(range_mod_extrm_pat.search(tb_col) or range_mod_extrm_pat.search(tb_seg)),
            "lit_mod_sev": bool(literal_mod_sev_pat.search(tb_col) or literal_mod_sev_pat.search(tb_seg)),
            "atrcc": (row.get("ATRCC") or "").strip()
        })

conus = [r for r in dedup_all if 24.0 <= r["lat"] <= 50.0 and -126.0 <= r["lon"] <= -66.0]
conus_grid_strict = [r for r in conus if 24.0 <= r["lat"] < 50.0 and -126.0 <= r["lon"] < -66.0]
boundary_pts = len(conus) - len(conus_grid_strict)

# Numerators by ARTCC and 1x1 cell
artcc_sev = Counter(r["atrcc"] for r in conus if r["atrcc"])
artcc_extrm = Counter(r["atrcc"] for r in conus if r["atrcc"] and r["has_extrm"])
artcc_strict = Counter(r["atrcc"] for r in conus if r["atrcc"] and not r["has_lower_token"])

cell_sev = Counter()
cell_extrm = Counter()
cell_strict = Counter()
cell_artcc = {}
for r in conus_grid_strict:
    ckey = f"{int(math.floor(r['lat']))},{int(math.floor(r['lon']))}"
    cell_sev[ckey] += 1
    if r["has_extrm"]:
        cell_extrm[ckey] += 1
    if not r["has_lower_token"]:
        cell_strict[ckey] += 1
    if r["atrcc"]:
        cell_artcc.setdefault(ckey, Counter())[r["atrcc"]] += 1

# 20 standard CONUS ARTCCs (filter to ARTCCs with >= 25,000 total CONUS PIREPs)
CONUS_ARTCCS = ["ZAB","ZAU","ZBW","ZDC","ZDV","ZFW","ZHU","ZID","ZJX","ZKC","ZLA","ZLC","ZMA","ZME","ZMP","ZNY","ZOA","ZOB","ZSE","ZTL"]
artcc_rows = []
for code in CONUS_ARTCCS:
    ntot = artcc_total[code]
    nturb = artcc_turb[code]
    nsev = artcc_sev[code]
    nextrm = artcc_extrm[code]
    nstr = artcc_strict[code]
    artcc_rows.append({
        "artcc": code,
        "total_pireps": ntot,
        "turb_pireps": nturb,
        "sev_extrm_count": nsev,
        "extrm_inclusive_count": nextrm,
        "strict_no_lower_count": nstr,
        "sev_per_1000_pireps": round(1000.0 * nsev / ntot, 3) if ntot else 0.0,
        "sev_per_1000_pireps_ci95": wilson_ci_per_1000(nsev, ntot),
        "sev_per_1000_turb_pireps": round(1000.0 * nsev / nturb, 3) if nturb else 0.0,
        "sev_per_1000_turb_ci95": wilson_ci_per_1000(nsev, nturb),
        "strict_per_1000_pireps": round(1000.0 * nstr / ntot, 3) if ntot else 0.0,
    })

artcc_by_rate = sorted(artcc_rows, key=lambda x: x["sev_per_1000_pireps"], reverse=True)
artcc_by_turb_rate = sorted(artcc_rows, key=lambda x: x["sev_per_1000_turb_pireps"], reverse=True)
artcc_by_count = sorted(artcc_rows, key=lambda x: x["sev_extrm_count"], reverse=True)

# 1x1 deg cells with >= 1,000 total PIREPs (and >= 2,000 sensitivity)
def rank_cells(min_pireps):
    rows = []
    for ckey, ntot in cell_total.items():
        if ntot < min_pireps:
            continue
        glat, glon = map(int, ckey.split(","))
        nturb = cell_turb[ckey]
        nsev = cell_sev[ckey]
        nextrm = cell_extrm[ckey]
        nstr = cell_strict[ckey]
        lead = cell_artcc[ckey].most_common(1)[0][0] if ckey in cell_artcc else "UNK"
        rows.append({
            "cell": ckey,
            "lat_center": glat + 0.5,
            "lon_center": glon + 0.5,
            "leading_artcc": lead,
            "total_pireps": ntot,
            "turb_pireps": nturb,
            "sev_extrm_count": nsev,
            "extrm_inclusive_count": nextrm,
            "strict_no_lower_count": nstr,
            "sev_per_1000_pireps": round(1000.0 * nsev / ntot, 3),
            "sev_per_1000_pireps_ci95": wilson_ci_per_1000(nsev, ntot),
            "sev_per_1000_turb_pireps": round(1000.0 * nsev / nturb, 3) if nturb else 0.0,
            "strict_per_1000_pireps": round(1000.0 * nstr / ntot, 3),
        })
    return sorted(rows, key=lambda x: x["sev_per_1000_pireps"], reverse=True)

cells_1k = rank_cells(1000)
cells_2k = rank_cells(2000)

# Save full CONUS grid arrays for plotting (26 lat bins [24..49] x 60 lon bins [-126..-67])
grid_tot = np.zeros((26, 60), dtype=np.int32)
grid_turb = np.zeros((26, 60), dtype=np.int32)
grid_sev = np.zeros((26, 60), dtype=np.int32)
for ckey, ntot in cell_total.items():
    glat, glon = map(int, ckey.split(","))
    if 24 <= glat < 50 and -126 <= glon < -66:
        grid_tot[glat - 24, glon + 126] = ntot
        grid_turb[glat - 24, glon + 126] = cell_turb[ckey]
        grid_sev[glat - 24, glon + 126] = cell_sev[ckey]

np.savez_compressed(
    os.path.join(RES, "air_conus_normalized_grid_v3.npz"),
    grid_total=grid_tot,
    grid_turb=grid_turb,
    grid_sev=grid_sev,
    lat_edges=np.arange(24, 51, 1),
    lon_edges=np.arange(-126, -65, 1),
)

out = {
    "source": "Iowa Environmental Mesonet (IEM) FAA PIREP Archive (2024-01-01T00:00Z to 2026-12-27T00:00Z)",
    "total_valid_pireps_global": tot_valid,
    "total_turb_pireps_global": tot_turb,
    "conus_valid_pireps": conus_valid,
    "conus_turb_pireps": conus_turb,
    "conus_dedup_sev_extrm": len(conus),
    "conus_interior_grid_sev_extrm": len(conus_grid_strict),
    "conus_exact_boundary_points_excluded_from_half_open_grid": boundary_pts,
    "conus_overall_sev_per_1000_pireps": round(1000.0 * len(conus) / conus_valid, 3),
    "conus_overall_sev_per_1000_turb_pireps": round(1000.0 * len(conus) / conus_turb, 3),
    "separate_field_mod_sev_count": sum(1 for r in conus if r["sep_mod_sev"]),
    "separate_field_mod_extrm_count": sum(1 for r in conus if r["sep_mod_extrm"]),
    "literal_mod_sev_count": sum(1 for r in conus if r["lit_mod_sev"]),
    "conus_strict_no_lower_count": sum(1 for r in conus if not r["has_lower_token"]),
    "artcc_ranked_by_sev_per_1000_pireps": artcc_by_rate,
    "artcc_ranked_by_sev_per_1000_turb_pireps": artcc_by_turb_rate[:10],
    "artcc_ranked_by_raw_count": artcc_by_count[:10],
    "cells_ge_1000_pireps_count": len(cells_1k),
    "top15_cells_by_rate_min1000": cells_1k[:15],
    "top15_cells_by_rate_min2000": cells_2k[:15],
    "normalization_caveat": "Normalizing SEV/EXTRM PIREPs by total PIREPs per cell or ARTCC adjusts for raw PIREP reporting volume (e.g., busy hubs vs mountain corridors), revealing per-report severity share. Because PIREPs remain voluntary, smooth-air reports are underreported relative to turbulence, and the numerator is deduplicated while the denominator counts raw reports, this hybrid metric measures severe-turbulence share of pilot reports rather than true hazard rate per flight-hour."
}

with open(os.path.join(RES, "air_realm_wave2_normalized.json"), "w") as f:
    json.dump(out, f, indent=2)

print("=== AIR REALM WAVE 2: PIREP-VOLUME-NORMALIZED RATES ===")
print(f"Global valid: {tot_valid:,} | CONUS valid: {conus_valid:,} | CONUS SEV/EXTRM: {len(conus):,} ({out['conus_overall_sev_per_1000_pireps']} per 1,000 PIREPs)")
print("\nTop 8 CONUS ARTCCs by SEV/EXTRM per 1,000 total PIREPs:")
for r in artcc_by_rate[:8]:
    print(f"  {r['artcc']}: {r['sev_per_1000_pireps']:.2f}/1k (CI {r['sev_per_1000_pireps_ci95']}) | raw={r['sev_extrm_count']:,} / {r['total_pireps']:,} | per 1k turb={r['sev_per_1000_turb_pireps']:.2f}")
print("\nTop 10 CONUS 1x1 deg cells (N >= 1,000 PIREPs) by SEV/EXTRM per 1,000 PIREPs:")
for c in cells_1k[:10]:
    print(f"  ({c['lat_center']:.1f}N, {c['lon_center']:.1f}E) [{c['leading_artcc']}]: {c['sev_per_1000_pireps']:.2f}/1k (CI {c['sev_per_1000_pireps_ci95']}) | raw={c['sev_extrm_count']:,} / {c['total_pireps']:,}")
