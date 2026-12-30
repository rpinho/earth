# Bermuda Triangle Multi-Modality Real-Data Audit (v2.1)

**Upgrades:** Dec 12, 2026 shipping-only inconclusive audit ([DOI: 10.5281/zenodo.25134699](https://doi.org/10.5281/zenodo.25134699))  
**Author:** Ricardo Pinho, PhD (ORCID: `0009-0006-2744-2599`)  
**Repository:** `rpinho/ocean/bermuda_triangle_v2_2026`  
**License:** CC-BY-4.0

---

## Executive Summary

Our earlier shipping-only audit (US Coast Guard MISLE 2002-2013, DOI `10.5281/zenodo.25134699`) was inconclusive because vessel traffic indices and reporting completeness could not bound ship risk. This v2.1 audit tests **four independent, primary US government datasets** with zero synthetic shortcuts. Every table entry below is generated directly from `results/bermuda_v2_audit.json`.

| Claim Tested | Primary Dataset | Key Real-Data Finding | Verdict |
|---|---|---|---|
| **1. Elevated Over-Water Aviation Accident Density** | NTSB Aviation Accident Database (`avall.mdb`, `2008-01-01` to `2026-11-23`, `27,025` valid geocoded accidents, Natural Earth 10m water mask, suspected placeholder cluster filtered) | Strictly `> 5 km` offshore: Bermuda Triangle logs **22** NTSB-recorded over-water accidents (`1.97 / 100k km²`; **18** with aircraft damage = `1.61`, **5** fatal = `0.45`) vs. **`4.75 / 100k km²`** pooled across three US comparison regions (**59% lower**, RR = `0.4148`, 95% CI `[0.2458, 0.6735]`, `p = 0.0001312`; damaged-only RR = `0.3787`; fatal RR = `0.3025`). Driven by Gulf and California; against NE Atlantic alone (after removing `11` suspected placeholder rows), RR = `1.7044` (`95% CI [0.6702, 5.1381]`, `p = 0.3113`, inconclusive). | **NOT SUPPORTED** *(lower than pooled US comparison waters; unresolved vs. NE Atlantic)* |
| **2. "Compass Goes Crazy" / Agonic Line (`0°` Declination)** | NOAA NCEI WMM2025 + IGRF-14 (`1900-2026`, broad-scale main field, validated to `0.00497°` across 100 NOAA test points & `0.0°` vs archived NOAA API response) | The `0°` agonic line crossed the Triangle's exact `25°N` western edge in **`1957.27`** and passed west of the **Miami vertex** (exiting the entire polygon) in late **1964 (`1964.73`)**. In 2026 it sits at `91.987°W` at `25°N` in the Gulf of Mexico (**`737.9 miles`** from Miami). Triangle main-field declination is an ordinary `-7.32°` to `-14.41°`, with spatial gradient (`0.400°/100 km`) matching the surrounding North Atlantic geographic grid (`0.393°/100 km`) and slower annual drift (`0.049°/yr` vs `0.127°/yr`). | **MYTH** *(exited polygon in 1964.73; ordinary broad-scale main field)* |
| **3. Uniquely Extreme Waves & Storm Pressure Drops** | NOAA NDBC Historical Buoys (`2015-2024` UTC, 14 buoys, `136` station-years, `1,002,840` hourly wave observations, 1st valid reading/hr) | Strictly inside the Triangle (`2` buoys: `41046, 41047`): **`13.57`** hrs/10k with `H_s > 6 m` (all `6` Triangle-region buoys: **`21.37`**), vs. **`2.33`** in the Gulf and **`56.82`** in sampled US North Atlantic buoys. Sampled North Atlantic buoys log **4.2x higher** pooled `H_s > 6 m` exceedance rates (2.7x vs 6-buoy region), **7.8x higher** gust rates `> 20 m/s` (~44.7 mph), and **27.7x higher** 3-hour pressure-drop rates `<= -6 hPa` than the two interior buoys (station-level Mann-Whitney `p = 0.2667` interior / `p = 0.2571` 6-buoy region; `n=2` vs `n=4` has low statistical power). | **NOT UNIQUE** *(sampled N. Atlantic buoys have higher pooled rates)* |
| **4. Gulf Stream Gateway Rapidly Advects Surface Objects** | NOAA AOML Global Drifter Program 6-Hour QC (`DOI: 10.25921/7ntx-z961`, 2019-2024, `324,736` valid fixes across 4 boxes, non-overlapping 72h windows, full-window drogue stratification) | Along the **Florida Current / Gulf Stream core** bordering the Triangle's Miami-Bahamas western gateway (`25-30°N, 80.2-79.0°W`), drifters (`161` 72h windows, `70` drifters) show **median endpoint displacement `95.8 miles`** (90th-pct **`244.2 miles`**), with **`70.8%`** ending beyond a **50-mile radius** (**`80.3%`** for full-window 15 m drogued drifters, `n = 66` windows, `29` drifters). The Triangle's Sargasso interior is calm (median `31.1 mi`, `17.9%` > 50-mi radius), vs. Gulf (`41.1%`), NE Atlantic (`39.3%`), and California (`6.1%`, drogued `5.1%`). | **REAL** *(along Miami-Bahamas Gulf Stream gateway)* |

**Bottom line:** Across four primary US government datasets, NTSB-recorded offshore aviation accident density per km² is lower in the Bermuda Triangle than in pooled US comparison waters (driven by the Gulf of Mexico and California Coast, while remaining statistically unresolved against the Northeast Atlantic alone); broad-scale geomagnetic declination is ordinary and the `0°` agonic line exited the entire Triangle in late 1964 (`1964.73`); and sampled US North Atlantic buoys show higher pooled extreme-wave, gust, and 3-hour hourly-bin pressure-drop rates than Triangle buoys. The one real physical mechanism strongly supported by primary measurements is rapid advection in the **Florida Current / Gulf Stream gateway** bordering the Triangle's western Miami-Bahamas corridor.

---

## 1. Modality 1: NTSB Over-Water Aviation Accidents (2008-2026)

### Data & Method
- **Primary source:** Official NTSB Aviation Accident Database (`avall.zip` -> `avall.mdb`, exported `2026-12-01`), tables `events` (`31,551` rows; `27,025` valid geocoded `ev_type == 'ACC'` events from `2008-01-01` to `2026-11-23` after excluding `11` out-of-range/zero coordinate rows) and `aircraft` (joined on `ev_id` for `damage` in `SUBS`/`DEST` and US `N`-registration).
- **Consistent boundaries & offshore distance:** Straight lon/lat region edges were densified at `0.05°` spacing before projection to World Equal Earth (`EPSG:8857`) so open-water areas (`km²`) match the exact point-in-polygon boundaries. For each over-water event, the nearest Natural Earth 10m shoreline point was located in lon/lat and evaluated by WGS84 geodesic distance (`pyproj.Geod`) for the `> 5 km` offshore threshold (independent event-centered projection checks confirmed zero classification changes), with `> 5 km` open-water areas computed via region-centered Azimuthal Equidistant buffers.
- **Suspected ocean placeholder filter:** Open-ocean offshore (`> 5 km`) events clustering `>= 3` times within `1.0 km` of each other are excluded as suspected generic agency placeholders. This automatically detected and excluded **`11`** NE Atlantic offshore rows stacked near `(37.635°N, 72.861°W)` (a generic "Atlantic Ocean" coordinate used when exact coordinates are unknown; note that narrative inspection in referee review showed at least two discarded placeholder events, `ERA19LA180` and `ERA19TA120`, occurred in or near Bermuda Triangle waters).
- **Aircraft-damage stratification & missing-aircraft note:** Because NTSB `ACC` includes in-flight turbulence injuries with no aircraft damage (e.g., `DCA16CA001`), we report both all recorded accidents and damaged-aircraft accidents (`SUBS`/`DEST`). We exclude `acft_missing` rates because `avall.mdb` contains zero `'Y'` entries in `acft_missing` across 2009-2018.

### Results (Suspected Placeholders Excluded, Densified Open-Water Areas)

| Region | Open Water (`km²`) | All Over-Water (`N`) | Density / `100k km²` `[95% CI]` | Offshore `> 5 km` (`N`) | Offshore / `100k km²` `[95% CI]` | Offshore Damaged (`N` / rate) | Offshore Fatal (`N` / rate) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Bermuda Triangle** | 1,132,696.5 | 32 | 2.83 `[1.93, 3.99]` | 22 | 1.97 `[1.23, 2.98]` | 18 (`1.61`) | 5 (`0.45`) |
| **Gulf of Mexico** | 866,362.1 | 158 | 18.24 `[15.50, 21.31]` | 54 | 6.49 `[4.87, 8.46]` | 48 (`5.77`) | 17 (`2.04`) |
| **California Coast** | 280,217.1 | 41 | 14.63 `[10.50, 19.85]` | 17 | 6.29 `[3.66, 10.06]` | 16 (`5.92`) | 4 (`1.48`) |
| **Northeast Atlantic** | 538,078.9 | 63 | 11.71 `[9.00, 14.98]` | 6 | 1.16 `[0.42, 2.51]` | 5 (`0.96`) | 3 (`0.58`) |

- **Rate Ratios (Bermuda Triangle vs. Pooled Comparison Regions, `> 5 km` offshore, clean):**
  - All recorded accidents: `RR = 0.4148` (`95% CI [0.2458, 0.6735]`, `p = 0.0001312`; pooled comparison rate `4.75 / 100k km²`).
  - Damaged-aircraft accidents (`SUBS`/`DEST`): `RR = 0.3787` (`95% CI [0.2121, 0.6436]`, `p = 0.0001085`; pooled comparison rate `4.25 / 100k km²`).
  - Fatal accidents: `RR = 0.3025` (`95% CI [0.0901, 0.8087]`, `p = 0.01257`; pooled comparison rate `1.48 / 100k km²`).
  - Against Northeast Atlantic alone (`> 5 km` offshore, clean): `RR = 1.7044` (`95% CI [0.6702, 5.1381]`, `p = 0.3113`, statistically inconclusive).

### Limitations
1. **Reporting jurisdiction & downward bias in foreign waters:** NTSB leads investigations in US territory/waters and participates in foreign-led investigations involving US-registered or US-manufactured aircraft (`28/32` Triangle events are US `N`-registered). Non-US aircraft over Bahamian, Turks & Caicos, Bermudian, or high-seas waters are investigated by foreign authorities and may be omitted or lack coordinates in `avall.mdb`, biasing Triangle counts downward relative to US coastal waters.
2. **Area vs. flight-hour denominator:** Normalizing by open-water area (`km²`) does not measure per-flight-hour risk, because general-aviation traffic is much lower in the eastern Sargasso portion of the Triangle than along US coasts. These records show lower density of NTSB-recorded accidents per km² relative to pooled US comparison waters (driven by Gulf and California), without establishing lower per-flight-hour risk.

---

## 2. Modality 2: NOAA WMM2025 & IGRF-14 Broad-Scale Geomagnetic Audit (1900-2026)

### Data & Verification
- **Primary sources:** NOAA NCEI `WMM2025.COF` (epoch `2025.0`, degree 12) and `igrf14coeffs.txt` (`1900.0-2025.0` + `2025-2030` secular variation, degree 13).
- **Independent verification:** Our Schmidt quasi-normalized spherical harmonic synthesis (`src/run_audit.py`) matched all **100** official reference points in `WMM2025_TestValues.txt` with a maximum absolute declination error of **`0.00497°`** (within NOAA's `0.01°` table rounding), and matched the archived live NOAA Magnetic Field Calculator API response (`raw_sources/noaa_wmm_api_spotcheck.json`, `25.0°N, 71.0°W, 2025.0`) to **`0.0°`** (`-11.94678°` vs `-11.94678°`).

### Results
- **Agonic line (`0°` declination) exit timeline:**
  - At `25°N` (exact Triangle western edge `78.7213°W`), the `0°` contour drifted west from `75.125°W` (`1900`) to `77.729°W` (`1945`), exiting the `25°N` edge in **`1957.27`**.
  - At the **Miami vertex (`25.7617°N, 80.1918°W`)**, declination remained positive until **`1964.73`** (late 1964), when the `0°` agonic line exited the **entire Bermuda Triangle polygon**.
  - In **`2026.0`**, the `0°` agonic contour at `25°N` sits at **`91.987°W`** in the central Gulf of Mexico, **`1,187.6 km` (`737.9 miles`)** from Miami.
- **2026 Declination across the Triangle:** Miami `-7.32°`, Triangle Center `-12.33°`, San Juan `-13.67°`, Bermuda `-14.41°` (1° geographic grid range `-14.34°` to `-8.04°`).
- **2026 North Atlantic 1° geographic grid (land and ocean; Triangle `n=102` vs. outside `15°N-50°N, 85°W-10°W`, `n=2,634`):**
  - Mean spatial declination gradient: **`0.400° / 100 km`** inside Triangle vs. **`0.393° / 100 km`** outside (max `0.584°` vs `1.138° / 100 km`).
  - Mean annual secular variation: **`0.049° / yr`** inside Triangle vs. **`0.127° / yr`** outside.
- **Scope limitation:** WMM2025 and IGRF-14 model Earth's broad-scale main geomagnetic field (degree 12-13); they do not resolve localized crustal magnetic anomalies or transient geomagnetic storms.

---

## 3. Modality 3: NOAA NDBC Historical Buoy Wave, Wind & Pressure Audit (2015-2024)

### Data & Method
- **Primary source:** NOAA NDBC `stdmet` historical files (`2015-2024` strictly enforced in UTC), `136` station-years across `14` buoys, **`1,002,840`** total valid wave-hours.
- **Cadence & pairing controls:** Every station was standardized to the **first valid reading per UTC hour** (eliminating 10-minute vs. 60-minute hourly-maximum sampling bias). Wave steepness (`S = WVHT / (1.56 * DPD^2)`) was computed at each raw observation pairing `WVHT` with its exact same-timestamp `DPD` before hourly downsampling.
- **Polygon honesty:** Because only `41046` (East Bahamas) and `41047` (NE Bahamas) sit strictly inside the Miami-Bermuda-San Juan polygon while `41048, 41049, 41010, 41043` sit `110-240 km` outside its edges, we report BOTH **Triangle Interior (`2` buoys)** and **Triangle Region (`6` buoys)** alongside **Gulf of Mexico (`4` buoys)** and **North Atlantic (`4` buoys)**.

### Results (Rates per 10,000 Valid Observations)

| Group | Wave-Hours | Mean `H_s` (m) | Mean 99th-pct `H_s` (m) | Max `H_s` (m) | `H_s > 6 m` (rate / 10k) | `H_s > 8 m` (rate / 10k) | Steep Sea Proxy* (rate / 10k) | Gust `> 20 m/s` (~44.7 mph) (rate / 10k) | `ΔP <= -6 hPa / 3h` (rate / 10k) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Triangle Interior (2: `41046, 41047`)** | 161,434 | 1.687 | 4.25 | 12.28 | **13.57** | 2.91 | 1.80 | **10.63** | **1.22** |
| **Triangle Region (6: interior + perimeter)** | 462,858 | 1.720 | 4.48 | 13.42 | **21.37** | 4.13 | 2.01 | **19.44** | **2.05** |
| **Gulf of Mexico (4)** | 257,674 | 1.070 | 3.41 | 10.76 | **2.33** | 0.31 | 1.16 | **11.94** | **0.77** |
| **North Atlantic (4)** | 282,308 | 1.713 | 5.35 | 13.03 | **56.82** | 7.05 | 9.49 | **82.98** | **33.80** |

*Note on steep sea proxy:* `H_s >= 4.0 m` and `S >= 0.045`. Hourly `stdmet` measures bulk significant wave height (`WVHT`) and hourly barometric pressure (3-hour pressure drops are computed across hourly bins three hours apart after taking the first valid reading per UTC hour), so it cannot directly count individual 20-minute rogue crests or sub-hourly micro-squalls.

- **Station-level Mann-Whitney U tests (`H_s > 6 m` rate):**
  - Triangle Interior (2) vs. Gulf (4): `U = 8.0, p = 0.1333` (minimum attainable two-sided p for `2 vs 4` is `2/15 = 0.1333`, so this station test has no power); vs. North Atlantic (4): `U = 1.0, p = 0.2667`.
  - Triangle Region (6) vs. Gulf (4): `U = 23.0, p = 0.019`; vs. North Atlantic (4): `U = 6.0, p = 0.2571`.
- **Takeaway:** Sampled US North Atlantic buoys exhibit **4.19x higher** pooled `H_s > 6 m` exceedance rates, **7.81x higher** gust rates `> 20 m/s`, and **27.7x higher** 3-hour storm pressure-drop rates than the two interior Triangle buoys (`2.66x`, `4.27x`, and `16.5x` vs. the 6-buoy Triangle region).

---

## 4. Modality 4: NOAA AOML Global Drifter Program Currents & 72-Hour Displacement (2019-2024)

### Data & Method
- **Primary source:** NOAA AOML Global Drifter Program 6-Hour QC interpolated satellite-tracked drifters (`drifter_6hour_qc`, DOI: `10.25921/7ntx-z961`), `2019-2024`, **`324,736`** valid 6-hour position fixes across 4 regional bounding boxes, including `drogue_lost_date`.
- **72-hour displacement & full-window drogue stratification:** Trajectories were tracked within each downloaded regional box using sequential non-overlapping 72-hour windows (`step = 12` six-hour intervals; adjacent windows may share an endpoint) starting inside each target corridor. For drogued strata, the 15 m drogue is required to remain intact across the **entire 72-hour window** (`i..i+12`). We report **endpoint displacement at 72h** and **maximum radial excursion observed at 6-hour fixes within 72h** relative to a **50-mile radius (`80.467 km`)**. Because trajectories leaving an outer download box before 72 hours are unobserved and excluded, all regional percentages are conditional on having a complete 72-hour trajectory within the download box.

### Results

| Region (Stratum) | 6h Fixes | 72h Windows (`N` drifters) | Drogued Share | Mean Speed (`m/s`) | Max Speed (`m/s` / `mph`) | Median 72h Endpoint (`mi` / `km`) | 90th-pct 72h Endpoint (`mi` / `km`) | End `> 50-mi` Radius | Ever `> 50-mi` Radius |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Florida Current / Gulf Stream Core (All)** | 1,530 | 161 (70) | 38.2% | 0.803 | 2.52 / 5.64 | 95.8 mi (154.2 km) | 244.2 mi (393.0 km) | 70.8% | 71.4% |
| **Florida Current / Gulf Stream Core (Full-Window Drogued 15 m)** | 584 | 66 (29) | 100.0% | 0.883 | 2.36 / 5.27 | 112.4 mi (180.9 km) | 264.0 mi (424.9 km) | 80.3% | 80.3% |
| **Bermuda Triangle Polygon (All)** | 112,106 | 9,557 (230) | 17.0% | 0.251 | 2.53 / 5.66 | 31.1 mi (50.0 km) | 58.9 mi (94.8 km) | 18.2% | 18.4% |
| **Bermuda Triangle Polygon (Full-Window Drogued 15 m)** | 19,024 | 1,617 (54) | 100.0% | 0.225 | 2.29 / 5.11 | 28.2 mi (45.4 km) | 54.9 mi (88.3 km) | 14.3% | 14.5% |
| **Bermuda Triangle Sargasso Interior (All, E of 76°W)** | 109,098 | 9,314 (211) | 16.9% | 0.249 | 2.53 / 5.66 | 31.1 mi (50.0 km) | 58.5 mi (94.1 km) | 17.9% | 18.1% |
| **Gulf of Mexico (All)** | 21,805 | 1,725 (118) | 11.7% | 0.413 | 2.50 / 5.59 | 41.5 mi (66.7 km) | 123.1 mi (198.1 km) | 41.1% | 41.4% |
| **Gulf of Mexico (Full-Window Drogued 15 m)** | 2,557 | 203 (17) | 100.0% | 0.386 | 1.96 / 4.38 | 31.2 mi (50.2 km) | 134.0 mi (215.7 km) | 35.0% | 35.0% |
| **Northeast Atlantic (All)** | 37,177 | 2,857 (176) | 39.3% | 0.475 | 2.83 / 6.33 | 39.5 mi (63.5 km) | 124.7 mi (200.7 km) | 39.3% | 41.4% |
| **Northeast Atlantic (Full-Window Drogued 15 m)** | 14,609 | 1,148 (64) | 100.0% | 0.373 | 2.78 / 6.21 | 28.7 mi (46.1 km) | 103.3 mi (166.2 km) | 26.3% | 28.2% |
| **California Coast (All)** | 55,619 | 4,457 (189) | 81.8% | 0.167 | 2.60 / 5.82 | 20.9 mi (33.6 km) | 44.1 mi (71.0 km) | 6.1% | 6.1% |
| **California Coast (Full-Window Drogued 15 m)** | 45,476 | 3,652 (158) | 100.0% | 0.158 | 2.60 / 5.82 | 20.0 mi (32.1 km) | 42.1 mi (67.8 km) | 5.1% | 5.1% |

### Interpretation & Caveats
- The Bermuda Triangle spans **two distinct regimes**: a slow **Sargasso Sea interior** (median `31.1 mi` in 72h; full Triangle polygon `18.2%` ending beyond a 50-mile radius, below Gulf `41.1%` and NE Atlantic `39.3%`), bordered along its western **Miami-Bahamas gateway** by the **Florida Current / Gulf Stream core** (`25-30°N, 80.2-79.0°W`, largely just west of the Miami-Bermuda rhumb line), where drifters show a **median 72h endpoint displacement of `95.8 miles`** (`112.4 miles` for full-window 15 m drogued drifters) and **`70.8%`** (**`80.3%`** drogued) end beyond a 50-mile radius.
- **Drogue & debris caveat:** Requiring full-window 15 m drogue integrity confirms rapid Florida Current advection is not an undrogued-windage artifact (`80.3%` vs `5.1%` off California, `26.3%` NE Atlantic, `35.0%` Gulf). Drifter displacement measures 6-hourly satellite-tracked buoy motion rather than direct aircraft debris escape probability; floating surface wreckage also experiences direct windage and Stokes drift.

---

## 5. Provenance, Checksums & AI Disclosure

- `raw_sources/SHA256SUMS.txt` records SHA-256 hashes for all 165 primary downloaded files (`avall.zip`, `igrf14coeffs.txt`, `WMM2025COF.zip`, `noaa_wmm_api_spotcheck.json`, 136 NDBC `.txt.gz` files, 24 GDP `.csv` files, and `ne_10m_land.shp`).
- `src/download_data.py` downloads all NOAA NDBC and AOML GDP ERDDAP files and exports NTSB tables from `avall.mdb`.
- `src/run_audit.py` reproduces `results/bermuda_v2_audit.json` end-to-end (~20 s), and `src/build_report.py` populates all tables in `REPORT.md` directly from the JSON.
- **AI disclosure:** Analysis scripts, data processing, and independent cross-lab adversarial refereeing were executed with AI research agents (`Gemini`, `Claude Opus 5.6`, `GPT-6.3 Astra`) under the direction and verification of Ricardo Pinho.
