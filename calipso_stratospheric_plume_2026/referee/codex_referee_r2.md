# Round 2 — Independent Referee Audit

**Recommendation: Revision required.** The revised analysis resolves most Round-1 methodological objections, but several numerical inconsistencies and a genuine temporal-selection error prevent acceptance.

I examined all seven requested files, independently inspected the 193 L2 and 100 L3 granules, and reran both analysis scripts with output writes intercepted. **Both scripts reproduced their respective JSON files byte for byte.** The remaining discrepancies are therefore reproducible.

## 1. Round-1 blocker assessment

| Requirement | Status | Independent finding |
|---|---|---|
| True contiguous runs ≥20 profiles | **PASS** | Confirmed 0/74, 5/43 and 3/76 detections using the supplied granule selections. |
| Propagation to derived plume quantities | **PASS** | Centroids, peaks, transport and PDR use qualifying runs. |
| Profile-level UTC | **PARTIAL** | Transport timing is correct. Control sensitivity incorrectly uses granule start time. |
| Full control denominators | **PARTIAL** | Counts reproduce, but the nominal date window includes Jan 15 profiles. |
| Strict pre-precursor sensitivity | **FAIL** | Correct result is 0/53, not 0/54. |
| Pre-Ambae SH baseline | **PARTIAL** | Correct 21-month window before the principal April and July injections. Reported baseline values disagree with JSON. |
| Calendar time and finite observations | **PASS** | Missing months and nonpositive post-peak excesses are handled correctly in regressions. |
| April–August 2022 dropout audit | **PASS** | Independently confirmed substantial vertical retrieval truncation. |
| Neutral PDR interpretation and clustered CI | **PARTIAL** | Statistical treatment passes. All five reported orbit medians are incorrect. |
| Operational 5σ heights and sensitivity | **PARTIAL** | Heights reproduce. Several detection months are incorrect. |
| Programmatic Canada 2023 values | **PARTIAL** | Values reproduce under an undocumented exclusion of valid negative retrievals. |
| NASA DOIs and primary literature | **PARTIAL** | Both DOIs verified. Citation and interpretation corrections remain. |
| Manifest reproducibility | **FAIL** | Aggregate counts agree, but individual granules are absent from the manifest. |

## 2. Remaining mandatory corrections

### A. Incorrect precursor control selection

