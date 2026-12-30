#!/usr/bin/env python3
"""Build strictly causal 2020-2024 North Atlantic TC cohort from NOAA NHC HURDAT2."""
import csv
import datetime
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HURDAT_PATH = ROOT / "raw_sources" / "hurdat2-1851-2024-040425.txt"
OUT_CSV = ROOT / "data" / "cohort_hurdat2_2020_2024.csv"
OUT_META = ROOT / "data" / "cohort_meta.json"


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def main():
    sha = hashlib.sha256(HURDAT_PATH.read_bytes()).hexdigest()
    storms = {}
    cur = None
    with open(HURDAT_PATH, "r", encoding="utf-8") as f:
        for line in f:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) <= 4 and parts[0].startswith("AL"):
                cur = parts[0]
                yr = int(cur[4:8])
                if 2020 <= yr <= 2024:
                    storms[cur] = {"name": parts[1], "year": yr, "fixes": []}
                else:
                    cur = None
            elif cur is not None:
                dt = datetime.datetime.strptime(parts[0] + parts[1], "%Y%m%d%H%M")
                if dt.hour not in (0, 6, 12, 18) or dt.minute != 0:
                    continue
                status = parts[3]
                lat = float(parts[4][:-1]) * (1.0 if parts[4][-1] == "N" else -1.0)
                lon = float(parts[5][:-1]) * (1.0 if parts[5][-1] == "E" else -1.0)
                vmax = int(parts[6])
                pmin = int(parts[7])
                storms[cur]["fixes"].append((dt, status, lat, lon, vmax, pmin))

    rows = []
    for sid, info in sorted(storms.items()):
        fmap = {f[0]: f for f in info["fixes"]}
        for dt, st, lat, lon, vmax, pmin in info["fixes"]:
            if st not in ("TD", "TS", "HU"):
                continue
            if vmax < 34:
                continue
            # GOES-16 operational Atlantic FOV
            if not (-115.0 <= lon <= -20.0 and 5.0 <= lat <= 45.0):
                continue
            dt24 = dt + datetime.timedelta(hours=24)
            if dt24 not in fmap:
                continue
            st24, _, _, vmax24, _ = fmap[dt24][1], fmap[dt24][2], fmap[dt24][3], fmap[dt24][4], fmap[dt24][5]
            if st24 not in ("TD", "TS", "HU"):
                continue
            dv24 = vmax24 - vmax

            # Strictly causal history (<= t)
            dt6 = dt - datetime.timedelta(hours=6)
            dt12 = dt - datetime.timedelta(hours=12)
            if dt6 in fmap:
                _, _, lat6, lon6, vmax6, _ = fmap[dt6]
                trans_spd_kt = haversine_km(lat6, lon6, lat, lon) / 6.0 / 1.852
                dv6 = vmax - vmax6
            else:
                trans_spd_kt = float("nan")
                dv6 = float("nan")
            if dt12 in fmap:
                dv12 = vmax - fmap[dt12][4]
            else:
                dv12 = float("nan")

            doy = dt.timetuple().tm_yday
            rows.append({
                "storm_id": sid,
                "storm_name": info["name"],
                "year": info["year"],
                "timestamp_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "date_utc": dt.strftime("%Y-%m-%d"),
                "prev_date_utc": (dt - datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
                "doy": doy,
                "doy_sin": round(math.sin(2 * math.pi * doy / 365.25), 6),
                "doy_cos": round(math.cos(2 * math.pi * doy / 365.25), 6),
                "status": st,
                "lat": lat,
                "lon": lon,
                "vmax_kt": vmax,
                "pmin_hpa": pmin if pmin > 0 else "",
                "dv6_kt": "" if math.isnan(dv6) else dv6,
                "dv12_kt": "" if math.isnan(dv12) else dv12,
                "trans_spd_kt": "" if math.isnan(trans_spd_kt) else round(trans_spd_kt, 3),
                "vmax_t24_kt": vmax24,
                "dv24_kt": dv24,
                "ri_30kt": 1 if dv24 >= 30 else 0,
                "ri_25kt": 1 if dv24 >= 25 else 0,
                "ri_35kt": 1 if dv24 >= 35 else 0,
            })

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    unique_prev_dates = sorted({r["prev_date_utc"] for r in rows})
    unique_ts = sorted({r["timestamp_utc"] for r in rows})
    meta = {
        "hurdat2_file": HURDAT_PATH.name,
        "hurdat2_sha256": sha,
        "n_fixes": len(rows),
        "n_storms": len({r["storm_id"] for r in rows}),
        "n_ri30_fixes": sum(r["ri_30kt"] for r in rows),
        "n_ri30_storms": len({r["storm_id"] for r in rows if r["ri_30kt"] == 1}),
        "n_unique_prev_dates_oisst": len(unique_prev_dates),
        "n_unique_synoptic_timestamps": len(unique_ts),
        "n_missing_dv12": sum(1 for r in rows if r["dv12_kt"] == ""),
        "n_missing_dv6": sum(1 for r in rows if r["dv6_kt"] == ""),
    }
    OUT_META.write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
