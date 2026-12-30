# Northern Hemisphere Tree-Ring vs. Ice-Core Volcanic Catalog (`eVolv2k` v4) Orphan Cooling Shock Audit (750-1898 CE)

**Author:** Ricardo Pinho, PhD (ORCID: 0009-0006-2744-2599)  
**Date:** December 29, 2026  
**License:** CC-BY-4.0  
**AI Disclosure:** Data ingestion scripts, statistical audits, and report generation were assisted by AI coding agents under the author's supervision; all primary data were downloaded directly from NOAA NCEI and PANGAEA, and all quantitative tables, summary metrics, and figures are generated programmatically by `scripts/run_full_audit.py`.

---

## Executive Summary

We cross-audited Northern Hemisphere tree-ring summer temperature reconstructions (**NTREND2015**, 36 non-gridded raw sites across 5 continental macro-regions, Wilson et al. 2016; **Schneider et al. 2015**, 15 pure Maximum Latewood Density [MXD] sites, pure-MXD sensitivity check sharing 11 documented overlapping/high-correlation regional MXD chronologies/pairs with NTREND2015; **Guillet et al. 2017**; and **Buntgen et al. 2021**) plus deduplicated **PAGES 2k v2.0.0** Southern Hemisphere tree rings against the **eVolv2k v4** bipolar ice-core volcanic stratospheric sulfur injection (VSSI) catalog (Sigl & Toohey 2024, 256 eruptions, 491 BCE [ISO -490] to 1890 CE) over the common calendar window **750-1898 CE**.

Our audit establishes two complementary, conservatively scoped empirical results:

1. **Honest Null Result on Record-Wide Significant Orphan Shocks & Evidence for Volcanic Enrichment (750-1898 CE):** Using a covariance-adjusted multi-continental high-pass shock index ($Z_{\text{cov}}$, accounting for the observed non-volcanic inter-regional correlation matrix, mean off-diagonal $r = 0.030$), **0/5** tested specifications yield a narrow-window unmatched ("orphan") year outside `[E-2, E+3]` that clears record-wide family-wise error control (FWER $p < 0.05$) under our replication-dependent heteroscedastic 20,000-draw multivariate VAR(1) null (the strongest narrow-window orphan across specifications is `1699`, with minimum heteroscedastic orphan FWER in `NTREND_M1_5reg`: $p_{\text{orph}} = 0.1764 \pm 0.0027$ and $p_{\text{all}} = 0.4099 \pm 0.0035$). Note that this orphan null depends on adopting the heteroscedastic variance model over the homoscedastic model (see Finding 2). **NTREND detection-power caveat:** In the primary **NTREND M1 5-region** composite, `6/6` canonical volcanic positive controls fail to clear record-wide FWER under the homoscedastic null (`Hom p_all` = `0.1497` to `1.0000`) and `6/6` fail under the heteroscedastic null (`Het p_all` = `0.6609` to `1.0000`; Table 1), with replication-dependent heteroscedasticity further degrading NTREND power as noisier early low-replication centuries dominate the record-wide extreme tail. (This power caveat applies specifically to the primary NTREND M1 5-region composite; Table 1 p-values are for NTREND only.) This null therefore bounds detectability within NTREND's composite power rather than proving no undocumented eruptions occurred.
   - **Evidence for volcanic enrichment (re-estimated & fixed-$Z_{\text{cov}}$ circular calendar displacement; pooled 6-test Holm family):** Across the pooled 6-test Holm-Bonferroni family (`3` thresholds $\times$ `2` networks), `3/3` tests in the overlapping **Schneider 2015 Pure MXD** sensitivity network pass Holm at $\alpha = 0.05$, versus `0/3` tests in the primary **NTREND2015** network. Observed total exceedances exceed the circular-shift medians (Table 3), so re-estimated p-values reflect coherence as well as calendar alignment; under fixed-$Z_{\text{cov}}$ alignment alone, only Schneider <= -2.5 would pass a 6-test Holm correction:
     - **NTREND2015** ($N = 1144$, `[E-2, E+3]` base rate `58.0%`): $Z_{\text{cov}} \le -2.5$: `17/21` (`81.0%`, re-est $p = 0.01741$, Holm $p = 0.05222$, fixed-$Z_{\text{cov}}$ $p = 0.03307$); $\le -3.0$: `10/12` (`83.3%`, re-est $p = 0.06092$, Holm $p = 0.12185$, fixed $p = 0.09312$); $\le -3.5$: `3/4` (`75.0%`, re-est $p = 0.12359$, Holm $p = 0.12359$, fixed $p = 0.42385$).
     - **Schneider 2015 Pure MXD** (overlapping sensitivity network, $N = 1149$, base rate `58.2%`): $Z_{\text{cov}} \le -2.5$: `19/21` (`90.5%`, re-est $p = 0.00261$, Holm $p = 0.01567$, fixed $p = 0.00435$); $\le -3.0$: `9/10` (`90.0%`, re-est $p = 0.00435$, Holm $p = 0.02176$, fixed $p = 0.02785$); $\le -3.5$: `4/4` (`100.0%`, re-est $p = 0.00696$, Holm $p = 0.02785$, fixed $p = 0.08442$).
   - **Conditional catalog matching (`[E-2, E+5]`):** Under the wider `[E-2, E+5]` window (base rate `70.1%` NTREND, `70.2%` Schneider) including all `eVolv2k` v4 events, `0/12` NTREND and `0/10` Schneider shocks with $Z_{\text{cov}} \le -3.0$ remain unmatched; restricting matches to VSSI $\ge 3$ TgS leaves `4` NTREND (`800, 853, 854, 884`) and `2` Schneider (`800, 1542`) shocks unmatched. We present these wide-window unmatched counts strictly as a **conditional catalog-matching result**, noting both high background window coverage and `eVolv2k` v4's partial use of tree-ring evidence in constraining eruption dates.

