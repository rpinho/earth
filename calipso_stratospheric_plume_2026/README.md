# NASA CALIPSO Space LiDAR Audit: 2022 Hunga Tonga Stratospheric Plume and Five Extreme Injections (2015-2023)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25774916.svg)](https://doi.org/10.5281/zenodo.25774916)

Reproducible quantitative audit of the January 15, 2022 Hunga Tonga-Hunga Ha'apai stratospheric aerosol plume and four comparative extreme stratospheric injections (2020 Australian Black Summer wildfire pyroCb, 2019 Raikoke eruption, 2015 Calbuco eruption, and 2017 Pacific NW/BC wildfire pyroCb) using primary NASA CALIPSO space LiDAR datasets:

- **CALIPSO L2 V5-00** (`CAL_LID_L2_05kmAPro-Standard-V5-00`, 193 nighttime orbits, Jan 10-31, 2022; DOI `10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00`)
- **CALIPSO L3 V2-00** (`CAL_LID_L3_Stratospheric_APro-Standard-V2-00`, 100 available monthly profiles, Jan 2015-Jun 2023; DOI `10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00`)

![NASA CALIPSO Space LiDAR Audit Card](figures/calipso_hunga_tonga_card_v3.png)

## Key Verified Findings (Dual Blind Cross-Lab Referee `VERDICT: ACCEPT`)

- **Pre-Eruption Control:** `0/74` nighttime orbits in the Jan 10-14 CMR window (`0/53` strictly pre-Jan 13 15:20 UTC via `Profile_UTC_Time`) met the true `>= 20`-profile contiguous stratospheric plume detector.
- **Westward Transit (Jan 16-19):** `5/43` orbits intercepted contiguous runs (`25-98` profiles, peak run sAOD `2.268`, peak backscatter `0.0264 km^-1 sr^-1`), drifting west at **`20.78 +/- 4.46 deg/day`** (`25.2 m/s` = `90.6 km/h`, `p = 0.0186`, `R^2 = 0.879` across all 5 intercepts; daily-max `23.62 deg/day` = `103.0 km/h`).
- **Particle Shape:** **`96.37%`** of non-negative PDR bins (`2,366/2,455`; median PDR `0.0111`) had `PDR < 0.05`, indicating predominantly spherical particles. High-PDR bins (`>= 0.10`) sat lower in `5/5` orbits (pooled median `+0.81 km`; orbit-clustered 95% CI `[-0.63, +2.51] km`, suggestive).
- **8.5-Year Comparative Audit:** Against a 21-month pre-Ambae SH/tropical reference (`2016-07` to `2018-03`), Hunga Tonga reached an operational 5-sigma zonal-mean detection height of **`29.71 km`** (`@0.10` ASR anomaly; `29.35 km` `@0.15`), roughly `9.3-11.1 km` higher in monthly zonal scans than Australian Black Summer (`20.37 km`), Calbuco (`19.29 km`), and Raikoke (`18.57 km`). After documenting an Apr-Aug 2022 L3 valid-bin coverage dropout (`48-72%` valid), Hunga Tonga remained **`2.65x`** above pre-Ambae baseline in June 2023 (`+16` calendar months post-peak, normal `0.825` coverage), compared to `1.18x-1.27x` for Australia, Calbuco, and Raikoke (`t_1/2 = 2.87-4.26 mo`, `R^2 = 0.924-0.956`).

## Contents

- `REPORT.md` - Complete peer-reviewed-style scientific report (generated programmatically from JSONs via `scripts/06_generate_report.py`).
- `scripts/` - Full end-to-end acquisition (`01`), L2 orbit audit (`02`), L3 comparative audit (`03`), card renderer (`04`), video renderer (`05`), and report generator (`06`).
- `results/` - Reproducible JSON outputs (`l2_hunga_tonga_audit.json`, `l3_comparative_audit.json`).
- `raw_sources/download_manifest.json` - Per-file granule names, byte sizes, SHA-256 hashes, and NASA OPeNDAP URLs for all 100 L3 and 193 L2 files.
- `referee/` - Full blind adversarial referee logs from Claude Opus 5.6 and GPT-6.3 Astra (Rounds 1-3, final dual `VERDICT: ACCEPT`).
- `figures/calipso_hunga_tonga_card_v3.png` - 4:3 lossless `pal256` publication figure.

## AI Disclosure

Analysis scripts, independent verification, and blind cross-lab adversarial refereeing were executed by AI coding agents under Ricardo Pinho's direction.
