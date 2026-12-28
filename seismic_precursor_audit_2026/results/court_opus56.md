# Referee report: seismic_precursor_audit_2026

I re-ran the whole pipeline on a scratch copy, and the rerun matches every archived JSON value I compared (primary, all 5 sensitivities). I changed nothing in the repo and did not read the other referee's report. The code is reproducible, but **the README does not match its own JSON, leaves out an adverse sensitivity result, and rests on an asymmetric control design.**

## Blocking defects

**B1. 21 README numbers contradict `audit_results.json`.**

The whole `Events >= M_c` column (README lines 34–43) is wrong. A direct recount from the archived catalogs matches the JSON, and no Mc or date definition I tried reproduces the README values.

| Region | README | JSON and recount |
|---|---:|---:|
| California / Nevada | 70,581 | 80,696 |
| Alaska | 94,087 | 104,250 |
| Japan | 4,837 | 3,716 |
| Chile | 6,419 | 5,720 |
| New Zealand | 1,105 | 889 |
| Mediterranean | 1,158 | 2,127 |
| Iceland | 140 | 194 |
| **Total** | **178,327** | **197,592** |

Thirteen cells in the three diagnostic rows (lines 24–26) are also wrong:

| Row | Field | README | JSON |
|---|---|---|---|
| Clustering | Triplet CI | [0.4275, 0.6596] | [0.4239, 0.6594] |
| Clustering | Region CI | [0.4275, 0.7195] | [0.4614, 0.7212] |
| Clustering | AUPRC | 0.4241 | 0.4284 |
| Clustering | FPR at 50% recall | 48.4% | 46.8% |
| 7-day ratio | Triplet CI | [0.5171, 0.6844] | [0.5312, 0.6738] |
| 7-day ratio | Region CI | [0.5256, 0.6929] | [0.5479, 0.6371] |
| 7-day ratio | AUPRC | 0.5173 | 0.5036 |
| 7-day ratio | FPR at 50% recall | 40.3% | 38.7% |
| Poisson Z | Triplet CI | [0.5618, 0.7302] | [0.5531, 0.7436] |
| Poisson Z | Region CI | [0.5611, 0.7308] | [0.5380, 0.7708] |
| Poisson Z | AUPRC | 0.5784 | 0.5654 |
| Poisson Z | FPR at 50% recall | 31.5% | 25.0% |
| Poisson Z | Recall at ≤10% FPR | 32.3% | 29.0% |

The three primary rows and the four published sensitivity rows do match.

**B2. An adverse sensitivity result was run but not reported.**
- The README says "5 sensitivity audits" but tabulates four.
- The missing one is `dense_local_catalogs_ca_ak`, the only subset with low Mc. Both headline signals are non-significant there:

| Metric | N (cases/controls) | AUROC | Triplet CI | p |
|---|---|---:|---|---:|
| Rate ratio | 19/38 | 0.597 | [0.399, 0.785] | 0.140 |
| Migration | 18/36 | 0.551 | [0.375, 0.719] | 0.282 |

- It is underpowered, so it does not refute the signal. Omitting it without comment is still selective reporting.

**B3. Controls and cases follow different exclusion rules.**
- Controls may not fall within 365 days after an M≥6.5 event within 300 km. Cases face no such rule.
- **14 of 62 cases** break it, against 0 of 124 controls. Four of those cases follow another M≥6.5 by less than 30 days, so its aftershocks can count as "foreshocks".
- Gardner-Knopoff does not fix this, because its radius is only about 61–102 km for these magnitudes, against a 300 km control buffer.
- I applied the rule to both arms and redrew controls 200 times:

| Design | Rate ratio: median AUROC, median p | Migration: median AUROC, median p |
|---|---|---|
| As published | 0.662, 0.0005 | 0.609, 0.026 |
| Same 365 d rule for both arms | 0.646, 0.002 | **0.592, 0.093** |
| 730 d rule for both arms | 0.629, 0.0075 | **0.570, 0.175** |

