# Independent referee report

**Recommendation: Major revision.**

The study contains a genuine, substantial CALIPSO observational signal. Both analysis scripts reproduce their respective JSON outputs exactly. However, several headline conclusions depend on incorrectly implemented selection criteria, contaminated reference periods, statistical pseudoreplication, and physical interpretations that exceed the information content of the measurements.

I independently examined all five requested files, reran both analyses against the 193 local L2 granules and 100 L3 granules with file writes suppressed, and performed additional sensitivity calculations directly from the underlying data. No project files were modified.

## 1. Numerical reproducibility

| Quantity | Reported | Independent verification | Assessment |
|---|---:|---:|---|
| L2 orbit counts | 74 / 43 / 76 | 74 / 43 / 76 | Pass |
| Control profiles | 49,401 | 49,401 | Pass, denominator caveat |
| Control mean sAOD | 0.000665 | 0.000664519 | Pass |
| Control median backscatter | 0.00077 | 0.000769547 | Pass |
| Early peak sAOD | 2.293 | 2.293181 | Pass under implemented selection |
| Early peak backscatter | 0.0307 | 0.030745745 | Pass under implemented selection |
| Low-PDR fraction | 96.0% | 5,767 / 6,005 = 96.04% | Pass |
| Overall median PDR | 0.0099 | 0.00987861 | Pass |
| Median altitude separation | 0.90 km | 0.898 km | Pass |
| Mann–Whitney U | 141,998.5 | 141,998.5 | Pass numerically |
| Mann–Whitney p | 0.00163 | 0.001626908 | Pass numerically |
| Leading-edge OLS | 23.51°/day | 23.51355°/day | Pass numerically |
| Post-outage contiguous interceptions | 11 / 76 | **3 / 76** | Fail |
| Post-outage longitude sectors | 6 / 12 | **3 / 12** | Fail |
| Consecutive monthly observations | 100 | **100 of 102** | Fail |
| SH baseline months | 36 | 36, JSON declares 35 | Inconsistent |
| NH baseline months | 29 | 29 | Pass |
| Hunga peak band sAOD | 0.03031 | 0.03031 | Pass |
| Hunga peak enhancement | 4.87× | 4.87176× | Pass conditionally |
| Hunga standardized anomaly | 18.4σ | 18.4197σ | Pass conditionally |
| Hunga threshold altitude | 30.07 km | 30.06577 km | Pass conditionally |
| June 2023 enhancement | 2.36× | 2.36× | Pass conditionally |

Both regenerated JSON documents were **byte-for-byte identical** to the supplied results. This establishes computational reproducibility from the cached files. It also confirms that the substantive discrepancies originate in the analysis and interpretation.

## 2. Numbered publication blockers

### Blocker 1 — The contiguous-profile detector does not test contiguity

**Location:** `02_analyze_l2_orbits.py`, lines 103–109.

```python
strong_prof = np.any(strong_bins, axis=1)
n_strong = int(strong_prof.sum())

if n_strong < MIN_CONTIGUOUS_PROFILES:
    continue
```

This counts qualifying profiles anywhere within an orbit's latitude band. Twenty completely disconnected detections satisfy the criterion.

I independently calculated uninterrupted runs of qualifying profiles in their original along-track order.

| Period | Script detections | Actual runs ≥20 profiles |
|---|---:|---:|
| January 10–14 | 0 / 74 | 0 / 74 |
| January 16–19 | 5 / 43 | 5 / 43 |
| January 26–31 | 11 / 76 | **3 / 76** |

The eleven post-outage orbit maximum run lengths are:

`35, 4, 3, 5, 13, 4, 9, 30, 7, 16, 32`

Restricting centroids and associated measurements to qualifying runs changes several reported results.

| Measurement | Published | Run-restricted |
|---|---:|---:|
| Post-outage longitude sectors | 6 | 3 |
| Post-outage median centroid altitude | 24.98 km | 26.37 km |
| Early maximum sAOD | 2.2932 | 2.2683 |
| Early maximum backscatter | 0.03075 | 0.02638 |
| Early valid PDR bins | 6,005 | 2,455 |
| High-PDR bins | 38 | 16 |

The early plume detection survives. The claimed post-outage belt verification does not survive.

**Required correction:** Implement genuine run-length filtering, propagate the resulting spatial masks through every derived quantity, and regenerate all tables and figures.

### Blocker 2 — The negative control does not establish a zero false-positive rate or validated SAA rejection

The observation of zero qualifying control orbits is reproducible. The control nevertheless contains:

- 55 strong profiles.
- Maximum sAOD of 1.0231.
- Maximum backscatter of 0.03262 km⁻¹ sr⁻¹, exceeding the reported early plume maximum.
- Maximum extinction of 3.6358 km⁻¹.

