#!/usr/bin/env python3
"""Run 3 parallel native claude-opus-5-6 scouts to propose real-world satellite change candidates."""
import concurrent.futures
import json
import pathlib
import subprocess
import sys
import time

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SCOUTS = {
    "scout_mining": """You are a remote-sensing geologist and open-science satellite scout.
Propose 8 specific, real-world, NON-POLITICAL candidate locations (exact lat, lon in decimal degrees) where dramatic artisanal or industrial mining boomtowns, forest-to-pit scars, or desert gold-rush settlements erupted between 2017 and 2026, prioritizing lesser-known / under-documented sites (little or no Wikipedia coverage, minimal OSM mapping) that are clearly visible at 10m Sentinel-2 resolution (at least 1 to 20 km^2 of visible change).

Examples of regions to consider (pick your best 8 specific coordinates where you are confident of the exact lat/lon of the active mine/scar):
- Amazon / Guyana Shield (e.g., Creporizão / Rio Crepori / Tapajós / Rio Jamanxim / Yanomami Uraricoera / Suriname Marowijne / Guyana Puruni / Peru La Pampa Madre de Dios / Venezuela Yapacana or Las Claritas)
- Sahara / Sahel artisanal gold rushes (e.g., Tchibarakaten Niger, Kouri Bougoudi Chad, Djado Niger, Wadi Halfa / northern Sudan - avoid active war zones, Mauritania Tasiast / Gleibat El Foula, Mali Kangaba / Yanfolila, Guinea Siguiri)
- Sulawesi / Halmahera Indonesia nickel laterite strip mines (e.g., Weda Bay Halmahera, Morowali / Bahodopi, Obi Island / Kawasi)
- DRC / Zambia / Zimbabwe remote mining scars (avoid conflict zones)

Return ONLY a valid JSON object with key "candidates", a list of 8 objects, each with:
- "id": short_snake_case_id
- "name": concise site name + region/country
- "category": "mining"
- "lat": float (precise to 4 decimals, centered on the actual pit/scar)
- "lon": float (precise to 4 decimals)
- "half_width_km": float (recommended half-width of square AOI in km, typically 4.0 to 10.0)
- "dry_months": list of 2-4 integer months (1-12) for best cloud-free dry season
- "before_year_range": [int, int] (e.g., [2017, 2019])
- "after_year_range": [int, int] (e.g., [2024, 2026])
- "index": "NDVI" or "NDBI" or "BSI" (best spectral change index)
- "expected_change": brief 1-sentence description of physical change
- "wikipedia_novelty_hypothesis": why it is likely under-documented on Wikipedia/OSM
""",
    "scout_infra": """You are a remote-sensing analyst and open-science satellite scout.
Propose 8 specific, real-world, NON-POLITICAL candidate locations (exact lat, lon in decimal degrees) of explosive 2021-2026 AI Data Center mega-campuses, Lithium Brine evaporation pond complexes, or Giga-scale Desert Solar farms that went from empty farmland/desert/salt-flat to huge engineered footprints visible at 10m Sentinel-2 resolution (at least 1 to 50 km^2 of change). Prioritize sites that are newly built (2022-2026) and under-documented on Wikipedia or missing up-to-date quantitative area measurements.

Consider:
- 2023-2026 AI Data Center mega-campuses (e.g., Abilene TX Lancium/Stargate ~32.51, -99.78; Richland Parish LA Meta Hyperion ~32.45, -91.73; New Albany OH Intel/AI campus ~40.10, -82.73; Ellendale ND Applied Digital ~46.01, -98.52; Mount Pleasant WI Microsoft ~42.69, -87.92; Pryor OK; Cheyenne WY; Fort Wayne IN Google)
- 2021-2026 Lithium Brine evaporation ponds (e.g., Salar de Pastos Grandes, Salar de Centenario-Ratones, Salar del Rincon, Salar de Cauchari-Olaroz, Salar del Hombre Muerto in Argentina; Thacker Pass Nevada clay pit)
- 2022-2026 Mega-Solar farms (e.g., Khavda Renewable Energy Park Gujarat India ~24.08, 69.36; Midong Urumqi / Kubuqi / Tengger Desert solar China; Al Dhafra UAE; Arinos / Janaúba Brazil)

Return ONLY a valid JSON object with key "candidates", a list of 8 objects, each with:
- "id": short_snake_case_id
- "name": concise site name + region/country
- "category": "infrastructure"
- "lat": float (precise to 4 decimals, centered on the actual construction/ponds/panels)
- "lon": float (precise to 4 decimals)
- "half_width_km": float (recommended half-width of square AOI in km, typically 3.0 to 12.0)
- "dry_months": list of 2-4 integer months (1-12) for best cloud-free dry season
- "before_year_range": [int, int] (e.g., [2020, 2022] or [2018, 2020])
- "after_year_range": [int, int] (e.g., [2025, 2026])
- "index": "NDBI" or "NDWI" or "NDVI"
- "expected_change": brief 1-sentence description of physical change
- "wikipedia_novelty_hypothesis": why it is likely under-documented on Wikipedia/OSM
""",
    "scout_earth": """You are a remote-sensing geomorphologist and open-science satellite scout.
Propose 8 specific, real-world, NON-POLITICAL candidate locations (exact lat, lon in decimal degrees) of dramatic 2017-2026 natural Earth surface changes: rapidly vanishing/shrinking lakes, newly formed volcanic lava fields or barrier islands, dramatic river avulsions/reservoir births, or major glacier-calving/ice-shelf/rockslide collapses. Prioritize lesser-known or newly emerged 2022-2026 sites (little or no Wikipedia coverage, or no up-to-date 2025-2026 Sentinel-2 area quantification) clearly visible at 10m Sentinel-2 resolution (at least 1 to 100 km^2 change).

Consider:
- Rapidly vanishing lakes (e.g., Lake Sawa Iraq, Lake Burdur / Lake Akşehir / Lake Tuz Turkey, Lake Bakhtegan / Lake Parishan Iran, Laguna de Aculeo Chile, Lake Poopó Bolivia, Lake Abijatta Ethiopia, Lake Faguibine Mali, Lake Ebinur / Lake Aibi China, Lake Chew Bahir)
- Volcanic / coastal / glacier / river events (e.g., Sundhnúkur / Grindavík lava fields Iceland 2023-2025; Fagradalsfjall Iceland; Hunga Tonga / Home Reef; Birn / Birch Glacier collapse Blatten Switzerland 2025; Conger / Brunt / Pine Island / Thwaites / Jakobshavn / Upsala / Viedma glacier retreat; Padma / Brahmaputra / Beni river channel avulsion; Grand Ethiopian Renaissance Dam reservoir filling - avoid politically sensitive framing, or use a less-known dam/lake)

Return ONLY a valid JSON object with key "candidates", a list of 8 objects, each with:
- "id": short_snake_case_id
- "name": concise site name + region/country
- "category": "earth_change"
- "lat": float (precise to 4 decimals, centered on the actual feature)
- "lon": float (precise to 4 decimals)
- "half_width_km": float (recommended half-width of square AOI in km, typically 4.0 to 15.0)
- "dry_months": list of 2-4 integer months (1-12) for best cloud-free dry season
- "before_year_range": [int, int] (e.g., [2017, 2020])
- "after_year_range": [int, int] (e.g., [2024, 2026])
- "index": "NDWI" or "NDVI" or "NBR"
- "expected_change": brief 1-sentence description of physical change
- "wikipedia_novelty_hypothesis": why it is likely under-documented on Wikipedia/OSM
"""
}


