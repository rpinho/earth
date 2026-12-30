"""Download EMIT L2B CH4 plume-complex metadata (EMITL2BCH4PLM v002) for a lon/lat box.

Usage: python -I src/fetch_emit.py OUTDIR [west south east north]
Writes OUTDIR/granules.json (CMR listing) and OUTDIR/meta/<granule>.json, then
OUTDIR/../plumes_emit.csv is built by build_plume_table.py.
The Earthdata token is read from ~/.config/earthdata/token and never printed.
"""
import json
import os
import sys
import time
import urllib.request

CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"


def cmr_list(bbox, short_name="EMITL2BCH4PLM"):
    """All granules in bbox, via umm_json + CMR-Search-After paging.
    Returns [{"title": GranuleUR, "links": [{"href": url}, ...]}]."""
    out, after = [], None
    while True:
        url = (f"https://cmr.earthdata.nasa.gov/search/granules.umm_json?short_name={short_name}"
               f"&bounding_box={','.join(str(int(x)) if float(x).is_integer() else str(x) for x in bbox)}&page_size=200")
        req = urllib.request.Request(url, headers={"CMR-Search-After": after} if after else {})
        with urllib.request.urlopen(req, timeout=120) as r:
            after = r.headers.get("CMR-Search-After")
            items = json.load(r)["items"]
        for it in items:
            u = it["umm"]
            out.append({"title": u["GranuleUR"], "links": [{"href": x["URL"]} for x in u.get("RelatedUrls", [])]})
        if len(items) < 200 or not after:
            return out


def meta_url(entry):
    for l in entry["links"]:
        h = l.get("href", "")
        if h.startswith("https://") and "CH4PLMMETA" in h and h.endswith(".json"):
            return h
    return None


def main():
    outdir = sys.argv[1]
    bbox = [float(x) for x in sys.argv[2:6]] if len(sys.argv) > 5 else [-125, 24, -66, 50]
    tok = open(os.path.expanduser("~/.config/earthdata/token")).read().strip()
    os.makedirs(os.path.join(outdir, "meta"), exist_ok=True)
    ents = cmr_list(bbox)
    json.dump(ents, open(os.path.join(outdir, "granules.json"), "w"))
    print("granules", len(ents))
    def one(e):
        u = meta_url(e)
        if u is None:
            return "nolink " + e["title"]
        fn = os.path.join(outdir, "meta", e["title"] + ".json")
        if os.path.exists(fn) and os.path.getsize(fn) > 0:
            return "have"
        req = urllib.request.Request(u, headers={"Authorization": "Bearer " + tok})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                json.loads(data)
                open(fn + ".part", "wb").write(data)
                os.replace(fn + ".part", fn)
                return "new"
            except Exception as ex:  # retry; never print the token
                time.sleep(2 * (attempt + 1))
        return "FAIL " + e["title"]

    from concurrent.futures import ThreadPoolExecutor
    from collections import Counter
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(one, ents))
    c = Counter(r.split()[0] for r in res)
    print(dict(c))
    for r in res:
        if r.startswith(("FAIL", "nolink")):
            print(r)
    n_new = c.get("new", 0)
    print("downloaded", n_new)


if __name__ == "__main__":
    main()