The reported control statistics use substantially different populations.

| Control population | Count |
|---|---:|
| Geographically selected profiles | 49,401 |
| Accepted sAOD columns | 41,517 |
| Positive sAOD columns | 181 |
| Positive, altitude-qualified backscatter bins | 1,365 |
| Columns flagged −111 | 7,884 |

NASA identifies −111 as degraded column quality due to low laser energy. The V5 documentation also describes the South Atlantic Anomaly and the instrument's low-energy mitigation procedures. The script provides no independent geographic or quality-flag demonstration that the residual detections are radiation spikes. [NASA CALIOP V5 profile documentation](https://asdc.larc.nasa.gov/documents/calipso/quality_summaries/cal_lid_l2_pro_v5-00_desc_qs.pdf)

The 3,450× and 40× enhancement factors are arithmetically correct. They compare extreme plume values with a highly zero-inflated control mean and a conditional positive-bin median, respectively. Their physical interpretation requires qualification.

Furthermore, zero detections in 74 independent trials gives a one-sided 95% upper confidence bound of approximately **3.97%** on the orbit-level false-positive probability. Independence itself requires justification.

The control also overlaps the separate January 13, 2022 stratospheric eruption documented by [Carn et al. (2022)](https://doi.org/10.3389/feart.2022.976962). Restricting the control to observations before January 13 at 15:20 UTC retains zero detections across 53 granules, while changing mean sAOD to 0.000767.

**Required correction:** Report zero *observed* control detections, disclose all denominators and quality exclusions, validate SAA rejection, and include the earlier control sensitivity analysis.

### Blocker 3 — The hemispheric quiet baselines are demonstrably event-contaminated

**Location:** `03_analyze_l3_comparative.py`, lines 133–140 and 353–356.

The SH/tropical baseline includes the 2018 Ambae eruptions, which substantially perturbed stratospheric aerosol loading. This is established in the literature, including [Kloss et al. (2020)](https://doi.org/10.1029/2020JD032410) and [Malinina et al. (2021)](https://doi.org/10.5194/acp-21-14871-2021).

Additional problems include:

- The Calbuco analysis window overlaps its own reference period during July–October 2016.
- The NH exclusion of the 2017 Canadian pyroCb is sensible, but does not establish that all remaining months are uncontaminated.
- Seasonal variability is pooled into a single reference distribution.
- The JSON and script docstring declare 35 SH months. The implemented selection contains 36.

As a sensitivity experiment, I restricted the SH reference to July 2016–March 2018, before the 2018 Ambae perturbation.

| Hunga metric | Published baseline | Earlier 21-month baseline |
|---|---:|---:|
| Peak enhancement | 4.87× | 5.46× |
| Standardized anomaly | 18.42 | 54.07 |
| Threshold altitude | 30.07 km | 29.71 km |

This alternative is illustrative and has its own sampling limitations. The magnitude of the change demonstrates that the standardized anomalies are strongly reference-dependent.

**Required correction:** Construct independently justified, seasonally evaluated reference periods, exclude overlapping event windows, and propagate baseline uncertainty. Withdraw the description “strictly event-free” until demonstrated.

### Blocker 4 — The decay regression uses an incorrect time axis and selective observations

**Location:** `03_analyze_l3_comparative.py`, lines 86–126 and 275–279.

January 2015 through June 2023 contains 102 calendar months. The local archive omits:

- February 2016.
- November 2022.

The code constructs time using `np.arange(len(decay_idx))`, compressing each missing month out of elapsed time. It additionally excludes all nonpositive excess-sAOD observations.

I repeated the nonlinear regression using actual elapsed calendar months, retaining the original fitted function and parameter bounds.

| Event | Published half-life | Calendar-corrected, positive excess | Calendar-corrected, all observations |
|---|---:|---:|---:|
| Hunga Tonga | 14.54 | **17.46** | **17.46** |
| Australian Black Summer | 4.43 | 4.43 | **3.99** |
| Raikoke | 3.68 | 3.68 | **3.33** |
| Calbuco | 2.59 | **2.83** | **2.83** |
| Pacific NW / BC | 7.40 | 7.40 | **4.57** |

All values are months.

Hunga's calendar-corrected exponential fit has **R² = 0.0944**, even poorer than the reported 0.1118.

Its published upper confidence limit is also diagnostic:

\[
120\ln 2 = 83.1777\ \mathrm{months}.
\]

The reported 83.18-month upper limit is exactly the imposed optimization boundary. The confidence interval is therefore bound-limited.

The description of the other events as clean monotonic decays is contradicted by their supplied monthly series. Australia, Raikoke and Calbuco exhibit four, five and four month-to-month increases, respectively, after their selected peaks.

Hunga exhibits a sharp decline followed by a rebound and sustained enhancement. The data support persistence and poor agreement with a single exponential. They do not establish a particular plateau mechanism or SO₂ oxidation history.

**Required correction:** Use calendar time, retain appropriately modeled signed residuals, account for temporal dependence and baseline uncertainty, and remove Hunga's half-life as a physically interpretable headline estimate. Test alternative models before claiming a specific decay regime.

### Blocker 5 — The transport regression is underpowered and does not verify circumnavigation

**Location:** `02_analyze_l2_orbits.py`, lines 225–263.

The leading-edge regression contains only **three observations**, selected as the maximum westward centroid on each available detection day.

| Regression property | Independent result |
|---|---:|
| Slope | 23.5136°/day |
| Standard error | 2.4689°/day |
| Intercept | −7.7153° |
| R² | 0.9891 |
| Residual degrees of freedom | 1 |
| Two-sided slope p-value | 0.0666 |
| Conventional 95% slope interval | −7.86 to 54.88°/day |
| All-five-intercept slope | 20.68°/day |
| All-five-intercept R² | 0.8771 |

The reported ±2.47 is one standard error. The angular-to-linear speed conversion at 20°S is correct, and the resulting speeds are physically plausible.

However:

- Daily maximum sampled centroids are imperfect proxies for a continuously observed leading edge.
- The time coordinate comes from the granule filename. Actual plume interception occurs approximately 32–35 minutes later.
- Occupied longitude sectors do not measure continuous angular coverage.
- The corrected post-outage detector identifies only three sectors.

The January 31 detection near 351° westward displacement is consistent with near-global transport under the assumed trajectory. It cannot independently establish a complete revolution or winding number.

**Required correction:** Use profile-level timestamps, disclose the three-point selection and conventional regression uncertainty, report all-five and through-origin sensitivities, and describe 15.3–16.9 days as model-based extrapolations.

### Blocker 6 — The PDR statistical inference and chemical identification are unsupported

**Location:** `02_analyze_l2_orbits.py`, lines 147–162 and 265–298.

The supplied Mann–Whitney statistic and bootstrap interval reproduce exactly. Their inferential interpretation is compromised by spatial dependence.

The 38 high-PDR bins occupy only **29 profiles across five intercepts**. Adjacent altitude bins and neighboring profiles are correlated. The bootstrap independently resamples individual bins and additionally caps the low-PDR sample at 5,000.

The Mann–Whitney test assesses differences in rank distributions. It does not independently establish chemical composition or a median sedimentation displacement.

There are also selection inconsistencies:

- PDR is collected across the entire qualifying orbit latitude band.
- The detector's strong-profile mask is absent from the PDR selection.
- Of 7,116 backscatter-qualified early bins, 1,111 have negative PDR estimates and are excluded.
- The script docstring specifies different classification thresholds from the executable code.

The corrected contiguous-run sensitivity gives 2,366 low-PDR bins and 16 high-PDR bins, with a descriptive median separation of approximately **0.81 km**.

Low depolarization is consistent with predominantly spherical particles. CALIOP alone cannot uniquely distinguish aqueous sulfate, hydrated ash, other spherical aerosols, or establish gaseous water abundance. High depolarization likewise does not uniquely identify volcanic ash. NASA specifically documents sensitivity of PDR retrievals to attenuation and extinction-retrieval errors. [NASA V5 documentation, pp. 18–19](https://asdc.larc.nasa.gov/documents/calipso/quality_summaries/cal_lid_l2_pro_v5-00_desc_qs.pdf)

Independent observations support rapid development of predominantly spherical aerosol in this plume. [Legras et al. (2022)](https://doi.org/10.5194/acp-22-14957-2022)

**Required correction:** Use neutral low- and high-PDR classifications, report orbit-level results, evaluate retrieval uncertainties, and use spatially clustered inference. With five intercepts, any strong significance claim requires considerable restraint.

### Blocker 7 — The L3 altitude metric is mischaracterized, and one event is incorrectly reported

**Location:** `03_analyze_l3_comparative.py`, lines 219–273.

The code implements an anomaly threshold of ≥5 baseline standard deviations and ≥0.10 ASR. The docstring specifies 0.15.

The resulting Hunga altitude is reproducible. Its designation as a “noise-free plume top” is unjustified.

| Event | Threshold 0.10 | Threshold 0.15 |
|---|---:|---:|
| Hunga | 30.07 km | 29.35 km |
| Australia | 20.37 km | 18.93 km |
| Raikoke | 18.57 km | 17.49 km |
| Calbuco | 19.29 km | 18.57 km |
| Pacific NW / BC | No joint detection | No joint detection |

Three additional numerical problems require correction.

- **Pacific NW / BC:** Its maximum standardized ASR anomaly is **13.43σ**, with absolute anomaly 0.07217. It fails the absolute threshold. The table's `<5 sigma` entry is false.
- **Peak anomaly altitude:** The script selects the month with maximum absolute zonal ASR and then computes that month's maximum anomaly altitude. For Pacific NW / BC, the actual maximum anomaly is at **12.46 km**, versus the published 14.98 km.
- **Different peak months:** Hunga's threshold altitude occurs in January, peak band sAOD and zonal anomaly in February, and maximum gridcell ASR in April. These measurements need separate time labels.

The gridcell comparisons also require sample-count and uncertainty screening. Australia's maximum ASR occurs at 34.74 km, Calbuco's at 32.22 km, and Raikoke's at 26.83 km, well above the respective zonal threshold heights. The Raikoke maximum contains only seven accepted samples.

Finally, the claimed universal altitude masking is inaccurate. Both scripts use precomputed stratospheric column optical depths without applying the stated additional altitude gates. The L3 saved Hunga anomaly array at lines 322–331 also omits the tropopause mask.

**Required correction:** Define these as operational detection heights, correct the anomaly-selection algorithm and Pacific NW entry, distinguish column and profile masks, report peak dates, and perform threshold and retrieval-quality sensitivity analyses.

### Blocker 8 — Instrument specifications, mission chronology, citations and acquisition provenance require correction

| Claim | Referee finding |
|---|---|
| L2 vertical resolution of 60 m through 30 km | Incorrect. NASA specifies 60 m below 20.2 km and **180 m above 20.2 km**. |
| L2 upper boundary | Nominal 30 km is correct. The highest sampled center is 29.7963 km. |
| Contact with the upper bin proves an injection above 30 km | Unsupported by L2 alone. The observation is vertically censored. |
| January 20–25 outage | Confirmed as an observational gap. The precise safe-mode attribution requires an operational citation. January 18 also has only one local nighttime granule. |
| Mission terminated June 30, 2023 | Incorrect. NASA ended science operations on **August 1, 2023**. June is the final monthly observation in this archive. |
| Canadian May–June sAOD | Verified independently as 0.0119511 and 0.0098901. |
| Canadian July–August peak | External attribution absent from the analyzed archive. Requires evidence and a defined peak variable. |
| MLS HTTP 403 | Disclosed appropriately as an access limitation, but no supplied request log independently establishes the response. |
| L3 DOI | Correct. |
| L2 DOI | Missing from the report. |

Relevant primary references include:

- [NASA CALIPSO L2 aerosol profiles V5-00](https://doi.org/10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00).
- [NASA CALIPSO L3 stratospheric aerosol profiles V2-00](https://doi.org/10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00).
- [NASA CALIPSO mission chronology](https://science.nasa.gov/mission/calipso/).
- [Published discussion documenting the January 20–25 CALIOP outage](https://acp.copernicus.org/articles/22/14957/2022/acp-22-14957-2022-discussion.html).
- [Proud et al. (2022), independent 57 km eruption-height measurement](https://pubmed.ncbi.nlm.nih.gov/36378963/).
- [Stratospheric impact of the anomalous 2023 Canadian wildfires](https://doi.org/10.5194/acp-25-14551-2025).

The Canadian exclusion from comparative lifetime estimation is reasonable. Its numerical note is hard-coded at lines 359–363 of the L3 script, although the underlying values independently verify.

There is also an acquisition reproducibility defect. The supplied download manifest records **117 L2 downloads**, and `01_download_calipso.py` never requests the additional 76 `circumnav__` files. Those files are present locally, allowing analysis reproduction, but a clean acquisition using the documented workflow would omit them.

**Required correction:** Correct specifications and dates, provide primary citations, document the missing acquisition step, generate Canadian values programmatically, and distinguish independently established atmospheric facts from CALIPSO-only findings.

## 3. Findings that survive adversarial review

The following conclusions remain defensible with appropriate qualification.

- A substantial, spatially coherent elevated aerosol plume was intercepted on five nighttime CALIPSO orbits during January 16–19.
- Zero pre-main-eruption control orbits satisfy the genuine 20-consecutive-profile criterion.
- The observed displacement is consistent with rapid westward transport.
- Predominantly low particulate depolarization supports a largely spherical aerosol population.
- Hunga produces the highest operational zonal anomaly detection altitude among the five analyzed events under the implemented threshold.
- The tropical-band sAOD remained substantially elevated in June 2023 relative to the selected historical baseline.
- A single exponential provides a poor description of Hunga's post-peak evolution.

The observational core is scientifically worthwhile. The study requires reanalysis before its claims of validated global coverage, chemical separation, noise-free altitude determination, and comparative physical half-lives are suitable for publication.

**Publication is blocked by items 1–8 above.**

VERDICT: REVISE