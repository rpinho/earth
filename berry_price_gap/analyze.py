#!/usr/bin/env python3
"""Nordic wild bilberry price audit. Reads data/ and PROTOCOL.json, writes a results file.

Needs Python 3.10+ and pdfplumber (see requirements.txt). Every input file is
checked against data/manifest.json before use.

The saved web pages (*.html) are third-party material and may be absent, as in the
public deposit. Shelf prices then come from retail_snapshot.json, the table taken
from those pages, and the text checks that need the pages are listed as skipped.

Default output: results.json with the saved pages, results_offline.json without
them, and DIR/results.json with --snapshot DIR. --output overrides all three.
"""
import argparse
import csv
import hashlib
import html
import itertools
import json
import math
import random
import re
import sys
from pathlib import Path
from statistics import mean, median

import pdfplumber

ROOT = Path(__file__).resolve().parent
BASE, DATA = ROOT, ROOT / "data"   # main() repoints both for --snapshot
SEED, DRAWS = 20261227, 20000
VAT, VAT_OLD = 0.06, 0.12   # 6% applies 2026-04-01 to 2027-12-31, 12% before that
BERRIES = ("bilberry", "lingonberry", "cloudberry")
MUSHROOMS = ("chanterelle", "boletes", "milkcaps")
SPECIES = BERRIES + MUSHROOMS
YEARS = list(range(2000, 2026))
MIN_PAIRS = 10   # bar in PROTOCOL.json
BASELINES = (2, 5, 10)   # years; 2 is the main comparison


def r(x, n=4):
    return None if x is None else round(x, n)


def fi(x):
    """Finnish number format to float."""
    return float(x.replace("\u00a0", "").replace(" ", "").replace(",", "."))


def check(name, ok, detail=""):
    CHECKS.append({"check": name, "pass": bool(ok), "detail": detail})
    if not ok:
        sys.exit(f"CHECK FAILED: {name} {detail}")


CHECKS, SKIPPED = [], []


