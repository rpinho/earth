# Sinkholes Everywhere: A Four-Realm Real-Data Audit (Land, Ocean, Air, Space) - Wave 2

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25704218.svg)](https://doi.org/10.5281/zenodo.25704218) (Concept DOI: `10.5281/zenodo.25704217`)

**Status:** Refereed Multi-Realm Open-Science Audit (Wave 2: 3-Model Court `Opus 5.6` Blue + `GPT-6.3 Astra` Red + `Fable 5.2` Blind Arbiter -> **`VERDICT: ACCEPT_WITH_CAVEATS`**)
**Hub Path:** `rpinho/earth/sinkholes_everywhere_2026/` (Realm 2 Ocean base published in `rpinho/ocean/blue_holes_2026/`)
**Data Sources:** 100% real public datasets (5 USGS 3DEP 1 m LiDAR tiles, OSM Overpass GIS, 101 NOAA OCS BlueTopo tiles, 3.67M IEM FAA PIREPs 2024-2026, 4 ESA Gaia DR3 dark clouds, Douglass 2023 SDSS DR7 & Mao 2017 BOSS DR12 cosmic void catalogs). Zero AI-generated imagery.
**OpenRouter Spend:** `$0.00`

---

## Executive Summary

People use "sinkhole" across four radically different physical realms: limestone collapse pits on land, submerged blue holes on the seafloor, "air pockets" that drop aircraft, and dark voids in deep space. While the four-realm comparison is a descriptive analogy (each realm obeys different physics and uses different observables), measuring all four directly from primary public datasets separates real measurements from myths and exposes severe observational biases in every realm:

| Realm | Primary Public Dataset | Anchor Feature / Key Measurement | Headline Verified Wave 2 Result | Critical Methodological Caveat |
|---|---|---|---|---|
| **1. LAND** | 5 USGS 3DEP 1 m LiDAR DEMs (`401.54 km^2` valid across `501.20 km^2` nominal, FL & KY) + OSM Overpass GIS | Devil's Millhopper (Alachua FL), Leon Sinks (Big Dismal, Black, Magnolia), Mammoth Cave plain (KY) | **Devil's Millhopper: `110.8 ft` (`33.78 m`)** full-tile D4 escape (`114.0-116.7 ft` rim, `57.9 deg` max wall); **Big Dismal: `61.6 ft` (`18.78 m`)** subaerial; **Mammoth Cave plain dolines: up to `85.7 ft` (`26.11 m`)** in 440 m local windows; OSM GIS screens **`10/29` (`34.5%`)** blind leads as suburban/pond-adjacent | **0 newly certified karst discoveries** without historical aerial/field verification; blind sweeps cap top 6 per tile and use 440 m local windows (lower bounds vs 1 km domains); FGS `ca.dep.state.fl.us` returned **HTTP 500** (stored as `null`, not zero) |
| **2. OCEAN** | 101 NOAA OCS BlueTopo tiles (`1.78 GB`: 57 published WFS/Keys + 44 Wave 2 Miami Terrace, Dry Tortugas, PR/USVI) | Pourtales Terrace `C1` (`24.7739 N, -80.4198 E`), Marathon control, West Puerto Rico shelf lidar | Wave 1 (`rpinho/ocean/blue_holes_2026/`): **`C1` `223.6 ft` (`68.14 m`)** background relief (`-262.82 m` floor, escape bounds `19.63-58.52 m`); Marathon **`200.2 ft` (`61.03 m`)**. Wave 2 uncapped sweep (+44 tiles): **`501/502` (`99.8%`)** `>= 280 m` spatially deduplicated `>= 15 m` depressions rejected (`531/532`, `99.8%` without 280 m suppression), leaving **1 rim-safe single-survey survivor (`BF2JW2JD`, West PR lidar, `77.3 ft` / `23.57 m`, `u = 1.97 m`)** | **0 verified uncataloged karst blue holes** (`C1` and `BF2JW2JD` remain karst-or-scour ambiguous without ROV/lithology); Wave 1 `C1` background relief across multi-product `W00424` is not directly comparable to Wave 2 single-contributor-ID restricted D4 routing |
| **3. AIR** | IEM FAA PIREPs (`2024-01-01` to `2026-12-27 00:00 UTC`, 36/36 intervals) | **`3,666,201`** valid global PIREPs; **`3,339,347`** CONUS-box PIREPs (`1,862,599` turb); **`19,927`** dedup `SEV`/`EXTRM` | **PIREP-volume normalization reversal:** Raw #1 Denver (`ZDV`: `2,347` / `299,014` = `7.85/1k`) falls to #7 by rate; **Los Angeles (`ZLA`) leads US ARTCCs at `17.38/1k` (CI `16.62-18.18`; `49.99/1k` turb PIREPs)**. #1 `1x1 deg` cell (`N>=1,000`): **Banning Pass (`33.5 N, -116.5 E`, `ZLA`) at `76.04/1k` (`12.7x` box avg `5.97/1k`)**, consistent with orographic mountain-wave corridors | Normalizing by PIREP volume removes raw reporting-volume differences, but voluntary PIREPs still underreport smooth air and reflect a hybrid deduplicated-numerator / raw-denominator rate; measures **severe share of pilot reports**, not hazard per flight-hour |
| **4. SPACE** | 4 ESA Gaia DR3 dark nebulae (`I/355/gaiadr3`, 100% contained control annuli) + Douglass (2023) SDSS DR7 + Mao (2017) BOSS DR12 + Local Void (Tully 2019) | Barnard 68, Coalsack Globule 2, Barnard 335, Barnard 72 + 805 SDSS & 1,106 BOSS `Reff<=Dbound` voids | Optical star-count drop (`r<1.0'`): **Barnard 68 `99.45%`** (`4` stars), **Coalsack G2 `98.61%`** (`2` stars), **Barnard 335 `97.72%`** (`5` stars), **Barnard 72 `93.23%`** (`38` stars). True voids (`h=0.6736`): **SDSS DR7 interior `116.6-277.9 Mly` (median `150.2 Mly`)**, **Local Void `~195.7 Mly` (`51-69 Mpc` -> `70.8th-97.0th` pct of SDSS)**, **BOSS DR12 `Reff<=Dbound` (`N=1,106`) median `508.3 Mly`**, **`57.5%`** `delta_min<=-0.80`, **`2.7%`** `<=-0.90`, deepest `-0.953` | Dark nebulae are dense dust clouds blocking optical starlight, not empty space; BOSS `delta_min` is local minimum tracer contrast, not empty volume fraction; `Reff <= Dbound` is a boundary-sensitivity cut, not proof of full interior containment |

![Four-Realm Wave 2 Real-Data Master Figure](figures/sinkholes_everywhere_master_v3_pal256.png)

---

## 1. Realm 1: LAND (5 USGS 3DEP 1 m Bare-Earth LiDAR Tiles + OSM GIS Exclusion)

### Expanded 1 m LiDAR Coverage & Verified Classic Natural Karst Anchors
We expanded our Wave 1 two-tile audit (`Alachua x36y329`, `Pasco/Hernando x34y315`) to **five native 1 m USGS 3DEP bare-earth GeoTIFFs** spanning **`401.54 km^2` of valid bare-earth DEM pixels across `501.20 km^2` of nominal raster footprint** in Florida's "Sinkhole Alley" and Kentucky's Mammoth Cave karst belt:
1. `Alachua_1m_x36y329` (`FL_Peninsular_FDEM_2018_D19_DRRA`, `0.0%` NoData)
2. `Pasco_Hernando_1m_x34y315` (`FL_Peninsular_2018_D18`, `60.10%` native NoData / `59.98%` coarse)
3. `Leon_Sinks_FL_1m` (`USGS_1M_16_x75y336_FL_HurricaneMichael_2020_D20`, `0.0%` coarse NoData)
4. `Marion_Ocala_FL_1m` (`USGS_1M_17_x38y323_FL_Peninsular_2018_D18`, `0.0%` coarse NoData)
5. `Mammoth_Cave_KY_1m` (`USGS_1M_16_x57y411_KY_CentralEast_A23`, `39.15%` coarse NoData, southern rim of Mammoth Cave National Park Sinkhole Plain)

On **verified classic natural karst sinkholes** (native 1 m D4 surface escape routing):
- **Devil's Millhopper Geological State Park (Alachua Co., FL; `29.707105 N, -82.394429 E`):** Floor `18.28 m` NAVD88; full-tile D4 escape `52.06 m` -> **`33.78 m` (`110.8 ft`)** closed relief across `40,657 m^2`; floor-centered `90-180 m` rim plateau yields **`114.0 ft` (p50) to `116.7 ft` (p90)**; inner pit eq. diam. `142.5 m` (`467.4 ft`); max wall slope **`57.9 deg`** (`47.3 deg` p95).
- **Big Dismal Sink (Leon Sinks Geological Area, Leon Co., FL; `30.315697 N, -84.351454 E`):** Blind-rediscovered within `14 m` of OSM `natural=sinkhole`; **`18.78 m` (`61.6 ft`)** subaerial rim-to-waterline D4 relief (`72.0 m` eq. diam., 440 m window). Because bare-earth LiDAR returns off the water surface, true bathymetric depth extends deeper underwater.
- **Black Sink (Leon Sinks, `30.313771 N, -84.353897 E`):** Within `3 m` of OSM `natural=sinkhole`; **`13.09 m` (`43.0 ft`)** subaerial D4 relief (`129.7 m` eq. diam.).
- **Magnolia Sink (Leon Sinks, `30.317738 N, -84.355620 E`):** Within `26 m` of OSM `natural=sinkhole`; **`8.99 m` (`29.5 ft`)** local 440 m D4 relief (`10.20 m` in a 1 km domain; `101.6 m` eq. diam.).

### Live OSM Overpass GIS Screening, Window Sensitivity & FGS API Transparency
Blind screening evaluated the top 20 coarse 8 m connected components (`>= 4` pixels) per tile on native 1 m `440 m x 440 m` local windows, stopping at **6 accepted leads per tile** (`29` total audited leads across 5 tiles; without the top-6 cap, `49` leads qualify inside the top-20 searches). Because `440 m` windows can truncate compound karst basins, local blind-sweep depths are lower bounds relative to `1 km` windows (e.g., two Kentucky dolines increase from `20.03 m` and `21.07 m` in `440 m` windows to `35.78 m` and `44.16 m` in `1 km` windows, while `37.117268 N, -86.116633 E` stays `26.11 m` / `85.7 ft`).

All 29 audited leads were cross-checked live against **OpenStreetMap Overpass API** (`maps.mail.ru` mirror, **5/5 tiles HTTP 200**). Note that OSM tag proximity (within `150-220 m`, or `2.5 km` to park centroids) provides screening evidence rather than legal parcel containment or proof of artificial origin. The official **Florida Geological Survey (FGS) Subsidence Incident Reports** endpoint (`ca.dep.state.fl.us/arcgis/rest/services/OpenData/FGS_SUBSIDENCE/MapServer/0`) returned **HTTP 500** at query time (2026-12-28 UTC); all JSON records store `fgs_sir_matches_250m: null` (`HTTP_500_UNAVAILABLE` in FL; `N/A_NON_FLORIDA` in KY) and are **not** treated as zero FGS matches.

Screening breakdown of the 29 audited leads:
- **`3` Cataloged Natural Karst Sinkholes** (Big Dismal, Black, and Magnolia Sinks in Leon Sinks; checking `natural=sinkhole` prior to `water=pond` prevents water-filled natural karst from being screened out as ponds).
- **`10` Screened Suburban / Stormwater-Adjacent Leads (`34.5%`)**: `2` explicit OSM `basin`/`pond` features (e.g., Alachua `29.68556 N, -82.44050 E`, `24.9 ft`, tagged `water=basin` with 15 buildings within 150 m) + `8` suburban residential/commercial-adjacent depressions.
- **`3` Protected-Area-Adjacent Karst Candidates**: 1 near Leon Sinks Geological Area (`29.3 ft`) and 2 near Scott Springs Park in Ocala (`46.0 ft`, `20.3 ft`).
- **`13` Rural Uncataloged Karst Candidates (Pending Field Check)**: Including **6 steep-walled dolines on the Mammoth Cave Sinkhole Plain (KY)** (`55.3-85.7 ft` / `16.86-26.11 m` in `440 m` windows, `flat_bottom_frac <= 0.018`, 0 buildings within 150 m), plus 7 rural Florida depressions (`23.2-33.6 ft`).
- **Verified new karst discoveries = 0:** Rural depressions require historical aerial photography and field geological verification to rule out undocumented borrow pits or unmapped drainage structures.

---

## 2. Realm 2: OCEAN (101 NOAA BlueTopo Tiles, 1.78 GB, Uncapped Rim-Safe Provenance Gate)

### Wave 1 Published Anchor (`rpinho/ocean/blue_holes_2026/`, 57 Tiles, 946.6 MB)
From `rpinho/ocean/blue_holes_2026/results/astra_redteam_verdict.json`:
- **Pourtales Terrace `C1` (`24.773856 N, -80.419792 E`):** Floor **`-262.82 m`**, background-referenced relief **`68.14 m` (`223.6 ft`)** across the multi-product `W00424` multibeam campaign (escape-closure bounds **`19.63-58.52 m`**; classified `REAL_KARST_OR_SCOUR_AMBIGUOUS`).
- **Marathon Sinkhole Calibration Control (`24.2555 N, -80.9045 E`):** Background-referenced relief **`61.03 m` (`200.2 ft`)** vs `61 m` published.
- **West Florida Shelf Coverage Gap:** Public BlueTopo fails to resolve Amberjack Hole, Green Banana, or Jewfish Sink because WFS tiles rely on interpolated 1950s hydrographic smooth sheets (`H07793.interpolated`, `H08013.interpolated`) or 4 m lidar.

### Wave 2 Uncapped Expansion (+44 Additional 8 m BlueTopo Tiles, 834.6 MB)
We downloaded and swept **44 additional 8 m NOAA BlueTopo tiles** across **Miami Terrace (7 tiles)**, **Dry Tortugas / Lower Keys (14 tiles)**, and **Puerto Rico / USVI (23 tiles)**, bringing the combined audit to **101 tiles (`1.78 GB`)**. Removing any coarse candidate cap, we evaluated all `955` coarse connected components (`>= 2` pixels), applying a **`280 m` (`35-pixel`) spatial-proximity deduplication** around previously recorded native floors (preventing duplicate counts within sub-basins of the same depression) plus exact-floor deduplication, and computed native D4 escape relief (`>= 15 m`) and diameter bounds (`60-1,800 m`) **before** provenance filtering:
- **Eligible `>= 280 m`-deduplicated candidate floor locations (`>= 15 m` relief, `60-1,800 m` diam.):** **`502`** (note: these are deduplicated candidate floor locations, not distinct connected basins; sensitivity without `280 m` spatial suppression: `532` exact-floor locations, `531/532 = 99.8%` rejected, identical `1` survivor)
- **Rejected by strict provenance, rim-seam, and uncertainty gates:** **`501 / 502` (`99.8%`)**:
  - `484` rejected because the floor pixel lies in a legacy pre-1995 smooth sheet or coarse `GMRT_61m` / `GEBCO` / `CRM` synthesis fill.
  - `13` rejected as mixed-survey basin seams (`< 85%` of basin pixels matching the floor contributor ID).
  - `4` downgraded by our **rim/escape-path single-contributor D4 test** (treating foreign contributor pixels as NoData boundaries) or vertical uncertainty (`u >= drop`): Dry Tortugas `BF2GX2K5` (`24.14509 N, -83.16075 E`, `17.43 m` -> **`0.00 m`** restricted D4, bordering 1954 `H08017.interpolated`, `u = 19.71 m > 17.43 m`), Miami Terrace `BF2HD2KC` (`26.02038 N, -79.87656 E`, `22.96 m` -> `6.84 m` restricted), and two distinct candidate coordinates inside West PR tile `BF2JW2JC` (`17.89700 N, -67.29566 E`, `21.93 m` -> `0.00 m` restricted, bordering a 1909 survey; and `17.98750 N, -67.36240 E`, `20.09 m` -> `13.35 m` restricted).
- **Rim-safe single-survey modern survivor (`>= 15 m`):** **`1` depression** across all 44 Wave 2 tiles:
  - **West Puerto Rico Carbonate Shelf (`BF2JW2JD`, `18.04518 N, -67.40547 E`):** **`23.57 m` (`77.3 ft`)** in BOTH full D4 and restricted single-contributor D4 (`-48.1 m` floor, `u = 1.97 m`, `300.8 m` eq. diam., `44.2 deg` max slope, native 3 m NOAA lidar `H11557_LI_3m_MLLW_1of1`, 2006).
- **Comparability & geological caveat:** Wave 1 `C1` (`68.14 m` background relief across multi-product `W00424`) and Wave 2 `BF2JW2JD` (`23.57 m` single-contributor restricted D4) use different relief definitions and filters and should not be ranked as identical single-survey metrics. Both remain **karst-or-scour ambiguous** without submersible/ROV lithology.

---

## 3. Realm 3: AIR (PIREP-Volume-Normalized 3.67M FAA PIREPs, 2024-2026)

### Full-Archive Denominator Streaming & Deduplicated Numerators
We streamed all **72 half-month IEM FAA PIREP slices** (`2024-01-01T00:00Z` to `2026-12-27T00:00Z`, 36/36 intervals, partial Dec 2026) through our physical-line 11-column parser (`0` malformed quarantined):
- **Global valid PIREPs:** `3,666,201` (`2,056,943` turbulence mentions)
- **Rectangular CONUS box (`24.0-50.0 N, -126.0 to -66.0 E`, includes adjacent offshore/border reports):** **`3,339,347`** valid PIREPs; **`1,862,599`** turbulence mentions (`39,963` total and `659` severe reports lack an ARTCC code).
- **Deduplicated CONUS-box `SEV`/`EXTRM` turbulence reports:** **`19,927`** (`776` Extreme-inclusive, `19,151` Severe without Extreme; **`5.967` per 1,000 total PIREPs**; **`10.698` per 1,000 turbulence PIREPs**).
- **Consistent half-open `1 x 1 deg` grid (`[24, 50) x [-126, -66)`):** Contains `19,925` reports; the `2` exact-boundary records at `(50.0 N, -66.0 E)` are excluded from interior grid cells in both analysis and figure. Across the `629` grid cells with `>= 1,000` PIREPs plotted in Panel 3, there are `3,164,957` total PIREPs and `17,871` deduplicated `SEV`/`EXTRM` reports (`5.647/1k`).
- **Intensity-range & dedup sensitivity:** Separate-field regex counts **`8,427`** moderate-to-severe and **`154`** moderate-to-extreme matches (`7,145` literal `MOD-SEV`); excluding any lower-intensity token (`MOD`/`LGT`) leaves **`9,916`** strict severe/extreme reports. A 5-min / `0.1 deg` sliding-window deduplicator retains `19,693` (`-1.2%`). Because the primary rate is a hybrid measure (deduplicated numerator over raw PIREP denominator), we also verified un-deduplicated numerators: **`ZLA` (`19.72/1k`)**, **Banning Pass (`86.22/1k`)**, and **`ZDV` at #7** all hold (ranks 2-5 shuffle slightly).

### PIREP-Volume Normalization Reversal: ARTCCs & `1 x 1 deg` Corridors

| Rank (Rate) | ARTCC | `SEV`/`EXTRM` per 1,000 PIREPs (95% Wilson CI) | `SEV`/`EXTRM` per 1,000 Turb PIREPs | Raw `SEV`/`EXTRM` Count (Raw Rank) | Total CONUS-Box PIREPs |
|---|---|---|---|---|---|
| **1** | **Los Angeles (`ZLA`)** | **`17.38`** (`16.62-18.18`) | **`49.99`** | `1,871` (#2) | `107,655` |
| **2** | **Washington (`ZDC`)** | **`11.82`** (`11.21-12.46`) | `26.84` | `1,352` (#3) | `114,368` |
| **3** | **Albuquerque (`ZAB`)** | **`11.69`** (`10.98-12.44`) | `16.73` | `970` (#7) | `82,990` |
| **4** | **New York (`ZNY`)** | **`10.74`** (`10.05-11.48`) | `26.80` | `862` (#10) | `80,239` |
| **5** | **Salt Lake City (`ZLC`)** | **`10.54`** (`9.87-11.27`) | `18.26` | `865` (#9) | `82,045` |
| **6** | **Oakland (`ZOA`)** | **`8.64`** (`7.99-9.34`) | `30.89` | `622` (#18) | `71,997` |
| **7** | **Denver (`ZDV`)** | **`7.85`** (`7.54-8.17`) | `9.74` | **`2,347` (#1)** | **`299,014`** |
| **8** | **Fort Worth (`ZFW`)** | **`7.33`** (`6.91-7.78`) | `14.47` | `1,092` (#6) | `148,962` |

- **Why Denver (`ZDV`) drops from #1 to #7:** `ZDV` logs `299,014` total CONUS-box PIREPs (`2.78x` `ZLA`'s `107,655`), plausibly reflecting higher reporting/solicitation of smooth and light/moderate mountain reports (a reporting-culture hypothesis rather than proven causation). By contrast, **`ZLA` runs `2.91x` the CONUS-box average (`17.38` vs `5.97/1,000`)** and **`49.99/1,000`** per turbulence report (`9.65/1,000` under the strict no-lower-token filter).
- **Top `1 x 1 deg` CONUS cells (`N >= 1,000` PIREPs):**
  1. **`33.5 N, -116.5 E` (`ZLA`, Banning Pass / San Gorgonio Pass / Coachella lee):** **`76.04 / 1,000`** (CI `68.58-84.22`; `336 / 4,419` = **`12.7x` box avg**; remains #1 at `46.84/1,000` under the strict no-lower-token filter!)
  2. **`34.5 N, -116.5 E` (`ZLA`, Mojave / San Bernardino Mtns lee):** **`37.74 / 1,000`** (`62 / 1,643`)
  3. **`34.5 N, -119.5 E` (`ZLA`, Santa Ynez / Santa Barbara Coastal Range):** **`29.47 / 1,000`** (`100 / 3,393`)
  4. **`39.5 N, -119.5 E` (`ZOA`, Sierra Nevada lee / Reno-Tahoe):** **`28.99 / 1,000`** (`170 / 5,864`)
  5. **`41.5 N, -76.5 E` (`ZNY`, Appalachian / Allegheny lee):** **`27.98 / 1,000`** (`53 / 1,894`)
  6. **`34.5 N, -117.5 E` (`ZLA`, Cajon Pass / San Gabriel-San Bernardino Mtns):** **`27.21 / 1,000`** (`223 / 8,196`)
  - At a stricter **`N >= 2,000`** threshold, **#1 Banning Pass (`76.04/1k`) is unchanged**, while cells #2 (`1,643`) and #5 (`1,894`) drop below `2,000` (moving Santa Ynez, Sierra/Reno, Cajon Pass, and `35.5 N, -115.5 E` into ranks 2-5). **Colorado Front Range (`40.5 N, -105.5 E`, `ZDV`)** ranks #10 at **`25.00 / 1,000`** (`304 / 12,160`, `4.2x` box avg).
- **Physical & Reporting-Bias Caveat:** Geographic clustering along steep western and Appalachian terrain is **consistent with** orographic mountain-wave and rotor corridors, though PIREP remarks alone do not prove physical cause (only `1/336` Banning reports explicitly matches our `MTW`/`ROTOR` regex). Among `18,359` valid altitudes (`1,568` missing/invalid excluded), median altitude is **`13,000 ft`** (`62.3%` `< 20,000 ft`, `22.3%` `>= 30,000 ft`); Spring (`7,033`) + Winter (`6,582`) = `68.3%`. PIREP-volume normalization measures **severe-turbulence share of pilot reports**, not true hazard rate per flight-hour (smooth air remains underreported).

---

## 4. Realm 4: SPACE (4 ESA Gaia DR3 Dark Clouds + SDSS DR7 / BOSS DR12 / Local Void)

### Part A: Multi-Globule Optical Star-Count Contrast (ESA Gaia DR3, `I/355/gaiadr3`)
All four dark clouds were queried identically from VizieR `I/355/gaiadr3` (excluding sources without G-band photometry) with cone radii sized so **`100.0%` of each refined control annulus lies strictly inside the downloaded cone** (eliminating boundary clipping):

| Dark Nebula (Constellation) | Gaia DR3 G-Stars (Cone) | Background Density (`stars/arcmin^2`) | Core `r < 1.0'` Stars (Refined) | Optical Star-Count Drop (`r < 1.0'`, Refined / Fixed) | Half-Density Diam. (Assumed Distance Range) |
|---|---|---|---|---|---|
| **Barnard 68** (Ophiuchus) | `56,403` (`9'` cone) | `233.19` (`5-8'`) | **`4`** | **`99.45%`** / `98.79%` | `4.5'` (`0.53-0.62 ly` at `125-144 pc`) |
| **Coalsack Globule 2** (Crux) | `44,707` (`16'` cone) | `45.92` (`7-11'`) | **`2`** | **`98.61%`** / `97.82%` | `8.5'` (`1.21-1.52 ly` at `150-188 pc`) |
| **Barnard 335** (Aquila) | `16,618` (`9'` cone) | `69.84` (`5-8'`) | **`5`** | **`97.72%`** / `98.18%` | `4.5'` (`0.43-0.70 ly` at `100-165 pc`) |
| **Barnard 72** (Snake Nebula, Oph) | `112,369` (`14'` cone) | `178.54` (`6-9'`) | **`38`** | **`93.23%`** / `21.35%*` | `5.5'` (`0.65-0.75 ly` at `125-144 pc`) |

*\*Barnard 72 is a curved S-shaped filament, so a circular aperture at the nominal bounding center spans background stars whereas the refined minimum-count aperture tracks the opaque bend (note that Barnard 72 and Coalsack G2 have tied minimum-count grid points; the first grid minimum is selected deterministically).* All four dark clouds are **dense molecular dust clouds** obscuring optical starlight, not empty space.

### Part B: True Intergalactic Cosmic Voids (SDSS DR7, BOSS DR12 & Local Void)
1. **Douglass et al. (2023, ApJS 265, 7) SDSS DR7 VAST VoidFinder (`Planck2018`, `edge = 0`):** **`805` interior voids** span **`116.6 to 277.9 Mly`** in equivalent diameter (`h = 0.6736`, `1 h^-1 Mpc = 4.8420 Mly`), with **median `150.2 Mly`** (IQR `136.2-170.4 Mly`, p90 `195.0 Mly`).
2. **Mao et al. (2017, ApJ 835, 161) BOSS DR12 ZOBOV (`native h^-1 Mpc`):** Of `1,228` voids (all-void median `523.5 Mly` at `h = 0.6736`; `60.7%` with `delta_min <= -0.80`), applying a boundary-sensitivity filter (**`Reff <= Dbound`**, `N = 1,106`, excluding `122` extreme watershed tail entries where formal spherical radius exceeds boundary distance) yields **median `508.3 Mly`**, max `1,482.4 Mly`, **`57.5%` (`636/1,106`) with `delta_min <= -0.80`**, and **`2.7%` (`30/1,106`) with `delta_min <= -0.90`**. The deepest entry in this subset is **`CMASS South ID 6142`** (`z = 0.471`, `delta_min = -0.953`, **`95.3%` local minimum tracer density deficit**, `Reff = 90.625 h^-1 Mpc` = `877.6 Mly`). Note: `delta_min` is local minimum galaxy tracer density contrast, not empty volume fraction, and `Reff <= Dbound` is a spherical sensitivity filter rather than proof of full irregular-watershed interior containment.
3. **Local Void Comparison (Literature Benchmark):** **Tully et al. (2019, ApJ 880, 24, Cosmicflows-3)** report approximate Local Void dimensions of **`69 x 51 x 60 Mpc`** at a specified density contour (characteristic scale `~60 Mpc` / `~195.7 Mly`; too nearby to appear in SDSS DR7 or BOSS DR12). At `60 Mpc` (`195.7 Mly`), it sits at the **`90.2nd` percentile** of SDSS DR7 VoidFinder interior voids (**`70.8th` to `97.0th` percentile** across the `51-69 Mpc` axis range) and the **`1.2nd` percentile** of BOSS DR12 ZOBOV `Reff <= Dbound` voids (`508.3 Mly` median, tracing sparser luminous red galaxies at `z ~ 0.2-0.7`).

---

## Reproducibility & Scripts

- `scripts/analyze_land_wave2.py` & `scripts/audit_land_gis_wave2.py` -> `results/land_realm_wave2_results.json`
- `scripts/analyze_ocean_wave2.py` -> `results/ocean_realm_wave2_results.json`
- `scripts/analyze_air_wave2.py` -> `results/air_realm_wave2_normalized.json`, `results/air_conus_normalized_grid_v3.npz`
- `scripts/analyze_space_wave2.py` -> `results/space_realm_wave2_results.json`
- `scripts/render_master_v3.py` -> `figures/sinkholes_everywhere_master_v3_pal256.png` (`325,286 B`, `0.328x` sips Q85 JPEG; metadata in `results/master_v3_figure_meta.json`)

---

## 3-Model Adversarial Court Log

- **Blue Team (`Claude Opus 5.6`):** `redteam/wave2_blue_opus56.md` (flagged 7 precision/numerical discrepancies, all corrected).
- **Red Team (`GPT-6.3 Astra`, high reasoning effort):** `redteam/wave2_red_astra.md` (Round 1: 8 blocking issues) -> `redteam/wave2_red_astra_round2.md` (Round 2: 7/8 resolved; final Ocean 280 m spatial-deduplication disclosure and Air JSON caveat wording subsequently fixed).
- **Blind Arbiter (`Claude Fable 5.2`):** `redteam/wave2_arbiter_fable52.md` -> **`VERDICT: ACCEPT_WITH_CAVEATS`** (all 5 binding Arbiter caveats incorporated above: candidate-floor wording, `PIREP-VOLUME-NORMALIZED` script output, two distinct `BF2JW2JC` coordinates, FGS `null` persistence in `audit_land_gis_wave2.py`, and re-rendered figure).

*AI Disclosure:* Data-processing scripts, adversarial cross-lab red-team auditing, and report drafting were assisted by AI models (`Gemini`, `Claude Opus 5.6`, `GPT-6.3 Astra`, `Claude Fable 5.2`) under human direction by Ricardo Pinho, PhD (ORCID `0009-0006-2744-2599`). All measurements are derived strictly from public primary scientific datasets with zero AI-generated imagery.
