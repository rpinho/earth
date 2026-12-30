#!/usr/bin/env python3
"""Fetch and verify the SODIR exploration wellbore table.

Default:    if data/wellbore_exploration_all.csv exists, verify it against the
            checksums in data/manifest.json. If it is missing, download it.
--refresh:  download a new copy and write a new manifest.

The export carries a daily sync date, so the file checksum changes every day
even when no well changes. The manifest therefore also stores a checksum of only
the columns used by analyze.py, sorted by wellbore id. If that one matches,
analyze.py gives the same results.

Standard library only.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import sys
import urllib.request

URL = ("https://factpages.sodir.no/public?/Factpages/external/tableview/"
       "wellbore_exploration_all&rs:Command=Render&rc:Toolbar=false"
       "&rc:Parameters=f&IpAddress=not_used&CultureCode=en"
       "&rs:Format=CSV&Top100=false")
HERE = pathlib.Path(__file__).resolve().parent
CSV_PATH = HERE / "data" / "wellbore_exploration_all.csv"
MANIFEST = HERE / "data" / "manifest.json"

# Every column analyze.py reads.
COLUMNS = ["wlbNpdidWellbore", "wlbWellboreName", "wlbPurposePlanned",
           "wlbDiskosWellboreType", "wlbContent", "wlbDiscoveryWellbore",
           "wlbStatus", "wlbMainArea", "wlbWaterDepth", "wlbEntryDate",
           "wlbCompletionDate", "wlbNsDecDeg", "wlbEwDecDeg"]
MIN_ROWS = 2000


def describe(raw):
    """Validate the schema and return row count and checksums."""
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise SystemExit(f"schema check failed, missing columns: {missing}")
    rows = list(reader)
    if len(rows) < MIN_ROWS:
        raise SystemExit(f"schema check failed, only {len(rows)} rows")
    ids = [r["wlbNpdidWellbore"] for r in rows]
    if len(set(ids)) != len(ids):
        raise SystemExit("schema check failed, duplicate wellbore ids")
    for r in rows:
        for c in ("wlbEntryDate", "wlbCompletionDate"):
            if r[c].strip():
                dt.datetime.strptime(r[c].strip(), "%d.%m.%Y")
    used = sorted("\x1f".join(r[c].strip() for c in COLUMNS) for r in rows)
    return {"rows": len(rows), "columns": len(reader.fieldnames),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "sha256_analysis_columns":
                hashlib.sha256("\n".join(used).encode()).hexdigest()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()
    pinned = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else None

    if CSV_PATH.exists() and not args.refresh:
        if pinned is None:
            raise SystemExit("data file has no manifest, run with --refresh")
        got = describe(CSV_PATH.read_bytes())
        if got["sha256"] != pinned["sha256"]:
            raise SystemExit("checksum mismatch, the data file was altered")
        print(f"verified {got['rows']} rows, sha256 {got['sha256']}")
        return

    with urllib.request.urlopen(URL, timeout=180) as resp:
        raw = resp.read()
    got = describe(raw)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if pinned and not args.refresh:
        same = (got["sha256_analysis_columns"]
                == pinned["sha256_analysis_columns"])
        print("columns used by the analysis match the published snapshot"
              if same else
              "WARNING: SODIR has changed columns used by the analysis since "
              "the published snapshot. Results can differ.", file=sys.stderr)
    CSV_PATH.parent.mkdir(exist_ok=True)
    CSV_PATH.write_bytes(raw)
    MANIFEST.write_text(json.dumps(
        {"source": URL, "retrieved_utc": stamp, **got}, indent=2) + "\n")
    print(f"downloaded {got['rows']} rows at {stamp}, sha256 {got['sha256']}")


if __name__ == "__main__":
    main()
