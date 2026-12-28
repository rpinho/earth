#!/usr/bin/env python3
"""Download and verify the public data used by analyze.py (standard library only).

python3 fetch_data.py            verify data/ against data/manifest.json, download only if data/ is missing
python3 fetch_data.py --refresh  download everything again and rewrite the manifest

SMHI extends its archive files every day, so whole-file checksums change after a refresh.
The manifest therefore also stores a checksum of only the rows the analysis uses.
"""
import concurrent.futures as cf
import datetime as dt
import gzip
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MANIFEST = DATA / "manifest.json"
SLU = "https://skogsstatistik.slu.se/api/v1/sv/OffStat/Skogsmark/StandortVegetation/SM_Barproduktion_tab.px"
SMHI = "https://opendata-download-metobs.smhi.se/api/version/1.0/parameter"
PARAMS = {"19": "daily minimum temperature", "2": "daily mean temperature", "5": "daily precipitation"}
TEMP, RAIN = ("19", "2"), ("5",)
STATIONS = [  # id, region, anchor station, parameters
    (162860, "N Norrland", True, TEMP + RAIN),
    (148330, "N Norrland", False, TEMP + RAIN),
    (180760, "N Norrland", False, TEMP + RAIN),
    (134110, "S Norrland", True, TEMP),
    (134090, "S Norrland", True, RAIN),  # precipitation partner of 134110, about 7 km away
    (136090, "S Norrland", False, TEMP + RAIN),
    (117440, "S Norrland", False, TEMP + RAIN),
    (104580, "Svealand", True, TEMP + RAIN),
    (103090, "Svealand", False, TEMP + RAIN),
    (97530, "Svealand", False, TEMP + RAIN),
    (64510, "Götaland", True, TEMP + RAIN),
    (83270, "Götaland", False, TEMP + RAIN),
    (85240, "Götaland", False, TEMP + RAIN),
]
REGIONS = ["N Norrland", "S Norrland", "Svealand", "Götaland", "Hela landet"]
YEARS = range(2016, 2026)
MONTH_DAYS = {4: 30, 5: 31, 10: 31, 11: 30}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def request(url, body=None):
    for attempt in range(6):
        try:
            headers = {"User-Agent": "open-science-client"}
            if body:
                headers["Content-Type"] = "application/json"
            with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=90) as r:
                raw = r.read()
                length = r.headers.get("Content-Length")
                if length and int(length) != len(raw):
                    raise OSError("short read")
                return raw
        except OSError:
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))


def analysis_rows(raw):
    """Return {ISO date: value text} for April, May, October, November of the study years.

    Excludes any May observation window whose end timestamp (column 1, Till Datum Tid UTC)
    falls on or after June 1, preserving the strict May 31 cutoff.
    """
    rows = {}
    for line in raw.decode("utf-8-sig").splitlines():
        c = line.split(";")
        if len(c) < 5 or len(c[2]) != 10 or c[2][4] != "-":
            continue
        y, m = int(c[2][:4]), int(c[2][5:7])
        if y in YEARS and m in MONTH_DAYS:
            if m == 5 and c[1][:10] >= f"{y}-06-01":
                continue
            if c[2] in rows:
                raise ValueError("duplicate day " + c[2])
            float(c[3])
            rows[c[2]] = c[3]
    return rows


def check_smhi(raw, station, param):
    head = raw.decode("utf-8-sig").splitlines()[:5]
    if head[1].split(";")[1] != str(station):
        raise ValueError(f"station id mismatch in {station}/{param}")
    rows = analysis_rows(raw)
    for y in YEARS:
        for m, n in MONTH_DAYS.items():
            got = sum(k.startswith(f"{y}-{m:02d}-") for k in rows)
            expected = 30 if (m == 5 and param in ("2", "5")) else n
            need_all = m in (4, 5) or param == "2"
            if need_all and got != expected:
                raise ValueError(f"{station}/{param}: {y}-{m:02d} has {got} of {expected} days")
    text = "\n".join(f"{k};{v}" for k, v in sorted(rows.items()))
    return head[1].split(";")[0], head[4], len(rows), sha(text.encode())


def check_slu(schema, table):
    s, t = json.loads(schema), json.loads(table)
    var = {v["code"]: v for v in s["variables"]}
    if var["Landsdel"]["valueTexts"] != REGIONS or var["Art"]["valueTexts"] != ["Blåbär", "Lingon"]:
        raise ValueError("SLU schema changed")
    if [c["text"] for c in t["columns"]][-2:] != ["Antal bär per m²", "1000 ton"]:
        raise ValueError("SLU measures changed")
    years = [int(y) for y in var["År"]["valueTexts"]]
    if len(t["data"]) != len(years) * len(REGIONS) * 2:
        raise ValueError("SLU table is incomplete")
    return years, t["metadata"][0]["updated"]


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def refresh():
    DATA.mkdir(exist_ok=True)
    schema = request(SLU)
    table = request(SLU, b'{"query":[],"response":{"format":"json"}}')
    years, updated = check_slu(schema, table)
    files = {}
    for name, raw, method in (("slu_schema.json", schema, "GET"), ("slu_bilberry_lingonberry.json", table, "POST")):
        (DATA / name).write_bytes(raw)
        files[name] = {"url": SLU, "method": method, "retrieved_utc": now(), "bytes": len(raw), "sha256": sha(raw)}

    def get(job):
        station, region, anchor, param = job
        url = f"{SMHI}/{param}/station/{station}/period/corrected-archive/data.csv"
        raw = request(url)
        name, desc, n, rows_sha = check_smhi(raw, station, param)
        fn = f"smhi_p{param}_{station}.csv.gz"
        (DATA / fn).write_bytes(gzip.compress(raw, 9, mtime=0))
        return fn, {"url": url, "method": "GET", "retrieved_utc": now(), "bytes": len(raw), "sha256": sha(raw),
                    "sha256_note": "checksum of the uncompressed CSV exactly as served",
                    "station_id": station, "station_name": name, "region": region, "anchor": anchor,
                    "parameter": param, "parameter_description": desc,
                    "analysis_rows": n, "analysis_rows_sha256": rows_sha}

    jobs = [(s, r, a, p) for s, r, a, ps in STATIONS for p in ps]
    with cf.ThreadPoolExecutor(4) as ex:
        files.update(sorted(ex.map(get, jobs)))
    MANIFEST.write_text(json.dumps({"slu_years": years, "slu_table_updated": updated, "files": files},
                                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load(fn):
    raw = (DATA / fn).read_bytes()
    return gzip.decompress(raw) if fn.endswith(".gz") else raw


def verify():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for fn, meta in man["files"].items():
        raw = load(fn)
        if sha(raw) != meta["sha256"]:
            raise SystemExit("checksum mismatch: " + fn)
        if "station_id" in meta:
            if check_smhi(raw, meta["station_id"], meta["parameter"])[3] != meta["analysis_rows_sha256"]:
                raise SystemExit("analysis rows mismatch: " + fn)
    check_slu(load("slu_schema.json"), load("slu_bilberry_lingonberry.json"))
    return man


if __name__ == "__main__":
    if "--refresh" in sys.argv or not MANIFEST.exists():
        refresh()
    m = verify()
    print(f"verified {len(m['files'])} files; SLU years {m['slu_years'][0]} to {m['slu_years'][-1]}, table updated {m['slu_table_updated']}")
