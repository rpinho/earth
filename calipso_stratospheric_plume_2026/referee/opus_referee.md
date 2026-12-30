# Referee report: CALIPSO audit of the Hunga Tonga plume and five injections (2015-2023)

I read the five files, the download and card scripts, and the card. I re-ran scripts 02 and 03 from a scratch copy, and both reproduce the committed JSONs **byte for byte**. I then tested the main claims against the raw granules. I changed nothing in the project folder.

**Overall:** the arithmetic is mostly right and the plume detections are real. However, several headline claims do not survive a check against the raw data. The most serious is the "non-exponential plateau", which comes largely from missing L3 data.

## Blockers

**1. The "non-exponential plateau" (R² = 0.112) is largely a data-dropout artefact.**
- Band sAOD falls from 0.0289 (Mar 2022) to 0.0074 (May), then rises to 0.0174 (Dec). The report never mentions this dip, although card panel C shows it.
- In the same months, the valid L3 bin fraction at 18-27 km drops from about 0.82 to **0.53 (Apr) and 0.48 (May)**. It stays reduced through August.
- The rejected-sample fraction rises from about 0.12 to 0.33-0.43 between March and September.
- In May 2022, many plume-latitude cells read 0.002-0.003, below the quiet value of about 0.005. Neighbouring cells read 0.031-0.043.
- As a sensitivity test, I dropped Apr-Aug 2022 and used true calendar time. The fit becomes **t½ = 9.5 months [8.0, 11.8], R² = 0.90**. This exclusion is post hoc, so it is not a replacement result, but it shows the conclusion depends on the dropout.
- The cause offered in the report (SO2 oxidation and poleward redistribution) is not tested anywhere.

**2. The half-life confidence limit of 83.18 months is the optimiser's bound.**
- `curve_fit` caps tau at 120 months, and 120 × ln 2 = 83.18. The upper limit is unconstrained and must not be reported as a CI.

**3. The decay time axis is wrong where months are missing.**
- The archive is not "100 consecutive" months. Jan 2015 to Jun 2023 is 102 months, and **2016-02 and 2022-11 are absent**, undisclosed.
- Script 03 line 277 uses `np.arange`, which closes these gaps:

| Event | Reported t½ | Calendar-time t½ |
|---|---:|---:|
| Calbuco | 2.59 mo | 2.83 mo (R² 0.947) |
| Hunga Tonga (all months) | 14.54 mo | 17.46 mo |

- The card's x-axis has the same error. It labels June 2023 as "+17 mo", but plots it at 15; it is 16 months after the February 2022 peak.
- The fit also silently drops months at or below baseline (`y > 0`), which biases the tail. This affects Black Summer (15 of 18 months kept) and Raikoke (14 of 16).
- "Clean monotonic" is false. Raikoke rises from 0.0115 (Jul 2020) to 0.0163 (Nov 2020), and Black Summer rises after March 2021.

**4. The "3.7x to 7.2x stronger" gridcell ASR claim compares the plume with noise.** The JSON gives the altitudes, but the report omits them.

| Event | Peak grid ASR | Altitude and location | At or below 26 km |
|---|---:|---|---:|
| Black Summer | 5.72 | 34.7 km, 37.5S 30W, May 2020 | 3.61 |
| Calbuco | 2.93 | 32.2 km, 37.5S 30W | 2.11 |
| Raikoke | 4.36 | 26.8 km, one month after eruption | 2.42 |

- The first two sit in the South Atlantic Anomaly. Quiet 2017 months give ASR up to 2.87 at similar places and heights.
- The report itself warns that single-gridcell values saturate with noise, then uses one as a headline.