2. **Top Descriptive Narrow-Window Candidate: The 1699 CE Delayed Cold Extreme (+4 yr Post-1695):** Building on prior studies of the late Maunder Minimum 1690s cold pulse (notably **D'Arrigo et al. 2020**, *Complexity in crisis*, which analyzed NTREND regional composites for 1698-1700 alongside the 1693/1695 eruptions; see also Schneider et al. 2015, Wilson et al. 2016, Guillet et al. 2017, Buntgen et al. 2020), our 750-1898 CE ranking identifies **1699 CE** as rank `#1` in NTREND M1 5-region ($Z_{\text{cov}} = -3.996$; rank `#2` in M3, `#3` in 6-reg, `#6` in Schneider MXD, `#8` in M2). Occurring **4 years after** the 1695 CE `eVolv2k` v4 eruption (15.74 TgS; preceded by 1693 at 2.82 TgS, followed by a 12-year gap until 1707 Fujisan), 1699 CE is unmatched under `[E-2, E+3]` but **catalog-matched under the wider `[E-2, E+5]` window**. Descriptively, `30/33` (`90.9%`) raw NTREND sites and `17/17` (`100.0%`) NTREND pure-MXD sites are negative under M1 (one of `3` years in 750-1898 CE with 100% NTREND pure-MXD unanimity at $\ge 10$ sites: `1230, 1542, 1699`, where `1230` matches `23.8` TgS and `1542` matches a small `0.95` TgS event in 1541). Relative to the **1680-1692 CE** pre-eruption baseline (which excludes the 1693/1695 eruption years themselves while retaining 1691-1692 from the `-2 yr` pre-eruption dating buffer; NH mean `-0.392°C`), the reconstructed NH anomaly reaches `-1.446°C` (a filter-independent contrast of `-1.054°C` relative to baseline), and NTREND pure-MXD sites show **`14/17` negative** (versus `14/17` in 1695, showing that `17/17` unanimity is M1-filter-dependent) with M1-SD-normalized median anomaly `-1.755` (vs `-1.143` in 1695, `-0.064` in 1696, `+0.280` in 1700, and `-0.856` in 1701).
   - **Specification-specific FWER:** Under the homoscedastic VAR(1) null, 1699 clears all-year FWER (`p_all < 0.05`) in `1/5` specifications (NTREND_M1_5reg) and orphan-restricted FWER (`p_orph < 0.05`) in `3/5` specifications (NTREND_M1_5reg, NTREND_M3_5reg, NTREND_M1_6reg). `0/5` specifications clear either heteroscedastic FWER criterion (Table 2). Secondary narrow-window orphan candidate `884 CE` yields orphan FWER $p = 0.1945$ (homoscedastic) / `0.5249` (heteroscedastic).
   - **Scope of Claim:** We restrict our claim to the **honest null result on record-wide significant orphan shocks under the heteroscedastic null** and the descriptive characterization of **1699 CE** as the strongest narrow-window delayed cooling extreme (and, in a **post hoc** lag-profile comparison across 16 major `eVolv2k` v4 eruptions with VSSI $\ge 10.0$ TgS [excluding 1453 at 9.97 TgS] and no subsequent $\ge 3$ TgS eruption in years `+1..+4`, `1` qualifying case(s) [`1695`] whose lag `+4` cooling exceeds lag `0/+1` and reaches $Z_{\text{cov}} \le -3.0$). We do **not** claim 1699 CE proves an undocumented eruption; it remains consistent with (a) coupled ocean-sea-ice-circulation amplification following the 1693+1695 volcanic cluster, (b) a polar-ice-undersampled ~1698 CE eruption, or (c) an internal multi-continental circulation extreme.

---

## Methodology & Provenance Crosswalk

- **Filters & Regional Sets:** Every chronology is reindexed to consecutive integer calendar years and filtered over its full span prior to slicing to 750-1898 CE. **M1** (primary): residual from the local median of `[t-10, t-2] U [t+2, t+10]` requiring $\ge 4$ valid years per side; **M2**: residual from preceding 10-yr mean `[t-10, t-1]` ($\ge 6$ yrs); **M3**: residual from `[t-15, t-3] U [t+3, t+15]` median ($\ge 5$ yrs/side). Each site's residual is standardized by its 750-1898 CE SD, averaged within macro-regions (NTREND `5-reg`: `WNA`, `ENA`, `EUR`, `WSIB`, `EASIA`; NTREND `6-reg` splits `EUR` into `EUR_N` and `EUR_SC`; Schneider `5-reg`: `WNA`, `ENA`, `EUR_ALP`, `EUR_FEN`, `SIB_ASIA`), and re-standardized to unit SD. The M1-SD-normalized pre-1693 MXD anomaly divides each site's difference from its 1680-1692 mean by its 750-1898 CE M1 residual SD.
- **Composite Indices & Eligibility:** For years with $k \ge 3$ available regions ($S_t$), naive Stouffer $Z(t) = \sum_{r \in S_t} z_r(t) / \sqrt{k}$ and covariance-adjusted $Z_{\text{cov}}(t) = \sum_{r \in S_t} z_r(t) / \sqrt{\mathbf{1}^\top \hat{\Sigma}_{S_t} \mathbf{1}}$, where $\hat{\Sigma}$ is the inter-regional correlation matrix over non-volcanic years (`[E-2, E+3]` excluded).
- **Multivariate VAR(1) Null & FWER Definitions:** Per-region AR(1) coefficients $\phi_j$ are estimated strictly on consecutive non-volcanic year pairs. Stationary Gaussian VAR(1) realizations (20,000 draws; RNG seeds `2026..2030`) with innovation covariance $\Sigma_{\varepsilon,ij} = \hat{\Sigma}_{ij}(1 - \phi_i \phi_j)$ are masked to the exact observed calendar missingness pattern (`Hom-VAR(1)`). In `Het-VAR(1)`, each region's realizations are additionally scaled by empirical non-volcanic SD ratios across site-count bins ($n \in \{1, 2, \ge 3\}$ when bin $N \ge 30$). Record-wide FWER `p_all` is the fraction of draws whose minimum across **all eligible years** is $\le Z_{\text{cov,obs}}$; `p_orph` is the fraction whose minimum across **eligible narrow-window non-volcanic years** is $\le Z_{\text{cov,obs}}$.
- **Circular Volcanic-Calendar Displacement:** Over all 1149 circular shifts of the `[E-2, E+3]` volcanic mask on the full 750-1898 CE grid, the test statistic is the **count of eligible volcanic-window years with $Z_{\text{cov}} \le$ threshold**. In the re-estimated test, $\hat{\Sigma}_{\text{non-volc}}$ and $Z_{\text{cov}}$ are recomputed at every shift (jointly testing coherence and alignment because observed totals exceed the shift medians); the companion fixed-$Z_{\text{cov}}$ test holds $Z_{\text{cov}}$ fixed to isolate pure calendar alignment. Holm-Bonferroni adjustment is applied across the pooled 6-test family (`3` thresholds $\times$ `2` networks). Both tests assume circular-shift exchangeability.
- **NTREND2015 vs. Schneider 2015 Overlap:** 11 regional MXD chronologies/pairs overlap or share high-correlation geographic signals (`ALPS`/`LoeMXD`, `TYR`/`TyrMXD`, `PYR`/`PyrMXD`, `JAEM`/`JaeMXD`, `Efmean`/`NscMXD`+`TorMXD`, `POLx`/`PolMXD`, `MANx`/`ManMXD` [first-diff $r=0.970$], `ALT`/`AltMXD`, `QUEx`/`QueMXD`, `FIRT`/`AlaMXD` [$r=0.958$], and `ICE`/`AthMXD` [$r=0.891$]). Schneider 2015 is therefore a pure-MXD sensitivity check, not an independent dataset.
- **Southern Hemisphere PAGES 2k Check:** After excluding `Aus-BuckleysChance.Buckley.1997` per raw metadata line 94 (retaining `Aus-MtRead.Cook.2006`; using first column `trsgi3` for Central Andes 6 & 9; noting PAGES 2k austral-summer chronologies are typically assigned to the calendar year in which growth begins, which can introduce a 0-1 yr offset relative to boreal summers), the 10 retained SH tree-ring records with data in 1699 CE show a mixed signal (mean $z = -0.383$: Central Andes `-2.638` to `-0.561`; Tasmania/NZ `-0.631` to `+1.357`).

---

## Programmatically Verified Tables

### 1. Positive Control Calibration & NTREND M1 5-Region Detection-Power Audit (750-1898 CE)
| Event | NTREND $Z_{\text{cov}}$ | NTREND Stouffer $Z$ | NTREND Hom $p_{\text{all}}$ | NTREND Het $p_{\text{all}}$ | Schneider $Z_{\text{cov}}$ | NTREND Raw Neg |
|---|---:|---:|---:|---:|---:|---:|
| 1258_Samalas_p1 | -1.776 | -1.879 | 1.0000 | 1.0000 | -3.054 | 12/19 |
| 1259_Samalas_p2 | -3.447 | -3.648 | 0.2743 | 0.7845 | -1.345 | 13/19 |
| 1453_Unknown | -3.629 | -3.840 | 0.1497 | 0.6609 | -4.202 | 19/23 |
| 1601_Huaynaputina | -3.449 | -3.650 | 0.2727 | 0.7830 | -3.637 | 23/27 |
| 1783_Laki | -3.296 | -3.488 | 0.4279 | 0.8733 | -3.046 | 28/35 |
| 1816_Tambora | -3.188 | -3.373 | 0.5595 | 0.9222 | -3.046 | 25/35 |

### 2. Specification-Specific Record-Wide FWER for 1699 CE (20,000 VAR(1) Draws)
| Specification | 1699 $Z_{\text{cov}}$ | Rank | Top Orphan (Z) | Hom $p_{\text{all}}$ | Hom $p_{\text{orph}}$ | Het $p_{\text{all}}$ | Het $p_{\text{orph}}$ |
|---|---:|---:|---|---:|---:|---:|---:|
| NTREND_M1_5reg | -3.996 | #1 | 1699 (-3.996) | 0.0372 ± 0.0013 | 0.0156 ± 0.0009 | 0.4099 ± 0.0035 | 0.1764 ± 0.0027 |
| NTREND_M2_5reg | -3.530 | #8 | 1699 (-3.530) | 0.2109 ± 0.0029 | 0.0945 ± 0.0021 | 0.6764 ± 0.0033 | 0.3457 ± 0.0034 |
| NTREND_M3_5reg | -3.784 | #2 | 1699 (-3.784) | 0.0816 ± 0.0019 | 0.0346 ± 0.0013 | 0.5047 ± 0.0035 | 0.2361 ± 0.0030 |
| NTREND_M1_6reg | -3.864 | #3 | 1699 (-3.864) | 0.0589 ± 0.0017 | 0.0240 ± 0.0011 | 0.5098 ± 0.0035 | 0.2334 ± 0.0030 |
| Schneider_M1_5reg | -3.173 | #6 | 1699 (-3.173) | 0.5761 ± 0.0035 | 0.2985 ± 0.0032 | 0.7365 ± 0.0031 | 0.3906 ± 0.0034 |

### 3. Conditional Catalog Matching & Circular Enrichment (750-1898 CE)
| Network & Threshold | Total | Volcanic `[E-2..E+3]` | Base Rate | Fisher $p$ | Circ. Re-est $p$ | Holm $p$ | Fixed-$Z_{\text{cov}}$ Circ. $p$ | Re-est Tot Med [IQR] | Orph (`m5p2` all / $\ge 3$ TgS) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| NTREND $Z_{\text{cov}} \le -2.5$ | 21 | 17 (81.0%) | 58.0% | 0.02373 | 0.01741 | 0.05222 | 0.03307 | 17 [16-19] | 2 / 7 |
| NTREND $Z_{\text{cov}} \le -3.0$ | 12 | 10 (83.3%) | 58.0% | 0.06357 | 0.06092 | 0.12185 | 0.09312 | 11 [9-11] | 0 / 4 |
| NTREND $Z_{\text{cov}} \le -3.5$ | 4 | 3 (75.0%) | 58.0% | 0.44147 | 0.12359 | 0.12359 | 0.42385 | 2 [1-3] | 0 / 2 |
| Schneider $Z_{\text{cov}} \le -2.5$ | 21 | 19 (90.5%) | 58.2% | 0.00134 | 0.00261 | 0.01567 | 0.00435 | 16 [16-17] | 0 / 6 |
| Schneider $Z_{\text{cov}} \le -3.0$ | 10 | 9 (90.0%) | 58.2% | 0.03601 | 0.00435 | 0.02176 | 0.02785 | 5 [5-5] | 0 / 2 |
| Schneider $Z_{\text{cov}} \le -3.5$ | 4 | 4 (100.0%) | 58.2% | 0.11450 | 0.00696 | 0.02785 | 0.08442 | 2 [2-2] | 0 / 1 |

### 4. The 1694-1701 CE Trajectory & Pre-1693 Event-Excluded Baseline
| Year | NTREND NH (°C) | NTREND $Z_{\text{cov}}$ | Schneider $Z_{\text{cov}}$ | NTREND MXD Neg (M1) | Pre-1693 MXD Neg (M1-SD Med) | `eVolv2k` v4 |
|---:|---:|---:|---:|---:|---:|---:|
| 1694 | -0.439 | +0.466 | -0.052 | 5/17 | 7/17 (+0.150) | - |
| 1695 | -0.927 | -1.276 | -2.448 | 15/17 | 14/17 (-1.143) | **15.74 TgS** |
| 1696 | -0.622 | -0.943 | -0.581 | 11/17 | 9/17 (-0.064) | - |
| 1697 | -0.912 | -1.428 | -1.184 | 10/17 | 10/17 (-0.171) | - |
| 1698 | -1.369 | -3.176 | -2.844 | 11/17 | 11/17 (-0.702) | - |
| 1699 | -1.446 | -3.996 | -3.173 | 17/17 | 14/17 (-1.755) | - |
| 1700 | -1.141 | -1.559 | -0.544 | 7/17 | 8/17 (+0.280) | - |
| 1701 | -1.080 | -1.813 | -0.937 | 14/17 | 13/17 (-0.856) | - |

---

## Reproducibility & References

Run `scripts/run_full_audit.py` to regenerate `REPORT.md`, `results/summary_metrics.json`, `results/annual_scores_750_1898.csv`, `results/orphan_shock_catalog.csv`, `results/trajectory_1690_1704.csv`, `results/pre1693_baseline_1693_1702.csv`, `results/major_eruption_lags.csv`, `results/earthdex_chart_data.csv`, and `figures/orphan_shocks_summary.png`.

- Buntgen, U. et al. (2020). Prominent role of volcanism in Common Era climate variability and human history. *Dendrochronologia*, 64, 125757.
- Buntgen, U. et al. (2021). The influence of decision-making in tree ring-based climate reconstructions. *Nature Communications*, 12, 3411.
- D'Arrigo, R. et al. (2020). Complexity in crisis: The volcanic cold pulse of the 1690s and the consequences of Scotland's failure to cope. *Journal of Volcanology and Geothermal Research*, 389, 106746.
- Guillet, S. et al. (2017). Climate response to the Samalas volcanic eruption in 1257 revealed by proxy records. *Nature Geoscience*, 10, 123-128.
- PAGES 2k Consortium (2017). A global multiproxy database for temperature reconstructions of the Common Era. *Scientific Data*, 4, 170088.
- Schneider, L. et al. (2015). Revising midlatitude summer temperatures back to A.D. 600 based on a wood density network. *Geophysical Research Letters*, 42, 4556-4562.
- Sigl, M. & Toohey, M. (2024). Volcanic stratospheric sulfur injections from 500 BCE to 1900 CE, eVolv2k_version4. PANGAEA, doi:10.1594/PANGAEA.971968.
- Wilson, R. et al. (2016). Last millennium northern hemisphere summer temperatures from tree rings: Part I: The long term context. *Quaternary Science Reviews*, 134, 1-18.