# ---------------------------------------------------------------- inputs
def load_protocol():
    d = json.loads((ROOT / "PROTOCOL.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(json.dumps(d["protocol"], sort_keys=True).encode()).hexdigest()
    check("protocol text matches its recorded checksum", digest == d["protocol_sha256"])
    check("protocol asks for ten matched pairs", "ten matched pairs" in d["protocol"]["bar"] and MIN_PAIRS == 10)
    return d["protocol"]


def load_manifest():
    """Verify every file present. Only web pages and the reading copy may be absent."""
    files = json.loads((DATA / "manifest.json").read_text())["files"]
    n = 0
    for m in files:
        path = BASE / m["file"]
        if not path.exists():
            if m["kind"] != "record" and path.suffix != ".html":
                sys.exit(f"MISSING INPUT: {m['file']}. Run fetch_data.py first.")
            SKIPPED.append(f"{m['file']} is not present, so its checksum and text checks were not run")
            continue
        check(f"sha256 {m['file']}", hashlib.sha256(path.read_bytes()).hexdigest() == m["sha256"])
        n += 1
    return files, n


def snapshot_date(manifest):
    """UTC date on which the shop pages were retrieved, from the manifest."""
    return max(m["retrieved_utc"] for m in manifest if m["file"].startswith("data/mathem_"))[:10]


def bar_labels(page, box):
    """Rotated value labels in one bar chart, read left to right."""
    x0, x1, y0, y1 = box
    chars = sorted((c for c in page.chars if not c["upright"] and x0 <= c["x0"] < x1 and y0 <= c["top"] < y1),
                   key=lambda c: c["x0"])
    cols = []
    for c in chars:
        if cols and c["x0"] - cols[-1][-1]["x0"] < 1.5:
            cols[-1].append(c)
        else:
            cols.append([c])
    return [int("".join(c["text"] for c in sorted(col, key=lambda c: -c["top"]))) for col in cols]


def load_marsi():
    prices, real, volumes = {s: {} for s in SPECIES}, {s: {} for s in SPECIES}, {}
    with pdfplumber.open(DATA / "marsi_2025.pdf") as pdf:
        text = {n: pdf.pages[n - 1].extract_text() for n in (16, 24, 30, 32, 41, 60, 64, 65)}
        # page 64: nominal and real price table 2000-2025, column order below
        order = ("bilberry", "lingonberry", "cloudberry", "chanterelle", "boletes", "milkcaps")
        for line in text[64].splitlines():
            p = line.split()
            if len(p) == 13 and re.fullmatch(r"20\d\d", p[0]):
                for i, s in enumerate(order):
                    prices[s][int(p[0])] = fi(p[1 + i])
                    real[s][int(p[0])] = fi(p[7 + i])
        # pages 18-20, 26: bar charts 1990-2025, tonnes
        full, lower, right_up, right_low = (130, 410, 0, 540), (130, 410, 290, 540), (510, 800, 0, 290), (510, 800, 290, 540)
        for s, page, box in (("bilberry", 18, full), ("lingonberry", 19, full), ("cloudberry", 20, full),
                             ("boletes", 26, lower), ("milkcaps", 26, right_up), ("chanterelle", 26, right_low)):
            v = bar_labels(pdf.pages[page - 1], box)
            check(f"36 annual bars for {s}", len(v) == 36, f"{len(v)}")
            volumes[s] = {y: q for y, q in zip(range(1990, 2026), v) if y >= 2000}
        total = bar_labels(pdf.pages[25], (130, 410, 0, 290))[10:]
    for s in SPECIES:
        check(f"26 annual prices for {s}", sorted(prices[s]) == YEARS)

    def national(page, names):
        rows = [l for l in text[page].splitlines() if l.startswith("KOKO MAA")]
        return {s: [fi(x) for x in row.split()[2:13]] for s, row in zip(names, rows)}

    late = range(2015, 2026)
    # independent tables in the same report
    p_check = {**national(30, BERRIES), **national(32, MUSHROOMS)}
    bad = [(s, y) for s in SPECIES for y, p in zip(late, p_check[s]) if abs(p - prices[s][y]) > 0.0051]
    # p. 30 prints cloudberry 2025 as 83,0, which is income in 1000 euros (p. 12), not a price
    check("prices 2015-2025 match pages 30 and 32", bad == [("cloudberry", 2025)], f"known misprint: {bad}")
    v_check = {**national(16, BERRIES), **national(24, MUSHROOMS)}
    bad = [(s, y) for s in SPECIES for y, q in zip(late, v_check[s]) if abs(q - volumes[s][y]) > 0.61]
    check("volumes 2015-2025 match pages 16 and 24", not bad, str(bad))
    # The total also counts other mushrooms, so the remainder must be >= 0 every year. In 2015 it is
    # funnel chanterelle 5.4 t plus false morel 12.1 t (p. 63).
    rest = {y: t - sum(volumes[s][y] for s in MUSHROOMS) for y, t in zip(YEARS, total)}
    check("three mushroom groups never exceed the all-mushroom chart, 2000-2025", min(rest.values()) >= 0,
          f"remainder {min(rest.values())} to {max(rest.values())} t")
    check("2015 remainder equals the other mushrooms listed on page 63", abs(rest[2015] - 17.5) <= 2, f"{rest[2015]} t")
    ratio = [prices[s][2025] / real[s][2025] for s in SPECIES]
    check("real prices are in 2025 euros", all(abs(x - 1) < 1e-9 for x in ratio))
    check("page 64 names the deflator", "Kotimarkkinoiden perushintaindeksi (ent.tukkuhintaindeksi); Tilastokeskus" in text[64])

    with pdfplumber.open(DATA / "marsi_2017_appendix.pdf") as pdf:
        old, grades17 = pdf.pages[13].extract_text(), pdf.pages[16].extract_text()
    row = re.search(r"^Mustikka ([\d ]+)$", old, re.M)[1].split()
    kg = [int("".join(row[i:i + 3])) for i in range(0, 27, 3)]
    check("bilberry volumes 2009-2015 match the 2017 appendix",
          all(abs(kg[i] / 1000 - volumes["bilberry"][2009 + i]) < 1 for i in range(7)))
    euros17 = fi(re.search(r"KOKO MAA Mustikka.* 3 617,1 ([\d ]+,\d) 1,82", grades17)[1])
    check("2017 appendix prints euros in its 2017 kg column", abs(kg[8] / 1000 - euros17) < 0.1,
          f"{kg[8]} equals 1000 x {euros17} euros, so the 2016-2017 columns are not used")

    # page 65: cleaned and uncleaned bilberries, national
    grade = {}
    for year, line in zip((2025, 2024), (l for l in text[65].splitlines() if l.startswith("KOKO MAA Mustikka"))):
        m = re.fullmatch(r"KOKO MAA Mustikka ([\d ]+,\d) (0,\d{3}) (\d \d{3}) (\d+,\d\d) (\d,\d\d) (\d \d{3}) (\d+,\d\d) (\d,\d\d)", line)
        t, eur, dirty, both = fi(m[1]), fi(m[2]), fi(m[3]), fi(m[6])
        grade[year] = {"cleaned_tonnes": t, "cleaned_eur_per_kg": r(eur * 1000 / t, 3), "uncleaned_eur_per_kg": fi(m[5]),
                       "all_eur_per_kg": fi(m[8]), "uncleaned_tonnes": dirty, "all_tonnes": both}
        check(f"cleaned and uncleaned tonnes add up {year}", abs(t + dirty - both) <= 1)
        check(f"grade table total {year}", grade[year]["all_eur_per_kg"] == prices["bilberry"][year])

    rows = [l.split() for l in text[41].splitlines() if l.startswith("Ulkomaiset poimijat") and len(l.split()) == 10]
    foreign = {k: dict(zip(range(2018, 2026), map(int, x[2:]))) for k, x in zip(("berries", "mushrooms"), rows)}
    check("foreign share of berries 87, 36, 75% in 2023-2025", [foreign["berries"][y] for y in (2023, 2024, 2025)] == [87, 36, 75])
    return prices, real, volumes, grade, foreign


def load_comext(name):
    d = json.loads((DATA / name).read_text())
    ids, size = d["id"], d["size"]
    cats = {k: sorted(d["dimension"][k]["category"]["index"], key=d["dimension"][k]["category"]["index"].get) for k in ids}
    out = {}
    for k, v in d["value"].items():
        i, c = int(k), {}
        for dim, n in zip(reversed(ids), reversed(size)):
            c[dim] = cats[dim][i % n]
            i //= n
        key = (c["reporter"], c["flow"], c["product"], c["partner"], c["time"])
        out.setdefault(key, {})[c["indicators"]] = v
    return {k: (v["VALUE_IN_EUROS"], v["QUANTITY_IN_100KG"] * 100) for k, v in out.items()
            if v.get("VALUE_IN_EUROS") and v.get("QUANTITY_IN_100KG")}, d["updated"]


def load_fx():
    out = {}
    for f in ("ecb_eursek_annual.csv", "ecb_eursek_monthly.csv"):
        with open(DATA / f, newline="") as fh:
            out.update({x["TIME_PERIOD"]: float(x["OBS_VALUE"]) for x in csv.DictReader(fh)})
    return out


# Class and the page wording that supports it. analyze.py stops if the wording is gone.
LISTINGS = [
    ("9893-blabar-klass1", "fresh_cultivated_import", ["Färska odlade blåbär", "Ursprungsland Marocko"], ""),
    ("15864-blabar-klass1", "fresh_cultivated_import", ["Ursprungsland Sydafrika"],
     "Cultivation is inferred from South African origin, the page does not state it"),
    ("9173-magnihill-blabar-frysta", "frozen_wild_swedish", ["vilda osötade blåbär som är plockade i de norrländska skogarna"], ""),
    ("13435-magnihill-blabar-frysta-eko-krav", "frozen_wild_swedish", ["vilda blåbär kommer från skogarna i norra Sverige"], "organic"),
    ("6588-garant-eko-blabar-eko-krav-fryst", "frozen_wild_swedish", ["blåbär plockade i svenska skogar"],
     "organic"),
    ("69936-finnerodja-vilda-blabar-eko-krav-fryst", "frozen_wild_swedish", ["Vilda Blåbär", "Ursprungsland Sverige"], "organic"),
    ("8915-eldorado-blabar-frysta", "frozen_wild_origin_unstated", ["Blåbär (vildplockade)", "Tillverkningsland Polen"], ""),
    ("5457-garant-blabar-frysta", "frozen_uncertain", ["Ingredienser Blåbär.", "Tillverkningsland Sverige"],
     "neither wild or cultivated nor berry origin is stated"),
    ("64825-eldorado-odlade-blabar-frysta", "frozen_cultivated", ["Odlade blåbär", "Tillverkningsland Polen"], ""),
    ("5578-garant-stora-blabar-odlade-frysta", "frozen_cultivated", ["Odlade blåbär", "Tillverkningsland Polen"], ""),
]


# Every other sitemap URL is excluded. These are the near misses, sorted from the URL slugs.
EXCLUDED = {"mixes with other fruit": ("8057", "9374", "9439"), "dried or freeze-dried blueberries": ("2387", "67575")}
EXCLUDED_REST = "blueberry only as an ingredient, flavour or scent (dairy, jam, drinks, cereal, baby food, sweets, tea, soap)"


# Two counts that no parser makes. The AI research agent read the visible text of the saved pages and the URL list below.
# They hold only for files with exactly these hashes. For any other snapshot they are reported as null.
AUDIT = {
    "lot_matched_pairs": 0, "fresh_wild_swedish_listings": 0,
    "by": "Inspected by the AI research agent directly from the saved product page text. Not yet independently re-audited by a human.",
    "sha256": {
        "data/mathem_9893-blabar-klass1.html": "65b191bd7730a6c4bcba03c9c7160e71234cfa73c21d8f204ede4c03d7f26512",
        "data/mathem_15864-blabar-klass1.html": "84dc6256c33880c0e934615122ee7d30d33c51c41e2fff3f987c148b1cb19422",
        "data/mathem_9173-magnihill-blabar-frysta.html": "e0c4e5cf8ebe93ace979509a9cbe324e232929da93b000a3e6ecd82851b4e163",
        "data/mathem_13435-magnihill-blabar-frysta-eko-krav.html": "4776f01e6175383dfb1083fab0033e0050a14afe5da1a72bf1222e59b91a78c4",
        "data/mathem_6588-garant-eko-blabar-eko-krav-fryst.html": "4225c900fe4daf6938986499addf6669a1f73b2a175c3fcbd8a226ba1d4ecfd4",
        "data/mathem_69936-finnerodja-vilda-blabar-eko-krav-fryst.html": "ea425c3660c4165c90a4c1ba5738428fad8438595e1f01bd2ef4480084207ab3",
        "data/mathem_8915-eldorado-blabar-frysta.html": "ddb992e2a8ab7589ab75258c38521fadb39fce499000306df0a9cdba828828cd",
        "data/mathem_5457-garant-blabar-frysta.html": "c47d437fbac204f5f7262bb45b4c43a7f124d183d38c1811c1bbfb011f000e3b",
        "data/mathem_64825-eldorado-odlade-blabar-frysta.html": "9e2e467619101284957fff5767404a1a3fbae05e5f9e0893e8b1e9e494bede3d",
        "data/mathem_5578-garant-stora-blabar-odlade-frysta.html": "cd7fd64a9e90fc51ae5965dd0a6930da46fe91e689ad678ffbf7a961962a8778",
        "data/mathem_sitemap_blabar_urls.txt": "8b84d47c3f72bca68095af853bddc833038c74310df46ab6dc14a87b99152fb7",
    }}


def audited_counts(manifest):
    now = {m["file"]: m["sha256"] for m in manifest if m["file"].startswith("data/mathem_")}
    same = now == AUDIT["sha256"]
    return {"audited": same, "audited_by": AUDIT["by"] if same else None,
            "lot_matched_pairs": AUDIT["lot_matched_pairs"] if same else None,
            "fresh_wild_swedish_listings": AUDIT["fresh_wild_swedish_listings"] if same else None,
            "files_differing_from_audit": sorted(f for f in now.keys() | AUDIT["sha256"].keys() if now.get(f) != AUDIT["sha256"].get(f)),
            "audited_page_sha256": AUDIT["sha256"]}


def screen_sitemap():
    """Selection record: which 'blabar' product URLs were kept and why the others were not.

    The agent sorted one exact URL list. For any other list the exclusions are null and the status is unreviewed.
    """
    raw = (DATA / "mathem_sitemap_blabar_urls.txt").read_bytes()
    reviewed = hashlib.sha256(raw).hexdigest() == AUDIT["sha256"]["data/mathem_sitemap_blabar_urls.txt"]
    skus = [u.split("/products/")[1].split("-")[0] for u in raw.decode().split()]
    kept, near = {x[0].split("-")[0] for x in LISTINGS}, {s for v in EXCLUDED.values() for s in v}
    check("sitemap entries are unique and cover every kept item", len(set(skus)) == len(skus) and kept <= set(skus))
    if reviewed:
        check("reviewed sitemap covers every near-miss item", near <= set(skus) and not kept & near)
    reasons = {k: len(v) for k, v in EXCLUDED.items()}
    reasons[EXCLUDED_REST] = len(skus) - len(kept) - len(near)
    return {"entries_screened": len(skus), "screen": "all Mathem sitemap product URLs with 'blabar' in the slug",
            "inclusion_rule": "a pack of plain whole blueberries or bilberries, fresh or frozen, with nothing else in it",
            "review_status": "reviewed" if reviewed else "unreviewed",
            "included": len(kept), "excluded": len(skus) - len(kept) if reviewed else None,
            "excluded_by_reason": reasons if reviewed else None,
            "basis": "Sorted by the AI research agent from the URL slugs. Pages of excluded items were not saved. The reasons were written down after the "
                     "selection. A product without 'blabar' in its URL would be missed." if reviewed else
                     "This URL list differs from the one the AI research agent sorted. The ten kept items are in it, and nobody has sorted the rest."}


def plain(raw):
    t = re.sub(r"<(script|style|svg).*?</\1>", "", raw, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", t)))


def extract_listings(manifest):
    """Read the ten shelf prices from the saved product pages."""
    meta = {m["file"]: m for m in manifest}
    rows, listed = [], (DATA / "mathem_sitemap_blabar_urls.txt").read_text().split()
    for slug, cls, wording, note in LISTINGS:
        f = f"data/mathem_{slug}.html"
        raw = (BASE / f).read_text(encoding="utf-8")
        page = plain(raw)
        ld = next(json.loads(x) for x in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', raw, re.S)
                  if '"Product"' in x)
        price = float(ld["offers"]["price"])
        grams = int(re.search(r"Storlek (\d+) gram", page)[1])
        was = re.search(r"Ursprungspriset var: ([\d,]+) kr", page.split("Lägg till i varukorgen")[0])
        regular = fi(was[1]) if was else price
        shown = fi(re.search(r"Styckpris: ([\d,]+) kr /kg", page)[1])
        check(f"in shop sitemap {slug}", any(u.endswith(f"/{slug}/") for u in listed))
        check(f"retail wording {slug}", all(w in page for w in wording))
        if slug.startswith("6588-"):
            check("6588 never says wild and its KRAV text says grown", "vild" not in page.lower() and "blåbären är odlade på ett uthålligt sätt" in page)
        check(f"retail unit price {slug}", abs(price / grams * 1000 - shown) < 0.01, f"{shown} SEK/kg")
        check(f"retail in stock {slug}", ld["offers"]["availability"].endswith("InStock"))
        kg = price / grams * 1000
        rows.append({"sku": slug.split("-")[0], "brand": ld.get("brand", "none stated"), "class": cls,
                     "note": ", ".join(x for x in (note, "on temporary discount" if was else "") if x),
                     "evidence_on_page": wording, "pack_g": grams, "price_sek": price, "regular_price_sek": regular,
                     "sek_per_kg_inc_vat": r(kg, 2), "sek_per_kg_ex_vat_6pct": r(kg / (1 + VAT), 2),
                     "sek_per_kg_ex_vat_12pct_counterfactual": r(kg / (1 + VAT_OLD), 2),
                     "regular_sek_per_kg_inc_vat": r(regular / grams * 1000, 2),
                     "url": meta[f]["url"], "http_status": meta[f]["http_status"],
                     "retrieved_utc": meta[f]["retrieved_utc"], "sha256": meta[f]["sha256"]})
    return rows


def extract_probes(manifest):
    """Look for a blueberry price in the visible text of the other shops' pages. Script contents are not searched."""
    out = []
    for m in manifest:
        if m["kind"] == "probe":
            page = plain((BASE / m["file"]).read_text(encoding="utf-8", errors="replace"))
            out.append({"shop": m["id"][6:], "url": m["url"], "http_status": m["http_status"], "sha256": m["sha256"],
                        "retrieved_utc": m["retrieved_utc"], "blueberry_named_in_visible_text": "blåbär" in page.lower(),
                        "price_matched_in_visible_text": bool(re.search(r"[Bb]låbär.{0,400}?\d+[,.:]\d\d ?(kr|SEK)", page))})
    return out


def table_digest(table):
    return hashlib.sha256(json.dumps(table, sort_keys=True).encode()).hexdigest()


def load_retail(manifest):
    """Shelf table from the saved pages, or from retail_snapshot.json when the pages are absent.

    With the pages present, an existing retail_snapshot.json must match them and is never overwritten.
    """
    path = BASE / "retail_snapshot.json"
    pages = [m for m in manifest if m["kind"] == "probe" or m["file"] in {f"data/mathem_{x[0]}.html" for x in LISTINGS}]
    raw = all((BASE / m["file"]).exists() for m in pages)
    if not raw and not path.exists():
        sys.exit("MISSING INPUT: neither the saved shop pages nor retail_snapshot.json is present.")
    fresh = {"listings": extract_listings(manifest), "shops_without_price_match": extract_probes(manifest)} if raw else None
    if raw and not path.exists():
        path.write_text(json.dumps({
            "about": "Shelf prices and shop checks taken from saved web pages by analyze.py. The pages themselves are not redistributed. "
                     "Each row carries the SHA-256 of its page.",
            "license": "CC-BY-4.0 for this table. The underlying product information remains under the retailers' terms.",
            "snapshot_date": snapshot_date(manifest),
            "checksum_rule": "SHA-256 of json.dumps(table, sort_keys=True) in Python. It detects accidental changes, not deliberate ones.",
            "table_sha256": table_digest(fresh), "table": fresh}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    saved = json.loads(path.read_text(encoding="utf-8"))
    table = saved["table"]
    check("retail_snapshot.json matches its recorded checksum", table_digest(table) == saved["table_sha256"])
    check("retail_snapshot.json has the manifest's snapshot date", saved["snapshot_date"] == snapshot_date(manifest))
    if raw:
        check("retail_snapshot.json equals a new extraction from the saved pages", table == fresh)
    else:
        SKIPPED.append("shop page wording, stock and shelf price checks were not run, the table in retail_snapshot.json was used")
    rows, probes = table["listings"], table["shops_without_price_match"]
    check("every retail row points to its page hash in the manifest",
          {x["sha256"] for x in rows + probes} == {m["sha256"] for m in pages} and len(rows + probes) == len(pages))
    check("retail rows are the ten listed items in their stated classes",
          [(x["sku"], x["class"], x["evidence_on_page"]) for x in rows] == [(x[0].split("-")[0], x[1], x[2]) for x in LISTINGS])
    check("retail unit prices follow from price and pack size",
          all(abs(x["price_sek"] / x["pack_g"] * 1000 - x["sek_per_kg_inc_vat"]) < 0.01 for x in rows))
    check("no price matched in the visible text of any probe page", not any(p["price_matched_in_visible_text"] for p in probes))
    return rows, probes, "saved pages" if raw else "retail_snapshot.json"


# ---------------------------------------------------------------- analysis 1
def analysis_1(protocol, manifest, retail, probes, prices, grade, fx, annual, monthly):
    by = {}
    for x in retail:
        by.setdefault(x["class"], []).append(x)
    med = {k: median(x["sek_per_kg_inc_vat"] for x in v) for k, v in by.items()}
    fresh, wild, cult = med["fresh_cultivated_import"], med["frozen_wild_swedish"], med["frozen_cultivated"]
    one = {x["sku"]: x for x in retail}
    kg = lambda s: one[s]["sek_per_kg_inc_vat"]
    pair_gaps = [w["sek_per_kg_inc_vat"] - c["sek_per_kg_inc_vat"] for w in by["frozen_wild_swedish"] for c in by["frozen_cultivated"]]
    shelf = {
        "class_medians_sek_per_kg_inc_vat": {k: r(v, 2) for k, v in med.items()},
        "raw_fresh_import_over_frozen_wild_swedish": r(fresh / wild, 3),
        "frozen_wild_swedish_median_sek_per_kg_ex_vat": r(wild / (1 + VAT), 2),
        "same_ratio_ex_vat": r((fresh / (1 + VAT)) / (wild / (1 + VAT)), 3),
        "step_fresh_to_frozen_fresh_import_over_frozen_cultivated": r(fresh / cult, 3),
        "step_frozen_wild_vs_cultivated_frozen_cultivated_over_frozen_wild_swedish": r(cult / wild, 3),
        "frozen_wild_swedish_over_frozen_cultivated": r(wild / cult, 3),
        "listing_pairs_frozen_wild_swedish_vs_frozen_cultivated": {
            "pairs": len(pair_gaps), "wild_swedish_dearer": sum(g > 0 for g in pair_gaps),
            "lowest_wild_swedish_sek_per_kg": min(x["sek_per_kg_inc_vat"] for x in by["frozen_wild_swedish"]),
            "highest_cultivated_sek_per_kg": max(x["sek_per_kg_inc_vat"] for x in by["frozen_cultivated"]),
            "outside_the_class": "Eldorado 8915 is wild-picked, but its page does not state where the berries grew, so it is in none of these pairs"},
        "steps_reading": "Descriptions of class medians, not causal effects. Fresh against frozen also changes origin, freight and pack size. "
                         "Wild Swedish against cultivated also changes origin, organic status, brand and pack size.",
        "equal_pack_size_frozen_wild_swedish_over_cultivated": {
            "500 g: Magnihill 9173 over Eldorado 64825": r(kg("9173") / kg("64825"), 3),
            "225 g: Garant Eko 6588 (organic, sale price) over Garant 5578": r(kg("6588") / kg("5578"), 3)},
        "item_6588_class_basis": "Classed as wild from 'plockade i svenska skogar' (picked in Swedish forests). The visible page text never says "
                                 "wild, and its KRAV text says the berries are 'odlade' (grown) sustainably.",
        "frozen_wild_swedish_over_frozen_cultivated_without_6588": r(
            median(x["sek_per_kg_inc_vat"] for x in by["frozen_wild_swedish"] if x["sku"] != "6588") / cult, 3),
        "organic_among_frozen_wild_swedish": sum("organic" in x["note"] for x in by["frozen_wild_swedish"]),
        "non_organic_wild_swedish_9173_over_frozen_cultivated": r(kg("9173") / cult, 3),
        "cheapest_wild_picked_8915_over_dearest_cultivated_5578": r(kg("8915") / kg("5578"), 3),
        "original_pair_9893_over_9173": r(kg("9893") / kg("9173"), 3),
        "within_brand_frozen_wild_over_cultivated": {
            "Eldorado 8915 (450 g, origin unstated) over 64825 (500 g)": r(kg("8915") / kg("64825"), 3),
            "Garant 6588 (225 g, organic, sale price) over 5578 (225 g)": r(kg("6588") / kg("5578"), 3),
            "Garant 6588 at regular price over 5578": r(one["6588"]["regular_sek_per_kg_inc_vat"] / kg("5578"), 3)},
    }
    check("equal-size pairs have equal pack sizes", one["9173"]["pack_g"] == one["64825"]["pack_g"] == 500
          and one["6588"]["pack_g"] == one["5578"]["pack_g"] == 225)
    check("shelf steps multiply to the raw ratio", abs((fresh / cult) * (cult / wild) - fresh / wild) < 1e-12)

    # Trade unit values for frozen Vaccinium myrtillus, CN8 08119050
    def window(rep, flow, partner, months):
        parts = [(monthly[k], fx[m]) for m in months if (k := (rep, flow, "08119050", partner, m)) in monthly]
        eur, q, sek = sum(v for (v, _), _ in parts), sum(q for (_, q), _ in parts), sum(v * x for (v, _), x in parts)
        return {"months_with_data": len(parts), "tonnes": r(q / 1000, 1), "eur_per_kg": r(eur / q, 3), "sek_per_kg": r(sek / q, 2)}

    last12 = [f"2025-{m:02d}" for m in range(10, 13)] + [f"2026-{m:02d}" for m in range(1, 10)]
    last3 = last12[-3:]
    border = {}
    for label, args in {"SE imports, world": ("SE", "1", "WORLD"), "SE imports, from FI": ("SE", "1", "FI"),
                        "SE exports, world": ("SE", "2", "WORLD"), "FI exports, world": ("FI", "2", "WORLD")}.items():
        border[label] = {"oct2025_sep2026": window(*args, last12), "jul_sep2026": window(*args, last3)}

    fx25 = fx["2025"]
    first_sale = {"finland_2025_all": prices["bilberry"][2025], "finland_2025_uncleaned": grade[2025]["uncleaned_eur_per_kg"],
                  "finland_2025_cleaned": grade[2025]["cleaned_eur_per_kg"], "finland_2024_all": prices["bilberry"][2024]}
    bench = {k: v * (fx["2024"] if "2024" in k else fx25) for k, v in first_sale.items()}
    for k, v in border.items():
        for w, x in v.items():
            bench[f"{k}, {w}"] = x["sek_per_kg"]

    wild_ex = sorted(x["sek_per_kg_inc_vat"] / (1 + VAT) for x in by["frozen_wild_swedish"])
    w_ex, w_ex12 = median(wild_ex), wild / (1 + VAT_OLD)
    ratios = {k: {"benchmark_sek_per_kg": r(b, 2), "median_ratio_ex_vat_6pct": r(w_ex / b, 2),
                  "lowest_listing_ratio": r(wild_ex[0] / b, 2), "highest_listing_ratio": r(wild_ex[-1] / b, 2),
                  "median_ratio_ex_vat_12pct_counterfactual": r(w_ex12 / b, 2),
                  "gap_sek_per_kg": r(w_ex - b, 2)} for k, b in bench.items()}
    floor = min(ratios, key=lambda k: ratios[k]["lowest_listing_ratio"])
    fs, fc = bench["finland_2025_all"], bench["finland_2025_cleaned"]
    cascade = [
        ("Fresh cultivated import, shelf price inc. VAT, over 2025 picker price", fresh / fs),
        ("Switch to frozen wild Swedish (processing, species, origin, freight, organic status, brand and pack size)", wild / fs),
        ("Remove 6% VAT", w_ex / fs),
        ("Use the picker price for cleaned berries", w_ex / fc),
        ("Use the Swedish import unit value, Oct 2025 to Sep 2026", w_ex / bench["SE imports, world, oct2025_sep2026"]),
        ("Use the Swedish export unit value, Oct 2025 to Sep 2026", w_ex / bench["SE exports, world, oct2025_sep2026"])]

    split = {"fresh_cultivated_import": r(fresh / fs, 2), "frozen_cultivated": r(cult / fs, 2), "frozen_wild_swedish": r(wild / fs, 2),
             "reading": "Class median inc. VAT over the 2025 picker price. The frozen cultivated median is below the fresh one, and the frozen "
                        "wild Swedish median is above the frozen cultivated one. This describes class medians and is not a causal split."}

    table = []
    for (rep, flow, prod, partner, y), (eur, q) in sorted(annual.items()):
        if int(y) >= 2015 and partner == "WORLD":
            tiny = q < 500   # rounds to 0 t, too little for a meaningful unit value
            table.append({"reporter": rep, "flow": {"1": "import", "2": "export"}[flow], "cn8": prod, "year": int(y),
                          "tonnes": r(q / 1000, 1), "eur_per_kg": None if tiny else r(eur / q, 3),
                          "sek_per_kg": None if tiny else r(eur / q * fx[y], 2)})
    mirror = []
    for y in range(2020, 2026):
        a, b = annual[("SE", "1", "08119050", "FI", str(y))], annual[("FI", "2", "08119050", "SE", str(y))]
        mirror.append({"year": y, "sweden_reports_tonnes": r(a[1] / 1000, 1), "sweden_reports_eur_per_kg": r(a[0] / a[1], 3),
                       "finland_reports_tonnes": r(b[1] / 1000, 1), "finland_reports_eur_per_kg": r(b[0] / b[1], 3)})
    aug = monthly[("FI", "2", "08119050", "SE", "2025-08")]
    a25 = annual[("FI", "2", "08119050", "WORLD", "2025")]
    anomaly = {"flow": "Finland-reported exports to Sweden, August 2025", "tonnes": r(aug[1] / 1000, 1), "eur_per_kg": r(aug[0] / aug[1], 3),
               "finland_exports_world_2025_eur_per_kg": r(a25[0] / a25[1], 3),
               "finland_exports_world_2025_eur_per_kg_without_it": r((a25[0] - aug[0]) / (a25[1] - aug[1]), 3),
               "handling": "Kept in the tables as published. The 2026 benchmark windows start after it."}
    check("August 2025 anomaly is far below the picker price", aug[0] / aug[1] < 0.5 * prices["bilberry"][2025])
    se25 = sum(v[0] for k, v in monthly.items() if k[:4] == ("SE", "1", "08119050", "WORLD") and k[4] < "2026")
    check("Swedish 2025 monthly import values add up to the annual value",
          abs(se25 / annual[("SE", "1", "08119050", "WORLD", "2025")][0] - 1) < 0.001)

    w, f = annual[("SE", "1", "08104030", "WORLD", "2025")], annual[("SE", "1", "08104030", "FI", "2025")]
    c = annual[("SE", "1", "08104050", "WORLD", "2025")]
    fresh_code = {"what": "Swedish 2025 imports under 08104030, fresh V. myrtillus", "from_finland_tonnes": r(f[1] / 1000, 1),
                  "from_finland_eur_per_kg": r(f[0] / f[1], 3), "from_elsewhere_tonnes": r((w[1] - f[1]) / 1000, 1),
                  "from_elsewhere_eur_per_kg": r((w[0] - f[0]) / (w[1] - f[1]), 3),
                  "cultivated_code_08104050_eur_per_kg": r(c[0] / c[1], 3)}
    n_wild = len(by["frozen_wild_swedish"])
    audit, date = audited_counts(manifest), snapshot_date(manifest)
    pairs = audit["lot_matched_pairs"]
    # Audited or not, four listings cannot make ten pairs
    check("bar cannot be met even in the best case", n_wild < MIN_PAIRS and (pairs is None or pairs < MIN_PAIRS))
    bar = {
        "bar": protocol["bar"],
        "required_matched_pairs": MIN_PAIRS,
        "lot_matched_pairs": pairs,
        "why_zero": "In the retrieved data and ten Mathem product pages read, no listing gives a harvest lot, harvest year or purchase "
                    "price. We found no public Swedish first-sale price series, and the retrieved Finnish survey stops at the 2025 harvest. "
                    "Other shops may display prices in a full browser."
                    if audit["audited"] else None,
        "frozen_wild_swedish_listings": n_wild, "frozen_wild_swedish_brands": len({x["brand"] for x in by["frozen_wild_swedish"]}),
        "shops_with_prices_retrieved": 1, "fresh_wild_swedish_listings": audit["fresh_wild_swedish_listings"],
        "basis_of_zero_counts": "lot_matched_pairs and fresh_wild_swedish_listings come from reading the saved page text, not from a parser. "
                                "They are tied to the page hashes in audit and are null for any other snapshot.",
        "audit": audit,
        "best_case_pairs_if_every_listing_counted": n_wild,
        "lower_confidence_bound": None, "documented_costs": None,
        "bar_met": False,
        "verdict": f"NULL: not testable with the retrieved data and ten Mathem product pages read on {date}" if audit["audited"] else
                   f"UNAUDITED: the shop pages of {date} differ from the audited ones, so matched lots were not counted. "
                   f"The bar still cannot be met, with {n_wild} Swedish wild listings for {MIN_PAIRS} pairs.",
    }
    return {"vat": {"applied": VAT, "why": "Swedish food VAT was cut from 12% to 6% for 2026-04-01 to 2027-12-31",
                    "counterfactual_shown": VAT_OLD},
            "listing_selection": screen_sitemap(), "retail_listings": retail, "shops_checked_without_price_match": probes,
            "shops_checked_method": "One plain HTTP request per page. Scripts, styles and tags are stripped and the visible text is searched for a "
                                    "blueberry price. A price loaded or stored by a script would be missed.",
            "shop_not_requested": "Willys: its robots.txt limits visits to 04:00-08:45 UTC, so fetch_data.py does not query it",
            "shelf_decomposition": shelf,
            "first_sale_eur_per_kg": first_sale, "border_08119050": border,
            "benchmark_ratios_not_matched_pairs": ratios,
            "lowest_ratio_of_any_listing_to_any_benchmark": {"benchmark": floor, "ratio": ratios[floor]["lowest_listing_ratio"]},
            "cascade": [{"step": s, "ratio": r(v, 2)} for s, v in cascade],
            "cascade_second_step_split": split,
            "trade_unit_values_world": table,
            "trade_unit_values_note": "Unit values are null for flows under 0.5 tonnes, which round to 0 t", "finland_sweden_mirror_08119050": mirror, "trade_anomaly": anomaly, "fresh_wild_code_check": fresh_code,
            "eur_sek": {"2024": r(fx["2024"]), "2025": r(fx25), "2026-09": r(fx["2026-09"]),
                        "use": "annual averages for yearly figures, monthly averages for each month from 2025-10 to 2026-09"}, "frozen_bar": bar}


# ---------------------------------------------------------------- analysis 2
def analysis_2(prices, real, volumes, foreign):
    logs = {s: {y: math.log(prices[s][y]) for y in YEARS} for s in SPECIES}

    def shift(group, t, base=2, src=logs):
        """Mean log price in (t, t+1) minus the mean over the `base` years before t."""
        return mean(mean(src[s][y] for y in (t, t + 1)) - mean(src[s][y] for y in range(t - base, t)) for s in group)

    def did(t, base=2, b=BERRIES, m=MUSHROOMS, src=logs):
        return shift(b, t, base, src) - shift(m, t, base, src)

    def rank(f, base=2, step=1):
        """One-sided rank of the 2024-25 window among all windows, largest first."""
        ts = [t for t in range(2024, 2000 + base - 1, -step)]
        vals = {t: f(t) for t in ts}
        k = sum(v >= vals[2024] - 1e-12 for v in vals.values())
        prior = {t: v for t, v in vals.items() if t != 2024}
        best = max(prior, key=prior.get)
        return {"windows": len(ts), "rank": k, "rank_p": r(k / len(ts)), "largest_earlier_window": f"{best}-{best + 1}",
                "largest_earlier_shift_pct": r(pct(prior[best]), 1)}

    pct = lambda x: 100 * (math.exp(x) - 1)
    obs = did(2024)
    main = {"berry_shift_pct": r(pct(shift(BERRIES, 2024)), 1), "mushroom_shift_pct": r(pct(shift(MUSHROOMS, 2024)), 1),
            "did_log": r(obs), "did_pct": r(pct(obs), 1),
            "species_shift_pct": {s: r(pct(shift((s,), 2024)), 1) for s in SPECIES}}
    reals = {s: {y: math.log(real[s][y]) for y in YEARS} for s in SPECIES}
    main["berry_shift_real_pct"] = r(pct(shift(BERRIES, 2024, src=reals)), 1)
    main["did_real_pct"] = r(pct(did(2024, src=reals)), 1)
    check("a common deflator leaves the berry-mushroom contrast unchanged", abs(did(2024, src=reals) - obs) < 0.01)

    # MarSi deflates with one index for all species, so nominal over real gives that index (2025 = 100)
    index = {y: 100 * sum(prices[s][y] for s in SPECIES) / sum(real[s][y] for s in SPECIES) for y in YEARS}
    change = mean(math.log(index[y]) for y in (2024, 2025)) - mean(math.log(index[y]) for y in (2022, 2023))
    main["deflator"] = {
        "name": "Kotimarkkinoiden perushintaindeksi (formerly tukkuhintaindeksi), Statistics Finland: basic price index for domestic supply, "
                "formerly the wholesale price index", "source": "MarSi 2025, p. 64",
        "implied_index_2025_100": {y: r(index[y], 1) for y in range(2019, 2026)}, "change_2024_25_vs_2022_23_pct": r(pct(change), 1)}
    check("the fall in the deflator explains the real berry rise",
          abs(shift(BERRIES, 2024) - change - shift(BERRIES, 2024, src=reals)) < 0.01)

    rolling = {
        "berries_only": rank(lambda t: shift(BERRIES, t)),
        "berries_minus_mushrooms": rank(did),
        "berries_minus_mushrooms_two_sided": None,
        "non_overlapping_outcome_periods": {**rank(did, step=2), "note": "Outcome years do not overlap, but the baseline of each "
                                            "window is the outcome period of the one before it"},
        "separate_four_year_blocks": {**rank(did, step=4), "note": "No year is used twice, baseline or outcome"},
        "sidedness": "rank_p is one-sided (largest first) everywhere except berries_minus_mushrooms_two_sided",
        "series": [{"window": f"{t}-{t + 1}", "berries_pct": r(pct(shift(BERRIES, t)), 1),
                    "mushrooms_pct": r(pct(shift(MUSHROOMS, t)), 1), "did_pct": r(pct(did(t)), 1)} for t in range(2002, 2025)]}
    absval = [abs(did(t)) for t in range(2002, 2025)]
    k = sum(v >= abs(obs) - 1e-12 for v in absval)
    rolling["berries_minus_mushrooms_two_sided"] = {"rank": k, "windows": len(absval), "rank_p": r(k / len(absval))}

    base = {f"{n} years": {"did_pct": r(pct(did(2024, n)), 1), "berry_shift_pct": r(pct(shift(BERRIES, 2024, n)), 1),
                           **rank(lambda t: did(t, n), base=n)} for n in BASELINES}
    loso = {f"{n} years": {} for n in BASELINES}
    for n, s in itertools.product(BASELINES, SPECIES):
        b, m = tuple(x for x in BERRIES if x != s), tuple(x for x in MUSHROOMS if x != s)
        loso[f"{n} years"][f"without {s}"] = {"did_pct": r(pct(did(2024, n, b, m)), 1), **rank(lambda t: did(t, n, b, m), base=n)}

    # Null controls, each run against all three baselines
    rng = random.Random(SEED)
    gap = {y: mean(logs[s][y] for s in BERRIES) - mean(logs[s][y] for s in MUSHROOMS) for y in YEARS}
    d = [gap[y] - gap[y - 1] for y in range(2001, 2024)]   # changes before the 2024 window
    d = [x - mean(d) for x in d]

    def controls(n):
        seen = did(2024, n)
        stat = lambda g: (g[-1] + g[-2]) / 2 - sum(g[-2 - n:-2]) / n
        check(f"gap series reproduces the contrast, {n}-year baseline", abs(stat(list(gap.values())) - seen) < 1e-12)
        combos = [did(2024, n, c, tuple(s for s in SPECIES if s not in c)) for c in itertools.combinations(SPECIES, 3)]
        top = sum(v >= seen - 1e-12 for v in combos)
        hits, vals = 0, list(gap.values())
        for _ in range(DRAWS):
            rng.shuffle(vals)
            hits += stat(vals) >= seen - 1e-12
        out = {"species_label_permutation": {"assignments": len(combos), "at_least_as_large": top, "p": r(top / len(combos))},
               "year_shuffle_p": r((hits + 1) / (DRAWS + 1)), "bootstrap_of_annual_gap_changes_p": {}}
        for block in (1, 2):   # with two baseline years, length 3 would only replay the rolling windows
            hits = 0
            for _ in range(DRAWS):
                steps = []
                while len(steps) < n + 1:
                    i = rng.randrange(len(d))
                    steps += [d[(i + j) % len(d)] for j in range(block)]
                hits += stat(list(itertools.accumulate(steps[:n + 1], initial=0))) >= seen - 1e-12
            out["bootstrap_of_annual_gap_changes_p"][f"block_{block}"] = r((hits + 1) / (DRAWS + 1), 5)
        # Injection control: how often would a true berry-only jump rank first of all windows?
        # Update the underlying gap series for the two injected years (t, t+1) so overlapping windows update consistently.
        ts = list(range(2000 + n, 2024))
        def did_gap(g, t):
            return (g[t] + g[t + 1]) / 2 - sum(g[t - k] for k in range(1, n + 1)) / n
        out["injected_jump_share_ranked_first"] = {}
        for p in (0, 25, 50, 75, 100):
            delta = math.log(1 + p / 100)
            wins = 0
            for t in ts:
                g_inj = {y: gap[y] + (delta if y in (t, t + 1) else 0.0) for y in YEARS}
                if did_gap(g_inj, t) > max(did_gap(g_inj, u) for u in ts if u != t):
                    wins += 1
            out["injected_jump_share_ranked_first"][f"+{p}%"] = r(wins / len(ts), 2)
        return out

    null = {f"{n} years": controls(n) for n in BASELINES}
    vol = {s: volumes[s] for s in SPECIES}
    change = {s: r(100 * (mean(vol[s][y] for y in (2024, 2025)) / mean(vol[s][y] for y in (2022, 2023)) - 1), 1) for s in SPECIES}
    return {"status": "Specified post hoc after an earlier pilot inspected the MarSi series. Not part of the test in PROTOCOL.json.",
            "main_2024_25_vs_2022_23": main, "rolling_windows": rolling, "leave_one_species_out": loso, "baseline_length": base,
            "null_controls_by_baseline": {
                **null, "draws": DRAWS, "seed": SEED,
                "sidedness": "All p values here are one-sided: the share of draws at least as large as the observed contrast.",
                "bootstrap_input": "Yearly changes in the berry-mushroom log gap, 2001 to 2023, with their mean removed",
                "reading": "The 2-year baseline flatters the jump, because 2022 and 2023 were cheap years for berries. The label test cannot "
                           "go below 1/20, and species are not exchangeable: the three berries share buyers, pickers and shocks, so it is in "
                           "effect one berry group against one mushroom group and weak descriptive evidence. The shuffle and bootstrap treat years or short blocks as independent and rest on 26 yearly "
                           "values and 23 yearly changes, so their p values are optimistic."},
            "volume_change_pct_2024_25_vs_2022_23": change,
            "confounding": {
                "foreign_picker_share_pct": foreign,
                "visa_suspension": "Finland stopped receiving Thai berry pickers' Schengen visa applications before the 2024 season (MarSi 2024, p. 43)",
                "employment_rule": "Gathering natural products, including wild berries, came under the Seasonal Workers Act on 2025-02-17 (MarSi 2025, p. 40)",
                "inspections": "FCCA inspections took place in September 2023, one season before the 2024 price jump (FCCA release, 2026-05-27)",
                "timing": "The inspections and the visa suspension came before the 2024 season. The employment rule was not yet in force during "
                          "the 2024 harvest season; anticipation effects cannot be assessed with these data.",
                "alleged_cartel_period": "2013-2023, so the 2, 5 and 10 year baselines all fall inside it",
                "causal_claim": "none"}}


def verify_records(manifest):
    page = DATA / "kkv_fi_release_2026-05-27.html"
    if page.exists():
        fcca = plain(page.read_text(encoding="utf-8"))
        check("FCCA release dates the inspections to September 2023",
              "carried out inspections at the companies’ premises in September 2023" in fcca)
        check("FCCA release: date, amount, period and pending Market Court decision",
              all(x in fcca for x in ("27.5.2026", "9 429 159 euros", "2013–2023", "The Market Court will decide")))
    page = DATA / "regeringen_food_vat.html"
    if page.exists():
        check("Swedish food VAT is 6% from 2026-04-01 to 2027-12-31",
              "från 12 till 6 procent från och med den 1 april 2026 till och med den 31 december 2027"
              in plain(page.read_text(encoding="utf-8")))
    with pdfplumber.open(DATA / "marsi_2024.pdf") as pdf:
        t = " ".join(pdf.pages[42].extract_text().split())
    check("MarSi 2024 p. 43 records the visa suspension", "vastaanoton Thaimaassa" in t)
    with pdfplumber.open(DATA / "marsi_2025.pdf") as pdf:
        t = " ".join(pdf.pages[39].extract_text().split())
    check("MarSi 2025 p. 40 records the seasonal work rule", "17.2.2025" in t)
    path = DATA / "konkurrensverket_586_2023.pdf"
    if path.exists():
        with pdfplumber.open(path) as pdf:
            t = re.sub(r"\(cid:\d+\)", "", " ".join(p.extract_text() for p in pdf.pages))
        t = " ".join(t.split())
        check("Konkurrensverket 586/2023: closed, no position on legality",
              all(x in t for x in ("2025-03-14 Dnr 586/2023", "Ärendet avslutas", "ställningstagande till om förfarandet är i överensstämmelse")))
    url = {m["id"]: m["url"] for m in manifest}
    return {"sweden": {"case": "Konkurrensverket 586/2023", "date": "2025-03-14", "url": url.get("kkv_se_586_2023"),
                       "outcome": "Closed. The authority stated that closing is not a position on whether the conduct complied with the rules."},
            "finland": {"case": "FCCA proposal to the Market Court", "date": "2026-05-27", "url": url["kkv_fi_release"],
                        "proposed_penalties_eur": 9429159, "alleged_period": "2013-2023",
                        "outcome": "Pending on the retrieved page. No final judgment was found."}}


def main():
    global BASE, DATA
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", type=Path, default=ROOT, metavar="DIR",
                    help="folder holding data/, for example one made by fetch_data.py --refresh")
    ap.add_argument("--output", type=Path, metavar="FILE", help="where to write the results")
    args = ap.parse_args()
    BASE = args.snapshot.resolve()
    DATA = BASE / "data"

    protocol = load_protocol()
    manifest, n = load_manifest()
    prices, real, volumes, grade, foreign = load_marsi()
    fx = load_fx()
    annual, updated = {}, None
    for rep, f in itertools.product(("SE", "FI"), ("imports", "exports")):
        part, updated = load_comext(f"comext_annual_{rep}_{f}.json")
        annual.update(part)
    monthly, _ = load_comext("comext_monthly_08119050.json")
    retail, probes, source = load_retail(manifest)
    results = {
        "study": "Nordic wild bilberry price audit", "snapshot_date": snapshot_date(manifest), "comext_updated": updated,
        "analysis_1_retail_vs_first_sale": analysis_1(protocol, manifest, retail, probes, prices, grade, fx, annual, monthly),
        "analysis_2_berries_vs_mushrooms": analysis_2(prices, real, volumes, foreign),
        "marsi_series": {"unit_price": "nominal EUR/kg paid to pickers, no VAT, no buyer commission", "unit_volume": "tonnes",
                         "years": YEARS, "price": {s: [prices[s][y] for y in YEARS] for s in SPECIES},
                         "volume": {s: [volumes[s][y] for y in YEARS] for s in SPECIES}, "bilberry_grades": grade,
                         "uncleaned_share_2025": r(grade[2025]["uncleaned_tonnes"] / grade[2025]["all_tonnes"]),
                         "uncleaned_share_2025_basis": "Bilberries, uncleaned tonnes over all tonnes sold, MarSi 2025 p. 65"},
        "competition_records": verify_records(manifest),
        "sources": manifest,
        "run": {"shelf_prices_read_from": source, "files_verified": n, "checks_skipped": SKIPPED, "checks": CHECKS}}

    complete = not any(m["file"].endswith(".html") and not (BASE / m["file"]).exists() for m in manifest)
    out = args.output or BASE / ("results.json" if complete or BASE != ROOT else "results_offline.json")
    out.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{n} files verified, {len(CHECKS)} checks passed, {len(SKIPPED)} skipped, shelf prices from {source}, {out} written")

    archived = ROOT / "results.json"
    if BASE == ROOT and out.resolve() != archived and archived.exists():
        old, new = json.loads(archived.read_text(encoding="utf-8")), json.loads(json.dumps(results))
        differ = [k for k in new if k != "run" and new[k] != old.get(k)]
        print(f"DIFFERS from results.json in: {', '.join(differ)}" if differ else "Every result equals the archived results.json")


if __name__ == "__main__":
    main()
