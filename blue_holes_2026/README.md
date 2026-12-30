# NOAA Underwater Sinkhole ("Blue Hole") Hunt: West Florida Shelf & Pourtales Terrace Audit

**Status:** Refereed Technical Null / Follow-Up Target Catalog (`NO_VERIFIED_UNCATALOGED_KARST`)
**Domain Hub:** `rpinho/ocean` (`blue_holes_2026/`)
**Data Source:** 57 real public NOAA Office of Coast Survey (OCS) BlueTopo GeoTIFF tiles (946.6 MB, AWS S3 `noaa-ocs-nationalbathymetry-pds`, tile scheme `2026-12-24`)
**Cross-Lab Adversarial Referee:** `GPT-6.3 Astra` (`codex exec -m gpt-6.3-astra -c model_reasoning_effort="high"`, independent raw-GeoTIFF verification)
**OpenRouter Spend:** `$0.00`

---

## Executive Summary

We downloaded and scanned **57 public NOAA BlueTopo bathymetry tiles** (4 m, 8 m, and 16 m grids) spanning the **West Florida Shelf** (Sarasota, Tampa, Venice, Pasco County) and the **Florida Keys / Pourtales Terrace** carbonate karst belt. Every pixel was audited across all three native BlueTopo bands: Elevation (Band 1), Vertical Uncertainty (Band 2), and Contributor Survey Provenance (Band 3 linked to each tile's `.tiff.aux.xml` Raster Attribute Table).

1. **West Florida Shelf Calibration Null (Coverage Gap Discovery):** Even at exact USGS and CaveAtlas coordinates, public NOAA BlueTopo tiles do **not** resolve **Amberjack Hole** (`27.287400°N, -83.160300°W`), **Green Banana** (`27.137120°N, -83.439930°W`), or **Jewfish Sink** (`28.429333°N, -82.709145°W`). Band-3 provenance proves why: Amberjack Hole and Green Banana sit on interpolated 1950s hydrographic smooth sheets (`H07793.interpolated` from 1950 and `H08013.interpolated` from 1952-1954, with fewer than 10 real sounding cells per 2 km x 2 km square), while Jewfish Sink's ~4.6 m shaft is unresolved in 2020 NGS green-wavelength aerial topobathymetric lidar (`BH4S457J`, 4 m grid). Hunting small shallow WFS blue holes in BlueTopo therefore requires restricting to modern multibeam surveys (`W00*`, `H11*-H14*`, `E0*`) or dedicated USGS/Mote multibeam releases.
2. **Pourtales Terrace Modern-Multibeam Calibration & Sweep:** On the Pourtales Terrace, modern NOAA Ship *Nancy Foster* multibeam (`W00424`, Sept 2011; `W00406`, June 2015) cleanly resolves the known **Marathon Sinkhole** control (`24.2559°N, -80.9053°W`, 61.0 m measured relief vs. 61 m published by Reed et al. 2005). Across 1,095 raw closed depressions, enforcing strict modern-multibeam provenance (`>= 95%` inside and outside the rim, multi-pixel diameter `>= 40 m`, drop below surrounding 25th-percentile seafloor `>= 10 m`) isolated **9 real, high-relief seafloor depressions** (`C1`-`C9`, drops 14.8 m to 68.1 m, depths 206 m to 263 m).
3. **Cross-Lab Adversarial Red-Team Verdict (`GPT-6.3 Astra`):** Independent verification on the native 16 m contributor lattice confirmed **0 artifact kills** (all 9 lows are real seafloor bathymetry, not seams, dredging pits, or wrecks), **2 current-scour moat kills** (`C6` and `C8`, flanking positive bioherm ridges with poor escape closure), and **7 unresolved `REAL_KARST_OR_SCOUR_AMBIGUOUS` depressions** (`C1`-`C5`, `C7`, `C9`). Because a known nearby ROV control (`Kraken 2-19`, 2011 FLoSEE II Leg 2, -247.8 m) exhibits 48.5 m relief and 32.2° walls interpreted as Florida Current scour, bathymetry alone cannot prove karst collapse without sub-bottom seismic reflection or ROV/submersible rock inspection. **Verified new uncataloged karst sinkhole count: 0.** Candidates **C1** (`24.7739°N, -80.4198°W`, 68.1 m drop) and **C4** (`24.7445°N, -80.4433°W`, 31.4 m drop, aspect 1.15, 29.0 m escape closure) are the top two follow-up targets.

---

## Why Real Blue Holes Are Not "Ocean Bathtub Drains" (Physics Debunk)

Viral YouTube and TikTok CGI clips often depict offshore blue holes as giant underwater vortices sucking the ocean into Earth's mantle like a pulled bathtub plug. That premise violates basic hydrostatics and geology. Real marine blue holes and submarine karst sinkholes are **flooded Ice Age limestone caves**, not drains: during Pleistocene glacial lowstands (roughly 8,000 to 120,000 years ago), global sea level stood up to 120 meters lower, exposing the carbonate West Florida Shelf and Florida Keys platform as dry land where slightly acidic rainwater dissolved vertical shafts and caverns in porous limestone. When sea levels rose and submerged those caves, seawater filled them to hydrostatic equilibrium with the surrounding ocean, leaving zero net pressure head to drive a sustained downward vortex. In fact, many Florida blue holes (such as Amberjack Hole and Spring Creek) show episodic *upward* brackish or groundwater discharge from the Floridan Aquifer driven by inland hydraulic head, or gentle tidal pumping (a few centimeters per second), never a catastrophic downward whirlpool.

---

## 1. Calibration Audit: Known Florida Blue Holes & Pourtales Controls

Independent verification by `GPT-6.3 Astra` caught a 34.73 km error in Wikipedia's approximate Amberjack Hole coordinate and a 51.46 km error in Wikipedia's Green Banana coordinate relative to official USGS Field Activity records (`2019-328-FA`, `2020-317-FA`). Both corrected USGS coordinates still yield complete nondetections in public NOAA BlueTopo due to 1950s interpolated smooth sheets, whereas modern multibeam (`W00424`) reproduces Marathon Sinkhole's published 61 m relief to within 0.01 m.

| Calibration Site | Source Coordinates | Tile (Grid) | Point Depth (m) | Local 1 km Drop (m) | BlueTopo Provenance (Band 3 RAT) | Resolved? |
|---|---|---|---:|---:|---|---|
| **Amberjack Hole (WFS)** | `27.287400, -83.160300` (USGS) | `BF2GX2KH` (8 m) | -33.33 | 0.50 | `H07793.interpolated` (1950 smooth sheet; 9/63,001 real cells) | **No** (rim depth only; >107 m shaft missed) |
| **Green Banana (WFS)** | `27.137120, -83.439930` (USGS) | `BC25Z26M` (16 m) | -46.86 | 1.24 | `H08013.interpolated` (1952-54 smooth sheet; 6/15,625 real cells) | **No** (rim depth only; ~130 m shaft missed) |
| **Jewfish Sink (WFS)** | `28.429333, -82.709145` (CaveAtlas) | `BH4S457J` (4 m) | -1.89 | 1.47 | `2020_ngs_topobathyDEM_michael` (aerial green lidar) | **No** (~4.6 m shaft unresolved at 4 m grid) |
| **Marathon Sinkhole (Control)** | `24.255860, -80.905290` (Reed et al.) | `BF2H92K5` (8 m) | -526.90 | **61.0** | `W00424` (2011 NOAA Ship *Nancy Foster* multibeam) | **Yes** (matches 61 m published relief) |
| **Jordan Sinkhole (Control)** | `24.273700, -81.036400` (Reed et al.) | `BF2H82K5` (8 m) | -342.80 | **140.5** | `H08104` / `GMRT_61m` / `NBS Generalization` | **Yes** (macro 1.2 km karst basin) |

![Calibration Audit: WFS Legacy Coverage Gap vs. Marathon Multibeam Control](figures/wfs_calibration_gap.png)

---

## 2. Modern-Multibeam Sweep & Cross-Lab Adversarial Red-Team Verdicts

Restricting the 57-tile sweep to modern full-coverage multibeam (`W00424`, `W00406`, `H13*`, `E0*`) and eliminating single-swath transit trackline offsets (`D00158`) and 1-pixel legacy smooth-sheet soundings (`H08104`/`H08060`) produced **9 real seafloor depressions** (`C1`-`C8` inside the Pourtales Terrace HAPC in `BF2HB2K7`; `C9` west of the HAPC off Key West in `BF2H62K6`). Every candidate was independently re-measured on the native 16 m multibeam contributor lattice by `GPT-6.3 Astra` (`scripts/astra_redteam.py`, `results/astra_redteam_verdict.json`).

| ID | Tile | Lat, Lon (WGS84) | Bg / Bottom (m) | 16 m Relief (m) | Escape Closure (m) | Half-Diam (m) | Aspect | Wall p95 | Nearest Known Feature (km) | Astra Adversarial Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| **C1** | `BF2HB2K7` | `24.773856, -80.419792` | -194.7 / -262.8 | **68.1** | 19.6 / 58.5* | 370 | 1.58 | 38.4° | Alligator Bioherm #4 (5.15 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` (Top target #1) |
| **C2** | `BF2HB2K7` | `24.736945, -80.440848` | -185.7 / -242.3 | **56.5** | 12.3 / 47.9* | 350 | 2.11 | 36.1° | Alligator Bioherm #4 (2.13 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` |
| **C3** | `BF2HB2K7` | `24.782429, -80.432097` | -199.4 / -257.7 | **58.3** | 40.7 / 58.6 | 487 | 1.98 | 38.2° | Alligator Bioherm #4 (4.99 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` (+18.2 m high SSW) |
| **C4** | `BF2HB2K7` | `24.744468, -80.443346` | -184.3 / -215.7 | **31.4** | **29.0 / 29.0** | 299 | **1.15** | 29.1° | Alligator Bioherm #4 (1.67 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` (Top target #2) |
| **C5** | `BF2HB2K7` | `24.773773, -80.435777` | -194.0 / -222.8 | **28.8** | 19.2 / 19.2 | 353 | 1.74 | 21.0° | Alligator Bioherm #4 (4.00 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` |
| **C6** | `BF2HB2K7` | `24.738280, -80.491156` | -184.7 / -215.9 | **31.2** | 18.3 / 18.3 | 468 | 1.32 | 25.3° | Alligator Bioherm #4 (3.26 km) | **`CURRENT_SCOUR_MOAT_KILLED`** (NW bank flank) |
| **C7** | `BF2HB2K7` | `24.712525, -80.481137` | -195.6 / -217.6 | **21.9** | 18.3 / 18.3 | 324 | 1.61 | 19.4° | Alligator Bioherm #3 (3.72 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` (+17.5 m high SW) |
| **C8** | `BF2HB2K7` | `24.726754, -80.501328` | -183.0 / -206.1 | **23.0** | **7.8 / 7.8** | 781 | 1.27 | 19.7° | Alligator Bioherm #3 (2.68 km) | **`CURRENT_SCOUR_MOAT_KILLED`** (open trench) |
| **C9** | `BF2H62K6` | `24.357248, -81.831149` | -192.7 / -207.5 | **14.8** | 13.7 / 13.7 | 280 | 1.46 | 11.2° | Key West Bioherm (1.62 km) | `REAL_KARST_OR_SCOUR_AMBIGUOUS` (outside HAPC) |

*\*Note: Escape closure shows `contact / blocked` bounds across small internal non-MB fill cells (7 GMRT/generalization cells in C1 floor; 1 in C2 floor). Dredging/borrow pits are ruled out by water depth (183-263 m vs. ~100 m hopper-dredger limits); oil/gas platforms have no active Straits of Florida BOEM leases.*

![Pourtales Terrace Top Follow-Up Targets (C1, C4) vs. Marathon Sinkhole Control](figures/pourtales_top_targets_2d_3d.png)

---

## 3. Reproducibility & Next Ground-Truthing Steps

All scripts, manifests, raw candidate tables, and independent referee outputs are preserved in `blue_holes_2026/`:
- `scripts/download_tiles.py` (downloads 57 NOAA BlueTopo GeoTIFF + `.aux.xml` RAT tiles from AWS S3)
- `scripts/detect_blue_holes.py` & `scripts/multiscale_karst_audit.py` (calibration and Band-3 provenance-strict sweep)
- `scripts/astra_redteam.py` (independent GPT-6.3 Astra native-16 m lattice verification, SHA256-reproducible)
- `scripts/render_figures.py` (generates `figures/pourtales_top_targets_2d_3d.png` and `figures/wfs_calibration_gap.png`)
- `results/astra_redteam_verdict.md` & `results/astra_redteam_verdict.json` (full adversarial audit)

**Required Evidence to Upgrade C1 or C4 to Verified Karst:** Sub-bottom chirp/seismic profiles (to test for down-dropped carbonate strata vs. current-scour unconformities), raw `W00424` multibeam soundings across C1's small GMRT floor patch, and ROV/AUV visual or backscatter surveys to check for breakdown debris, cavernous walls, or aquifer seepage.