- The rate-ratio signal survives. The migration signal does not.

**B4. The migration "PASS" depends on the control seed.**
- Even under the published design, migration clears its BH threshold (p < 0.0333) in only **54%** of 200 control draws.
- AUROC ranges from 0.552 to 0.677 across draws (2.5–97.5%), and the reported 0.6357 is above the median.
- The bootstrap CI holds the controls fixed, so it hides this variance. The README never mentions it.

## Major defects

**M1. Completeness is overstated.**
- The JSON gives a 2014–19 Mc above the selected Mc in Japan (4.7 vs 4.6), Chile's later half (4.5 vs 4.4) and the Mediterranean (4.6 vs 4.4). The README reports this only as "checked".
- One Mc per region is too coarse. Within 150 km of the epicentre, local Mc exceeds the regional value for 22 of 60 estimable cases, by at least 0.3 for 8. The largest gap is 1.0, in Alaska.
- Alaska's MAXC (2.0) sits on the download floor (2.0), so it is a truncated estimate.
- Mc uses the full 2014–2026 catalog, including data after each event. This is mild look-ahead that "zero leakage" should disclose.

**M2. The b-value binning is wrong for California.**
- 73% of California magnitudes have two decimals. The code filters them unrounded at ≥1.8 but still applies the ΔM/2 = 0.05 correction.
- This biases b low. Around the three California mainshocks, b is 0.777, 0.867 and 0.595 as coded, against 0.847, 0.902 and 0.621 when magnitudes are rounded first.
- It partly cancels in `b_drop`, but "exact Aki-Utsu" is not accurate.

**M3. The b-value null is inconclusive.**
- It has 15 cases from **two** regions. The region CI [0.4132, 0.6667] is just the two single-region AUROCs, so it is not a valid interval.
- "`N_pre >= 10` achieved for 15/62" is false. It is **21/62**; 19 have a finite `b_drop`, and 15 remain after requiring a valid control.

## Overclaiming

- **"Exact" permutations:** these are 10,000 Monte Carlo draws, and p = 0.0001 is the resolution floor.
- **ETAS:** no ETAS model was fitted, so "Foreshock triggering is real, consistent with ETAS" is interpretation.
- **"Collapses to chance":** the clustering test uses a different metric and a smaller sample (36/62). Its CI reaches 0.659, which includes the migration AUROC.
- **"Demonstrating why causal declustering is mandatory":** the 0.6739 to 0.7029 shift lies inside the primary CI, is untested, and also involves different control draws.
- **300 km buffer:** the code uses 2R, so it is 200 km and 500 km in the radius sensitivities.
- **"Pre-registered":** the code comments say this, but I found no registration in the directory.
- **Court logs:** the README says they are archived, but `court_opus56.md` was still empty when I checked.

## What passed

- **Window leakage:** none found. Windows are strictly before t0, the mainshock ID is excluded, and the pre and baseline windows do not overlap.
- **Core math:** the Gardner-Knopoff formulas, AUROC, within-triplet permutation with (k+1)/(N+1), and BH q-values are correct.
- **Rate ratio against event-anchored controls:** I tested whether any earthquake would show this signal. It does not explain the result. M≥6.5 cases still beat M5–6 anchors at the same locations (median AUROC 0.616, p = 0.007; 0.599, p = 0.031 with the symmetric rule).

## Required for acceptance

1. Generate every README number from the JSON.
2. Report the dense-catalog result next to the headline.
3. Apply the same M≥6.5 exclusion to cases and controls.
4. Report results over many control draws, and downgrade migration to "not robust".
5. Use local or time-varying Mc, and round magnitudes before filtering.
6. Correct the 15/62 claim and the overclaims above.

The rate-ratio finding will probably survive these fixes at a somewhat lower AUROC, about 0.63–0.65.

VERDICT: REJECT
