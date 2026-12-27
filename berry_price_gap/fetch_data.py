#!/usr/bin/env python3
"""Download the public sources for the Nordic wild bilberry price audit.

Default run: verify every file in data/ against data/manifest.json and download
missing PDFs, trade and exchange-rate files. A download is kept only if it matches
the manifest. Missing web pages are not downloaded, because the live page would
differ: analyze.py then uses retail_snapshot.json.

--refresh takes a new snapshot of the live sources into its own folder (--output,
default refresh_<UTC date>). The archived data/, manifest and results stay as they are.

Standard library, plus certifi when installed. No CAPTCHA or bot protection is bypassed: a refused page
is recorded with its HTTP status and left alone.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

try:   # some Python builds ship without root certificates
    import certifi
    TLS = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    TLS = ssl.create_default_context()

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"   # the archived snapshot
MANIFEST = DATA / "manifest.json"
AGENT = "berry-price-snapshot-bot/1.0 (one-off research snapshot)"
MARSI = "https://www.ruokavirasto.fi/globalassets/tuet/elintarvikkeet/marsi-raportit/"
COMEXT = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409?"
ECB = "https://data-api.ecb.europa.eu/service/data/EXR/"
MATHEM = "https://www.mathem.se/se/products/"
COOP = "https://www.coop.se/handla/varor/"

# id, kind, file name, URL. "pdf" = pinned document, "live" = can change,
# "probe" = availability check on a shop, never used as a price, "record" = pinned
# reading copy that no calculation needs. The Swedish authority refuses this
# script (HTTP 403), so its PDF may have to be saved by hand from the URL.
SOURCES = [
    ("marsi_2025", "pdf", "marsi_2025.pdf", MARSI + "marjojen-ja-sienten-kauppaantulomaarat-2025-raportti.pdf"),
    ("marsi_2024", "pdf", "marsi_2024.pdf", MARSI + "marsi-2024-raportti.pdf"),
    ("marsi_2017_appendix", "pdf", "marsi_2017_appendix.pdf", MARSI + "marsi-2017-raportin-liitteet.pdf"),
    ("kkv_se_586_2023", "record", "konkurrensverket_586_2023.pdf",
     "https://www.konkurrensverket.se/globalassets/dokument/konkurrens/beslut/avskrivningsbeslut/23-0586.pdf"),
    ("kkv_fi_release", "live", "kkv_fi_release_2026-05-27.html",
     "https://www.kkv.fi/en/current/press-releases/the-fcca-proposes-approximately-eur-9-4-million-in-penalty-payments-for-a-cartel-in-the-wild-berry-sector/"),
    ("vat_se", "live", "regeringen_food_vat.html",
     "https://www.regeringen.se/pressmeddelanden/2026/09/livsmedelspriserna-sjonk-med-55-procent-efter-halveringen-av-matmomsen/"),
    ("ecb_annual", "live", "ecb_eursek_annual.csv", ECB + "A.SEK.EUR.SP00.A?startPeriod=2012&format=csvdata"),
    ("ecb_monthly", "live", "ecb_eursek_monthly.csv", ECB + "M.SEK.EUR.SP00.A?startPeriod=2024-01&format=csvdata"),
    ("comext_monthly", "live", "comext_monthly_08119050.json",
     COMEXT + "freq=M&reporter=SE&reporter=FI&product=08119050&flow=1&flow=2&partner=WORLD&partner=FI&partner=SE"
     "&sinceTimePeriod=2025-01&untilTimePeriod=2026-12"),
]
for _r in ("SE", "FI"):
    for _f, _name in (("1", "imports"), ("2", "exports")):
        SOURCES.append((f"comext_{_r}_{_name}", "live", f"comext_annual_{_r}_{_name}.json",
                        COMEXT + f"freq=A&reporter={_r}&flow={_f}&product=08119050&product=08104030&product=08104050"
                        "&partner=WORLD&partner=FI&partner=SE&sinceTimePeriod=2013&untilTimePeriod=2025"))
for _slug in ("9893-blabar-klass1", "15864-blabar-klass1", "9173-magnihill-blabar-frysta",
              "13435-magnihill-blabar-frysta-eko-krav", "6588-garant-eko-blabar-eko-krav-fryst",
              "69936-finnerodja-vilda-blabar-eko-krav-fryst", "8915-eldorado-blabar-frysta",
              "5457-garant-blabar-frysta", "64825-eldorado-odlade-blabar-frysta",
              "5578-garant-stora-blabar-odlade-frysta"):
    SOURCES.append(("mathem_" + _slug.split("-")[0], "live", f"mathem_{_slug}.html", f"{MATHEM}{_slug}/"))
SOURCES += [
    ("probe_coop_fresh", "probe", "probe_coop_fresh.html", COOP + "frukt-gronsaker/frukt-bar/bar/blabar-7340007910807"),
    ("probe_coop_frozen_swedish", "probe", "probe_coop_frozen_swedish.html",
     COOP + "frys/bar-frukt/blabar/svenska-blabar-eko-7340191174337"),
    ("probe_hemkop", "probe", "probe_hemkop.html", "https://www.hemkop.se/produkt/Blabar-100658012_ST"),
    ("probe_citygross", "probe", "probe_citygross.html", "https://www.citygross.se/matvaror/fryst/frysta-bar-och-frukt"),
    ("probe_ica", "probe", "probe_ica.html",
     "https://handlaprivatkund.ica.se/stores/1003777/search?q=bl%C3%A5b%C3%A4r"),
]
SITEMAP_ID, SITEMAP_FILE = "mathem_sitemap", "mathem_sitemap_blabar_urls.txt"


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def get(url, tries=3):
    """Return (status, body). Retries server errors only, never refusals."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60, context=TLS) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or i == tries - 1:
                return e.code, e.read()
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        time.sleep(3 * (i + 1))


