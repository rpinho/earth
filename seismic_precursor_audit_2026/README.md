# Global Seismic Precursor & Matched-Control Foreshock / b-Value Audit (USGS ComCat, 2015-2026)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25704946.svg)](https://doi.org/10.5281/zenodo.25704946)

![Global Seismic Precursor Audit](assets/seismic_precursor_audit_v1_pal256.png)

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) · **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) · **Zenodo DOI:** [`10.5281/zenodo.25704946`](https://doi.org/10.5281/zenodo.25704946) · **License:** CC-BY-4.0

## Summary

We audited three widely claimed short-term earthquake precursors in pre-event `[-30d, 0)` epicenter-conditioned windows across **48 symmetric-eligibility `M >= 6.5` mainshocks** (from 80 raw `M >= 6.5` earthquakes and 62 causal Gardner-Knopoff declustered events, 2015-2026) and **96 location-, region-, and completeness-matched non-mainshock control windows (1:2 design)** from official USGS ComCat FDSNWS catalogs across seven tectonic regions (`317,648` raw events archived, 2014-2026; `204,310` events at `mag_rounded >= M_c`).

Regional completeness `M_c` is calibrated **strictly on 2014** (`2014-01-01` to `2014-12-31`, zero 2015-2026 look-ahead), magnitudes are rounded to `0.1` prior to completeness filtering and exact discrete geometric `b`-value MLE estimation, both arms enforce zero prior `M >= 6.5` events within `300 km` in `[-365d, 0)` (with the additional causal Gardner-Knopoff screen on cases and `[0, +30d]` non-mainshock screen on controls qualified below), `p`-values are computed via **exact conditional within-triplet permutation dynamic programming**, and control-sampling variance is quantified across **200 control draws sharing the same 48 cases** (a PASS verdict in the summary table requires both `q_BH < 0.05` on the primary seeded draw and `>= 80%` of control draws clearing `q_BH < 0.05`).

**Headline findings (Benjamini-Hochberg FDR at alpha = 0.05 across 3 primary tests):**

1. **Empirical foreshock rate ratio (`30d / 335d` with 0.5 baseline pseudocount) SURVIVES BH-FDR across control draws at R = 150 km (mixed across radii and interior coverage):** across **200 1:2 control draws (sharing the same 48 cases)**, median `AUROC = 0.6421` (2.5-97.5% draw range `[0.5973, 0.6807]`), median exact `p = 0.001695`, median `q_BH = 0.005007`, clearing `q_BH < 0.05` in **95.5% (191/200) of draws**. In the primary seeded draw (`N = 48/96`), `AUROC = 0.5972` (triplet 95% CI `[0.5064, 0.6914]`, region-clustered CI `[0.5498, 0.6752]`, exact `p = 0.010901`, `q_BH = 0.032703`). Across fixed-control radius checks, `R = 100 km` does not clear BH-FDR (`AUROC = 0.5758`, `q = 0.0943`) and `R = 250 km` is borderline (`AUROC = 0.6028`, `q = 0.0495`). Restricting to the **fully covered interior subset** (`>= 300 km` inside regional bounding boxes, `N = 26/52`) yields primary `AUROC = 0.5899` (`q = 0.184352`), with 200-draw median `AUROC = 0.6144` and **20.5% (41/200)** of draws clearing BH-FDR (materially qualifying robustness, though reduced sample size and geographic composition preclude attributing the drop solely to boundary bias). In the dense local-catalog subgroup (`CA/NV + Alaska`, `M_c <= 2.2`, `N = 15/30`), `AUROC = 0.6244` (exact `p = 0.078121`, underpowered but directionally consistent). In-sample conditional false-alarm rates remain substantial (`FPR = 33.3%` at `50.0%` recall on matched controls).
2. **Epicentral migration toward the eventual epicenter (`mean_dist_base - mean_dist_pre`) FAILS BH-FDR and is NOT robust:** primary seeded draw `AUROC = 0.5863` (`N = 33/63`, exact `p = 0.071315`, `q_BH = 0.106972`, **FAIL**). Across 200 control draws, median `AUROC = 0.5676` (draw range `[0.4916, 0.6534]`), median `q_BH = 0.240262`, clearing `q_BH < 0.05` in only **9.0% (18/200) of draws**.
3. **Gutenberg-Richter `b`-value drop (`b_base - b_pre`, exact discrete geometric MLE, `N_pre >= 10`) FAILS BH-FDR (INCONCLUSIVE / no directional support):** primary seeded draw `AUROC = 0.4091` (`N = 11/22`, exact `p = 0.800380`, `q_BH = 0.800380`, **INCONCLUSIVE**); across 200 control draws, median `AUROC = 0.4194` (draw range `[0.2973, 0.5621]`), clearing `q_BH < 0.05` in **0.0% (0/200) of draws**. Sample attrition limits statistical power: of 48 primary mainshocks, 13 reach `N_pre >= 10`, 12 also satisfy `N_base >= 20`, and 11 have an eligible matched control (all in 2 active regions: California / Nevada and Alaska).

## Primary Results & 200-Draw Control Robustness (R = 150 km, Symmetric 365d/300km Eligibility)

Table verdict rule: **PASS** requires `q_BH < 0.05` on the primary seeded draw AND `>= 80%` of the 200 control draws (sharing the same 48 cases) clearing `q_BH < 0.05`.

| Precursor Metric | Cases / Controls (1:2 / 1:1 sets) | Primary AUROC | Triplet Boot 95% CI | Region Boot 95% CI | Exact DP `p` | BH-FDR `q` | 200-Draw Median AUROC `[2.5%, 97.5%]` | Draws `q < 0.05` | Verdict |
|---|---:|---:|---|---|---:|---:|---|---:|---|
| **Foreshock Rate Ratio** (`30d/335d`) | 48 / 96 (48 / 0) | **0.5972** | `[0.5064, 0.6914]` | `[0.5498, 0.6752]` | 0.010901 | **0.032703** | **0.6421** `[0.5973, 0.6807]` | 95.5% | **PASS** |
| **Epicentral Migration** (`mean_dist` drop) | 33 / 63 (30 / 3) | **0.5863** | `[0.4682, 0.7000]` | `[0.5203, 0.7358]` | 0.071315 | **0.106972** | **0.5676** `[0.4916, 0.6534]` | 9.0% | **FAIL** |
| **Gutenberg-Richter `b`-Value Drop** (`N>=10`) | 11 / 22 (11 / 0) | **0.4091** | `[0.2107, 0.6157]` | N/A (<3 regions) | 0.800380 | **0.800380** | **0.4194** `[0.2973, 0.5621]` | 0.0% | **INCONCLUSIVE (FAIL)** |

## Primary & Diagnostic Operating Metrics (Primary Seeded Draw, Conditional on 1:2 Cohort)

| Metric | Cases / Controls | AUROC | Triplet Boot 95% CI | Region Boot 95% CI | Conditional AUPRC (Base) | FPR @ >=50% Rec | Recall @ <=10% FPR | Exact DP `p` |
|---|---:|---:|---|---|---:|---:|---:|---:|
| Primary: Foreshock Rate Ratio (`30d/335d`) | 48 / 96 | 0.5972 | `[0.5064, 0.6914]` | `[0.5498, 0.6752]` | 0.4655 (0.333) | 33.3% | 29.2% | 0.010901 |
| Primary: Epicentral Migration (`mean_dist` drop) | 33 / 63 | 0.5863 | `[0.4682, 0.7000]` | `[0.5203, 0.7358]` | 0.4441 (0.344) | 41.3% | 15.2% | 0.071315 |
| Primary: `b`-Value Drop (`N_pre>=10`) | 11 / 22 | 0.4091 | `[0.2107, 0.6157]` | N/A (<3 regions) | 0.3632 (0.333) | 68.2% | 9.1% | 0.800380 |
| Diagnostic: 30-Day Poisson Rate Z-Score | 48 / 96 | 0.5855 | `[0.4813, 0.6877]` | `[0.5016, 0.6999]` | 0.4454 (0.333) | 31.2% | 18.8% | 0.027770 |
| Diagnostic: 7-Day Foreshock Rate Ratio (`7d/335d`) | 48 / 96 | 0.5750 | `[0.4756, 0.6706]` | `[0.5191, 0.6331]` | 0.4807 (0.333) | 37.5% | 22.9% | 0.052445 |
| Diagnostic: Inter-Event Clustering (`N_pre>=2`) | 27 / 49 | 0.4906 | `[0.3422, 0.6372]` | `[0.4314, 0.6890]` | 0.3493 (0.355) | 46.9% | 3.7% | 0.577319 |
| Diagnostic: `b`-Value Drop (`N_pre>=5`) | 13 / 26 | 0.4024 | `[0.2337, 0.5740]` | N/A (<3 regions) | 0.3488 (0.333) | 65.4% | 7.7% | 0.839462 |
| Diagnostic: Raw Low `b`-Value (`-b_pre`, `N>=10`) | 11 / 22 | 0.4091 | `[0.2397, 0.5579]` | N/A (<3 regions) | 0.2940 (0.333) | 63.6% | 0.0% | 0.893834 |

## Regional Catalogs & Strictly Historical 2014 Completeness (`M_c`)

Regional `M_c` was calibrated strictly on `2014-01-01` to `2014-12-31` using 0.1-rounded magnitudes via `max(MAXC + 0.2, GFT_90)` when GFT90 passes (and `MAXC + 0.2` fallback when GFT90 fails, flagged explicitly). Post-2014 `M_c` is shown descriptively only and is never used for filtering; note that 2014 `M_c` is below the 2015-2026 descriptive estimate in Chile (0.1), New Zealand (0.1), Mediterranean (0.1).

| Region | Raw Events (2014-26) | 2014 Cal `N` | `M_c` (2014 Selected) | GFT90 Passed | 2015-26 `M_c` (Desc.) | Events `>= M_c` (Rounded) | Raw `M>=6.5` | GK Declustered | Symmetric Primary |
|---|---:|---:|---:|:---:|---:|---:|---:|---:|---:|
| California / Nevada | 142,730 | 10,146 | 1.8 | Yes (1.6) | 1.8 | 87,461 | 3 | 3 | 2 |
| Alaska | 143,777 | 7,693 | 2.2 | Yes (2.0) | 2.2 | 104,305 | 19 | 16 | 13 |
| Japan | 10,763 | 894 | 4.7 | Yes (4.5) | 4.6 | 2,574 | 23 | 17 | 9 |
| Chile | 12,489 | 1,381 | 4.4 | Yes (4.2) | 4.5 | 5,720 | 23 | 16 | 14 |
| New Zealand | 2,162 | 133 | 4.4 | No (MAXC+0.2) | 4.5 | 1,199 | 6 | 4 | 4 |
| Mediterranean | 4,957 | 410 | 4.3 | Yes (4.1) | 4.4 | 2,857 | 6 | 6 | 6 |
| Iceland | 770 | 397 | 4.7 | Yes (4.5) | 4.7 | 194 | 0 | 0 | 0 |
| **Total** | **317,648** | - | - | - | - | **204,310** | **80** | **62** | **48** |

## All Seven Sensitivity Analyses (Fixed Controls Preserved Across Radii & Subgroups)

| Specification | Cases / Controls | Foreshock Rate Ratio AUROC (`q_BH`) | Epicentral Migration AUROC (`q_BH`) | `b`-Value Drop AUROC (`q_BH`) |
|---|---:|---|---|---|
| **Primary** (`R=150 km`, symmetric 365d/300km + GK) | 48 / 96 | 0.5972 (`q=0.0327`) | 0.5863 (`q=0.1070`) | 0.4091 (`q=0.8004`) |
| Radius `R=100 km` (fixed controls, 300 km excl.) | 48 / 96 | 0.5758 (`q=0.0943`) | 0.5522 (`q=0.4013`) | 0.4579 (`q=0.6512`) |
| Radius `R=250 km` (fixed controls, 300 km excl.) | 48 / 96 | 0.6028 (`q=0.0495`) | 0.5681 (`q=0.1574`) | 0.5954 (`q=0.1574`) |
| Shallow only (`depth <= 70 km`, fixed controls) | 39 / 78 | 0.6070 (`q=0.0358`) | 0.6298 (`q=0.0447`) | 0.3906 (`q=0.8022`) |
| Fully covered interior (`>= 300 km` from box borders; 20.5% draws `q<0.05`) | 26 / 52 | 0.5899 (`q=0.1844`) | 0.5952 (`q=0.2251`) | 0.4583 (`q=0.6433`) |
| Dense local catalogs (`CA/NV + Alaska`, `M_c <= 2.2`) | 15 / 30 | 0.6244 (`q=0.2344`) | 0.5051 (`q=0.7422`) | 0.4091 (`q=0.8004`) |
| GK-declustered only (asymmetric, 62 cases) | 62 / 124 | 0.6343 (`q=0.0012`) | 0.6170 (`q=0.0117`) | 0.3822 (`q=0.8898`) |
| Undeclustered all `M >= 6.5` (80 events) | 80 / 160 | 0.6956 (`q<0.0001`) | 0.6567 (`q=0.0004`) | 0.4238 (`q=0.8421`) |

## Methodological Safeguards & Limitations

1. **Retrospective epicenter-conditioned design:** Event selection uses a `150 km` epicentral disk (2D Haversine distance, without focal depth) centered on the eventual mainshock coordinates `(lat_i, lon_i)`, with identical coordinates used for its 1:2 matched controls. Accordingly, all metrics measure retrospective epicenter-conditioned discrimination rather than prospective real-time forecasting.
2. **Eligibility qualification, exchangeability & boundary coverage:** Completeness thresholds are calibrated strictly on `2014` data. All precursor windows use `[t_0 - 30d, t_0)` with `max(t_pre) < t_0` asserted in code, and baselines use `[t_0 - 365d, t_0 - 30d)`. Both cases and controls enforce zero prior `M >= 6.5` events within `300 km` during `[-365d, 0)`. Cases additionally undergo causal Gardner-Knopoff (1974) declustering (whose temporal window spans `885`-`1010` days across the observed primary magnitudes `M = 6.5`-`8.3`, longer than both the 365-day symmetric exclusion and the 1-year 2014 pre-history for early-2015 targets), while controls additionally exclude any `M >= 6.5` in `[0, +30d]`. Exact within-triplet exchangeability is therefore approximate where a prior `M >= 6.5` occurred 366-1010 days earlier. Regional bounding boxes are not spatially padded beyond the listed coordinates, so border-adjacent disks and exclusion circles are truncated identically for cases and location-matched controls; results are conditional on the archived regional bounding boxes and 2014-2026 catalog coverage rather than globally padded catalogs.
3. **Dependence & control-draw robustness:** Distinct matched triplets in active regions share overlapping catalog events in both their 365-day baselines and 30-day precursor windows, so triplet bootstrap intervals treat triplets as approximately independent and should be read with that caveat. The 200-draw resampling check quantifies control-sampling variance across the same 48 mainshocks and is not an independent external replication.
4. **Catalog depth & `b`-value power:** Outside California/Nevada (`M_c = 1.8`) and Alaska (`M_c = 2.2`), USGS ComCat primarily reflects NEIC global PDE completeness (`M_c = 4.3-4.7`). Thus the `b`-value drop test is restricted to 11 matched cases across 2 active regions and is inconclusive for lower-magnitude completeness in Japan, Chile, New Zealand, or the Mediterranean.
5. **Conditional operating metrics:** Reported AUPRC and FPR values are conditional on the 1:2 matched case-control cohort and do not represent operational false-alarm rates over continuous background time.

## Reproduction

```bash
python3 scripts/fetch_usgs_catalogs.py   # Downloads official USGS ComCat CSVs (2014-2026)
python3 scripts/run_audit.py                # Runs v2 symmetric audit, 200 control draws & 6 sensitivities
python3 scripts/add_coverage_sensitivity.py # Adds >=300 km interior coverage sensitivity (200 draws)
python3 scripts/generate_readme.py          # Regenerates README.md directly from results/audit_results.json
python3 scripts/plot_audit_figure.py     # Renders assets/seismic_precursor_audit_v1_raw.png
# Quantize raw PNG to 256-color indexed PNG:
ffmpeg -y -i assets/seismic_precursor_audit_v1_raw.png -vf 'palettegen=max_colors=256:stats_mode=full' /tmp/pal.png
ffmpeg -y -i assets/seismic_precursor_audit_v1_raw.png -i /tmp/pal.png -lavfi 'paletteuse=dither=none' assets/seismic_precursor_audit_v1_pal256.png
```

## Cross-Lab Adversarial Court & AI Disclosure

This is an unrefereed open-science audit directed by Ricardo Pinho and executed with AI research agents (`Gemini`, with independent cross-lab adversarial reviews by `Claude Opus 5.6` and `GPT-6.3 Astra`). Full unedited court transcripts across audit rounds are archived in `results/court_*.md`. This is not a peer-reviewed journal article.
