# Round 3 final referee report: Atlantic Rapid Intensification (RI) multi-modality audit

**Recommendation: accept.** Every required Round 2 revision is resolved, and I found no new blocking error.

**Method:**
- I reran scripts 05, 06 and 07 in a scratch copy. `analysis_summary.json`, `loso_predictions.csv`, `rigor_checks.json` and the card PNG all came out byte-identical.
- I compared 144 README values with the JSON, and all agree.
- I read both Round 2 reviews but not the other Round 3 file.
- I did not re-download the NOAA files or recheck their hashes.

## Round 2 revisions

| # | Item | Result |
|---|---|---|
| 1 | Five major 2024 hurricanes and false-alarm rates | **Resolved.** Hits of 8/24, 12/24 and 17/24, and holdout false-positive rates (FPRs) of 7.0%, 6.8% and 18.9%, reproduce. Both appear in the README and `rigor_checks.json`. |
| 2 | Staleness and pre-`t+24h` counts | **Resolved.** Script 06 computes 80 GLM files at 9 timestamps, 5 analyzed non-RI fixes and 1 late ABI scan. It also computes 1,698 to 1,406 (96 missing, 196 non-tropical). The README discloses all of these. |
| 3 | Card v3 | **Resolved.** "Surge" and the quieting headline are gone. Script 07 writes the exact PNG that the README embeds. |
| 4a | Literature sentence | **Resolved.** "Mixed, radius-dependent" is neutral. It fits the abstract-level and secondary summaries I found for [Stevenson et al. 2018](https://staff.ral.ucar.edu/jvigh/papers/stevensonEA2018.pdf) and DeMaria et al. 2012 (via [a citing paper](https://repository.library.noaa.gov/view/noaa/54771/noaa_54771_DS1.pdf)). I did not read either full text. |
| 4b | Coefficients and matching imbalance | **Resolved.** -0.6045 and -0.3338 are attributed to `B0_plus_GLM`. The `dV_12h` imbalance (10.00 vs 5.57 kt) is in the README, the JSON and, rounded, on the card. |
| 4c | Subset labels and em dashes | **Resolved.** Both subset tables are labeled. There are no em dashes in the README, scripts or results JSON. |

## Check on the new interpretation
The README says the extra `FULL_Fusion` alerts largely reflect a higher false-alarm rate under warmer 2023-2024 seas. My recomputation supports this:
- **At a matched 7.0% holdout FPR**, `FULL_Fusion` and `B0_plus_GLM` both catch 12/24, against 8/24 for `B0_Track`.
- **Sea surface temperature drives the drift.** Adding it to the baseline alone raises the FPR from 7.0% to 16.5%. Adding rainfall alone does not raise it (5.8%).

## Optional edits (not conditions of acceptance)
- `case_studies_holdout_2023_2024` in `analysis_summary.json` still lists four storms without Rafael. Add him, or point to `rigor_checks.json`.
- The GLM source description says frames end "at or just before `t`", but 63 files end 0.3-0.5 s after it. The audit table already discloses this, so only the wording needs aligning.
- The inner-core energy feature is `log10(1 + energy x 1e12)`, not a plain `log10`. State the offset and scaling.
- Pin the package versions. scikit-learn 1.10 warns that the `C` argument these scripts use will be removed in 1.14.

## Assessment
The central claim is supported and suitably limited. Adding GLM lightning raises leave-one-season-out AUROC by **+0.0453** over best-track persistence (`p = 0.0010`, `q = 0.0045`), with gains in all five seasons. The README and card both report the full-fusion null and the matched-control results that fail FDR correction. The README also states the borderline tree-model result, the retrospective inputs and the missing wind-shear baseline.

VERDICT: ACCEPT
