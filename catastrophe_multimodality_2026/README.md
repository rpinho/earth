# Multi-Modality Spaceborne Sensor Audit of North Atlantic Hurricane Rapid Intensification (2020-2024)

**Can fusing three independent spaceborne physical sensors (geostationary lightning, convective rainfall coverage, and prior-day sea surface temperature) improve 24-hour detection of Hurricane Rapid Intensification over best-track persistence?**

![Multi-Modality Hurricane Rapid Intensification Summary Card](assets/hurricane_ri_multimodality_card_v3.png)

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) | **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) | **Zenodo DOI:** [`10.5281/zenodo.25776249`](https://doi.org/10.5281/zenodo.25776249) | **License:** CC-BY-4.0

---

## Executive Summary

We audited **1,338 over-water six-hourly tropical storm and hurricane fixes** across **91 North Atlantic tropical cyclones (2020-2024)**, combining **17,952 raw official NOAA primary files (9,798,033,934 bytes; 9.80 GB)** from four independent public sources:

1. **Best-Track & Persistence Baseline (`NOAA NHC HURDAT2`)**: post-season reanalyzed wind speed `V_max(t)`, prior 12-hour intensity change `dV_12h`, center position `(lat, lon)`, 6-hour translation speed, and day-of-year seasonality.
2. **Spaceborne Optical Lightning (`NOAA GOES-16 GLM-L2-LCFA`)**: up to 15 consecutive 20-second frames ending at or within `0.5 s` of `t` (nominal `[t - 5 min, t]`, 16,533 files; 17 of 1,338 fixes had 10-14 frames, and 5 non-RI fixes included older frames starting `> 5 min` before `t` from the preceding hour) measuring inner-core (`0-100 km`) and outer-band (`100-300 km`) flash rates, inner/outer ratio, `log10(1 + energy * 1e12)`-transformed inner-core optical energy, and mean flash area.
3. **Spaceborne Thermal-IR Convective Rainfall (`NOAA GOES-16 ABI-L2-RRQPEF`)**: nearest full-disk 2-km quantitative precipitation scan ending strictly at or before `t` (1,098 files; 1 scan ended `> 20 min` before `t`) measuring inner-core (`0-100 km`) mean/95th-percentile rain rate, heavy-rain area fractions (`>= 2` and `>= 5 mm/hr`), outer-band mean rain rate, and **8-octant active-rain coverage** (fraction of 8 azimuthal octants with mean rain `>= 2 mm/hr`).
4. **Ocean Surface Thermal State (`NOAA NCEI OISST v2.1 AVHRR`)**: prior-day (`t - 1 day`, 320 daily final retrospective files) 0.25-degree sea surface temperature (`SST`), `SST` anomaly, and excess above `26.5 C` within `0-100 km` of the storm center.

### Core Findings (Out-of-Sample, Storm-Clustered Inference, `B = 10,000`)

- **Main Positive Finding (Robust Across 5/5 Seasons in Linear Models):** Adding GOES-16 GLM lightning to best-track persistence (`B0_plus_GLM`) lifts 5-fold Leave-One-Season-Out (LOSO) AUROC for 24-hour Rapid Intensification (`RI >= 30 kt/24h`, `N = 101` RI fixes across `29` storms) from **0.7038** `[0.6092, 0.7813]` to **0.7491** `[0.6670, 0.8179]` (**`Delta AUROC = +0.0453`**, fixed-prediction storm-clustered bootstrap **`p = 0.0010`**, BH-FDR **`q = 0.0045`** across 9 LOSO ablations). It improves over `B0_Track` in **all 5 seasons** (`2020-2024`, including a small `+0.0025` edge in 2022), lifts Recall at 10% FPR from **25.7% to 35.6%** (`+9.9 pp`), lifts **RI-onset-only AUROC** (first RI fix per storm, `29` onsets) from **0.6280 to 0.6874** (`+0.0594`), and remains significant at alternative RI thresholds (`RI >= 25 kt`: `+0.0340, p = 0.0010`; `RI >= 35 kt`: `+0.0410, p = 0.0030`). In nonlinear gradient-boosted trees (`HistGradientBoostingClassifier`), `B0_plus_GLM_HGB` shows a smaller, borderline lift (`0.7374 vs 0.7172`, `Delta AUROC = +0.0201`, `p = 0.0680`).
- **Negative Lightning Weights & Exploratory Matched-Control Audit:** Lightning alone (`M1_GLM_only`) performs at chance (**AUROC = 0.4977**). In both the headline `B0_plus_GLM` model (`glm_log_energy_inner = -0.6045`, `glm_log_rate_outer = -0.3338`) and `FULL_Fusion` (`-0.6115`, `-0.3263`), inner-core `log10` optical energy and outer-band flash rate carry negative weights, indicating that *lower* lightning activity conditional on intensity and location is associated with subsequent RI in this dataset. In exploratory 1:2 matched negative controls (`99` RI fixes vs `198` non-RI fixes from different storms matched on wind speed `61.31 vs 61.39 kt`, latitude `19.02 vs 19.55 N`, and day-of-year `264.67 vs 264.96`, spanning `53` unique storms with `19` appearing in both roles; note unmatched prior 12-hour intensification `dV_12h` remained higher in RI fixes at `10.00 vs 5.57 kt`), **all-storm cluster bootstrapping (`B = 10,000`)** shows nominal (`p < 0.05`) differences that do **not** survive 12-feature BH-FDR (`q = 0.1362`): 8-octant active-rain coverage is `+0.1092` higher (`0.8485 vs 0.7393`, `p = 0.0212`), outer-band lightning rate is lower (`mean 1.8061 vs 3.6296`, `median 0.4 vs 0.7 flashes/min`, `p = 0.0372`), mean `log10`-transformed inner-core lightning optical energy is lower (`0.0400 vs 0.0852`, `p = 0.0400`), and prior-day SST is `+0.3511 C` warmer (`29.2612 vs 28.9101 C`, `p = 0.0914`, not significant). Prior tropical-cyclone lightning studies report mixed, radius-dependent relationships between inner-core versus outer-band lightning and intensification (DeMaria et al. 2012; Stevenson et al. 2018); because our audit does not include a vertical wind shear baseline, we treat the negative GLM weights as an empirical predictive signal rather than a proven physical mechanism.
- **Honest Null in Pooled 5-Year LOSO for Full 21-Feature Fusion & Trees:** Full 3-sensor + best-track fusion (`FULL_Fusion`, 21 features) improves over `B0_Track` in **4 of 5 seasons** and clears BH-FDR in the **chronological 2023-2024 holdout** trained on `2020-2022` (`0.6766 -> 0.7998`, `Delta AUROC = +0.1231`, `p = 0.0110`, BH-FDR `q = 0.0420`; `Sensors_3mod_only` reaches `0.8114`, `p = 0.0448`, `q = 0.0806`). Applying strictly `2020-2022` training-fold 10%-FPR thresholds to all **five major 2024 RI hurricanes** (`24` RI fixes total across Beryl `7`, Helene `2`, Kirk `4`, Milton `7`, and Rafael `4`), alerts rise from `8/24` (`B0_Track` at **7.0% realized holdout FPR**: `0/7, 0/2, 0/4, 4/7, 4/4`) to `12/24` (`B0_plus_GLM` at **6.8% realized holdout FPR**: `0/7, 1/2, 1/4, 6/7, 4/4`) and `17/24` (`FULL_Fusion` at **18.9% realized holdout FPR**: `4/7, 1/2, 1/4, 7/7, 4/4`), showing that `FULL_Fusion`'s higher raw alert count largely reflects calibration drift / higher realized false-alarm rate under 2023-2024 SST warming, whereas `B0_plus_GLM` holds a `6.8%` FPR. In **pooled 5-fold LOSO**, `FULL_Fusion` (`0.7305`, `Delta AUROC = +0.0267`, `p = 0.5021`, `q = 0.6456`) does **not** clear statistical significance over `B0_Track`, and `FULL_Fusion_HGB` (`0.6651 vs 0.7172`, `Delta AUROC = -0.0521`, `p = 0.1859`) shows no nonlinear gain.

---

## Cohort, Data Provenance & Timestamp Audit

| Stage | Count | Notes |
|---|---:|---|
| `HURDAT2` 6-hourly fixes (`2020-2024`, `V_max >= 34 kt`, GOES-16 FOV `lat [5,45]`, `lon [-115,-20]`) | 1,698 | Logged in `rigor_checks.json` before `t+24h` filter |
| Persistent tropical target filter (`status(t+24h)` in `{TD, TS, HU}`) | 1,406 | Excludes 292 fixes (`96` missing `t+24h` + `196` non-tropical at `t+24h`) |
| Over-water filter (`OISST` ocean pixel fraction `>= 0.50` within `100 km`) | 1,355 | Excludes inland/landfall fixes |
| Valid `GOES-16 ABI-L2-RRQPEF` (`DQF == 0` valid fraction `>= 0.50` within `100 km`) | 1,341 | 1,098 full-disk scans |
| Complete 3-sensor cohort (`GLM >= 10` frames; 17 fixes have 10-14 frames) | **1,338** | **91 storms, 101 RI fixes (7.55%) across 29 RI storms** |

### Primary Sources & Sub-Second / Staleness Audit (`scripts/06_rigor_checks.py`)

| Source | Official Endpoint | Files Hashed | Raw Bytes | Timing & Staleness Audit |
|---|---|---:|---:|---|
| NOAA NHC HURDAT2 | `nhc.noaa.gov/data/hurdat/hurdat2-1851-2024-040425.txt` | 1 | 7,034,638 | Retrospective post-season best-track |
| NOAA NCEI OISST v2.1 | `ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr/` | 320 | 502,833,699 | `0` obs dates `>= fix date` (final retrospective v2.1 product) |
| NOAA GOES-16 ABI-L2-RRQPEF | `noaa-goes16.s3.amazonaws.com/ABI-L2-RRQPEF/` | 1,098 | 1,808,111,166 | `0` scans ending `> 0.0 s` after `t`; `1` scan ended `> 20 min` before `t` |
| NOAA GOES-16 GLM-L2-LCFA | `noaa-goes16.s3.amazonaws.com/GLM-L2-LCFA/` | 16,533 | 7,480,054,431 | `0` files ending `> 0.5 s` after `t` (`63` end `0.3-0.5 s` past `t`); `80` files across `9` timestamps started `> 5 min` before `t` (`5` analyzed non-RI fixes, `0` RI fixes) |
| **Total** | | **17,952** | **9,798,033,934 (9.80 GB)** | Full SHA-256 manifests in `raw_sources/manifest_*.jsonl` |

---

## Main Results

### 1. Primary 5-Fold Leave-One-Season-Out (LOSO) Ablation (`L2 Logistic Regression`, `N = 1,338`, `B = 10,000` Storm-Clustered Bootstraps)

| Model | AUROC [95% CI] | PR-AUC | Recall @ 10% FPR | Delta AUROC vs B0 | Cluster-Boot `p` | BH-FDR `q` |
|---|---:|---:|---:|---:|---:|---:|
| `B0_Track` (Best-track persistence) | 0.7038 `[0.6092, 0.7813]` | 0.1425 | 25.7% | Reference | - | - |
| `M1_GLM_only` (Lightning alone) | 0.4977 `[0.4334, 0.5635]` | 0.0699 | 2.0% | -0.2061 | 0.0008 | 0.0045 |
| `M2_ABI_only` (Convective rain alone) | 0.6364 `[0.5791, 0.6952]` | 0.1075 | 14.9% | -0.0674 | 0.2232 | 0.4831 |
| `M3_OISST_only` (Prior-day SST alone) | 0.5990 `[0.5008, 0.6935]` | 0.1044 | 18.8% | -0.1048 | 0.0478 | 0.1434 |
| `Sensors_3mod_only` (GLM + ABI + OISST, no track) | 0.7034 `[0.6234, 0.7792]` | 0.1671 | **40.6%** | -0.0004 | 0.9935 | 0.9935 |
| **`B0_plus_GLM` (Best-track + Lightning)** | **0.7491 `[0.6670, 0.8179]`** | **0.1758** | **35.6%** | **+0.0453** | **0.0010** | **0.0045** |
| `B0_plus_ABI` (Best-track + Convective rain) | 0.7266 `[0.6497, 0.7967]` | 0.1537 | 26.7% | +0.0228 | 0.4738 | 0.6456 |
| `B0_plus_OISST` (Best-track + Ocean SST) | 0.6741 `[0.5775, 0.7549]` | 0.1248 | 20.8% | -0.0297 | 0.2684 | 0.4831 |
| `B0_plus_ABI_OISST` (Best-track + Rain + SST) | 0.6885 `[0.5978, 0.7722]` | 0.1464 | 25.7% | -0.0152 | 0.7857 | 0.8839 |
| `FULL_Fusion` (Best-track + GLM + ABI + OISST) | 0.7305 `[0.6477, 0.8047]` | 0.1780 | 29.7% | +0.0267 | 0.5021 | 0.6456 |

### 2. Year-by-Year LOSO AUROC (`loso_yearly`) & Chronological 2023-2024 Holdout (Subset of 5 Key Models; All 9 Tested Models in `analysis_summary.json`)

| Season / Split | `N` (RI) | `B0_Track` | `B0_plus_GLM` | `B0_plus_ABI` | `Sensors_3mod_only` | `FULL_Fusion` |
|---|---:|---:|---:|---:|---:|---:|
| 2020 (LOSO) | 369 (34) | 0.7831 | **0.7998** | 0.7213 | 0.7142 | 0.7371 |
| 2021 (LOSO) | 236 (16) | 0.7866 | **0.8347** | 0.8111 | 0.7741 | **0.8415** |
| 2022 (LOSO) | 189 (9) | 0.6605 | **0.6630** | 0.6173 | 0.6420 | **0.6654** |
| 2023 (LOSO) | 313 (12) | 0.6204 | **0.7256** | 0.8228 | **0.8732** | **0.8278** |
| 2024 (LOSO) | 231 (30) | 0.6620 | **0.7020** | 0.6916 | **0.7476** | **0.7367** |
| **Chronological Holdout 2023-2024** (train 2020-2022) | 544 (42) | 0.6766 | **0.7307** (`p=0.0114, q=0.0420`) | **0.7543** (`p=0.0140, q=0.0420`) | 0.8114 (`p=0.0448, q=0.0806`) | **0.7998** (`p=0.0110, q=0.0420`) |

(Other 2023-2024 holdout ablations in `analysis_summary.json`: `B0_plus_ABI_OISST = 0.7704, p = 0.0244, q = 0.0549`; `B0_plus_OISST = 0.7009, q = 0.3898`; `M3_OISST_only = 0.7353, q = 0.4390`; `M2_ABI_only = 0.7180, q = 0.6889`; `M1_GLM_only = 0.5302, q = 0.2214`.)

### 3. Exploratory 1:2 Matched Negative Control Audit (Top 7 of 12 Tested Features; All 12 in `analysis_summary.json`)

Matched on `|dV_max| <= 10 kt` (`61.31 vs 61.39 kt`), `|dLat| <= 5 deg` (`19.02 vs 19.55 N`), and `|dDOY| <= 35 days` (`264.67 vs 264.96`) from different storms (`99` RI vs `198` non-RI fixes; `53` unique storms: `29` RI, `43` control, `19` overlap; unmatched `dV_12h` mean `10.00 vs 5.57 kt`). All-storm resampling (`B = 10,000`) accounts for both RI-storm clustering and control-storm reuse/overlap; none of the 12 features clears BH-FDR at `q < 0.05`:

| Physical Sensor Feature | RI Mean | Control Mean | Mean Diff [95% CI] | All-Storm Boot `p` | BH-FDR `q` |
|---|---:|---:|---:|---:|---:|
| `abi_rr_octant_sym` (8-octant active-rain coverage `>=2 mm/hr`) | 0.8485 | 0.7393 | +0.1092 `[+0.0161, +0.2103]` | 0.0212 | 0.1362 |
| `glm_rate_outer_per_min` (100-300 km lightning/min) | 1.8061 | 3.6296 | -1.8235 `[-3.7277, -0.1037]` | 0.0372 | 0.1362 |
| `glm_log_energy_inner` (`log10` 0-100 km lightning energy) | 0.0400 | 0.0852 | -0.0452 `[-0.0848, -0.0023]` | 0.0400 | 0.1362 |
| `glm_inner_outer_ratio` (inner/outer lightning ratio) | 0.8094 | 1.5575 | -0.7481 `[-1.5841, -0.0153]` | 0.0454 | 0.1362 |
| `oisst_sst_mean_c` (prior-day SST, C) | 29.2612 | 28.9101 | +0.3511 `[-0.0549, +0.7364]` | 0.0914 | 0.1635 |
| `oisst_excess_265_c` (SST > 26.5 C) | 2.7760 | 2.4659 | +0.3101 `[-0.0706, +0.6686]` | 0.1054 | 0.1635 |
| `glm_rate_inner_per_min` (0-100 km lightning/min) | 0.2183 | 0.4556 | -0.2372 `[-0.5647, +0.0464]` | 0.1090 | 0.1635 |

### 4. Nonlinear Models, Sensitivity Checks & Limitations

- **Nonlinear `HistGradientBoostingClassifier` (`LOSO`, `B = 2,000`):** `B0_Track_HGB = 0.7172` `[0.6342, 0.7967]`; `B0_plus_GLM_HGB = 0.7374` `[0.6611, 0.8115]` (`Delta AUROC = +0.0201`, `p = 0.0680`); `FULL_Fusion_HGB = 0.6651` (`Delta AUROC = -0.0521`, `p = 0.1859`); `Sensors_3mod_only_HGB = 0.6063` (`Delta AUROC = -0.1109`, `p = 0.0130`).
- **RI Onset Only (`29` first RI fixes, `1,266` total fixes):** `B0_Track = 0.6280` -> `B0_plus_GLM = 0.6874` (`+0.0594`), `FULL_Fusion = 0.6633` (`+0.0353`).
- **Alternative RI Thresholds (`LOSO`, `B = 2,000`):** `RI >= 25 kt/24h` (`n = 157`): `B0 = 0.7079` -> `B0_plus_GLM = 0.7419` (`+0.0340, p = 0.0010`), `FULL = 0.7335` (`+0.0257, p = 0.2579`); `RI >= 35 kt/24h` (`n = 68`): `B0 = 0.7310` -> `B0_plus_GLM = 0.7719` (`+0.0410, p = 0.0030`), `FULL = 0.7955` (`+0.0646, p = 0.1619`).
- **Key Limitations:**
  1. **Retrospective Best-Track & OISST Products:** `HURDAT2` center positions, `V_max(t)`, and `dV_12h` are post-season reanalyses rather than real-time NHC operational advisories, and `OISST v2.1` files are final retrospective daily analyses (real-time deployment requires preliminary OISST/RTG-SST and operational advisories).
  2. **Retrospective `t+24h` Tropical-Status Selection:** Requiring tropical status at `t+24h` excludes `292` of `1,698` fixes (`96` missing `t+24h` + `196` non-tropical at `t+24h`); results therefore apply to persistent tropical cyclones.
  3. **No Atmospheric Shear / SHIPS Baseline:** Without vertical wind shear and mid-level humidity predictors, we cannot determine how much of the GLM lightning signal is independent of environmental shear.
  4. **Short Lightning Window & Fixed-Prediction Bootstrap:** GLM features sample a nominal 5-minute window `[t-5m, t]` (rather than multi-hour lightning trends), and storm-clustered bootstraps resample fixed out-of-fold predictions without refitting models inside each replicate.

- **Cross-Lab Blind Refereeing:** Independently audited across 3 rounds by `Claude Opus 5.6` and `GPT-6.3 Astra`; both issued **`VERDICT: ACCEPT`** on Round 3 (`results/referee/opus56_review_r3.md`, `results/referee/astra63_review_r3.md`).

---

## Reproducibility

```bash
uv venv .venv && uv pip install --python .venv/bin/python numpy scipy pandas scikit-learn matplotlib requests netCDF4 h5py pillow
.venv/bin/python scripts/01_build_cohort.py
.venv/bin/python scripts/02_extract_oisst.py
.venv/bin/python scripts/03_extract_abi_rrqpe.py
.venv/bin/python scripts/04_extract_glm.py
.venv/bin/python scripts/05_analyze_multimodality.py
.venv/bin/python scripts/06_rigor_checks.py
.venv/bin/python scripts/07_make_card.py
```

`data/merged_clean_2020_2024.csv` and all `results/*.json` / `results/*.csv` outputs are included so `scripts/05_analyze_multimodality.py`, `scripts/06_rigor_checks.py`, and `scripts/07_make_card.py` reproduce every table and figure directly (runtime ~6 minutes at `B = 10,000` storm-clustered bootstraps) without re-downloading 9.80 GB of NOAA NetCDF files.
