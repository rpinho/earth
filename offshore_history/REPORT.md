# Does distance to earlier discoveries improve forecasts for Norwegian wildcats?

Unrefereed open-science study directed by Ricardo Pinho (ORCID 0009-0006-2744-2599) and executed with AI research agents. Not a peer-reviewed journal article.

## Summary

Norwegian wildcats drilled within 10 km of an earlier discovery find petroleum more often than wildcats drilled farther away. The question here is whether that helps a forecast, and whether the discovery itself carries the information.

1. **The holdout test does not pass.** For wells completed in 2023-2025, the distance rule had a lower Brier score than the plain historical rate for all discoveries (0.2511 vs 0.2626) and for oil-bearing discoveries (0.2164 vs 0.2310). At the primary 10 km threshold, all four holdout intervals include zero. For all discoveries, the distance rule (0.2511) also scored slightly worse than always forecasting 50% (0.2500).
2. **In development (2013-2022) only the oil-bearing result clears zero.** Its improvement was +0.0092, with both block intervals above zero. The year-block interval rests on 10 years, and percentile bootstraps with so few blocks tend to be too narrow. The all-discovery improvement was +0.0047, with both intervals including zero.
3. **The controls do not isolate a discovery-specific signal.** The same rule was run with distance to earlier wells that were not discoveries. None of the 16 differences from the discovery rule has a year-block or cell-block interval that excludes zero. In development, the cleanest version (dry or shows-only initial wildcats) gave about half of the oil-bearing improvement, +0.0049 against +0.0092. Shuffling the discovery labels among all earlier wellbores kept 93% of the oil-bearing improvement in development and 108% in the holdout (permutation p = 0.387 and 0.599). Shuffling them among initial wildcats only kept 90% and 83% (p = 0.340 and 0.316).
4. **Drilling density could account for much of the gain, but these tests do not prove it.** Appraisal wells and sidetracks follow discoveries, so well locations and density partly encode past success. The wildcats-only figures avoid moving labels onto those wells and are somewhat lower. The intervals are also wide enough to hide a modest discovery-specific effect.
5. **Base-rate drift is another explanation for part of the gain.** Recent wildcats succeeded more often than the past rate, so the baseline forecast too low in both periods. The distance rule forecasts higher on average, and that alone earns a better score. This shift in calibration level makes up 39% (all discoveries) and 13% (oil-bearing) of the improvement in development, and 48% and 34% in the holdout. See section 3.

**The holdout was not untouched.** An earlier stage of this project scored the same 74 wells with the same 10 km rule on 18 December 2026, and its primary test, on all discoveries, also failed. This run reproduces those scores and adds controls. It is not a second independent confirmation. See section 7.

## 1. Data

