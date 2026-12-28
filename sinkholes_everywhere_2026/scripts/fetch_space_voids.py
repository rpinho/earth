import os, json, requests

OUT = "./raw_sources/space"
os.makedirs(OUT, exist_ok=True)

# 1. Barnard 68: Query ESA Gaia DR3 TAP directly for all stars within 0.15 deg (9 arcmin) of Barnard 68
# Barnard 68 center (J2000): RA = 17h 22m 38.2s = 260.6592 deg, Dec = -23d 49m 34s = -23.8261 deg
print("=== 1. ESA Gaia DR3 TAP: Barnard 68 (0.15 deg radius) ===")
gaia_url = "https://gea.esac.esa.int/tap-server/tap/sync"
adql = """
SELECT source_id, ra, dec, phot_g_mean_mag, bp_rp, parallax
FROM gaiadr3.gaia_source
WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', 260.6592, -23.8261, 0.15))
  AND phot_g_mean_mag IS NOT NULL
"""
r = requests.post(gaia_url, data={
    "REQUEST": "doQuery",
    "LANG": "ADQL",
    "FORMAT": "csv",
    "QUERY": adql
}, timeout=60)
print("Gaia status:", r.status_code, "bytes:", len(r.content))
if r.status_code == 200 and len(r.content) > 500:
    dst = os.path.join(OUT, "barnard68_gaia_dr3.csv")
    with open(dst, "wb") as f:
        f.write(r.content)
    lines = r.text.splitlines()
    print(f"Saved {len(lines)-1} Gaia DR3 stars around Barnard 68 -> {dst}")

# 2. SDSS Cosmic Void Catalogs via VizieR CfA mirror (Harvard)
print("\n=== 2. VizieR CfA Mirror: SDSS Cosmic Void Catalogs ===")
# Pan et al. 2012 (MNRAS 421, 926): J/MNRAS/421/926/table2 (SDSS DR7 Voids, 1054 voids)
# Sutter et al. 2012 (ApJ 761, 44): J/ApJ/761/44/table2 (SDSS DR7 Voids)
# Mao et al. 2017 (ApJ 835, 161): J/ApJ/835/161/table3 (BOSS DR12 Voids)
catalogs = [
    ("pan2012_sdss_dr7_voids.tsv", "J/MNRAS/421/926/table2"),
    ("sutter2012_sdss_dr7_voids.tsv", "J/ApJ/761/44/table2"),
    ("mao2017_boss_dr12_voids.tsv", "J/ApJ/835/161/table3"),
]
for fname, cat in catalogs:
    for host in ["https://vizier.cfa.harvard.edu", "https://vizier.cds.unistra.fr"]:
        try:
            url = f"{host}/viz-bin/asu-tsv"
            resp = requests.get(url, params={"-source": cat, "-out.max": "unlimited"}, timeout=45)
            print(f"{cat} via {host}: HTTP {resp.status_code}, bytes={len(resp.content)}")
            if resp.status_code == 200 and len(resp.content) > 1000:
                dst = os.path.join(OUT, fname)
                with open(dst, "wb") as f:
                    f.write(resp.content)
                # Print first non-comment lines
                data_lines = [l for l in resp.text.splitlines() if l.strip() and not l.startswith("#")]
                print(f"  Saved {dst} ({len(data_lines)} lines). Head:")
                for l in data_lines[:5]:
                    print("   ", l[:120])
                break
        except Exception as e:
            print(f"{cat} via {host}: err {e}")
