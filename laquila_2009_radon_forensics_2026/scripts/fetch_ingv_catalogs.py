#!/usr/bin/env python3
"""Download official INGV FDSN earthquake catalogs:
1) L'Aquila 2009 sequence (2008-10-01 to 2009-05-01, lat 42.0-42.7, lon 13.0-13.8)
2) Central Apennines 21-year background control catalog (2005-01-01 to 2026-12-01, lat 41.5-43.5, lon 12.5-14.2)
"""
import urllib.request
import urllib.error
import pathlib
import time
import json
import sys

BASE = "https://webservices.ingv.it/fdsnws/event/1/query"
DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

def fetch_url(url, retries=3):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "laquila-forensics-2026/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                if resp.status == 204:
                    return ""
                return resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 204:
                return ""
            print(f"  HTTP {e.code} on attempt {attempt+1}: {url}", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
        except Exception as e:
            print(f"  Error on attempt {attempt+1}: {e}", file=sys.stderr)
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}")

# 1. L'Aquila 2009 sequence (all magnitudes)
laquila_url = (
    f"{BASE}?starttime=2008-10-01T00:00:00&endtime=2009-05-01T00:00:00"
    f"&minlat=42.0&maxlat=42.7&minlon=13.0&maxlon=13.8&format=text&limit=20000"
)
print("Fetching L'Aquila 2008-10-01 to 2009-05-01...")
txt = fetch_url(laquila_url)
lines = [l for l in txt.splitlines() if l.strip()]
out_laquila = DATA_DIR / "ingv_laquila_2008_2009.txt"
out_laquila.write_text("\n".join(lines) + "\n")
print(f"  Saved {len(lines)-1} events to {out_laquila}")

# 2. Central Apennines 2005-01-01 to 2026-12-01 (chunked by half-year to stay well below INGV 20k limit)
header = None
all_rows = []
seen_ids = set()
chunks = []
for yr in range(2005, 2027):
    if yr < 2026:
        chunks.append((f"{yr}-01-01T00:00:00", f"{yr}-07-01T00:00:00"))
        chunks.append((f"{yr}-07-01T00:00:00", f"{yr+1}-01-01T00:00:00"))
    else:
        chunks.append(("2026-01-01T00:00:00", "2026-07-01T00:00:00"))
        chunks.append(("2026-07-01T00:00:00", "2026-12-01T00:00:00"))

def fetch_window(t0, t1, depth=0):
    url = (
        f"{BASE}?starttime={t0}&endtime={t1}"
        f"&minlat=41.5&maxlat=43.5&minlon=12.5&maxlon=14.2&format=text&limit=19000"
    )
    txt = fetch_url(url)
    if not txt.strip():
        return []
    ls = [l for l in txt.splitlines() if l.strip()]
    hdr = ls[0]
    rows = ls[1:]
    if len(rows) >= 18900 and depth < 4:
        # Split window in half to avoid hitting limit (e.g., 2016 Amatrice-Norcia aftershocks)
        from datetime import datetime
        dt0 = datetime.fromisoformat(t0)
        dt1 = datetime.fromisoformat(t1)
        mid = dt0 + (dt1 - dt0) / 2
        tmid = mid.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"  Splitting dense window {t0}..{t1} ({len(rows)} rows) at {tmid}")
        return fetch_window(t0, tmid, depth + 1) + fetch_window(tmid, t1, depth + 1)
    return [(hdr, r) for r in rows]

print("Fetching Central Apennines 2005-2026 in chunks...")
for t0, t1 in chunks:
    res = fetch_window(t0, t1)
    added = 0
    for hdr, r in res:
        if header is None:
            header = hdr
        eid = r.split("|", 1)[0]
        if eid not in seen_ids:
            seen_ids.add(eid)
            all_rows.append(r)
            added += 1
    print(f"  {t0[:10]}..{t1[:10]}: +{added} events (total {len(all_rows)})", flush=True)
    time.sleep(0.15)

out_apennines = DATA_DIR / "ingv_apennines_2005_2026.txt"
out_apennines.write_text(header + "\n" + "\n".join(all_rows) + "\n")
print(f"DONE: Saved {len(all_rows)} unique events to {out_apennines}")