def fetch_sitemap():
    """List every Mathem product URL whose slug contains 'blabar'."""
    status, index = get("https://www.mathem.se/sitemap.xml")
    maps = re.findall(r"https://[^<]*/products/\d+\.xml", index.decode())
    urls = set()
    for m in maps:
        code, body = get(m)
        if code != 200:
            raise RuntimeError(f"sitemap {m} returned {code}")
        urls |= {u for u in re.findall(r"<loc>([^<]+)</loc>", body.decode()) if "blabar" in u}
        time.sleep(0.5)
    if not maps or not urls:
        raise RuntimeError("no product URLs found in the Mathem sitemap")
    return status, ("\n".join(sorted(urls)) + "\n").encode()


def run_host(jobs):
    out = []
    for sid, kind, name, url in jobs:
        status, body = fetch_sitemap() if sid == SITEMAP_ID else get(url)
        out.append(({"id": sid, "kind": kind, "file": f"data/{name}", "url": url, "http_status": status,
                     "retrieved_utc": now(), "sha256": sha(body), "bytes": len(body)}, body))
        time.sleep(1)
    return out


def download(todo, pinned):
    """Fetch the given sources, one worker per host. Pinned documents must match the archived checksum."""
    hosts, out = {}, []
    for src in todo:
        hosts.setdefault(urlsplit(src[3]).netloc, []).append(src)
    with ThreadPoolExecutor(8) as pool:
        done = [x for batch in pool.map(run_host, hosts.values()) for x in batch]
    for rec, body in done:
        if rec["http_status"] != 200:
            if rec["kind"] == "record":
                print(f"NOTE: refused with HTTP {rec['http_status']}, save by hand as {rec['file']}: {rec['url']}")
                continue
            if rec["kind"] != "probe":
                sys.exit(f"{rec['url']} returned HTTP {rec['http_status']}")
        if rec["kind"] in ("pdf", "record") and rec["id"] in pinned and pinned[rec["id"]]["sha256"] != rec["sha256"]:
            sys.exit(f"CHECKSUM FAILURE: {rec['file']} changed at the source")
        out.append((rec, body))
    return out


def restore(sources, pinned):
    """Verify the archived snapshot and fill gaps. Never changes the manifest or accepts different content."""
    todo, absent, verified, bad = [], [], 0, []
    for src in sources:
        path = DATA / src[2]
        if not path.exists():
            (absent if path.suffix == ".html" else todo).append(src)
        elif sha(path.read_bytes()) == pinned[src[0]]["sha256"]:
            verified += 1
        else:
            bad.append(src[2])
    if bad:
        sys.exit("CHECKSUM FAILURE, local file does not match the manifest:\n" + "\n".join(bad))
    got = download(todo, pinned)
    changed = [rec["file"] for rec, _ in got if rec["sha256"] != pinned[rec["id"]]["sha256"]]
    for rec, body in got:
        if rec["file"] not in changed:
            (ROOT / rec["file"]).write_bytes(body)
    print(f"verified {verified} local files, downloaded {len(got) - len(changed)}")
    if absent:
        print(f"{len(absent)} saved web pages are not present. analyze.py will use retail_snapshot.json.")
    if changed:
        sys.exit("These sources changed since the archived snapshot, so they were not saved. Use --refresh for a new one:\n"
                 + "\n".join("  " + f for f in changed))


def refresh(sources, pinned, target):
    """Take a new snapshot into its own folder."""
    if target == ROOT or (target.exists() and any(target.iterdir())):
        sys.exit(f"{target} is already in use. Choose an empty folder with --output.")
    copied, todo = [], []
    for src in sources:
        path = DATA / src[2]
        if src[1] in ("pdf", "record") and src[0] in pinned and path.exists():
            if sha(path.read_bytes()) != pinned[src[0]]["sha256"]:
                sys.exit(f"CHECKSUM FAILURE: {src[2]} does not match the manifest")
            copied.append(src)
        else:
            todo.append(src)
    got = download(todo, pinned)
    (target / "data").mkdir(parents=True)
    for src in copied:
        shutil.copy2(DATA / src[2], target / "data" / src[2])
    for rec, body in got:
        (target / rec["file"]).write_bytes(body)
    new = {**{src[0]: pinned[src[0]] for src in copied}, **{rec["id"]: rec for rec, _ in got}}
    (target / "data" / "manifest.json").write_text(
        json.dumps({"files": [new[src[0]] for src in sources if src[0] in new]}, indent=1) + "\n")
    changed = [rec["file"] for rec, _ in got if rec["id"] in pinned and rec["sha256"] != pinned[rec["id"]]["sha256"]]
    print(f"new snapshot in {target}: {len(got)} files downloaded, {len(copied)} pinned files copied, "
          f"{len(changed)} differ from the archived snapshot")
    print(f"next: python3 analyze.py --snapshot {target}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true", help="take a new snapshot of all live sources in a separate folder")
    ap.add_argument("--output", type=Path, metavar="DIR", help="folder for the --refresh snapshot, default refresh_<UTC date>")
    args = ap.parse_args()
    if args.output and not args.refresh:
        ap.error("--output only applies to --refresh")
    pinned = {m["id"]: m for m in json.loads(MANIFEST.read_text())["files"]}
    sources = SOURCES + [(SITEMAP_ID, "live", SITEMAP_FILE, "https://www.mathem.se/sitemap.xml")]
    if args.refresh:
        refresh(sources, pinned, (args.output or ROOT / f"refresh_{now()[:10]}").resolve())
    else:
        restore(sources, pinned)


if __name__ == "__main__":
    main()