Source: the exploration wellbore table from the Norwegian Offshore Directorate (SODIR) [FactPages](https://factpages.sodir.no/en/wellbore/tableview/exploration/all), used under the [Norwegian Licence for Open Government Data](https://data.norge.no/nlod/en).

- Retrieved: 2026-12-27T22:04:36Z
- Rows: 2,205, one per wellbore. Columns: 87.
- SHA-256 of the file: `80b17c8e81223d41126c4fd8581664a69546e06bcdb4156fdef75c27da0d1af3`
- SHA-256 of the columns used, sorted by wellbore id: `e01feb52d2edbf33e76f9dd86ec22550dad1e075bf0c3f1bbe0fa9f630bfb992`

The export contains a daily sync date, so the file checksum changes every day. The second checksum changes only if a value used in the analysis changes.

### Filtering

| Step | Wellbores left |
|---|---:|
| rows in the SODIR table | 2,205 |
| planned purpose is WILDCAT | 1,524 |
| initial wellbore (no sidetracks or re-entries) | 1,347 |
| valid coordinates | 1,347 |
| entry date present | 1,340 |
| completion date present and not before entry | 1,338 |

Valid coordinates means a latitude from 55 to 82 N and a longitude from 5 W to 40 E. Every row in the table passes.

The 1,338 remaining planned initial wildcats split into:

| Group | Wellbores |
|---|---:|
| History only: entered before 2013 and completed by 2022 | 942 |
| Development: entered 2013 or later and completed by 2022 | 305 |
| Holdout: completed 2023 to 2025 (2 of them entered in 2022) | 74 |
| Completed after 2025, not scored | 17 |

Wildcats planned for CO2 storage have a separate purpose code and are excluded by the first filter.

The wells used to measure distance are wider: every exploration wellbore with valid coordinates and dates, including appraisal wells, sidetracks and re-entries. There are 2,152 of them, 1,997 completed by 2022, of which 557 are discovery wellbores. The earliest was completed on 10 October 1966.

### Outcomes

- **All discoveries:** SODIR's discovery wellbore flag is YES.
- **Oil-bearing:** the flag is YES and the content is OIL, OIL/GAS or OIL/GAS/CONDENSATE. Shows alone do not count.

## 2. Method

**Feature.** Haversine distance (Earth radius 6,371 km) between surface locations, from each wildcat to the nearest discovery wellbore completed more than 365 days before that wildcat was entered. A wildcat is "near" at 10 km or less.

**Forecasts.** For each target, use only planned initial wildcats completed more than 365 days before its entry date.

- Baseline: the share of those wells that were successes.
- Distance rule: the same share, computed only among past wells in the same near or far group. Each past well keeps the group it had on its own entry date.
- Empty groups: if a grouped rate (distance, sea area, or both) has no past wells in the target's group, it falls back to the overall past rate. `verify.py` counts how often this happens in the main, sensitivity, placebo and sea-area forecasts. It never does.

**Score.** Improvement = Brier(baseline) - Brier(model). Positive is better.

**Holdout rule.** The 10 km threshold, the 365 day lag and the groups were fixed before 2023-2025 was scored. In the main version, outcomes from 2023 onward enter the past rate once they are more than 365 days old, as they would in real use. A second version freezes the rates on wells completed by 2022.

**Uncertainty.** 2,000 bootstrap resamples of completion years, and 2,000 of spatial cells (0.5 degrees latitude by 1.0 degree longitude; 94 cells in development, 37 in the holdout). Intervals are 2.5 to 97.5 percentiles. All comparisons in a cohort share the same draws. The forecasts are held fixed in every resample: the past rates and logistic fits are not re-estimated. The intervals therefore leave out the uncertainty in estimating those rates.

**Bar.** The bar set before scoring was a lower Brier score than the expanding historical rate, with year-block uncertainty excluding zero.

## 3. Main results

| Period | Outcome | Baseline Brier | Distance rule Brier | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 0.2494 | 0.2447 | +0.0047 | -0.0023 to +0.0110 | -0.0016 to +0.0104 |
| Development 2013-2022 | Oil-bearing | 0.2022 | 0.1930 | +0.0092 | +0.0025 to +0.0164 | +0.0021 to +0.0163 |
| Holdout 2023-2025 | All discoveries | 0.2626 | 0.2511 | +0.0115 | -0.0062 to +0.0226 | -0.0046 to +0.0237 |
| Holdout 2023-2025 | Oil-bearing | 0.2310 | 0.2164 | +0.0146 | -0.0005 to +0.0214 | -0.0032 to +0.0288 |

| Bar | Year-block interval excludes zero | Cell-block interval excludes zero |
|---|---|---|
| Development, all discoveries | No | No |
| Development, oil-bearing | Yes | Yes |
| Holdout, all discoveries | No | No |
| Holdout, oil-bearing | No | No |

Read the development oil-bearing result with some care. Its year-block interval comes from 10 completion years. Percentile bootstraps with so few blocks tend to be too narrow, so the lower limit of +0.0025 is probably optimistic. The cell-block interval rests on 94 cells and is also above zero.

### Calibration and base-rate drift

The mean forecast against the observed success rate. Gaps are forecast minus observed, in percentage points.

| Period | Outcome | Observed rate | Baseline mean forecast | Baseline gap | Distance rule mean forecast | Distance rule gap |
|---|---|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 44.3% | 39.0% | -5.3 | 41.2% | -3.1 |
| Development 2013-2022 | Oil-bearing | 27.9% | 24.4% | -3.5 | 27.4% | -0.5 |
| Holdout 2023-2025 | All discoveries | 51.4% | 40.1% | -11.3 | 42.9% | -8.5 |
| Holdout 2023-2025 | Oil-bearing | 33.8% | 25.4% | -8.4 | 29.2% | -4.6 |

Both forecasts were too low on average in every row, and the baseline was always the lower of the two. The distance rule forecasts higher because more of the recent wells are near an earlier discovery: 67% of development targets and 74% of holdout targets, against averages of 45% and 49% among the past wells used to set their rates.

A Brier score is the squared gap between mean forecast and observed rate, plus the variance of the forecast errors. The first part is the mean-shift component. Its difference between the two forecasts is exactly what the baseline would gain if one constant were added to all its forecasts to give it the same mean as the distance rule, with no information about which wells are near.

| Period | Outcome | Mean-shift component, baseline | Mean-shift component, distance rule | Improvement | From the mean shift | From the rest | Mean shift as % of improvement |
|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 0.0028 | 0.0010 | +0.0047 | +0.0018 | +0.0029 | 39% |
| Development 2013-2022 | Oil-bearing | 0.0012 | 0.0000 | +0.0092 | +0.0012 | +0.0080 | 13% |
| Holdout 2023-2025 | All discoveries | 0.0127 | 0.0072 | +0.0115 | +0.0055 | +0.0060 | 48% |
| Holdout 2023-2025 | Oil-bearing | 0.0071 | 0.0021 | +0.0146 | +0.0050 | +0.0096 | 34% |

So part of the improvement, and about half of it for all discoveries in the holdout, is a higher average forecast in a period when success rates were higher. The rest comes from how the forecasts differ between wells. With rates frozen at 2022 the holdout shares are 49% and 35%. These are point estimates without intervals.

**Against a coin flip.** Always forecasting 50% gives a Brier score of 0.2500 whatever happens. For all discoveries in the holdout, the distance rule scored 0.2511, slightly worse than that. It beat the historical rate (0.2626), but the historical rate was a weak reference in those years. In development the rule did better than 50% (0.2447).

### Hit rates

Differences are in percentage points.

| Period | Outcome | Within 10 km | Farther | Difference | Year-block 95% CI | Cell-block 95% CI |
|---|---|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 99/205 (48.3%) | 36/100 (36.0%) | +12.3 | -3.0 to +26.5 | -0.5 to +24.8 |
| Development 2013-2022 | Oil-bearing | 71/205 (34.6%) | 14/100 (14.0%) | +20.6 | +11.5 to +31.2 | +10.7 to +30.4 |
| Holdout 2023-2025 | All discoveries | 31/55 (56.4%) | 7/19 (36.8%) | +19.5 | -20.0 to +49.8 | -9.8 to +41.3 |
| Holdout 2023-2025 | Oil-bearing | 22/55 (40.0%) | 3/19 (15.8%) | +24.2 | +0.0 to +39.1 | +3.3 to +41.7 |

For oil-bearing discoveries in the holdout, the cell-block interval of the difference excludes zero. The year-block interval starts at exactly zero.

### AUC

The first three AUC columns rank wells by distance, nearer first. The last three compare the forecasts themselves.

| Period | Outcome | Distance AUC | Year-block 95% CI | Cell-block 95% CI | Baseline forecast | Distance rule forecast | Difference |
|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 0.573 | 0.483 to 0.660 | 0.502 to 0.648 | 0.507 | 0.534 | +0.026 |
| Development 2013-2022 | Oil-bearing | 0.649 | 0.594 to 0.706 | 0.584 to 0.724 | 0.497 | 0.595 | +0.098 |
| Holdout 2023-2025 | All discoveries | 0.558 | 0.309 to 0.741 | 0.388 to 0.698 | 0.469 | 0.577 | +0.107 |
| Holdout 2023-2025 | Oil-bearing | 0.650 | 0.500 to 0.812 | 0.509 to 0.783 | 0.424 | 0.559 | +0.136 |

The same holds for the distance AUC. For oil-bearing discoveries in the holdout, its cell-block interval excludes 0.5 (no effect) and its year-block interval starts at 0.500. So there is some evidence in the holdout that nearer wells find oil more often. That is a statement about the association. It does not show that the forecast improved, which was the test, or that the discoveries themselves are the reason.

### By completion year

| Year | Wells | All: near | All: far | All: improvement | Oil: near | Oil: far | Oil: improvement |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2013 | 35 | 10/20 | 4/15 | +0.0092 | 5/20 | 3/15 | -0.0026 |
| 2014 | 38 | 7/22 | 10/16 | -0.0158 | 7/22 | 3/16 | +0.0047 |
| 2015 | 39 | 11/30 | 3/9 | -0.0036 | 7/30 | 1/9 | -0.0031 |
| 2016 | 23 | 11/18 | 1/5 | +0.0180 | 7/18 | 0/5 | +0.0179 |
| 2017 | 21 | 6/11 | 5/10 | +0.0015 | 2/11 | 3/10 | -0.0118 |
| 2018 | 26 | 8/18 | 3/8 | +0.0016 | 5/18 | 0/8 | +0.0077 |
| 2019 | 44 | 16/32 | 2/12 | +0.0106 | 13/32 | 1/12 | +0.0170 |
| 2020 | 24 | 10/16 | 2/8 | +0.0174 | 8/16 | 0/8 | +0.0292 |
| 2021 | 26 | 10/17 | 4/9 | +0.0094 | 9/17 | 3/9 | +0.0182 |
| 2022 | 29 | 10/21 | 2/8 | +0.0077 | 8/21 | 0/8 | +0.0185 |
| 2023 | 21 | 10/17 | 2/4 | +0.0121 | 8/17 | 1/4 | +0.0214 |
| 2024 | 21 | 7/15 | 4/6 | -0.0062 | 5/15 | 2/6 | -0.0005 |
| 2025 | 32 | 14/23 | 1/9 | +0.0226 | 9/23 | 0/9 | +0.0201 |

The rule lost in 2024 for both outcomes. The holdout has only three years, so its year bootstrap can produce only 10 different combinations. The chance of drawing 2024 three times is 1 in 27 (3.7%), which is more than 2.5%, so the lower limit is simply the 2024 result. Read that interval as a statement about three years and no more.

### Holdout with rates frozen at 2022

| Outcome | Baseline Brier | Distance rule Brier | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---:|---:|---:|---:|---:|
| All discoveries | 0.2629 | 0.2514 | +0.0115 | -0.0059 to +0.0225 | -0.0044 to +0.0236 |
| Oil-bearing | 0.2312 | 0.2165 | +0.0147 | -0.0002 to +0.0214 | -0.0031 to +0.0287 |

## 4. Placebo and null controls

### 4a. Distance to earlier wells that were not discoveries

The same rule and the same 10 km cutoff, with distance measured to other kinds of earlier wells. "Discovery advantage" is the improvement of the discovery rule minus the improvement of the placebo.

| Period | Outcome | Distance measured to | Within 10 km | Farther | Improvement | Discovery advantage | Year-block 95% CI of advantage | Cell-block 95% CI of advantage |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | Discovery (the rule) | 99/205 (48.3%) | 36/100 (36.0%) | +0.0047 | | | |
| Development 2013-2022 | All discoveries | Any non-discovery wellbore | 108/227 (47.6%) | 27/78 (34.6%) | +0.0045 | +0.0002 | -0.0050 to +0.0044 | -0.0050 to +0.0054 |
| Development 2013-2022 | All discoveries | Dry or shows only, any wellbore | 98/213 (46.0%) | 37/92 (40.2%) | +0.0016 | +0.0031 | -0.0003 to +0.0059 | -0.0019 to +0.0086 |
| Development 2013-2022 | All discoveries | Dry or shows only, initial wildcats | 93/203 (45.8%) | 42/102 (41.2%) | +0.0012 | +0.0034 | -0.0001 to +0.0068 | -0.0014 to +0.0087 |
| Development 2013-2022 | All discoveries | Any earlier wellbore | 116/244 (47.5%) | 19/61 (31.1%) | +0.0050 | -0.0004 | -0.0036 to +0.0031 | -0.0045 to +0.0036 |
| Development 2013-2022 | Oil-bearing | Discovery (the rule) | 71/205 (34.6%) | 14/100 (14.0%) | +0.0092 | | | |
| Development 2013-2022 | Oil-bearing | Any non-discovery wellbore | 75/227 (33.0%) | 10/78 (12.8%) | +0.0082 | +0.0009 | -0.0064 to +0.0070 | -0.0049 to +0.0069 |
| Development 2013-2022 | Oil-bearing | Dry or shows only, any wellbore | 70/213 (32.9%) | 15/92 (16.3%) | +0.0062 | +0.0029 | -0.0028 to +0.0080 | -0.0032 to +0.0095 |
| Development 2013-2022 | Oil-bearing | Dry or shows only, initial wildcats | 66/203 (32.5%) | 19/102 (18.6%) | +0.0049 | +0.0043 | -0.0019 to +0.0096 | -0.0019 to +0.0104 |
| Development 2013-2022 | Oil-bearing | Any earlier wellbore | 80/244 (32.8%) | 5/61 (8.2%) | +0.0086 | +0.0005 | -0.0046 to +0.0056 | -0.0040 to +0.0046 |
| Holdout 2023-2025 | All discoveries | Discovery (the rule) | 31/55 (56.4%) | 7/19 (36.8%) | +0.0115 | | | |
| Holdout 2023-2025 | All discoveries | Any non-discovery wellbore | 31/56 (55.4%) | 7/18 (38.9%) | +0.0093 | +0.0021 | -0.0112 to +0.0093 | -0.0088 to +0.0115 |
| Holdout 2023-2025 | All discoveries | Dry or shows only, any wellbore | 28/52 (53.8%) | 10/22 (45.5%) | +0.0054 | +0.0060 | -0.0065 to +0.0159 | -0.0079 to +0.0187 |
| Holdout 2023-2025 | All discoveries | Dry or shows only, initial wildcats | 28/52 (53.8%) | 10/22 (45.5%) | +0.0053 | +0.0061 | -0.0072 to +0.0164 | -0.0069 to +0.0177 |
| Holdout 2023-2025 | All discoveries | Any earlier wellbore | 33/61 (54.1%) | 5/13 (38.5%) | +0.0075 | +0.0039 | -0.0054 to +0.0087 | -0.0024 to +0.0087 |
| Holdout 2023-2025 | Oil-bearing | Discovery (the rule) | 22/55 (40.0%) | 3/19 (15.8%) | +0.0146 | | | |
| Holdout 2023-2025 | Oil-bearing | Any non-discovery wellbore | 24/56 (42.9%) | 1/18 (5.6%) | +0.0223 | -0.0077 | -0.0225 to +0.0007 | -0.0192 to +0.0002 |
| Holdout 2023-2025 | Oil-bearing | Dry or shows only, any wellbore | 22/52 (42.3%) | 3/22 (13.6%) | +0.0161 | -0.0015 | -0.0100 to +0.0058 | -0.0166 to +0.0131 |
| Holdout 2023-2025 | Oil-bearing | Dry or shows only, initial wildcats | 22/52 (42.3%) | 3/22 (13.6%) | +0.0152 | -0.0006 | -0.0098 to +0.0067 | -0.0153 to +0.0132 |
| Holdout 2023-2025 | Oil-bearing | Any earlier wellbore | 24/61 (39.3%) | 1/13 (7.7%) | +0.0145 | +0.0001 | -0.0162 to +0.0095 | -0.0100 to +0.0074 |

None of the 16 discovery advantages has a year-block or cell-block interval that excludes zero. The closest is all discoveries in development against dry or shows-only initial wildcats, where the year-block interval starts just below zero (-0.00007). For oil-bearing discoveries in the holdout, all three of the non-discovery and dry placebos did better than the rule.

What each placebo includes, counting earlier wellbores completed by 2025:

| Distance measured to | Wellbores | Initial wildcats | Wildcat sidetracks and re-entries | Appraisal wellbores | Other purpose |
|---|---:|---:|---:|---:|---:|
| Discovery (the rule) | 608 | 536 | 44 | 28 | 0 |
| Any non-discovery wellbore | 1,519 | 785 | 116 | 613 | 5 |
| Dry or shows only, any wellbore | 837 | 671 | 56 | 109 | 1 |
| Dry or shows only, initial wildcats | 671 | 671 | 0 | 0 | 0 |
| Any earlier wellbore | 2,127 | 1,321 | 160 | 641 | 5 |

- **Any non-discovery wellbore** is every wellbore without the discovery flag. That includes appraisal wells that found petroleum in a known discovery, so it measures drilling activity as well as failure.
- **Dry or shows only, any wellbore** keeps the non-discoveries whose content is dry or shows. It still contains 109 appraisal wellbores and 56 wildcat sidetracks or re-entries. Appraisal wells are drilled to follow up a discovery, so this set is not a clean measure of failure either.
- **Dry or shows only, initial wildcats** removes those. It is the cleanest failure placebo here.
- **Any earlier wellbore** ignores the result and includes the discoveries themselves.

The cleanest placebo is also the weakest one in development. It gave +0.0012 for all discoveries and +0.0049 for oil-bearing, against +0.0047 and +0.0092 for the rule. That leaves room for a discovery-specific part, but not by a margin that excludes zero. In the holdout it gave +0.0053 and +0.0152, against +0.0115 and +0.0146.

### 4b. Permutation null

Discovery labels were shuffled 1,000 times among the earlier wells in each sea area, keeping locations, dates and the number of discoveries per area. Proximity was then recomputed for every well. The outcomes used for learning and scoring stayed as recorded. p = (1 + shuffles at least as good) / 1,001, one-sided.

| Period | Outcome | Shuffle | Observed improvement | Null mean | Null mean as % of observed | Null 95% range | Shuffles at least as good | p |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | Within sea area (main) | +0.0047 | +0.0038 | 82% | +0.0003 to +0.0078 | 324 | 0.325 |
| Development 2013-2022 | All discoveries | Within sea area and decade | +0.0047 | +0.0042 | 89% | +0.0004 to +0.0082 | 389 | 0.390 |
| Development 2013-2022 | All discoveries | Within sea area, initial wildcats only as sources | +0.0051 | +0.0039 | 76% | +0.0006 to +0.0078 | 236 | 0.237 |
| Development 2013-2022 | Oil-bearing | Within sea area (main) | +0.0092 | +0.0085 | 93% | +0.0042 to +0.0132 | 386 | 0.387 |
| Development 2013-2022 | Oil-bearing | Within sea area and decade | +0.0092 | +0.0084 | 92% | +0.0042 to +0.0131 | 369 | 0.370 |
| Development 2013-2022 | Oil-bearing | Within sea area, initial wildcats only as sources | +0.0094 | +0.0085 | 90% | +0.0042 to +0.0131 | 339 | 0.340 |
| Holdout 2023-2025 | All discoveries | Within sea area (main) | +0.0115 | +0.0088 | 77% | +0.0014 to +0.0168 | 257 | 0.258 |
| Holdout 2023-2025 | All discoveries | Within sea area and decade | +0.0115 | +0.0096 | 84% | +0.0021 to +0.0181 | 311 | 0.312 |
| Holdout 2023-2025 | All discoveries | Within sea area, initial wildcats only as sources | +0.0114 | +0.0065 | 57% | -0.0007 to +0.0138 | 94 | 0.095 |
| Holdout 2023-2025 | Oil-bearing | Within sea area (main) | +0.0146 | +0.0157 | 108% | +0.0059 to +0.0251 | 599 | 0.599 |
| Holdout 2023-2025 | Oil-bearing | Within sea area and decade | +0.0146 | +0.0161 | 110% | +0.0067 to +0.0256 | 625 | 0.625 |
| Holdout 2023-2025 | Oil-bearing | Within sea area, initial wildcats only as sources | +0.0144 | +0.0120 | 83% | +0.0023 to +0.0217 | 315 | 0.316 |

No p-value is below 0.05. The null means are well above zero because shuffled labels still mark places where wells were drilled. In the first two rows of each group, labels can move onto appraisal wells and sidetracks. Those wells follow discoveries, so their locations already carry some information about past success. In the third row only initial wildcats serve as earlier wells, which avoids that. Its observed value differs slightly because the set of earlier wells is smaller. The wildcats-only shuffle kept 76% (all discoveries) and 90% (oil-bearing) of the improvement in development, and 57% and 83% in the holdout.

### 4c. Sea area, water depth and drilling density

The logistic model is refitted for every target on past wells only. Controls are sea area, log water depth and log(1 + earlier wellbores within 10 km). It uses an L2 penalty of 1 on standardized slopes.

| Period | Outcome | Comparison (model vs reference) | Reference Brier | Model Brier | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---|---|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | Sea rate vs overall rate | 0.2494 | 0.2493 | +0.0001 | -0.0013 to +0.0019 | -0.0025 to +0.0027 |
| Development 2013-2022 | All discoveries | Distance rate vs sea rate | 0.2493 | 0.2447 | +0.0046 | -0.0027 to +0.0115 | -0.0027 to +0.0113 |
| Development 2013-2022 | All discoveries | Sea x distance rate vs sea rate | 0.2493 | 0.2443 | +0.0050 | -0.0023 to +0.0122 | -0.0010 to +0.0113 |
| Development 2013-2022 | All discoveries | Logit controls vs overall rate | 0.2494 | 0.2395 | +0.0099 | +0.0016 to +0.0182 | -0.0002 to +0.0203 |
| Development 2013-2022 | All discoveries | Logit controls + within 10 km vs logit controls | 0.2395 | 0.2394 | +0.0001 | -0.0002 to +0.0004 | -0.0004 to +0.0006 |
| Development 2013-2022 | All discoveries | Logit controls + log distance vs logit controls | 0.2395 | 0.2383 | +0.0012 | -0.0015 to +0.0043 | -0.0027 to +0.0057 |
| Development 2013-2022 | Oil-bearing | Sea rate vs overall rate | 0.2022 | 0.2064 | -0.0042 | -0.0098 to +0.0015 | -0.0118 to +0.0026 |
| Development 2013-2022 | Oil-bearing | Distance rate vs sea rate | 0.2064 | 0.1930 | +0.0134 | +0.0045 to +0.0210 | +0.0043 to +0.0243 |
| Development 2013-2022 | Oil-bearing | Sea x distance rate vs sea rate | 0.2064 | 0.2020 | +0.0045 | -0.0033 to +0.0124 | -0.0025 to +0.0105 |
| Development 2013-2022 | Oil-bearing | Logit controls vs overall rate | 0.2022 | 0.1950 | +0.0072 | -0.0030 to +0.0165 | -0.0019 to +0.0168 |
| Development 2013-2022 | Oil-bearing | Logit controls + within 10 km vs logit controls | 0.1950 | 0.1945 | +0.0006 | -0.0003 to +0.0014 | -0.0005 to +0.0017 |
| Development 2013-2022 | Oil-bearing | Logit controls + log distance vs logit controls | 0.1950 | 0.1928 | +0.0022 | -0.0000 to +0.0047 | -0.0015 to +0.0070 |
| Holdout 2023-2025 | All discoveries | Sea rate vs overall rate | 0.2626 | 0.2601 | +0.0025 | -0.0032 to +0.0089 | -0.0043 to +0.0111 |
| Holdout 2023-2025 | All discoveries | Distance rate vs sea rate | 0.2601 | 0.2511 | +0.0089 | -0.0047 to +0.0153 | -0.0098 to +0.0244 |
| Holdout 2023-2025 | All discoveries | Sea x distance rate vs sea rate | 0.2601 | 0.2467 | +0.0134 | -0.0083 to +0.0277 | -0.0043 to +0.0267 |
| Holdout 2023-2025 | All discoveries | Logit controls vs overall rate | 0.2626 | 0.2465 | +0.0161 | -0.0058 to +0.0412 | -0.0147 to +0.0433 |
| Holdout 2023-2025 | All discoveries | Logit controls + within 10 km vs logit controls | 0.2465 | 0.2455 | +0.0010 | -0.0005 to +0.0023 | -0.0019 to +0.0039 |
| Holdout 2023-2025 | All discoveries | Logit controls + log distance vs logit controls | 0.2465 | 0.2433 | +0.0032 | -0.0026 to +0.0067 | -0.0053 to +0.0117 |
| Holdout 2023-2025 | Oil-bearing | Sea rate vs overall rate | 0.2310 | 0.2273 | +0.0038 | -0.0109 to +0.0157 | -0.0077 to +0.0134 |
| Holdout 2023-2025 | Oil-bearing | Distance rate vs sea rate | 0.2273 | 0.2164 | +0.0108 | -0.0162 to +0.0309 | -0.0080 to +0.0269 |
| Holdout 2023-2025 | Oil-bearing | Sea x distance rate vs sea rate | 0.2273 | 0.2136 | +0.0137 | -0.0073 to +0.0237 | -0.0023 to +0.0263 |
| Holdout 2023-2025 | Oil-bearing | Logit controls vs overall rate | 0.2310 | 0.2103 | +0.0207 | +0.0030 to +0.0328 | -0.0101 to +0.0488 |
| Holdout 2023-2025 | Oil-bearing | Logit controls + within 10 km vs logit controls | 0.2103 | 0.2099 | +0.0003 | -0.0014 to +0.0041 | -0.0030 to +0.0047 |
| Holdout 2023-2025 | Oil-bearing | Logit controls + log distance vs logit controls | 0.2103 | 0.2082 | +0.0021 | -0.0021 to +0.0060 | -0.0062 to +0.0106 |

Once sea area, water depth and density are in the model, adding the 10 km discovery indicator changes the Brier score by +0.0001 to +0.0010, and every interval includes zero. With drilling density included, no measurable gain is left. The density term counts every earlier wellbore, including appraisal wells and sidetracks, so it can absorb part of a real discovery effect.

For oil-bearing discoveries in development, the distance rate beats the sea-area rate by +0.0134, with both intervals above zero. That number cannot be put down to distance alone. The two forecasts are not nested: one drops the sea areas and adds distance. The sea-area rate also scored 0.0042 worse than the overall rate, so part of the +0.0134 is the cost of splitting by sea. The nested comparison keeps the sea areas and adds distance (sea x distance rate vs sea rate). It gives +0.0045, and both intervals include zero (-0.0033 to +0.0124 by year, -0.0025 to +0.0105 by cell). So these results do not show that distance adds to sea area, and they do not rule it out.

## 5. Sensitivity

### 5a. Distance threshold

10 km is the primary threshold. The others are sensitivity checks.

| Period | Outcome | Threshold | Within | Farther | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 5 km | 50/103 (48.5%) | 85/202 (42.1%) | +0.0013 | -0.0057 to +0.0080 | -0.0038 to +0.0066 |
| Development 2013-2022 | All discoveries | 10 km | 99/205 (48.3%) | 36/100 (36.0%) | +0.0047 | -0.0023 to +0.0110 | -0.0016 to +0.0104 |
| Development 2013-2022 | All discoveries | 12 km | 105/219 (47.9%) | 30/86 (34.9%) | +0.0043 | -0.0016 to +0.0102 | -0.0010 to +0.0093 |
| Development 2013-2022 | All discoveries | 20 km | 117/246 (47.6%) | 18/59 (30.5%) | +0.0054 | -0.0015 to +0.0118 | -0.0012 to +0.0118 |
| Development 2013-2022 | All discoveries | 40 km | 125/273 (45.8%) | 10/32 (31.2%) | +0.0031 | -0.0026 to +0.0087 | -0.0036 to +0.0092 |
| Development 2013-2022 | Oil-bearing | 5 km | 38/103 (36.9%) | 47/202 (23.3%) | +0.0047 | -0.0011 to +0.0104 | -0.0013 to +0.0116 |
| Development 2013-2022 | Oil-bearing | 10 km | 71/205 (34.6%) | 14/100 (14.0%) | +0.0092 | +0.0025 to +0.0164 | +0.0021 to +0.0163 |
| Development 2013-2022 | Oil-bearing | 12 km | 74/219 (33.8%) | 11/86 (12.8%) | +0.0079 | +0.0021 to +0.0143 | +0.0027 to +0.0128 |
| Development 2013-2022 | Oil-bearing | 20 km | 79/246 (32.1%) | 6/59 (10.2%) | +0.0075 | +0.0021 to +0.0131 | +0.0018 to +0.0131 |
| Development 2013-2022 | Oil-bearing | 40 km | 82/273 (30.0%) | 3/32 (9.4%) | +0.0047 | +0.0016 to +0.0088 | -0.0005 to +0.0096 |
| Holdout 2023-2025 | All discoveries | 5 km | 17/32 (53.1%) | 21/42 (50.0%) | +0.0026 | -0.0136 to +0.0143 | -0.0128 to +0.0158 |
| Holdout 2023-2025 | All discoveries | 10 km | 31/55 (56.4%) | 7/19 (36.8%) | +0.0115 | -0.0062 to +0.0226 | -0.0046 to +0.0237 |
| Holdout 2023-2025 | All discoveries | 12 km | 34/60 (56.7%) | 4/14 (28.6%) | +0.0127 | +0.0052 to +0.0219 | -0.0000 to +0.0230 |
| Holdout 2023-2025 | All discoveries | 20 km | 36/67 (53.7%) | 2/7 (28.6%) | +0.0098 | +0.0002 to +0.0196 | -0.0052 to +0.0217 |
| Holdout 2023-2025 | All discoveries | 40 km | 37/71 (52.1%) | 1/3 (33.3%) | +0.0058 | -0.0004 to +0.0097 | -0.0058 to +0.0153 |
| Holdout 2023-2025 | Oil-bearing | 5 km | 15/32 (46.9%) | 10/42 (23.8%) | +0.0144 | +0.0043 to +0.0219 | -0.0026 to +0.0298 |
| Holdout 2023-2025 | Oil-bearing | 10 km | 22/55 (40.0%) | 3/19 (15.8%) | +0.0146 | -0.0005 to +0.0214 | -0.0032 to +0.0288 |
| Holdout 2023-2025 | Oil-bearing | 12 km | 24/60 (40.0%) | 1/14 (7.1%) | +0.0154 | +0.0140 to +0.0186 | +0.0022 to +0.0260 |
| Holdout 2023-2025 | Oil-bearing | 20 km | 25/67 (37.3%) | 0/7 (0.0%) | +0.0126 | +0.0088 to +0.0181 | -0.0002 to +0.0230 |
| Holdout 2023-2025 | Oil-bearing | 40 km | 25/71 (35.2%) | 0/3 (0.0%) | +0.0077 | +0.0043 to +0.0146 | -0.0023 to +0.0157 |

The threshold matters in the holdout. For oil-bearing discoveries, the year-block interval is above zero at 5, 12, 20 and 40 km, and includes zero only at the primary 10 km. For all discoveries it is above zero at 12 and 20 km.

This does not rescue the primary test:

- 10 km was the threshold fixed in advance. The project first looked at 12 km after the holdout had been scored at 10 km.
- The year-block intervals rest on only three years. With three blocks they are very coarse, and they say little about other years.
- These are five thresholds and two outcomes, with no adjustment for multiple comparisons.
- The far groups are small beyond 10 km: 14 wells at 12 km, 7 at 20 km and 3 at 40 km. They hold 1, 0 and 0 oil-bearing discoveries.
- The cell-block intervals include zero at every threshold for both outcomes, except oil-bearing at 12 km.

### 5b. Completion lag

The lag applies both to the distance feature and to the past outcomes used for the rates.

| Period | Outcome | Lag | Within 10 km | Farther | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 180 days | 100/207 (48.3%) | 35/98 (35.7%) | +0.0048 | -0.0019 to +0.0112 | -0.0015 to +0.0107 |
| Development 2013-2022 | All discoveries | 365 days | 99/205 (48.3%) | 36/100 (36.0%) | +0.0047 | -0.0023 to +0.0110 | -0.0016 to +0.0104 |
| Development 2013-2022 | All discoveries | 730 days | 98/200 (49.0%) | 37/105 (35.2%) | +0.0063 | -0.0021 to +0.0137 | -0.0016 to +0.0139 |
| Development 2013-2022 | Oil-bearing | 180 days | 72/207 (34.8%) | 13/98 (13.3%) | +0.0094 | +0.0034 to +0.0158 | +0.0032 to +0.0157 |
| Development 2013-2022 | Oil-bearing | 365 days | 71/205 (34.6%) | 14/100 (14.0%) | +0.0092 | +0.0025 to +0.0164 | +0.0021 to +0.0163 |
| Development 2013-2022 | Oil-bearing | 730 days | 70/200 (35.0%) | 15/105 (14.3%) | +0.0098 | +0.0027 to +0.0176 | +0.0015 to +0.0178 |
| Holdout 2023-2025 | All discoveries | 180 days | 31/56 (55.4%) | 7/18 (38.9%) | +0.0100 | -0.0073 to +0.0199 | -0.0068 to +0.0226 |
| Holdout 2023-2025 | All discoveries | 365 days | 31/55 (56.4%) | 7/19 (36.8%) | +0.0115 | -0.0062 to +0.0226 | -0.0046 to +0.0237 |
| Holdout 2023-2025 | All discoveries | 730 days | 28/52 (53.8%) | 10/22 (45.5%) | +0.0075 | -0.0137 to +0.0212 | -0.0121 to +0.0234 |
| Holdout 2023-2025 | Oil-bearing | 180 days | 22/56 (39.3%) | 3/18 (16.7%) | +0.0129 | -0.0007 to +0.0201 | -0.0035 to +0.0266 |
| Holdout 2023-2025 | Oil-bearing | 365 days | 22/55 (40.0%) | 3/19 (15.8%) | +0.0146 | -0.0005 to +0.0214 | -0.0032 to +0.0288 |
| Holdout 2023-2025 | Oil-bearing | 730 days | 20/52 (38.5%) | 5/22 (22.7%) | +0.0107 | -0.0117 to +0.0237 | -0.0106 to +0.0288 |

### 5c. Excluding junked wells and wells with no usable content label

These wells are removed only from scoring. They stay in the training history that sets the past rates, and they still count as earlier wells for distance.

| Period | Outcome | Wells | Within 10 km | Farther | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---|---:|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 296 | 99/198 (50.0%) | 36/98 (36.7%) | +0.0056 | -0.0014 to +0.0118 | -0.0009 to +0.0117 |
| Development 2013-2022 | Oil-bearing | 296 | 71/198 (35.9%) | 14/98 (14.3%) | +0.0102 | +0.0034 to +0.0177 | +0.0029 to +0.0176 |
| Holdout 2023-2025 | All discoveries | 71 | 31/53 (58.5%) | 7/18 (38.9%) | +0.0127 | -0.0062 to +0.0220 | -0.0028 to +0.0241 |
| Holdout 2023-2025 | Oil-bearing | 71 | 22/53 (41.5%) | 3/18 (16.7%) | +0.0160 | -0.0005 to +0.0283 | -0.0013 to +0.0301 |

### 5d. By sea area

| Period | Sea | All: near | All: far | Oil: near | Oil: far |
|---|---|---:|---:|---:|---:|
| Development 2013-2022 | North Sea | 58/136 | 5/30 | 44/136 | 3/30 |
| Development 2013-2022 | Norwegian Sea | 31/53 | 10/26 | 19/53 | 3/26 |
| Development 2013-2022 | Barents Sea | 10/16 | 21/44 | 8/16 | 8/44 |
| Holdout 2023-2025 | North Sea | 20/38 | 2/8 | 16/38 | 2/8 |
| Holdout 2023-2025 | Norwegian Sea | 6/11 | 2/6 | 3/11 | 0/6 |
| Holdout 2023-2025 | Barents Sea | 5/6 | 3/5 | 3/6 | 1/5 |

In development, near wells had a higher rate in all three seas for both outcomes. In the holdout the counts per sea are too small to interpret.

## 6. Interpretation

The raw pattern points in the same direction in both pooled periods. The near group had more oil-bearing discoveries in development and in the holdout, by 20.6 and 24.2 percentage points. It does not hold in every year. The far group had the higher all-discovery rate in 2014 and 2024, and the higher oil-bearing rate in 2017.

The step from that pattern to "discoveries point to more discoveries" is not supported by these tests, and it is not ruled out either. Much of the forecast gain remains when the discovery labels are shuffled among earlier wells:

| Improvement kept after shuffling within sea area | Development, all | Development, oil-bearing | Holdout, all | Holdout, oil-bearing |
|---|---:|---:|---:|---:|
| All earlier wellbores | 82% | 93% | 77% | 108% |
| Initial wildcats only | 76% | 90% | 57% | 83% |

The first row should not be read as a map with no information about results. Appraisal wells and sidetracks follow discoveries, so well locations and density partly encode past success. The wildcats-only row avoids moving labels onto those wells, and it is lower in all four columns. Even wildcat locations are not neutral, because operators choose them knowing earlier results. So drilling density is a plausible explanation for much of the gain, and these tests cannot separate it cleanly from past success.

Base-rate drift is a second alternative explanation. Success rates in both periods were above the historical rate, so a rule that moves the average forecast up toward them gets a better score from that alone, whatever its reason for moving it. The distance rule does that because recent wells are more often near an earlier discovery. The shift in calibration level accounts for 39% (all discoveries) and 13% (oil-bearing) of the improvement in development, and 48% and 34% in the holdout (section 3). It does not account for all of it. The two explanations can also overlap, because the share of near wells can rise as an area is drilled more, so these percentages should not be added to the shuffle percentages above.

The tests also have limited power. A 10 km yes or no indicator is coarse, and where many wells lie within 10 km almost any shuffled map puts a discovery nearby. On average, 63% of development targets and 68% of holdout targets were within 10 km of a shuffled discovery, against 67% and 74% for the real ones. With initial wildcats only, the shuffled shares were 64% and 68%, against 67% and 74%. So the near group is almost as large after a shuffle as it is with the real labels.

The placebo intervals are wide too. For oil-bearing discoveries in development, the advantage over dry or shows-only initial wildcats is +0.0043, with a year-block interval of -0.0019 to +0.0096 and a cell-block interval of -0.0019 to +0.0104. An advantage as large as the whole +0.0092 improvement would still fit inside both.

## 7. Limitations and protocol notes

1. **The holdout had been used.** The project plan allowed the holdout to be scored once. An earlier stage did that on 18 December 2026 with the same rule and outcomes, and gave the same Brier scores to four decimals. That stage named all discoveries as the primary outcome and oil-bearing as secondary. This run treats both as primary, but that was decided after the first scoring. The placebo, permutation and logistic results on the holdout are new, and were designed by someone who already knew the main result.
2. **The development set was explored heavily.** The 10 km rule and the oil-bearing outcome come from an exploratory pilot on these same 305 wells. The development intervals do not account for that selection. No interval or p-value here is adjusted for multiple comparisons.
3. **One fix after scoring.** The first full run warned about log(0): holdout well 35/11-31 S has a placeholder water depth of 0 m in the source. It now receives the median log depth of past wells in the same sea. This changed only the holdout logistic rows in section 4c. The script version from before this fix is not archived in this bundle, so a reader cannot check that claim here.
4. **Additions after review by an AI model.** The blind adversarial review of this study was performed by an AI model. It was not human peer review, and no human referee has checked this work. It had two rounds, and both asked for changes after all results were known. After the first, the dry or shows-only initial wildcat placebo, the composition table and the shuffle percentages were added. The year-block intervals for the discovery advantage had been computed before but were not reported until then. After the second, the calibration tables, the comparison with a 50% forecast and the base-rate drift explanation were added, and the sea-area conclusion in section 4c was corrected. The primary rule, the data and the earlier scores did not change.
5. **Labels are retrospective.** Discovery flags, contents and coordinates come from the December 2026 export, and SODIR can revise them. The 365 day lag approximates when a result was public. It does not prove it.
6. **Frequency is not value.** A discovery can be small or never developed. Nothing here measures volume, commercial success or profit.
7. **Operators chose these locations.** Near-field exploration is an established industry strategy, partly because [small discoveries near existing infrastructure can still be developed](https://www.norskpetroleum.no/en/exploration/exploration-activity/). The results describe wells that companies decided to drill. They say nothing about untested seabed and do not show that drilling nearby causes success.
8. **Surface distance.** Two wells 5 km apart at the seabed can test different rocks. Target formation, play and operator are not controlled.
9. **Small holdout.** 74 wells, 3 years, and 19 wells in the far group.

The 17 eligible wildcats completed after 2025 were counted but not scored. Together with later wells, they could form a test set that has not been used.

## 8. Related work

- Ofstad, Øvretveit, Kullerud and Heggland (2000), [Probability of discovery and the reasons for dry wells](https://doi.org/10.1016/S0928-8937%2800%2980008-9), from the Evaluation of Norwegian Wildcat Wells project.
- Mohammadi, Bratvold and Cardozo (2025), [Probability forecast verification in petroleum exploration](https://doi.org/10.1144/petgeo2025-014), which applies Brier scores to operators' own forecasts on the Norwegian shelf.

This study makes no claim of priority.

## 9. Verification

- `analyze.py` is deterministic. A rerun in a clean copy of this folder gave a byte-identical `results.json`.
- `verify.py` recomputes 576 point estimates, including the calibration tables, with separate code (plain Python, chord distances). All match within 0.000002.
- `verify_models.py` recomputes the logistic forecasts with scikit-learn, and the main bootstrap intervals and two permutation nulls (within sea area, with all wellbores and with initial wildcats only) with other random draws. Forecast scores agree within 0.00002, interval ends within 0.001, shares of targets near a shuffled discovery within 0.004 and p-values within 0.022. The intervals for the discovery advantage are not recomputed there.
- Both were written by the same AI agent as `analyze.py`. They catch coding errors. They are not an outside review.

`results.json` also holds outputs that the tables above leave out:

- `model_controls_frozen_at_2022`, under each holdout outcome: the sea-area and logistic comparisons of section 4c with rates and fits frozen on wells completed by 2022. Adding the 10 km indicator to the logistic controls changes the Brier score by +0.0009 (all discoveries) and +0.0005 (oil-bearing), and all four intervals include zero.
- `calibration_rates_frozen_at_2022`, under each holdout outcome: the calibration tables of section 3 with frozen rates.
- `descriptive_logit_completed_by_2022`: one logistic fit per outcome on the 1,247 wildcats completed by 2022, with coefficients in log odds per unit. The 10 km indicator has a coefficient of +0.11 for all discoveries and +0.25 for oil-bearing. They come without intervals, describe the past wells and are not used in any forecast or conclusion.

```
python3 fetch_data.py && python3 analyze.py
python3 verify.py
uv run --no-project --with pandas,scikit-learn python verify_models.py
```