**5. The baselines are not "strictly event-free".**
- The Southern Hemisphere/tropical window contains the **2018 Ambae eruptions**. Kloss et al. report a global sAOD perturbation of up to about 0.011 from Ambae.
- The project's own data show it: band sAOD rises from about 0.0059 (Jul 2018) to **0.0102 (Sep-Oct 2018)**.
- Using only the pre-July 2018 months gives a mean of 0.00563 ± 0.00049, instead of 0.00622 ± 0.00131. The peak ratio becomes 5.4x and z about 51, so "+18.4 sigma" depends heavily on the window.
- The band was already at 0.0082 on average in 2021, about 1.3x "quiet", before the eruption. This should be disclosed.
- Seasonality is not removed. The NH baseline climatology runs from 0.0095 to 0.0139.

**6. The "contiguous" criterion is not implemented.**
- Script 02 line 105 counts all strong profiles in an orbit, wherever they are.
- With a true run of at least 20 profiles, all 5 transit orbits still pass and the control stays at 0/74.
- The Jan 26-31 result falls from **11/76 to 3/76 orbits, and from 6/12 to 3/12 sectors**. Several "contiguous" orbits have longest runs of only 3-9 profiles, some of them over South America.
- Even 6/12 sectors does not show a "global belt". It also does not "independently corroborate" the fitted speed.

**7. The control is described misleadingly.**
- **Control maximum omitted:** control peak backscatter is **0.0326**, higher than the plume's 0.0307. Control peak sAOD is **1.02**. Both are in the JSON but not in the report.
- **The 3,450x ratio is meaningless:** 99.56% of control sAOD values are exactly zero, so 0.000665 is a detection-limited mean. The report's own L3 quiet value for a similar band is about 0.006.
- **The 40x ratio is also meaningless:** the control "median" uses only the 0.03% of bins with a positive retrieval.
- **The SAA spikes are not "1-4 profiles":** control orbits reach 5, 6, 6, 6 and 7.

**8. The transport speed is badly under-qualified.**
- The OLS uses **n = 3 points (1 degree of freedom)**, which the report does not state. The ±2.47 is a standard error. The 95% interval is about **±31 deg/day**, with p = 0.067.
- The all-5-orbit fit (20.68 deg/day, R² = 0.877) is in the JSON but omitted from the report.
- The "leading edge" is an orbit centroid, sampled at roughly 24° longitude spacing.
- The data show two layers: about 28.3-28.9 km (faster) and 26.3-26.5 km (slower). Shear is therefore mixed into the fit.
- The "~3.5 km" settling claim uses only the three high orbits and ignores centroids at 26.45 and 26.25 km. It is also biased by the 30 km ceiling.

**9. The ash-separation statistics are invalid as presented.**
- Mann-Whitney and the bootstrap treat vertically and horizontally correlated bins as independent. The 38 "ash" bins come from only 29 profiles in 5 orbits.
- Resampling by orbit gives a 95% CI of **[-0.54, +2.34] km**, which includes zero. The sign is the same in all five orbits, so "suggestive" is fair, but p = 0.00163 is not.
- 1,111 of 7,116 qualifying bins (15.6%) were dropped for negative PDR, undisclosed. Including them, about 96.7% fall below 0.05, so the low-depolarization result itself is robust.
- The "ash" bins are weak, with median backscatter 0.0013 against 0.0033.
- Low PDR shows **sphericity, not composition**. It cannot "confirm" sulfate, and water vapour is not a droplet type.

**10. The injection-height comparison is overstated.**
- The 5-sigma zonal-mean top is a detection metric, not a plume top or injection height.
- Khaykin et al. (2020) report the Black Summer smoke vortex reaching **35 km**, against 20.37 km here. The 2017 event is not detected at 5 sigma at all.
- "9.7 to 11.5 km higher" must be limited to the zonal-mean metric. Card panel B ("Injection Height: ~10 km Higher Than Any Other Event") is wrong as written.
- Published Hunga Tonga tops are 55-58 km, which the report should cite.

