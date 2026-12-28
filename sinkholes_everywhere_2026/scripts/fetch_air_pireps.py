import os, csv, io, json, re, socket, sys, time, requests
import urllib3.util.connection
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET
csv.field_size_limit(min(sys.maxsize, 10_000_000))

OUT = "./raw_sources/air"
CACHE = os.path.join(OUT, "months_v2")
os.makedirs(CACHE, exist_ok=True)

out_csv = os.path.join(OUT, "pireps_sev_extrm_2024_2026_v2.csv")
stats_json = os.path.join(OUT, "pirep_fetch_stats_v2.json")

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

sev_pat = re.compile(r"\b(SEV|SEVR|SEVERE|EXTM|EXTRM|EXTREME)\b", re.I)
rec_start_pat = re.compile(r"^20\d{10},[TF],")
FIELDNAMES = ["VALID", "URGENT", "AIRCRAFT", "REPORT", "ICING", "TURBULENCE", "ATRCC", "PRODUCT_ID", "FL", "LAT", "LON"]

def parse_physical_lines(text):
    m_total = 0; m_malformed = 0; m_tb = 0; rows_out = []
    for raw_line in text.splitlines():
        if not rec_start_pat.match(raw_line):
            continue
        try:
            cols = next(csv.reader([raw_line]))
        except csv.Error:
            try:
                cols = next(csv.reader([raw_line.replace('"', '')]))
            except csv.Error:
                m_malformed += 1
                continue
        if len(cols) != 11:
            if '"' in raw_line:
                cols2 = next(csv.reader([raw_line.replace('"', '')]))
                if len(cols2) == 11:
                    cols = cols2
                else:
                    m_malformed += 1
                    continue
            else:
                m_malformed += 1
                continue
        m_total += 1
        row = dict(zip(FIELDNAMES, cols))
        tb = (row["TURBULENCE"] or "").strip()
        rep = (row["REPORT"] or "").strip()
        has_tb = (tb != "" and tb.lower() != "none") or ("/TB " in rep)
        if has_tb:
            m_tb += 1
            tb_seg = rep.split("/TB ", 1)[1].split("/")[0] if "/TB " in rep else ""
            if sev_pat.search(tb) or sev_pat.search(tb_seg):
                rows_out.append(row)
    return m_total, m_malformed, m_tb, rows_out

def fetch_slice(sts, ets):
    url = "https://mesonet.agron.iastate.edu/cgi-bin/request/gis/pireps.py"
    for attempt in range(1, 6):
        try:
            r = requests.get(url, params={"sts": sts, "ets": ets, "fmt": "csv"}, timeout=90)
            if r.status_code == 200 and len(r.content) > 100 and r.text.startswith("VALID,"):
                return r.text
        except Exception:
            pass
        time.sleep(2.5 * attempt)
    return None

def fetch_month(s, e):
    tag = s.strftime("%Y-%m")
    c_json = os.path.join(CACHE, f"{tag}.json")
    c_csv = os.path.join(CACHE, f"{tag}.csv")
    if os.path.exists(c_json) and os.path.exists(c_csv):
        with open(c_json) as f: st = json.load(f)
        with open(c_csv) as f: rows = list(csv.DictReader(f))
        return tag, st, rows

    # 2 half-month slices
    mid = (s + (e - s) / 2).replace(hour=0, minute=0, second=0, microsecond=0)
    slices = [(s, mid), (mid, e)] if (mid > s and mid < e) else [(s, e)]
    m_total = 0; m_malformed = 0; m_tb = 0; rows_out = []
    for a, b in slices:
        txt = fetch_slice(a.strftime("%Y-%m-%dT%H:%MZ"), b.strftime("%Y-%m-%dT%H:%MZ"))
        if txt is None:
            return tag, {"month": tag, "status": "FAILED"}, []
        t, mal, tb, rws = parse_physical_lines(txt)
        m_total += t; m_malformed += mal; m_tb += tb; rows_out.extend(rws)
    st = {"month": tag, "status": "OK", "total": m_total, "malformed_quarantined": m_malformed, "turb": m_tb, "sev_extrm": len(rows_out)}
    with open(c_json, "w") as f: json.dump(st, f)
    with open(c_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        w.writeheader()
        for r in rows_out: w.writerow(r)
    print(f"{tag}: total={m_total}, mal={m_malformed}, turb={m_tb}, sev_extrm={len(rows_out)}", flush=True)
    return tag, st, rows_out

results_by_tag = {}
with ThreadPoolExecutor(max_workers=3) as ex:
    futs = {ex.submit(fetch_month, s, e): s.strftime("%Y-%m") for s, e in months}
    for fut in as_completed(futs):
        tag, st, rows = fut.result()
        results_by_tag[tag] = (st, rows)

# Retry any failed months sequentially
for s, e in months:
    tag = s.strftime("%Y-%m")
    if results_by_tag[tag][0].get("status") != "OK":
        print(f"Retrying {tag} sequentially...", flush=True)
        _, st, rows = fetch_month(s, e)
        results_by_tag[tag] = (st, rows)

failed = [t for t, (st, _) in results_by_tag.items() if st.get("status") != "OK"]
if failed:
    raise RuntimeError(f"Failed months: {failed}")

monthly_stats = []
total_rows = 0; total_mal = 0; total_tb = 0; total_sev_extrm = 0
with open(out_csv, "w", newline="") as fout:
    writer = csv.DictWriter(fout, fieldnames=FIELDNAMES, extrasaction="ignore")
    writer.writeheader()
    for tag in sorted(results_by_tag.keys()):
        st, rows = results_by_tag[tag]
        monthly_stats.append(st)
        total_rows += st["total"]
        total_mal += st["malformed_quarantined"]
        total_tb += st["turb"]
        total_sev_extrm += st["sev_extrm"]
        for row in rows:
            writer.writerow(row)

with open(stats_json, "w") as f:
    json.dump({
        "source": "Iowa Environmental Mesonet (IEM) FAA PIREP Archive",
        "url": "https://mesonet.agron.iastate.edu/cgi-bin/request/gis/pireps.py",
        "range": "2024-01-01T00:00Z to 2026-12-27T00:00Z",
        "months_expected": len(months),
        "months_ok": len(monthly_stats),
        "months_failed": 0,
        "parser_note": "Physical-line timestamp-anchored parser with 11-column validation prevents unclosed quotes from swallowing subsequent PIREPs.",
        "total_valid_pireps": total_rows,
        "total_malformed_quarantined": total_mal,
        "total_turb_field_mentions": total_tb,
        "raw_sev_extrm_rows": total_sev_extrm,
        "monthly": monthly_stats
    }, f, indent=2)
print(f"DONE (36/36 OK): total={total_rows}, malformed={total_mal}, turb={total_tb}, sev_extrm={total_sev_extrm}")