[`02_analyze_l2_orbits.py:313`](scripts/02_analyze_l2_orbits.py#L313) selects granules by their start timestamps.

The Jan 13 granule beginning at 14:53:40 UTC contains geographically selected profiles between **15:23:27 and 15:31:44 UTC**, entirely after the 15:20 UTC precursor documented by [Carn et al. (2022)](https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2022.976962/full).

Additionally, the final Jan 14 control granule contains selected profiles on Jan 15 between 00:13 and 00:21 UTC.

Independent profile-time filtering produces the following corrections.

| Metric | Strict Jan 10–14 UTC | Strict pre-Jan 13 15:20 UTC |
|---|---:|---:|
| Orbits | 73 | 53 |
| Geographic profiles | 48,734 | 35,380 |
| Accepted columns | 40,874 | 28,701 |
| Low-energy exclusions | 7,860 | 6,679 |
| Mean accepted sAOD | 0.000675 | 0.000767 |
| Qualifying detections | 0/73 | 0/53 |
| One-sided 95% upper bound | 4.02% | 5.50% |

The zero-detection conclusion survives. The reported denominators and confidence limits require correction.

### B. Incorrect orbit PDR table

[`REPORT.md:34–38`](REPORT.md#L34) disagrees with the raw retrievals and L2 JSON for every orbit.

| Orbit UTC | Report | Verified median PDR |
|---|---:|---:|
| Jan 16 15:08 | 0.0094 | **0.0096** |
| Jan 17 15:45 | 0.0110 | **0.0096** |
| Jan 17 17:24 | 0.0180 | **0.0183** |
| Jan 19 18:39 | 0.0102 | **0.0105** |
| Jan 19 20:18 | 0.0096 | **0.0110** |

The pooled results are correct. Independent enumeration of all 3,125 possible five-orbit bootstrap resamples confirms the reported **95% CI of [−0.63, +2.51] km**.

The cautious particle-shape and vertical-layering interpretation is justified.

### C. Incorrect comparative statistics

[`REPORT.md:12`](REPORT.md#L12) and [`REPORT.md:53–57`](REPORT.md#L53) contain stale numerical results.

| Quantity | Report | Reproduced result |
|---|---:|---:|
| Tropical 2021 background | 0.00820 | **0.00817** |
| Hunga peak / 2021 | 3.70× | **3.71×** |
| Hunga June 2023 / 2021 | 1.79× | **1.80×** |
| Australia/Calbuco baseline | 0.01074 ± 0.00135 | **0.01077 ± 0.00136** |
| Australia half-life CI | [3.63, 5.14] | **[3.54, 4.96]** |
| Raikoke half-life CI | [2.85, 3.96] | **[2.71, 4.05]** |
| Calbuco half-life CI | [2.33, 3.60] | **[2.35, 3.44]** |
| BC/PNW half-life CI | [2.71, 10.67] | **[2.14, 15.98]** |

All four comparative half-life point estimates reproduce correctly.

### D. Detection-height dates

Independent reconstruction of both threshold scans gives:

| Event | ≥0.10 anomaly | ≥0.15 anomaly |
|---|---|---|
| Hunga Tonga | 29.71 km, Jan 2022 | 29.35 km, Jan 2022 |
| Australia | 20.37 km, Jan 2020 | 18.93 km, **Feb 2020** |
| Raikoke | 18.57 km, **Sep 2019** | 17.49 km, Aug–Sep 2019 |
| Calbuco | 19.29 km, **Jun 2015** | 18.57 km, **Jun 2015** |
| BC/PNW | None | None |

The operational height definition is defensible. Report the dates separately for each threshold and serialize the currently omitted `top_015_ym` field.

### E. L3 retrieval filtering and dropout

[`03_analyze_l3_comparative.py:74`](scripts/03_analyze_l3_comparative.py#L74) discards every negative sAOD retrieval. NASA specifies a valid range of −0.02 to 2.00 in its [V2 quality summary](https://asdc.larc.nasa.gov/documents/calipso/quality_summaries/cal_lid_l3_strataero_V2-00_desc_qs.pdf).

Seven valid negative May 2023 NH cells are consequently excluded.

- Current May 2023 estimate — **0.01195**
- Including NASA-range-valid estimates — **0.01114**
- June 2023 remains **0.00989**

Document and justify the additional filter, or use the NASA validity range and regenerate affected statistics.

The dropout finding itself is strong. In May 2022, **73 of 119 accepted tropical columns** had extinction profiles terminating above 22 km, compared with zero in December 2021. This directly supports substantial retrieval-induced downward bias. Its precise contribution to the observed trough remains unquantified.

### F. Manifest and literature

The [manifest](raw_sources/download_manifest.json) contains aggregate counts only. I independently verified 293 distinct OPeNDAP URLs from the cached files’ embedded histories. The manifest should preserve individual granule identifiers, acquisition URLs, checksums, subset constraints and cache status. The downloader currently accepts cached files based on size alone. Fresh authenticated acquisition was not tested.

Both NASA dataset identifiers are correct according to the official [L2 V5-00 catalog](https://data.nasa.gov/dataset/calipso-lidar-level-2-aerosol-profile-v5-00) and [L3 V2-00 catalog](https://data.nasa.gov/dataset/calipso-lidar-level-3-stratospheric-aerosol-profiles-standard-v2-00).

Remaining literature corrections include:

- Add the missing [Carr et al. (2022)](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2022GL098131) bibliography entry.
- Correct [Malinina et al. (2021)](https://acp.copernicus.org/articles/21/14871/2021/) to pages 14871–14891.
- Clarify that the one-week circumnavigation in [Khaykin et al. (2022)](https://www.nature.com/articles/s43247-022-00652-x) concerns the uppermost moisture plume around 43–49 km.
- Discuss the standard L2 retrieval limitations identified by [Duchamp et al. (2026)](https://amt.copernicus.org/articles/19/1675/2026/), explicitly distinguishing their V4-51 assessment from this study’s V5-00 product.

## 3. Findings that survive independent verification

The principal numerical results remain substantially supported.

- **Transport:** 20.78°/day across five intercepts and 23.62°/day for daily maxima.
- **Particle shape:** 96.37% low-PDR among nonnegative estimates.
- **Hunga peak:** sAOD 0.03031, 5.46× reference, 54.1 reference standard deviations.
- **Detection height:** 29.71/29.35 km.
- **Persistence:** 2.65× reference at 16 calendar months.
- **Decay:** all-observation R² = 0.0926 and post-hoc screened half-life 9.96 months, R² = 0.8999.

The principal scientific conclusions survive. Acceptance requires correcting the temporal selection, synchronizing the manuscript with the reproducible outputs, documenting retrieval filtering, and completing the provenance record.

VERDICT: REVISE