**11. The outage and sampling gaps are misreported.**
- Duchamp, Legras et al. state that CALIOP was not operating on **18 January and from 20 to 26 January**, due to solar activity.
- The local files agree. There is a gap of about 24 hours from Jan 17 22:19Z to Jan 18 22:57Z, and data resume at Jan 26 19:46Z.
- The report omits the January 18 gap, which falls inside the fitted window. I found no source for the term "safe mode".
- CMR lists 14 nighttime orbits on January 15. They were excluded without explanation.

**12. The work is not reproducible as described, and the documentation conflicts.**
- Script 01 never requests Jan 26-31, and the manifest records **117** L2 files, not 193. The 76 `circumnav__` files have no provenance.
- The SH baseline is 36 months in the report and in fact, but **35** in the JSON and docstring.
- The plume-top threshold is 0.10 in the code and report, but 0.15 in the docstring.
- The ash/sulfate PDR cuts are 0.10/0.05 in the code, but 0.15/0.08 in the docstring. State whether these thresholds were tuned.

**13. There is no scientific literature cited.**
- The report claims to "replicate" but cites only a dataset DOI. It needs at least Khaykin 2020 and 2022, Legras 2022, Proud or Carr 2022, and Kloss 2020.
- Khaykin et al. (2022) report a one-week circumnavigation, which must be reconciled with 15.3 days. The difference may reflect altitude.
- The L2 DOI is missing: `10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00`.

## What passed

- **Table values:** the L2 and L3 table entries match the JSONs apart from rounding. The overall median PDR of 0.0099 is not in the JSON, but I confirmed it from raw data.
- **Units:** the deg/day, m/s and km/h conversions are correct, as is 104.61 km per degree at 20S.
- **L3 DOI:** it is registered and matches NASA CMR.
- **Zero-false-positive control:** 0/74 holds, including under a true contiguity test.
- **Late persistence:** 2.36x baseline in June 2023 is reproduced, at a time when L3 coverage was normal.
- **Limitations:** the 30 km L2 ceiling, Canada 2023 right-censoring (0.0120 and 0.0099 confirmed) and the MLS 403 are disclosed honestly. I did not re-test the 403.

## Minimum path to acceptance

1. Screen or model the 2022 L3 dropout, fix the time axis, and refit with a properly constrained interval.
2. Remove the 3,450x, 40x and 3.7-7.2x ratios.
3. Rebuild the SH baseline without Ambae.
4. Implement real contiguity and restate the late-January result.
5. Reframe the speed, ash and height claims as above.
6. Repair the provenance and citations, then regenerate the card. Its "Lasted 3x-5x Longer" title rests on the invalid 14.54-month fit.

## Sources

I read the literature through search summaries, not full papers, so check the exact wording before citing.
- [Duchamp, Legras et al., AMT 2026](https://amt.copernicus.org/articles/19/1675/2026/)
- [Khaykin et al. 2020](https://link.springer.com/article/10.1038/s43247-020-00022-5)
- [Khaykin et al. 2022](https://link.springer.com/article/10.1038/s43247-022-00652-x)
- [Kloss et al. 2020, Ambae](https://researchportal.ip-paris.fr/en/publications/impact-of-the-2018-ambae-eruption-on-the-global-stratospheric-aer/)
- [Legras et al. 2022](https://acp.copernicus.org/articles/22/14957/2022/)
- [NASA-hosted manuscript giving the 55-58 km tops](https://ntrs.nasa.gov/api/citations/20220016184/downloads/AGU_Manuscript_Hung_Tonga_gtaha.pdf)

VERDICT: REVISE (blockers 1-13 above: 1 L3 dropout behind the plateau; 2 CI at the fit bound; 3 missing months and decay time axis; 4 noise-cell ASR ratios; 5 Ambae in the baseline; 6 contiguity not implemented; 7 misleading control ratios and omitted maxima; 8 n=3 speed fit; 9 ash pseudo-replication and composition overclaim; 10 height overclaim; 11 outage dates and Jan 18 gap; 12 provenance and threshold conflicts; 13 missing literature and L2 DOI)
