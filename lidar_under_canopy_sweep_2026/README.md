# USGS 3DEP Bare-Earth LiDAR Under-Canopy Visualization & Detection Sweep (2026)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25728743.svg)](https://doi.org/10.5281/zenodo.25728743) [![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

> **Summary:** Using free, public **USGS 3D Elevation Program (3DEP) Bare-Earth DEMs** (`float32` GeoTIFF exported via `3DEPElevation/ImageServer` with local Web Mercator scale correction `half_wm = half_ground_m / cos(lat)` for `1.0 m/px` and `2.0 m/px` nominal ground spacing) paired 1:1 with Esri World Imagery, we (1) conduct a forensic geometric audit of the viral Maurepas Swamp, Louisiana site (`30.151633, -90.597721`), and (2) run an automated `30 km²` multi-region under-canopy computer-vision sweep across 5 dense-canopy US landscapes (`30/30` tiles succeeded; full table in [`results/sweep_catalog.json`](results/sweep_catalog.json)).

![Satellite vs. Bare-Earth LiDAR Reveal](figures/usgs_3dep_under_canopy_reveal_v1.png)

## 1. Track 1: Forensic Audit of Maurepas Swamp, Louisiana (`30.151633, -90.597721`)

- **Location:** St. John the Baptist Parish, Louisiana (Maurepas Swamp Wildlife Management Area, near historic Garyville/Lutcher cypress mill hubs).
- **Imagery Greenness Estimate:** `99.52%` green forest pixels in Esri World Imagery (`mean GRVI = (G - R)/(G + R) = +0.2877`; `canopy_frac` counts dark-to-medium green pixels with `G >= 0.95*R`, `G >= 1.05*B`, `R < 140`, `G < 160` in Maurepas and `G >= 0.90*R`, `G >= 1.02*B`, `R < 135`, `G < 155`, `B < 125` in the 30-tile sweep; see [`results/maurepas_audit.json`](results/maurepas_audit.json)).
- **Elevation Range (`1.6 km × 1.6 km` at `1.0 m/px`):** `0.330 m` to `1.637 m` NAVD88; 5th-to-95th percentile relief is **`18.9 cm`** (`0.553 m` to `0.742 m`).
- **Linear-Feature Geometry** ([`src/measure_maurepas_verified.py`](src/measure_maurepas_verified.py), [`results/maurepas_verified_runs.json`](results/maurepas_verified_runs.json); fixed `rng=42` Probabilistic Hough segments `>= 140 m` with `>= 55%` despeckled LRM occupancy; excludes the winding bayou channel `LRM < -0.15 m` plus a `25 m` levee buffer from both the detection mask and all perpendicular relief transects, and excludes the modern southern dredged canal corridor `y > 2,400 m, 85°–115°` in the 3 km tile):
  - **Inner `1.6 km × 1.6 km` (`1.0 m/px`, nested inside the 3 km tile; counts overlap and are not additive):** **28** candidate linear segments (`>= 140 m`; lengths describe detected segments, not necessarily whole logging runs), median length **188.1 m (617 ft)**, p90 **238.4 m**, max **395.4 m (1,297 ft)**, median inter-run spacing **34.8 m (114 ft)**, levee-clean median cross-section relief **6.8 cm** (max **11.5 cm**).
  - **Wider `3.0 km × 3.0 km` (`2.0 m/px`):** **93** candidate linear segments (excluding 102 pre-deduplication southern dredged-canal sub-segments, leaving only 2 segments in the 90°–100° bin), median length **185.3 m (608 ft)**, p90 **246.6 m**, max **425.7 m (1,397 ft)** (touches eastern tile boundary, so length is a lower bound), median spacing **61.0 m (200 ft)**, levee-clean median cross-section relief **6.9 cm** (max **12.1 cm**).
- **Null-Transect Contrast vs. QL2 Vertical Noise:** Although median scar relief (`6.8–6.9 cm`) is below the `10 cm` non-vegetated single-point RMSEz specification for USGS QL2 LiDAR (and vegetated error is typically larger), coherent median averaging along `>= 140 m` segments suppresses uncorrelated noise. Across 200 random interior 180 m swamp transects outside the bayou buffer, null relief is **1.27 cm** median (`2.67 cm` p95) at 1 m and **1.24 cm** median (`3.19 cm` p95) at 2 m — placing the detected linear scars **`5.35×–5.56×`** above the random background median and **`> 2×`** above the 95th percentile (`2.55×` at 1 m, `2.16×` at 2 m). Because candidates were selected on LRM, this measures contrast against random swamp background rather than a detector false-positive rate; spatially correlated ground-classification or interpolation error is not excluded.
- **Historical Context:** Consistent with regional late-19th to early-20th century (**1890s–1920s**) **steam-powered cypress pullboat logging runs** documented across the Maurepas/Pontchartrain cypress swamps (Mancil, 1972, *An Historical Geography of Industrial Cypress Lumbering in Louisiana*, LSU; CPRA/USGS Maurepas Swamp project reports). Site-specific timber-company deeds and exact pullboat anchor dates at `30.151633, -90.597721` are not independently verified here; attribution is based on regional historical geography and morphology consistent with pullboat logging (straight fan/parallel drag scars radiating from bayou banks with centimeter-scale spoil/trough relief).