def run_scout(name: str, prompt: str) -> dict:
    t0 = time.time()
    cmd = [
        "claude", "-p",
        "--model", "claude-opus-5-6",
        "--output-format", "json",
        "--tools", "",
        "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
        "--setting-sources", "",
    ]
    proc = subprocess.run(cmd, input=prompt, text=True, capture_output=True, timeout=180)
    elapsed = round(time.time() - t0, 1)
    if proc.returncode != 0:
        return {"name": name, "ok": False, "rc": proc.returncode, "stderr": proc.stderr[:500], "elapsed": elapsed}
    raw = json.loads(proc.stdout)
    (OUT_DIR / f"{name}_raw.json").write_text(json.dumps(raw, indent=2))
    result_text = raw.get("result", "")
    # Extract JSON block
    start = result_text.find("{")
    end = result_text.rfind("}")
    parsed = json.loads(result_text[start:end+1]) if start != -1 and end != -1 else {}
    (OUT_DIR / f"{name}.json").write_text(json.dumps(parsed, indent=2))
    usage = raw.get("modelUsage", raw.get("usage", {}))
    return {
        "name": name,
        "ok": True,
        "elapsed": elapsed,
        "n_candidates": len(parsed.get("candidates", [])),
        "modelUsage": usage,
    }


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(run_scout, name, prompt) for name, prompt in SCOUTS.items()]
        summary = [f.result() for f in futs]
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
