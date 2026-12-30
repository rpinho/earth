# Round 2 referee report: CALIPSO / Hunga Tonga

**The analysis is now sound, but REPORT.md does not match its own results files.** I re-ran scripts 02 and 03 on the raw granules, writing to a scratch folder. Both JSONs reproduced byte for byte. The remaining problems are stale numbers in the report, one mislabelled control subset, and overstated manifest and citation claims. None of them overturns a headline finding.

## Blocking issues

**1. Report values that disagree with `l3_comparative_audit.json`**

| Quantity | REPORT.md | JSON (reproduced) |
|---|---|---|
| Australia and Calbuco baseline | 0.01074 ± 0.00135 | 0.01077 ± 0.00136 |
| Australia half-life CI (months) | [3.63, 5.14] | [3.54, 4.96] |
| Raikoke half-life CI (months) | [2.85, 3.96] | [2.71, 4.05] |
| Calbuco half-life CI (months) | [2.33, 3.60] | [2.35, 3.44] |
| BC/PNW half-life CI (months) | [2.71, 10.67] | [2.14, 15.98] |
| 2021 tropical background | 0.00820 | 0.00817 |
| Peak and June 2023 ratios to 2021 | 3.70x, 1.79x | 3.71x, 1.80x |
| Raikoke detection-height month | 2019-08 | 2019-09 |
| Calbuco detection-height month | 2015-07 | 2015-06 |

The BC/PNW interval matters most, because the report understates its upper limit by about 5 months.

**2. All five per-orbit median PDRs in the Section 2 table are wrong**

| Orbit | REPORT.md | JSON (reproduced) |
|---|---:|---:|
| Jan 16 15:08Z | 0.0094 | 0.0096 |
| Jan 17 15:45Z | 0.0110 | 0.0096 |
| Jan 17 17:24Z | 0.0180 | 0.0183 |
| Jan 19 18:39Z | 0.0102 | 0.0105 |
| Jan 19 20:18Z | 0.0096 | 0.0110 |

- Including negative PDR bins, or using only strong-backscatter bins, does not recover the report's values.
- The pooled median (0.0111) is correct, and the low-PDR conclusion is unaffected.

**3. The "strictly before Jan 13 15:20 UTC" control is not strictly before it**
- The filter uses granule start time. The 14:53:40Z granule passes, but its 35S-5S profiles were taken at about 15:23-15:32 UTC, after the precursor eruption.
- The correct subset is **0 of 53 orbits**, with mean accepted sAOD 0.000767 and a 95% upper bound of 5.50%. The report gives 0 of 54 and 0.000749.
- Script 02's own docstring says 53, while its output says 54.
- The null result holds, but the filter should use `Profile_UTC_Time`.

**4. The manifest does not do what the report says**
- The report says it "records all 100 L3 and 193 L2 files". It is a 517-byte summary containing only counts.
- It needs a per-file list with granule name, size and SHA-256, plus the source URL. Otherwise the sentence should be corrected.
- The counts themselves are right: 100 L3 files, and 74 + 43 + 76 = 193 L2 files on disk.

**5. The references are incomplete**
- Carr et al. (2022) is cited for the 55-58 km plume top but is missing from the reference list.
- Malinina et al. (2021) ends at page 14891, not 14887, and its title is missing.
- Duchamp et al. (2026) lacks its title, end page and DOI: "Aerosol Composition and Extinction of the 2022 Hunga Plume Using CALIOP", 1675-1696, `10.5194/amt-19-1675-2026`.
- Proud et al. (2022) has no DOI.

## Round-1 blocker status

| Blocker | Status |
|---|---|
| Contiguity ≥20 propagated to derived quantities | **Resolved.** Centroids, peaks, sAOD and PDR all use the run mask. The same 5 transit orbits qualify at run lengths of 3 to 20. |
| Profile UTC | **Resolved for transport**, but not for the control cutoff (issue 3) |
| Control denominators and pre-Jan 13 sensitivity | **Partial.** Full-control numbers are correct; the subset is not (issue 3). |
| Pre-Ambae SH baseline | **Resolved in code.** The SH baseline is misquoted (issue 1). |
| Calendar time and all finite observations | **Resolved in code.** Four CIs are stale (issue 1). |
| Apr-Aug 2022 coverage dropout | **Resolved**, with a wording caveat below |
| Neutral PDR wording and clustered CI | **Resolved in the text.** The table is wrong (issue 2). |
| 5-sigma detection height at 0.10 and 0.15 | **Heights resolved.** Two months are wrong (issue 1). |
| Programmatic Canada 2023 values | **Resolved** (0.01195 and 0.00989) |
| DOIs and literature | **Partial.** Both NASA DOIs match NASA's catalogue; see issue 5. |
| Manifest reproducibility | **Not resolved** (issue 4) |

## Non-blocking recommendations

- **Rejected samples:** the rejected fraction was already 42.2% in March 2022 and still 36.6% in September, both outside the stated Apr-Aug window. Say that the window is defined by valid-bin fraction. The half-life is fairly stable if those months are also dropped: 10.4 months, against 9.96.
- **Dropout wording:** "largely an L3 data-dropout artifact" is a causal claim resting on coincidence in time. "Coincides with, and is probably dominated by" would be safer.
- **Post-outage count:** "3 of 76" depends heavily on the detector. It rises to 13 at run length ≥3, and to 12 at the lower 0.003 backscatter threshold with ≥20. Add this before interpreting it as plume thinning.
- **Seasonal baseline:** against same-month baselines, the end-window ratios are 2.53x for Hunga Tonga, 1.28x for Australia, 1.21x for Raikoke and 1.32x for Calbuco. The ranking of Hunga Tonga holds, but "near baseline" is weaker for Australia and Calbuco.
- **Vertical shear:** the Jan 16 upper-layer orbit averages about 15.8 deg/day since eruption, slower than the Jan 19 lower-layer orbit at 16.6. Call the fast-upper, slow-lower pattern suggestive.
- **Stale comment:** script 02 names Jan 17 17:24Z as the best curtain, but the output selects Jan 19 18:39Z.

## Needed for acceptance

Generate the report's tables directly from the JSONs, fix the control filter and re-run, write a per-file manifest, and complete the references. No new analysis is required.

VERDICT: REVISE
