import os, json, requests

OUT = "./raw_sources/land"
os.makedirs(OUT, exist_ok=True)

# 1. Query USGS TNM for Devil's Millhopper (Alachua County: 29.7073, -82.3941)
urls = {}
for name, bbox in [
    ("alachua_millhopper", "-82.41,29.70,-82.38,29.72"),
    ("pasco_hernando", "-82.60,28.42,-82.50,28.50"),
]:
    for attempt in range(3):
        try:
            r = requests.get("https://tnmaccess.nationalmap.gov/api/v1/products", params={
                "datasets": "Digital Elevation Model (DEM) 1 meter",
                "bbox": bbox,
                "prodFormats": "GeoTIFF",
                "max": 10
            }, timeout=45)
            if r.status_code == 200:
                items = r.json().get("items", [])
                print(f"{name}: {len(items)} items")
                for it in items:
                    print(" ", it.get("title"), it.get("sizeInBytes"), it.get("downloadURL"))
                if items:
                    urls[name] = items
                    break
            else:
                print(f"{name} attempt {attempt+1}: HTTP {r.status_code}")
        except Exception as e:
            print(f"{name} attempt {attempt+1}: {e}")

with open(os.path.join(OUT, "tnm_catalog.json"), "w") as f:
    json.dump(urls, f, indent=2)

# Pick best 1m tile for Devil's Millhopper and 1m tile for Pasco/Hernando
to_download = []
if "alachua_millhopper" in urls:
    # Prefer FL_Peninsular or newest project
    items = sorted(urls["alachua_millhopper"], key=lambda x: x.get("publicationDate", ""), reverse=True)
    to_download.append(("millhopper_1m.tif", items[0]["downloadURL"], items[0]))

if "pasco_hernando" in urls:
    # Prefer FL_2018PascoCounty_C22 or smallest/newest covering x34y315
    items = [x for x in urls["pasco_hernando"] if "x34y315" in x.get("title", "")]
    if not items:
        items = urls["pasco_hernando"]
    items = sorted(items, key=lambda x: x.get("sizeInBytes", 9e12))
    to_download.append(("pasco_1m.tif", items[0]["downloadURL"], items[0]))

meta = {}
for fname, url, info in to_download:
    dst = os.path.join(OUT, fname)
    meta[fname] = {"url": url, "title": info.get("title"), "sizeInBytes": info.get("sizeInBytes"), "publicationDate": info.get("publicationDate")}
    if os.path.exists(dst) and os.path.getsize(dst) > 10_000_000:
        print(f"Already downloaded {fname} ({os.path.getsize(dst)} bytes)")
        continue
    print(f"Downloading {fname} from {url} ...")
    with requests.get(url, stream=True, timeout=180) as resp:
        resp.raise_for_status()
        total = 0
        with open(dst, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024*1024):
                if chunk:
                    f.write(chunk)
                    total += len(chunk)
    print(f"Downloaded {fname}: {total/1e6:.1f} MB")

with open(os.path.join(OUT, "downloaded_meta.json"), "w") as f:
    json.dump(meta, f, indent=2)