## 2. Track 2: Automated `30 km²` Multi-Region 3DEP Under-Canopy Sweep

We scanned **30** `1 km × 1 km` tiles (`30 km²` total exported at `1.0 m/px` via the multi-resolution USGS 3DEP dynamic ImageServer, `half_wm = 500 / cos(lat)`; all 30 tiles succeeded and are archived in [`results/sweep_catalog.json`](results/sweep_catalog.json)) across 5 dense-canopy US regions using Local Relief Models (LRM at `sigma = 5 m` and `18 m`), 4-azimuth multi-directional hillshades, and deterministic CV detectors (`rng=42`; [`src/scan_3dep_lidar.py`](src/scan_3dep_lidar.py), [`src/measure_top_sites.py`](src/measure_top_sites.py), [`results/top_sites_verified.json`](results/top_sites_verified.json)).

### Featured Under-Canopy Sites

| Site | Coordinates | Region | Greenness (`canopy_frac`) | Quantitative LiDAR Measurement (Automated, Unfield-Checked) | Registry / Status |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Maurepas Swamp, LA** | `30.1516, -90.5977` | Louisiana Swamps | `99.5%` | 28 (`1.6×1.6 km`) / 93 (`3×3 km`, canal excluded) candidate linear segments; 6.8–6.9 cm levee-clean median relief (null: 1.24–1.27 cm) | Known historic cypress logging landscape (Maurepas Swamp WMA) |
| **Catoctin Mountain, MD** | `39.5850, -77.4550` | Appalachian Forests | `99.5%` | **117** candidate flat-bench anomalies (`1 km²`, automated slope-bench detector; median relief `1.04 m`); visual LRM inspection also shows connecting historic haul-road traces | Known historic industrial landscape (adjacent to NRHP Catoctin Furnace Historic District) |
| **Fort Hill, OH** | `39.1155, -83.4045` | Ohio River Valley | `100.0%` | Hopewell hilltop enclosure (`2.95 m` p95 upper-plateau ridge LRM relief; `57,791 m²` threshold-derived `LRM > 0.8 m` upper-plateau ridge area, which includes natural escarpment rim alongside the embankment; literature: ~2.6 km wall, 33 gateways) | Known preserved NRHP Hopewell site (Fort Hill State Memorial, Ohio History Connection) |
| **San Felasco Hammock, FL** | `29.7350, -82.4550` | FL/GA Karst | `97.8%` | **31** closed karst depressions `>= 1.0 m` deep (`1 km²`), max depth **7.04 m (23 ft)**, max equiv. diameter **94.8 m** | Known protected karst preserve (San Felasco Hammock Preserve State Park) |
| **Quabbin Forest (Prescott), MA** | `42.4450, -72.3450` | New England Forests | `66.9%*` | `0.37 m` p98 fine LRM relief; visual LRM inspection shows rectangular stone-wall pasture grids, abandoned carriage roads & cellar-hole foundations | Known historic ghost town (Prescott, MA, disincorporated 1938 for Quabbin Reservoir) |

*\*Esri imagery over Prescott, MA is a leaf-off seasonal capture over deciduous regrowth forest; the `97.8%–100.0%` values for the 4 leaf-on sites shown in the Reveal Card and Prescott's `66.9%` value are imagery-based greenness estimates (`canopy_frac`), not field-measured canopy closure.*

> **Attribution & Scope Note:** Every featured site above is a **known, documented historic, archaeological, or geological landscape** — not an "undiscovered lost city." Automated counts (e.g., Catoctin's 117 flat-bench candidates, Maurepas's Hough segments, Fort Hill's thresholded upper-plateau ridge area) are reproducible CV measurements on USGS 3DEP DEMs rather than field-excavated inventories. Native 1-meter vs. resampled source resolution and vertical RMSE depend on the underlying 3DEP project tiles served dynamically by `3DEPElevation/ImageServer`; SHA-256 hashes of the archived Maurepas GeoTIFFs are recorded in `results/maurepas_verified_runs.json`.

## 3. Reproducibility

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install numpy scipy pillow matplotlib tifffile requests scikit-image
python3 src/audit_maurepas.py
python3 src/measure_maurepas_verified.py
python3 src/scan_3dep_lidar.py
python3 src/measure_top_sites.py
python3 src/render_reveal_card.py
```

## 4. Data, License Scope & AI Disclosure

- **Primary Data & License Scope:** USGS 3D Elevation Program (3DEP) Dynamic Bare-Earth DEM (`elevation.nationalmap.gov`, public domain) and Esri World Imagery (`server.arcgisonline.com`). **CC BY 4.0 applies strictly to our original text, code, derived JSON measurements, and LiDAR renderings; Esri World Imagery panels in the figure remain subject to Esri's terms of use with attribution.** Note that legacy filenames containing `verified` (`measure_maurepas_verified.py`, `maurepas_verified_runs.json`, `top_sites_verified.json`) refer to computationally checked outputs, not field-excavated ground truth.
- **AI Disclosure:** Code, CV detection pipelines, figure rendering, and cross-lab adversarial verification were assisted by AI coding agents under human-defined scientific verification rules; all elevation data and imagery were fetched from live USGS/Esri servers, and all derived measurements are deterministic (`rng=42`) for the archived tiles.
