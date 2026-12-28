# L'Aquila 2009 Earthquake & Radon Gas Precursor Forensics (INGV ISIDe 2005-2026 & INGV IRON 2009-2021)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25717423.svg)](https://doi.org/10.5281/zenodo.25717423)

![L'Aquila 2009 and Central Apennines Forensics](figures/laquila_2009_forensics_v1_pal256.png)

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) · **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) · **Zenodo DOI:** [`10.5281/zenodo.25717423`](https://doi.org/10.5281/zenodo.25717423) · **License:** CC-BY-4.0

**AI Disclosure:** Data acquisition, statistical pipelines, miniSEED Steim-1 decoding, and independent cross-lab adversarial refereeing were assisted by AI coding agents (`Gemini`, `Claude Opus 5.6`, `GPT-6.3 Astra`, `Claude Fable 5.2`) under human scientific supervision and code-level verification. All primary data come directly from official public geophysical archives (INGV FDSNWS, INGV IRON Figshare DOI `10.6084/m9.figshare.27292554.v1`, and Open-Meteo Historical Weather API).

---

## Executive Summary

On April 6, 2009 at `01:32:40 UTC`, a shallow normal-faulting earthquake (`Mw 6.1` in the official INGV ISIDe catalog, EventID `1895389`, depth `8.3 km`; `Mw 6.3` USGS/GCMT) struck L'Aquila, Italy, killing 309 people. Two competing narratives have shaped public debate ever since: (1) that technician Giampaolo Giuliani successfully predicted the earthquake using radon gas anomalies, and (2) that nothing anomalous existed in the pre-mainshock seismic catalog before rupture.

This two-track open-science forensic study evaluates both claims quantitatively using primary Italian geophysical records:

1. **Track 1 (Radon Gas Precursor Audit):** Synthesizing primary peer-reviewed evaluations (Jordan et al., 2011 ICEF Report; Cicerone et al., 2009; Plastino et al., 2010; Woith, 2015) alongside a **retrospective causal Molchan error-diagram audit** of **7 long-running Central Apennines stations** (`4 indoor, 2 borehole, 1 shelter`; `15,561` total observed radon station-days) from the official **INGV IRON network (2009-2021)** paired with seasonal harmonics, Open-Meteo historical meteorological covariates (temperature, surface pressure, 24h pressure tendency, 3-day precipitation, wind), and station internal temperature where available in the initial 180-day window. **Verdict: No consistent, generalizable radon forecasting skill is detected across the network.** Seasonal harmonics plus meteorological covariates explain up to **59.9% of out-of-sample `log1p(Rn)` variance** (`SSFR R^2 = 0.599`, `FRME R^2 = 0.540`, `CTTR R^2 = 0.364`; 6-station primary mean `0.355`). Using exact trapezoidal Molchan Area Skill Scores (`ASS = (1 - pi) * (AUROC - 0.5)`) and calendar-day circular time-shift permutations (up to `2,000` shifts on the contiguous daily grid preserving gaps) against declustered `M >= 4.0` earthquakes within `100 km` (`14-day` causal lead window), **0 / 6 stations pass Benjamini-Hochberg FDR (`q < 0.05`) for raw radon** (mean `ASS = +0.0227`; matched-mask raw mean `+0.0063`) and **0 / 7 stations pass under Dobrovolsky strain-radius scaling** (mean `ASS = -0.0268`). For detrended `M >= 4.0` (`100 km`, mean `ASS = +0.0645`), 5 of 6 stations are null (`CTTR`, `10.9 km` from the 2016 Amatrice epicenter, scores `ASS = -0.0211`, `p = 0.614`), while 1 station (`FRME`, `n = 5` post-gap target days after a 13-month temperature outage covering 2016-2017) passes unconditional calendar-shift BH-FDR (`ASS = +0.2379`, `p = 0.003`, `q = 0.018`) but fails BH-FDR when conditioned on exact target count `k = 5` across its gap (`p_fixed_k = 0.0360`, `n_shifts = 110`, 6-station BH `q = 0.216`), fails raw testing (`p = 0.567`), and fails Dobrovolsky testing (`q = 0.448`). Given small target counts (`3-14` days/station in the `100 km` tests; `3-27` in Dobrovolsky) and null SDs of `0.07-0.19` (`0.05-0.20` in Dobrovolsky), statistical power is modest; the data show no reliable network-wide radon precursor signal rather than a mathematical impossibility proof.
2. **Track 2A (Retrospective L'Aquila 2009 Foreshock Forensics):** Analyzing all **8,937 official INGV ISIDe earthquakes** (`2008-10-01` to `2009-05-01`, `0` non-earthquakes, `518` strictly pre-mainshock `< 2009-04-06T01:32:40.400Z`, `346` local `<= 25 km` in `Jan 1 - Apr 6, 2009`) plus **40 / 40 origin-aligned 100 Hz `MN.AQU HHZ` waveforms** (`<= 15 km`, `M >= 2.2`, `2-10 Hz`). **Verdict: Measurable retrospective anomalies appeared after the March 30 `Mw 4.0` foreshock, though with important completeness, magnitude-scale, and aftershock-decay caveats.** Between March 30 `13:38 UTC` and April 6 `01:32 UTC`, local seismicity jumped from `2.35/day` to `21.24/day` (peaking at `28.89/day` in March 30 - April 3 before decaying to `12.33/day` in the final 72h, a decay profile also consistent with Omori aftershock decay of the `Mw 4.0` shock). Discrete geometric MLE `b`-value (`M >= 1.5`) dropped from **`1.067 ± 0.092` (`n = 93`) to `0.736 ± 0.074` (`n = 84`)** (`Delta b = -0.331`, 10,000-draw Monte Carlo permutation 1-sided `p = 0.0042`; excluding the triggering `Mw 4.0`: `0.767`, `p = 0.0063`; truncated strictly at the **March 31 `16:30 UTC` (`18:30 CEST`) Major Risks Commission meeting start**: `b = 0.731`, `p = 0.0092`, or `0.786`, `p = 0.0203` excluding `Mw 4.0`). However, sensitivity tests show this drop weakens under `ML`-only homogenization (`1.055 -> 0.853`, `p = 0.0478`) and at `M_c = 1.8` (`p = 0.099` incl. `M4`, `0.157` excl. `M4`). Focal depth IQR narrowed from `1.22 km` to `0.80 km` around `10.1 km` (Levene `p = 4.7e-5` all magnitudes; `p = 0.010` at `M >= 1.5`), whereas epicentral distance tightening (`2.89 -> 2.57 km`) is significant across all magnitudes (`MWU p = 0.0031`) but not above completeness `M >= 1.5` (`p = 0.0826`).
3. **Track 2B (21-Year Central Apennines Retrospective Base-Rate Audit, 2005-2026):** Scanning all **257,387 official INGV ISIDe earthquakes** (`258,926` raw records minus `1,539` quarry blasts/explosions; `lat 41.5-43.5, lon 12.5-14.2`, scan window `2005-04-01` to `2026-11-01`, excluding active `M >= 5.5` aftershock zones within `50 km / 365 days`, using strictly fixed causal daily checkpoints `[t0, t0+1d, ..., t0+7d]` with zero future-dependent checkpoints). **Verdict: Even L'Aquila's own in-sample signature produces an 80% false-alarm ratio and misses 50% of major sequences.** At `M_c = 1.5` (programmatically set from `2005-2008` `MAXC + 0.2`), Rule 3 (90-day swarm `>= 30` events + `M >= 4.0` + post-`M4` clustering `<= 5 km` + `b`-value drop below `0.90`) triggered **5 distinct episodes** over 21 years: **1 in-sample hit (L'Aquila 2009)** and **4 false alarms** (Spoleto Dec 2005, Falerone Jan 2010, Castel Ritaldi Aug 2010, Norcia Sep 2019) that produced zero `M >= 5.5` earthquake (**`PPV = 20.0%`**, 95% Clopper-Pearson CI `[0.5%, 71.6%]`; **`FAR = 80.0%`**; **leave-L'Aquila-out out-of-sample hits: `0 / 4`**). Moreover, **all rules missed the 2016 Amatrice `Mw 6.0` mainshock** (299 fatalities), which struck without any `M >= 4.0` foreshock swarm (**Recall = `50.0%`**, `1 / 2` independent `M >= 5.9` Central Apennines sequences).

---

## Track 1: Forensic Audit of Radon Gas Precursors

### 1.1 Primary Literature Audit of Giampaolo Giuliani's 2009 L'Aquila Claims

Primary peer-reviewed evaluations establish four documented constraints on Giuliani's 2009 earthquake-prediction claims (Jordan et al., 2011, *Annals of Geophysics* 54(4), ICEF Report; Cicerone et al., 2009, *Tectonophysics* 476:371-396; Plastino et al., 2010, *J. Env. Radioactivity* 101(1):45-50; Woith, 2015, *Eur. Phys. J. Special Topics* 224(4):611-627):

1. **March 29, 2009 Sulmona false alarm:** On March 29, 2009, Giuliani publicly warned the mayor and residents of **Sulmona** (`42.049N, 13.926E`, ~55 km southeast of L'Aquila) of an imminent catastrophic earthquake, prompting public panic and a formal police report for *procurato allarme* (causing public alarm), as documented in contemporaneous Italian civil-protection and press records and reviewed alongside his February 17 and March 30, 2009 claims in Jordan et al. (2011). No major earthquake struck Sulmona; the `Mw 6.1` (USGS `Mw 6.3`) earthquake ruptured beneath L'Aquila 8 days later on April 6, 2009.
2. **Instrumentation and undocumented false-alarm log:** Giuliani's custom "radometers" used lead-shielded gamma-ray scintillators measuring radon progeny (`222Rn` decay products) without published calibration against meteorological confounders or a pre-registered alarm rule and complete false-alarm log (Jordan et al., 2011).
3. **Gran Sasso underground geochemistry (Plastino et al., 2010):** Independent peer-reviewed monitoring inside the deep Gran Sasso National Laboratory (INFN) reported pre-seismic groundwater **uranium** anomalies as a geodynamic strain indicator and strong **co-seismic and post-seismic** radon releases from rock micro-fracturing, rather than a validated short-term deterministic radon evacuation trigger.
4. **50-year literature bias (Woith, 2015):** Auditing >100 radon-precursor publications, Woith (2015) documented a strong negative correlation between reported anomaly rate and record length (`1 to >10` anomalies/year in `<3`-year series vs `<1`/year in `>5`-year series, which represent only 19% of studies), ~50% of published series highlighting exactly one anomaly, and ~5x higher anomaly rates in soil-gas stations than groundwater due to meteorological confounding.

### 1.2 Real-Data Retrospective Causal Molchan Test: INGV IRON Network (2009-2021)

We evaluated **7 long-running Central Apennines stations** (`CTTR`, `CMPL`, `FRME`, `MURB`, `PTRL`, `NRCA`, `SSFR`; `15,561` observed radon days; `4 indoor, 2 borehole, 1 shelter`) from the official **INGV IRON dataset** (*Nature Scientific Data* 2025, DOI `10.1038/s41597-025-04735-0`, Figshare `10.6084/m9.figshare.27292554.v1`). **Station inclusion rule:** these 7 stations comprise all Central Apennines IRON stations with `>= 1,500` observed radon days for which Open-Meteo Historical Weather API files were retrieved prior to API `HTTP 429` rate-limiting (`CDCA` and `BADI` also exceed 1,500 days but were excluded by the API rate limit during retrieval). Each station is paired with Open-Meteo Historical Weather API daily fields (2m temperature, surface pressure, 24h pressure tendency `dP`, 3-day cumulative precipitation, max wind speed) and station internal temperature where `>= 50%` non-missing in the initial 180-day training window (strictly causal feature inclusion; zero usable relative-humidity records exist across these 7 stations, so raw and humidity-corrected radon columns are identical). Zero-valued radon readings (e.g., 33 readings at `MURB`) are retained (`log1p(Rn)`).

**Retrospective causal protocol:**
- **Raw Radon (`z_raw`):** Daily median `log1p(Rn)` standardized against its past 90-day rolling window (`[t-90, t-1]`, min 30 days).
- **Season + Meteorology Detrended (`z_detrend`):** Expanding-window Ridge regression (`alpha = 10.0`, refit every 30 days using only past rows after a 180-day warmup) on 1st/2nd annual harmonics plus Open-Meteo weather covariates (and station temperature for the 6 stations meeting the initial 180-day coverage rule; excluded at `CMPL`), with residuals causally standardized over `[t-90, t-1]`. Note that Open-Meteo historical weather products carry a multi-day reanalysis publication lag (~5 days), so this is a **retrospective causal upper bound** rather than a real-time operational forecast.
- **Exact Molchan ASS & Calendar-Day Circular Shifts:** Alarms on day `t` cover strictly future days `[t+1, t+14]`. Targets are declustered (`>= 14d` separation, keeping first event) INGV earthquakes (`EventType == 'earthquake'`) with `M >= 4.0` within `100 km` (primary) and Dobrovolsky strain radius `R_D = 10^(0.43 M) km` for `M >= 3.5`. We compute the exact full-threshold trapezoidal Molchan Area Skill Score `ASS = (1 - pi) * (AUROC - 0.5)` and test significance via **calendar-day circular time-shift permutations** (up to `2,000` shifts with `|shift| >= 30d` on the full contiguous calendar grid, preserving missing-data gaps) with Benjamini-Hochberg FDR per test family. To separate detrending effects from coverage changes, we also report `Raw (Matched Mask)` evaluated on the exact detrended valid-day mask.

| Station (Type) | Span (Obs. Days) | Season+Meteo OOS `R^2` | Raw `n_eq` (`<=100km`) | Raw ASS (`p`, `q_BH`) | Matched-Mask Raw ASS | Detrend `n_eq` | Detrend ASS (`p`, `q_BH`, shifts) | Dobrovolsky Detrend ASS (`n`, `q_BH`) |
|---|---|---:|---:|---|---:|---:|---|---|
| **CTTR** (indoor; 10.9 km Amatrice) | 2010-2021 (3,920d) | 0.364 | 14 | `-0.0360` (0.707, 0.707) | `-0.0488` | 13 | `-0.0211` (0.614, 0.664; 2000) | `-0.0459` (27, 0.922) |
| **CMPL** (indoor) | 2009-2019 (1,803d) | 0.179 | 4 | `+0.1064` (0.287, 0.707) | `+0.0946` | 4 | `+0.1283` (0.244, 0.502; 1980) | `+0.1080` (4, 0.668) |
| **FRME** (indoor; 26.2 km S L'Aquila) | 2013-2021 (2,705d) | 0.540 | 11 | `-0.0107` (0.567, 0.707) | `+0.1196` | 5 | `+0.2379` (0.003, **0.018**; `p_fk=0.036`; 2000)* | `+0.0967` (6, 0.448) |
| **MURB** (borehole) | 2013-2017 (1,510d) | 0.270 | 4 | `-0.0453` (0.669, 0.707) | `-0.0527` | 4 | `+0.0794` (0.251, 0.502; 1540) | `+0.1498` (4, 0.448) |
| **PTRL** (indoor) | 2010-2015 (1,757d) | 0.265 | 0** | N/A | N/A | 0** | N/A | `-0.2719` (3, 0.922) |
| **NRCA** (shelter; Norcia) | 2016-2021 (1,807d) | 0.178 | 10 | `+0.1112` (0.089, 0.535) | `-0.0831` | 4 | `+0.0088` (0.442, 0.663; 1894) | `-0.0578` (10, 0.922) |
| **SSFR** (borehole) | 2013-2020 (2,059d) | 0.599 | 6 | `+0.0109` (0.453, 0.707) | `+0.0082` | 6 | `-0.0463` (0.664, 0.664; 2000) | `-0.1667` (5, 0.922) |
| **6 Primary Eval. Mean** | **13,804 obs. d** (15,561 all 7) | **0.355** (0.342 all 7) | 49 total | **`+0.0227` (0/6 BH)** | **`+0.0063`** | 36 total | **`+0.0645` (1/6 BH)* ** | **`-0.0268` (0/7 BH)** |

*\*`FRME` note: `FRME` has a 13-month station-temperature outage (July 29, 2016 - August 5, 2017) that removes 6 of its 11 `M >= 4.0` targets (including the 2016-2017 Amatrice-Norcia sequence). Restricting raw radon to that exact same 5-target mask already raises `FRME` raw ASS from `-0.0107` to `+0.1196`, showing much of the apparent raw-to-detrended jump is a sample-coverage artifact; conditioning calendar circular shifts on exact target count `k = 5` yields `p_fixed_k = 0.0360` (`n = 110` shifts, 6-station BH `q = 0.216`, failing FDR); and `FRME` fails raw testing (`p = 0.567`) and Dobrovolsky testing (`q = 0.448`).*
*\*\*`PTRL` note: `PTRL`'s lone `M >= 4.0` target within 100 km (August 28, 2010) fell both inside a 4-month raw-radon data gap (July 20 - November 18, 2010) and inside the 180-day Ridge warmup, leaving 0 valid `100 km` targets.*

---

## Track 2: L'Aquila 2009 Foreshock Forensics & 21-Year Central Apennines Base-Rate Audit

### 2.1 Retrospective Epicenter-Conditioned L'Aquila 2009 Foreshock Forensics

We analyzed all **8,937 official INGV ISIDe earthquakes** in the L'Aquila box (`lat 42.0-42.7, lon 13.0-13.8`, `2008-10-01` to `2009-05-01`, `0` non-earthquakes excluded; `518` strictly pre-mainshock `< 2009-04-06T01:32:40.400Z`; `383` within `25 km` of EventID `1895389`). Because the `25 km` selection radius, epicentral distances, and final-72h window are conditioned on the eventual mainshock hypocenter, these measurements are explicitly **retrospective epicenter-conditioned forensics** rather than prospective real-time signals. Per-window `MAXC + 0.2` completeness is `1.5` pooled, `1.6` in Jan 1 - Mar 30, and `1.5` in Mar 30 - Apr 6.

| Retrospective Window (`<= 25 km` of Mainshock) | Events `N` (`N >= 1.5`) | Rate (`/day`) | Max `M` | Median Dist to MS (IQR) | Median Depth (IQR) | Discrete MLE `b` (`M >= 1.5`, Shi-Bolt SE / Fisher SE) |
|---|---:|---:|---:|---|---|---|
| Oct 1 - Dec 31, 2008 (Background) | 37 (20) | 0.40 | 2.4 | 18.97 km (5.79) | 11.0 km (4.70) | `1.165 ± 0.203 / 0.261` |
| **Jan 1 - Mar 30 (Pre-`Mw 4.0`)** | 208 (93) | 2.35 | 2.9 | 2.89 km (2.61) | 9.4 km (1.22) | **`1.067 ± 0.092 / 0.111`** |
| Mar 30 `13:38` - Mar 31 `16:30` (Pre-Commission Cutoff) | 61 (48) | 54.51 | 4.0 | 2.37 km (1.35) | 10.1 km (0.90) | `0.731 ± 0.098 / 0.106` |
| Mar 30 `13:38` - Apr 3 `01:32` (First 3.5d Post-`M4`) | 101 (67) | 28.89 | 4.0 | 2.58 km (1.23) | 10.1 km (0.90) | `0.761 ± 0.080 / 0.093` |
| **Mar 30 `13:38` - Apr 6 `01:32` (Full Post-`M4` Week)** | 138 (84) | **21.24** | **4.0** | **2.57 km (1.27)** | **10.1 km (0.80)** | **`0.736 ± 0.074 / 0.080`** |
| Final 72 Hours (Apr 3 `01:32` - Apr 6 `01:32`) | 37 (17) | 12.33 | 3.9 | 2.54 km (1.56) | 10.0 km (0.70) | `0.652 ± 0.168 / 0.158` |

**Complete `b`-Value, Completeness, Magnitude-Scale, and Cutoff Sensitivity Table (10,000-draw Monte Carlo permutation, 1-sided):**

| Test Specification (Jan 1 - Mar 30 vs. Post-Mar 30) | `n_early` / `n_late` | `b_early -> b_late` | `Delta b` | MC Perm `p` (1-sided) |
|---|---:|---|---:|---:|
| Primary `M_c = 1.5`, incl. `Mw 4.0` (Full week to Apr 6) | 93 / 84 | `1.067 -> 0.736` | `-0.331` | `0.0042` |
| **`M_c = 1.5`, excl. triggering `Mw 4.0`** | 93 / 83 | `1.067 -> 0.767` | `-0.300` | `0.0063` |
| `M_c = 1.6`, excl. `Mw 4.0` (early-window `MAXC+0.2`) | 76 / 73 | `1.121 -> 0.808` | `-0.313` | `0.0128` |
| `M_c = 1.8`, incl. / excl. `Mw 4.0` | 46 / 58 (57) | `1.155 -> 0.884 (0.943)` | `-0.271 (-0.212)` | `0.0994 (0.1569)` |
| `M_c = 2.0`, incl. / excl. `Mw 4.0` | 30 / 36 (35) | `1.313 -> 0.817 (0.889)` | `-0.496 (-0.423)` | `0.0325 (0.0612)` |
| **`ML`-only magnitude scale (`M_c = 1.5`, no `Mw`/`Md` mixing)** | 91 / 77 | `1.055 -> 0.853` | `-0.202` | `0.0478` |
| **Strict Pre-Commission Cutoff (Mar 31 `16:30 UTC`), incl. / excl. `M4`** | 93 / 48 (47) | `1.067 -> 0.731 (0.786)` | `-0.336 (-0.281)` | `0.0092 (0.0203)` |

**Key physical & statistical qualifications:**
- **Omori decay ambiguity:** Post-March-30 seismicity decayed from `28.89/day` (first 3.5 days) to `12.33/day` (final 72h), a pattern that closely resembles ordinary Omori aftershock decay following an `Mw 4.0` earthquake rather than monotonic pre-rupture acceleration (until the final 5 hours, when `Mw 3.9` and `Mw 3.5` struck).
- **Spatial & depth completeness check:** Focal depth variance narrowed significantly both across all magnitudes (Levene `p = 4.7e-5`) and restricted to `M >= 1.5` (`p = 0.010`), clustering around `10.0-10.1 km` (compared to the `8.3 km` catalog mainshock depth; routine catalog depth uncertainties were not independently modeled). Epicentral distance tightening (`2.89 -> 2.57 km`) is statistically significant across all magnitudes (`MWU p = 0.0031`) but not above completeness `M >= 1.5` (`p = 0.0826`), and IQR widened again to `1.56 km` in the final 72 hours.
- **Origin-aligned 100 Hz `MN.AQU HHZ` waveforms:** Decoding all **40 / 40** requested local (`<= 15 km`) `M >= 2.2` foreshock waveforms, trimming strictly to `[t_origin - 1.0s, t_origin + 8.0s]` (`2-10 Hz` bandpass), and cross-correlating 5-second peak-centered sub-windows (`+-1.0 s` lag search) shows within-period candidate multiplet pairs (`|CC| >= 0.80`) rising from `4/171 (2.34%)` early to `14/210 (6.67%)` late, and within-period median nearest-neighbor `|CC|` rising from `0.6945` to `0.8411` (`Delta = +0.1466`, 5,000-draw event-level permutation 1-sided `p = 0.106`). Because this uses single-station vertical-component correlation without multi-station relocation, these are candidate waveform multiplets rather than confirmed repeating earthquakes.

### 2.2 21-Year Central Apennines Retrospective Base-Rate Audit (2005-2026)

We scanned **257,387 official INGV ISIDe earthquakes** (`258,926` raw records minus `1,538` quarry blasts and `1` explosion; `lat 41.5-43.5, lon 12.5-14.2`, scan window `2005-04-01` to `2026-11-01`). Over 21 years, the catalog contains 5 `M >= 5.5` earthquakes belonging to **2 independent `M >= 5.9` sequences**: (1) **L'Aquila `2009-04-06` (`Mw 6.1`)** and (2) **Amatrice `2016-08-24` (`Mw 6.0`)** (followed within `50 km / 365 days` by Visso `Mw 5.9`, Norcia `Mw 6.5`, and Capitignano `Mw 5.5`).

For every non-aftershock `M >= 4.0` anchor (excluding active `M >= 5.5` aftershock zones within `50 km` and `365 days`), we evaluated **strictly fixed causal daily checkpoints** `[t0, t0+1d, ..., t0+7d]` (zero future-dependent checkpoints; fixed pre-trigger baseline `[t0 - 90d, t0)`), merged overlapping alerts within `30 days / 35 km`, and scored hits against earliest independent `M >= 5.9` targets in `(tc, tc + 30d]` within `35 km`:

| Retrospective Causal Rule (`2005-04-01` to `2026-11-01`) | `M_c` | Episodes | Hits (`M>=5.9`) | False Alarms (Zero `M>=5.5`) | **In-Sample PPV** | **FAR** | **Recall (Indep. `M>=5.9`)** | **Leave-L'Aquila-Out** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Rule 1:** Any non-aftershock `M >= 4.0` | 1.5 | 16 | 1 (L'Aquila) | 15 | **6.2%** | **93.8%** | 50.0% (1/2) | 0 / 15 |
| **Rule 2:** `M >= 4.0` + 90d swarm (`>= 30` ev.) | 1.5 | 8 | 1 (L'Aquila) | 7 | **12.5%** | **87.5%** | 50.0% (1/2) | 0 / 7 |
| **Rule 3 (Primary, in-sample):** Full L'Aquila Signature (+ tight `<= 5 km` + `b`-drop `< 0.90`) | **1.5** | **5** | **1 (L'Aquila)** | **4** | **20.0%** | **80.0%** | **50.0% (1/2)** | **0 / 4** |
| *Sensitivity: Rule 3 at `M_c = 1.8` (`>= 15` ev.)* | 1.8 | 4 | 1 (L'Aquila) | 3 | 25.0% | 75.0% | 50.0% (1/2) | 0 / 3 |
| *Sensitivity: Rule 3 at `M_c = 2.0` (`>= 15` ev.)* | 2.0 | 4 | 1 (L'Aquila) | 3 | 25.0% | 75.0% | 50.0% (1/2) | 0 / 3 |
| *Sensitivity: Rule 3, strictly pre-`M4` swarm (`>= 30`)* | 1.5 | 4 | 1 (L'Aquila) | 3 | 25.0% | 75.0% | 50.0% (1/2) | 0 / 3 |
| *Sensitivity: Rule 3, 730-day aftershock exclusion* | 1.5 | 5 | 1 (L'Aquila) | 4 | 20.0% | 80.0% | 50.0% (1/2) | 0 / 4 |

**The 4 Non-Mainshock Rule 3 False Alarms (at `M_c = 1.5`, Clopper-Pearson 95% CI for `1/5` PPV: `[0.5%, 71.6%]`):**
1. **2005-12-15 Spoleto (PG), `M 4.0`:** `n90 = 79`, `d_post = 1.71 km`, `b: 0.822 -> 0.763` -> Zero `M >= 5.5` quake.
2. **2010-01-10 Falerone (FM), `M 4.0`:** `n90 = 79`, `d_post = 3.02 km`, `b: 0.885 -> 0.674` -> Zero `M >= 5.5` quake.
3. **2010-08-28 Castel Ritaldi (PG), `M 4.1`:** `n90 = 43`, `d_post = 1.43 km`, `b: 1.388 -> 0.648` -> Zero `M >= 5.5` quake.
4. **2019-09-01 Norcia (PG), `M 4.0`:** `n90 = 208`, `d_post = 0.99 km`, `b: 1.188 -> 0.558` -> Zero `M >= 5.5` quake.
*(Note: Spoleto and Falerone already had `b_pre < 0.90` prior to the `M 4.0`, and Norcia 2019 occurred ~3 years after the 2016 Norcia `Mw 6.5` sequence, surviving even a 730-day exclusion window.)*

---

## Scientific & Operational Conclusions

1. **No reliable radon earthquake-prediction skill is established in Italy.** Historically, Giuliani's March 29, 2009 warning named the wrong town (Sulmona, ~55 km away) 8 days early without a validated alarm rule or false-alarm log (Jordan et al., 2011). Quantitatively, across 15,561 station-days of INGV's post-2009 IRON network, seasonal and meteorological covariates account for up to 59.9% of out-of-sample `log1p(Rn)` variance, raw radon yields `0/6` BH-FDR discoveries (`ASS = +0.023`), Dobrovolsky scaling yields `0/7` (`ASS = -0.027`), and the lone detrended BH-FDR hit (`FRME`, `n = 5`) is heavily sensitive to a 13-month temperature outage.
2. **L'Aquila 2009 did exhibit measurable pre-mainshock seismic anomalies by March 31, yet they remain operationally ambiguous.** Even truncated strictly at the March 31 `16:30 UTC` (`18:30 CEST`) Commission meeting start, `b`-value at `M_c = 1.5` had dropped from `1.067` to `0.731` (`p = 0.0092`; `0.786`, `p = 0.0203` excluding `Mw 4.0`) alongside a sharp burst of `M >= 3.0` shocks, which is difficult to reconcile with public reassurances that the ongoing swarm was discharging hazard. At the same time, post-March-30 rate decay (`28.9 -> 12.3/day`) and `M_c`/`ML` sensitivity show how difficult real-time separation from an ordinary `M 4.0` aftershock sequence was.
3. **Catalog-based deterministic evacuation rules fail base-rate reality even with 2026 archives.** Within this catalog-based rule family tuned in-sample to L'Aquila's exact signature, 4 of 5 matching Central Apennines swarms over 21 years fizzled out without a major earthquake (`80%` FAR; `0/4` leave-L'Aquila-out), while Amatrice 2016 (`Mw 6.0`, 299 fatalities) struck with zero `M >= 4.0` swarm warning (`50%` recall). These results support **probabilistic Operational Earthquake Forecasting (OEF)** paired with structural seismic retrofitting rather than deterministic short-term evacuation alarms.

---

## Methodological Limitations

1. **In-sample Rule 3 construction, `M_c` timing, mixed scales, and small `N = 2` mainshocks:** Rule 3 was intentionally built around L'Aquila 2009; excluding L'Aquila leaves `0/4` hits, and with only 2 independent `M >= 5.9` Central Apennines sequences in 21 years, binomial uncertainty is wide (`1/5` Clopper-Pearson 95% CI `[0.5%, 71.6%]`). The `2005-2008` completeness calibration (`M_c = 1.5`) post-dates the December 2005 Spoleto alarm, and Track 2B pools INGV `ML`/`Md`/`Mw` scales without homogenization.
2. **IRON radon statistical power, target declustering & edge censoring:** IRON began operating in late 2009 (post-L'Aquila), so it tests 2010-2021 Central Apennines earthquakes (including Amatrice-Norcia 2016) rather than L'Aquila 2009 itself. Simple 14-day first-event declustering can retain prolonged aftershocks beyond 14 days (e.g., 2016-2017 sequence) and does not separate independent mainshocks from secondary shocks. With `3-14` (`100 km`) and `3-27` (Dobrovolsky) target days per station, power to detect weak signals is limited. Stations near the catalog box edge (`PTRL`, `MURB`) have partial western 100 km coverage, and BH-FDR is computed separately per pre-specified test family (raw `100 km`, detrended `100 km`, Dobrovolsky).
3. **Independence assumptions in retrospective `b`-value/rank tests:** Event-level permutation, Mann-Whitney, and Levene tests treat individual swarm events as exchangeable and are reported as descriptive sensitivity diagnostics rather than formal prospective p-values.

## Reproduction

All analysis scripts are self-contained under `scripts/` using relative repository paths (`python3 scripts/<script>.py` with `numpy`, `scipy`, `pandas`, `matplotlib`, `scikit-learn`):
1. `scripts/fetch_ingv_catalogs.py` (INGV FDSNWS catalogs)
2. `scripts/fetch_iron_radon.py` & `scripts/download_iron_apennines.py` (INGV IRON Figshare DOI `10.6084/m9.figshare.27292554.v1`)
3. `scripts/fetch_era5_meteo.py` (Open-Meteo Historical Weather API)
4. `scripts/analyze_iron_radon_molchan.py` (Track 1 Molchan & calendar circular-shift audit)
5. `scripts/analyze_laquila_2009.py` & `scripts/analyze_laquila_waveforms.py` (Track 2A catalog & origin-aligned `MN.AQU` waveforms)
6. `scripts/analyze_apennines_21yr_ppv.py` (Track 2B 21-year retrospective base-rate audit)
7. `scripts/make_figure.py` followed by `ffmpeg` `palettegen`/`paletteuse dither=none` to produce `figures/laquila_2009_forensics_v1_pal256.png`.
