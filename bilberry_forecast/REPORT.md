# Spring weather did not reliably beat the trailing regional median for Swedish wild bilberry yield, 2016 to 2025

Unrefereed open-science study directed by Ricardo Pinho (ORCID 0009-0006-2744-2599) and executed with AI research agents. Not a peer-reviewed journal article.

## Summary

**Null result, numerically reproduced.** Five models added spring weather, complete by May 31, to a regional median forecast of wild bilberry (*Vaccinium myrtillus*) yield. In walk-forward tests on 24 region-years (4 regions, 2020 to 2025), none had a 95% confidence interval below zero against the trailing regional median. None did in leave-one-year-out (LOYO) tests on 40 region-years either.

| Target | Walk-forward MAE of the bar | Best weather model | Its MAE | Difference | 95% CI |
|---|---:|---|---:|---:|---:|
| Density (berries/m2) | 3.83 | Median + April to May GDD > 5 C | 3.97 | +0.13 | [-0.06, +0.45] |
| Production (1000 tonnes) | 58.6 | Median + ridge, all 4 features | 57.1 | -1.5 | [-5.3, +0.7] |

Differences are model MAE minus bar MAE, so negative means better. "Numerically reproduced" means that separate code in `verify.py` rebuilds these differences from the raw files, and that a fresh download on 2026-12-27 gave the same results. It does not mean peer review.

The trailing regional mean, which uses no weather and was not in the protocol, had a lower walk-forward MAE than all five median-anchored weather models on both targets: 3.30 on density and 54.9 on production. That order does not hold in LOYO (see "Conclusion").

The null is limited. Six scored seasons cannot rule out a small gain from weather, and one unusual year, 2018, changes the sign of several production results (see "Influence of single years").

## Question and bar

Can spring weather known before fruiting predict regional bilberry yield better than the median of that region's earlier years? The plan was prespecified (internal, not publicly registered) in two steps. The problem, the metric (mean absolute error, MAE), the test and the bar were frozen on 2026-12-19. The detailed choices are in `PROTOCOL.md`, written on 2026-12-27 before any model in this run was scored.

This was not a blind test. An earlier exploratory pilot had already seen the yields. It used one station per region and walk-forward tests on density only, and it noted that adding May frost days to the trailing mean made the forecast worse (MAE 4.02, against 3.30 for the mean alone). So the density result for the trailing mean was also known before `PROTOCOL.md` was written. The confidence intervals for the refits with one year removed were added post hoc, after the first scoring run.

## Data

**Yield.** Table 2.6 of the Swedish National Forest Inventory (SLU Riksskogstaxeringen), all available years, 2016 to 2025, table version 2026-05-27. The regional tonnages add up to the national figure within 1 thousand tonnes in every year. SLU publishes production in units of 1000 tonnes and both measures as whole numbers.

Bilberry density, berries per m2:

| Year | N Norrland | S Norrland | Svealand | Götaland | Sweden |
|---|---:|---:|---:|---:|---:|
| 2016 | 11 | 12 | 14 | 20 | 13 |
| 2017 | 8 | 6 | 4 | 3 | 6 |
| 2018 | 9 | 7 | 8 | 6 | 8 |
| 2019 | 3 | 3 | 3 | 4 | 3 |
| 2020 | 9 | 8 | 11 | 13 | 9 |
| 2021 | 10 | 6 | 6 | 9 | 8 |
| 2022 | 13 | 13 | 16 | 17 | 14 |
| 2023 | 9 | 14 | 19 | 18 | 13 |
| 2024 | 14 | 11 | 11 | 11 | 12 |
| 2025 | 12 | 8 | 10 | 11 | 11 |

Bilberry production, 1000 tonnes:

| Year | N Norrland | S Norrland | Svealand | Götaland | Sweden |
|---|---:|---:|---:|---:|---:|
| 2016 | 247 | 167 | 120 | 81 | 615 |
| 2017 | 165 | 88 | 30 | 20 | 302 |
| 2018 | 127 | 66 | 55 | 11 | 259 |
| 2019 | 63 | 37 | 30 | 23 | 152 |
| 2020 | 196 | 104 | 117 | 76 | 493 |
| 2021 | 194 | 82 | 65 | 41 | 381 |
| 2022 | 323 | 204 | 186 | 73 | 786 |
| 2023 | 200 | 193 | 203 | 85 | 681 |
| 2024 | 363 | 189 | 146 | 78 | 776 |
| 2025 | 240 | 98 | 140 | 77 | 555 |

**Weather.** SMHI Open Data, corrected archive: daily minimum temperature (parameter 19), daily mean temperature (parameter 2) and daily precipitation (parameter 5). Every station has every day of April, May, October and November in 2016 to 2025.

| Region | Station | SMHI id | Used for |
|---|---|---:|---|
| N Norrland | Lycksele A | 148330 | precipitation, Tmin, Tmean |
| N Norrland | Luleå-Kallax Flygplats (anchor) | 162860 | precipitation, Tmin, Tmean |
| N Norrland | Gällivare A | 180760 | precipitation, Tmin, Tmean |
| S Norrland | Hudiksvall | 117440 | precipitation, Tmin, Tmean |
| S Norrland | Östersund-Frösön Flygplats (anchor) | 134110 | Tmin, Tmean |
| S Norrland | Krångede A | 136090 | precipitation, Tmin, Tmean |
| S Norrland | Norderön (anchor) | 134090 | precipitation |
| Svealand | Gustavsfors | 103090 | precipitation, Tmin, Tmean |
| Svealand | Mora A (anchor) | 104580 | precipitation, Tmin, Tmean |
| Svealand | Uppsala Flygplats | 97530 | precipitation, Tmin, Tmean |
| Götaland | Växjö A (anchor) | 64510 | precipitation, Tmin, Tmean |
| Götaland | Skara | 83270 | precipitation, Tmin, Tmean |
| Götaland | Linköping-Malmslätt | 85240 | precipitation, Tmin, Tmean |

Östersund-Frösön has no daily precipitation in this archive after 2002, so Norderön, about 7 km away, supplies it. URLs, retrieval times and SHA-256 checksums for all files are in `results.json`.

## Methods

- **Features.** Days in May with Tmin below 0 C, lowest Tmin in May, April to May sum of max(Tmean - 5, 0), and April to May precipitation. Each is computed per station and averaged over the 3 stations of a region.
- **Model.** Forecast = regional training median x (1 + b'z), floored at 0. z is the weather value, centred on the regional training mean and divided by the pooled training SD. b is shared by all regions. With b = 0 the model is the bar itself.
- **Fitting.** Least squares for single features. The ridge model uses all 4 features, with its penalty chosen from 0.1, 1, 10, 100 and 1000 by leave-one-year-out inside the training years. Medians, centring, scaling, slopes and penalties use training years only.
- **Walk-forward (primary).** Train on all earlier years, at least 4, and score the next one. This gives 2020 to 2025.
- **LOYO (supporting).** Train on the other 9 years. The "trailing" median and mean are then the median and mean of all other years, later ones included, so LOYO is not a real forecast.
- **Uncertainty.** 2,000 bootstrap resamples of whole years, percentile 95% interval on the paired MAE difference. The intervals for the refits with one year removed (see "Influence of single years") use the same method but were added post hoc, after the first scoring run.
- **Relative MAE.** Absolute error divided by the regional training median, then averaged.

## Results

### Density, walk-forward (24 region-years)

| Model | MAE | Relative MAE | Difference from bar | 95% CI | Years better |
|---|---:|---:|---:|---:|---:|
| **Trailing regional median (bar)** | 3.83 | 0.53 | 0 | | |
| Trailing regional mean | 3.30 | 0.44 | -0.53 | [-0.79, -0.28] | 6/6 |
| Persistence (previous year) | 4.42 | 0.60 | +0.58 | [-1.67, +2.46] | 2/6 |
| Median + May frost days | 4.37 | 0.60 | +0.53 | [-0.09, +1.56] | 2/6 |
| Median + May minimum temperature | 4.39 | 0.60 | +0.56 | [+0.14, +1.09] | 1/6 |
| Median + April to May GDD > 5 C | 3.97 | 0.54 | +0.13 | [-0.06, +0.45] | 3/6 |
| Median + April to May precipitation | 4.29 | 0.59 | +0.46 | [-0.18, +1.33] | 2/6 |
| Median + ridge, all 4 features | 4.56 | 0.62 | +0.73 | [-0.32, +2.27] | 2/6 |
| Placebo: median + Oct to Nov temperature | 4.59 | 0.63 | +0.76 | [-0.20, +1.97] | 2/6 |

### Production, walk-forward (24 region-years)

| Model | MAE | Relative MAE | Difference from bar | 95% CI | Years better |
|---|---:|---:|---:|---:|---:|
| **Trailing regional median (bar)** | 58.6 | 0.81 | 0 | | |
| Trailing regional mean | 54.9 | 0.70 | -3.7 | [-8.7, +2.7] | 5/6 |
| Persistence (previous year) | 61.2 | 0.78 | +2.7 | [-17.1, +24.1] | 3/6 |
| Median + May frost days | 62.3 | 0.86 | +3.8 | [+0.0, +10.0] | 1/6 |
| Median + May minimum temperature | 63.5 | 0.87 | +4.9 | [+2.0, +7.9] | 1/6 |
| Median + April to May GDD > 5 C | 59.7 | 0.79 | +1.1 | [-9.1, +13.0] | 4/6 |
| Median + April to May precipitation | 64.6 | 0.87 | +6.0 | [-3.0, +20.6] | 3/6 |
| Median + ridge, all 4 features | 57.1 | 0.79 | -1.5 | [-5.3, +0.7] | 3/6 |
| Placebo: median + Oct to Nov temperature | 73.8 | 0.96 | +15.3 | [-4.4, +40.5] | 3/6 |

### Density, LOYO (40 region-years; 36 for persistence)

| Model | MAE | Relative MAE | Difference from bar | 95% CI | Years better |
|---|---:|---:|---:|---:|---:|
| **Trailing regional median (bar)** | 3.65 | 0.37 | 0 | | |
| Trailing regional mean | 3.83 | 0.39 | +0.18 | [+0.03, +0.36] | 3/10 |
| Persistence (previous year) | 4.67 | 0.47 | +1.14 | [-0.64, +3.06] | 3/9 |
| Median + May frost days | 3.89 | 0.40 | +0.24 | [-0.02, +0.60] | 5/10 |
| Median + May minimum temperature | 4.06 | 0.41 | +0.41 | [+0.06, +0.85] | 3/10 |
| Median + April to May GDD > 5 C | 4.03 | 0.41 | +0.38 | [+0.05, +0.83] | 4/10 |
| Median + April to May precipitation | 4.00 | 0.41 | +0.35 | [+0.12, +0.69] | 0/10 |
| Median + ridge, all 4 features | 3.69 | 0.38 | +0.04 | [+0.01, +0.08] | 0/10 |
| Placebo: median + Oct to Nov temperature | 4.21 | 0.43 | +0.56 | [+0.08, +1.36] | 2/10 |

### Production, LOYO (40 region-years; 36 for persistence)

| Model | MAE | Relative MAE | Difference from bar | 95% CI | Years better |
|---|---:|---:|---:|---:|---:|
| **Trailing regional median (bar)** | 48.0 | 0.40 | 0 | | |
| Trailing regional mean | 54.2 | 0.45 | +6.2 | [+3.7, +8.6] | 1/10 |
| Persistence (previous year) | 55.7 | 0.44 | +6.0 | [-19.3, +31.3] | 5/9 |
| Median + May frost days | 52.3 | 0.43 | +4.3 | [+0.2, +11.2] | 5/10 |
| Median + May minimum temperature | 54.3 | 0.45 | +6.3 | [+1.5, +12.3] | 2/10 |
| Median + April to May GDD > 5 C | 56.9 | 0.48 | +8.8 | [+0.6, +20.3] | 3/10 |
| Median + April to May precipitation | 52.4 | 0.43 | +4.3 | [+0.2, +10.3] | 4/10 |
| Median + ridge, all 4 features | 51.1 | 0.42 | +3.1 | [+0.2, +8.5] | 3/10 |
| Placebo: median + Oct to Nov temperature | 57.9 | 0.48 | +9.9 | [+0.6, +26.1] | 4/10 |

Persistence has no forecast for 2016. Its LOYO difference is measured against the bar on the same 36 region-years.

May minimum temperature was worse than the bar in all four tables, with intervals entirely above zero. In LOYO, all five weather models were worse on both targets, though the interval for frost days on density includes zero.

The trailing mean beat the trailing median on walk-forward density, by 0.53 berries/m2, in 6 of 6 years. It is a baseline, not a weather model, and `PROTOCOL.md` does not list it. In LOYO it was worse than the median, so this may only reflect the order of low and high years in a short series.

### Walk-forward MAE by region

Density, berries per m2:

| Model | N Norrland | S Norrland | Svealand | Götaland |
|---|---:|---:|---:|---:|
| **Trailing regional median (bar)** | 2.25 | 3.25 | 4.92 | 4.92 |
| Trailing regional mean | 2.56 | 2.93 | 4.22 | 3.49 |
| Persistence (previous year) | 3.50 | 3.50 | 5.83 | 4.83 |
| Median + May frost days | 2.95 | 3.90 | 5.60 | 5.02 |
| Median + May minimum temperature | 3.29 | 3.28 | 5.11 | 5.87 |
| Median + April to May GDD > 5 C | 2.29 | 3.46 | 5.17 | 4.94 |
| Median + April to May precipitation | 2.93 | 3.75 | 5.74 | 4.75 |
| Median + ridge, all 4 features | 3.23 | 3.88 | 5.81 | 5.33 |
| Placebo: median + Oct to Nov temperature | 3.40 | 4.07 | 5.58 | 5.32 |

Production, 1000 tonnes:

| Model | N Norrland | S Norrland | Svealand | Götaland |
|---|---:|---:|---:|---:|
| **Trailing regional median (bar)** | 73.4 | 59.3 | 71.1 | 30.4 |
| Trailing regional mean | 75.8 | 53.9 | 62.7 | 27.1 |
| Persistence (previous year) | 112.2 | 52.8 | 56.7 | 23.3 |
| Median + May frost days | 80.7 | 64.8 | 73.3 | 30.6 |
| Median + May minimum temperature | 85.7 | 59.6 | 75.8 | 32.8 |
| Median + April to May GDD > 5 C | 72.9 | 64.3 | 72.1 | 29.5 |
| Median + April to May precipitation | 87.5 | 67.1 | 74.4 | 29.5 |
| Median + ridge, all 4 features | 71.4 | 58.7 | 69.3 | 28.9 |
| Placebo: median + Oct to Nov temperature | 109.2 | 75.7 | 77.1 | 33.3 |

## Controls

### Shuffled weather

Weather years were shuffled 1,000 times and everything was refitted. p is the share of shuffles that did at least as well as the real weather. There are two schemes. "Separate" shuffles the years of each region on its own. "Shared" uses the same shuffle for all regions, which keeps the weather correlation between regions. "Shuffled mean" is the average difference from the bar over the 1,000 shuffles, given for each scheme.

| Target | Scheme | Model | Observed difference | Shuffled mean, separate | Shuffled mean, shared | p, separate | p, shared |
|---|---|---|---:|---:|---:|---:|---:|
| Density | Walk-forward | Median + May frost days | +0.53 | +0.20 | +0.47 | 0.926 | 0.616 |
| Density | Walk-forward | Median + May minimum temperature | +0.56 | +0.24 | +0.56 | 0.901 | 0.549 |
| Density | Walk-forward | Median + April to May GDD > 5 C | +0.13 | +0.25 | +0.63 | 0.353 | 0.219 |
| Density | Walk-forward | Median + April to May precipitation | +0.46 | +0.25 | +0.42 | 0.848 | 0.612 |
| Density | Walk-forward | Median + ridge, all 4 features | +0.73 | +0.15 | +0.33 | 0.974 | 0.821 |
| Density | Walk-forward | Best of the 5, family-wise | | | | 0.913 | 0.701 |
| Density | LOYO | Median + May frost days | +0.24 | +0.07 | +0.18 | 0.971 | 0.526 |
| Density | LOYO | Median + May minimum temperature | +0.41 | +0.09 | +0.23 | 1.000 | 0.732 |
| Density | LOYO | Median + April to May GDD > 5 C | +0.38 | +0.09 | +0.26 | 0.996 | 0.584 |
| Density | LOYO | Median + April to May precipitation | +0.35 | +0.10 | +0.17 | 0.992 | 0.858 |
| Density | LOYO | Median + ridge, all 4 features | +0.04 | +0.08 | +0.18 | 0.423 | 0.242 |
| Density | LOYO | Best of the 5, family-wise | | | | 0.817 | 0.612 |
| Production | Walk-forward | Median + May frost days | +3.8 | +2.5 | +5.7 | 0.695 | 0.420 |
| Production | Walk-forward | Median + May minimum temperature | +4.9 | +2.2 | +5.7 | 0.830 | 0.450 |
| Production | Walk-forward | Median + April to May GDD > 5 C | +1.1 | +2.2 | +6.2 | 0.415 | 0.226 |
| Production | Walk-forward | Median + April to May precipitation | +6.0 | +2.0 | +4.0 | 0.896 | 0.688 |
| Production | Walk-forward | Median + ridge, all 4 features | -1.5 | +1.7 | +3.6 | 0.043 | 0.096 |
| Production | Walk-forward | Best of the 5, family-wise | | | | 0.251 | 0.373 |
| Production | LOYO | Median + May frost days | +4.3 | +1.6 | +3.6 | 0.958 | 0.481 |
| Production | LOYO | Median + May minimum temperature | +6.3 | +1.4 | +3.5 | 1.000 | 0.812 |
| Production | LOYO | Median + April to May GDD > 5 C | +8.8 | +1.2 | +3.7 | 1.000 | 0.895 |
| Production | LOYO | Median + April to May precipitation | +4.3 | +1.4 | +2.5 | 0.997 | 0.742 |
| Production | LOYO | Median + ridge, all 4 features | +3.1 | +1.6 | +3.1 | 0.806 | 0.550 |
| Production | LOYO | Best of the 5, family-wise | | | | 1.000 | 0.947 |

The lowest p is 0.043, for the ridge model on walk-forward production. It does not hold up: it is 0.096 with the shared shuffle and 0.251 after accounting for picking the best of five models. Its confidence interval also includes zero.

### Autumn placebo

October to November temperature of the harvest year cannot affect fruit that ripened in July and August. It did not beat the bar in any of the four main tables. So there is no sign that this model form earns a false gain from trends.

### Influence of single years

Change in walk-forward MAE against the bar when one scored year is left out of the average. Density:

| Model | without 2020 | without 2021 | without 2022 | without 2023 | without 2024 | without 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Median + May frost days | +0.04 | +0.62 | +0.69 | +0.58 | +0.68 | +0.60 |
| Median + May minimum temperature | +0.48 | +0.62 | +0.62 | +0.32 | +0.68 | +0.61 |
| Median + April to May GDD > 5 C | +0.17 | +0.16 | +0.18 | +0.15 | -0.03 | +0.16 |
| Median + April to May precipitation | +0.06 | +0.62 | +0.59 | +0.40 | +0.54 | +0.54 |
| Median + ridge, all 4 features | +0.73 | +0.88 | +1.05 | -0.03 | +0.87 | +0.87 |

Production:

| Model | without 2020 | without 2021 | without 2022 | without 2023 | without 2024 | without 2025 |
|---|---:|---:|---:|---:|---:|---:|
| Median + May frost days | +0.9 | +4.5 | +4.2 | +4.5 | +3.9 | +4.7 |
| Median + May minimum temperature | +4.4 | +4.3 | +5.6 | +4.0 | +5.4 | +5.9 |
| Median + April to May GDD > 5 C | +4.8 | +2.1 | +1.9 | +0.8 | -4.1 | +1.4 |
| Median + April to May precipitation | -0.9 | +8.4 | +7.4 | +6.4 | +7.3 | +7.7 |
| Median + ridge, all 4 features | -1.9 | -1.7 | +0.4 | -1.9 | -2.0 | -1.8 |

The small production gain of the ridge model comes from 2022. Without that year it is slightly worse than the bar.

A stricter check removes a year from the data completely and refits everything. The confidence intervals in this check were added post hoc, after the first scoring run. The check itself was in the protocol.

Walk-forward needs 4 training years. So when 2018 is removed, 2020 can't be scored either, and 5 scored years are left (2021 to 2025) instead of 6. The fair comparison for "2018 removed" is therefore "Without 2020": the models trained on all data, averaged over the same 5 years. Removing 2018 changes the most signs for production, also on matched years.

Walk-forward, difference from the bar:

| Target | Model | All years (6 scored) | Without 2020 (5 scored) | 2018 removed (5 scored) | 95% CI, 2018 removed |
|---|---|---:|---:|---:|---:|
| Density | Median + May frost days | +0.53 | +0.04 | +0.20 | [-0.34, +0.54] |
| Density | Median + May minimum temperature | +0.56 | +0.48 | +1.01 | [+0.14, +1.88] |
| Density | Median + April to May GDD > 5 C | +0.13 | +0.17 | +0.25 | [+0.06, +0.50] |
| Density | Median + April to May precipitation | +0.46 | +0.06 | +0.24 | [-0.06, +0.53] |
| Density | Median + ridge, all 4 features | +0.73 | +0.73 | +0.78 | [-0.71, +2.81] |
| Production | Median + May frost days | +3.8 | +0.9 | -5.2 | [-11.6, +1.4] |
| Production | Median + May minimum temperature | +4.9 | +4.4 | +4.0 | [-5.8, +17.3] |
| Production | Median + April to May GDD > 5 C | +1.1 | +4.8 | -2.7 | [-11.9, +3.3] |
| Production | Median + April to May precipitation | +6.0 | -0.9 | -0.3 | [-3.6, +2.8] |
| Production | Median + ridge, all 4 features | -1.5 | -1.9 | +11.1 | [-2.4, +32.7] |

On production, three sign changes survive on matched years. Frost days and GDD go from worse than the bar to better, and ridge goes from slightly better to much worse. The sign change for precipitation does not come from removing 2018. It comes from losing 2020: the difference is already -0.9 without 2020, and -0.3 with 2018 removed. On density, frost days and precipitation look better with 2018 removed only when compared with all 6 years. On matched years they are worse (+0.04 to +0.20 and +0.06 to +0.24). All five production intervals with 2018 removed include zero.

LOYO, difference from the bar. Here the matched column leaves 2018 out of the average but keeps it in training:

| Target | Model | All years (10 scored) | Without 2018 (9 scored) | 2018 removed (9 scored) | 95% CI, 2018 removed |
|---|---|---:|---:|---:|---:|
| Density | Median + May frost days | +0.24 | +0.08 | +0.09 | [-0.23, +0.42] |
| Density | Median + May minimum temperature | +0.41 | +0.23 | +0.21 | [-0.28, +0.76] |
| Density | Median + April to May GDD > 5 C | +0.38 | +0.19 | +0.04 | [-0.11, +0.18] |
| Density | Median + April to May precipitation | +0.35 | +0.38 | +0.39 | [+0.08, +0.83] |
| Density | Median + ridge, all 4 features | +0.04 | +0.03 | +0.14 | [-0.02, +0.43] |
| Production | Median + May frost days | +4.3 | +1.0 | -1.2 | [-7.5, +5.1] |
| Production | Median + May minimum temperature | +6.3 | +3.8 | -1.7 | [-6.9, +5.2] |
| Production | Median + April to May GDD > 5 C | +8.8 | +3.7 | -6.0 | [-12.4, +0.0] |
| Production | Median + April to May precipitation | +4.3 | +4.2 | +4.6 | [-1.9, +12.6] |
| Production | Median + ridge, all 4 features | +3.1 | +0.4 | -2.7 | [-5.2, -0.1] |

With 2018 removed, four of the five weather models have a lower LOYO production MAE than the bar. The largest difference is for GDD: -6.0 [-12.4, +0.0], about one-eighth of the full-data bar MAE of 48.0. Its interval just includes zero. For ridge it is -2.7 [-5.2, -0.1], just below zero. On the same 9 years, with 2018 still in training, all four are worse. The ridge interval is the only interval below zero among 200 such weather comparisons (5 models, 2 targets, 2 schemes, 10 removed years), with no correction for that number. It is not a walk-forward result, and removing a year after seeing it is not a valid way to choose a model.

It does show that how badly weather models do on production depends on 2018, the year with the warmest April and May (by GDD) in all four regions. Density and production did not move together that year. In both Norrland regions production was low, but density was not unusually low. In Götaland production was 11 thousand tonnes, the lowest in its series, while density was 6 berries/m2, double the 3 of 2017, when production was 20 thousand tonnes.

### Sensitivity

SLU counted flowers and unripe berries as well as ripe ones through 2017, and only ripe berries since 2018. In 2017 it used only half of the permanent plots [1]. The first check below keeps only 2018 to 2025. The others use one anchor station per region.

| Target | Check | Frost days | May minimum | GDD | Precipitation | Ridge |
|---|---|---:|---:|---:|---:|---:|
| Density | LOYO, 2018 to 2025 only | +0.25 [+0.09, +0.46] | +0.25 [-0.23, +0.73] | +0.41 [+0.05, +0.83] | +0.26 [-0.34, +0.86] | +0.12 [+0.01, +0.26] |
| Density | One station per region, walk-forward | +0.78 [-0.24, +2.46] | +0.67 [+0.01, +1.37] | +0.14 [-0.06, +0.48] | +0.42 [-0.04, +1.18] | +0.50 [-0.77, +1.92] |
| Density | One station per region, LOYO | +0.23 [-0.22, +0.72] | +0.37 [+0.03, +0.77] | +0.36 [+0.05, +0.75] | +0.34 [+0.10, +0.65] | +0.03 [+0.01, +0.07] |
| Production | LOYO, 2018 to 2025 only | +7.3 [+1.4, +13.9] | +7.7 [+1.8, +13.9] | +11.5 [+1.5, +23.3] | +1.0 [-8.1, +10.6] | +6.6 [-0.1, +15.5] |
| Production | One station per region, walk-forward | +8.1 [-2.4, +26.9] | +4.8 [+0.2, +10.0] | +0.4 [-8.2, +11.5] | +6.7 [-1.6, +21.4] | +0.4 [-0.1, +0.9] |
| Production | One station per region, LOYO | +3.8 [-3.5, +12.6] | +4.7 [+0.3, +10.7] | +8.0 [+0.6, +17.9] | +4.6 [+0.0, +10.6] | +2.7 [+0.0, +7.7] |

No weather model has an interval below zero in any of them.

## Prior work

- **SLU berry forecasts.** SLU made regional forecasts from observations of flowering and ripening until 2017. Miina et al. [1] report that none had been made since 2018 for lack of resources, as of 2021. They also note that forecasting from flowering data is not straightforward. In 2017 the SLU forecaster said night frost had destroyed flowers in some places [2].
- **Airborne laser scanning.** Bohlin et al. [3] combined laser scanning with inventory plots from 2007 to 2016 to map where Swedish bilberry and cowberry yields are high. Hyyppä et al. [4] tested laser-based bilberry models across two years at one site in southern Finland. Both address where berries grow. This study asks how a whole region changes from year to year.
- **Annual variation.** Miina et al. [5] and Turtiainen et al. [6] modelled variation between years on permanent Finnish plots. Selås [7] explained 65% of the variation in a bilberry index for southern Norway, 1932 to 1977, with the two preceding years' index and climate during key stages of the flowering cycle. Boulanger-Lapointe et al. [8] linked flower abundance in Finnish Lapland to the previous summer's temperature, rodents and a moth outbreak.

These studies suggest that earlier seasons matter. This study did not test weather from the previous summer.

## Limitations

1. **Few seasons.** There are 10 years in total and 6 in the primary test. The 4 regions share weather, so 24 region-years are far fewer than 24 independent tests. A percentile bootstrap over 6 years tends to give intervals that are too narrow.
2. **Coarse regions.** Frost damage happens at the site: hollows, slopes, canopy cover and snow. Three stations averaged over a region of Sweden cannot see it. This null says nothing about frost at a single site.
3. **Fixed calendar windows.** May is not the same growth stage in Götaland and in N Norrland, where flowering is later. Frost in June is not covered.
4. **Yield uncertainty.** SLU does not publish standard errors for berry production [1]. Part of the error of every model is noise in the yield figures. The published values are also rounded.
5. **Method change.** The counting method changed in 2018.
6. **Current data versions.** The analysis uses today's SLU table and SMHI's corrected archive, not the versions available each June. The previous year's yield must be published before the forecast is made. The current SLU table was updated in late May 2026.
7. **Many comparisons.** Five models, two targets and two schemes were tested. The intervals are not adjusted for that. Adjusting would only widen them.
8. **Missing causes.** Summer drought, pollinators, rodents, moths, the previous year's crop and forest change are not modelled.

## Conclusion

On public data from 2016 to 2025, simple spring weather features did not improve on the trailing regional median.

The trailing median stays as the prespecified (internal, not publicly registered) bar for the 2027 season, but it did not have the lowest walk-forward error here. In walk-forward, the trailing regional mean beat it on density (-0.53, [-0.79, -0.28], better in 6/6 years). The mean also had a lower production MAE: 54.9, against 58.6 for the median and 57.1 for the best weather model. That production gain over the median is not clear, since its interval includes zero ([-8.7, +2.7]).

So the trailing mean, which was not in the protocol, had a lower walk-forward MAE than all five median-anchored weather models on both targets. That order does not hold in LOYO. There the mean was worse than the median on both targets. Ridge had a lower MAE than the mean on density (3.69 against 3.83), and so did ridge, precipitation and frost days on production (51.1, 52.4 and 52.3 against 54.2). This run did not test weather added to a mean anchor. The pilot did so only for frost days on density. A new model should be compared with both the median and the mean.

Site-level phenology and weather from the previous summer are the next things to test, on new seasons.

## Reproduction

`python3 fetch_data.py && python3 analyze.py && python3 verify.py`. Python 3.10 or later with numpy (run with 2.5.5). Random seed 20261227.

`verify.py` is in the archive and stops with an error if a check fails. It does three things:

1. It reads the raw files with its own code, without importing `analyze.py`, and rebuilds the weather features, MAEs, MAE differences, influence results and sensitivity results.
2. It checks the intervals of the four main tables against the exact bootstrap distribution, and the single-feature p values (both shuffle schemes) against new shuffles with another seed. The ridge and best-of-five p values, and the influence and sensitivity intervals, are not rebuilt separately.
3. It tests `analyze.py` for leakage. For each walk-forward year, it replaces the yield of that target year and all data (yield and weather) of later years. The April to May weather of the target year is kept, because it is a model input known before fruiting. The forecasts of all five weather models stay exactly the same.

`python3 fetch_data.py --refresh` downloads the raw data again. SLU and SMHI may revise their data later, so a later download can differ.

## Licenses and data terms

- **Code and report:** Creative Commons Attribution 4.0 International (CC-BY-4.0), https://creativecommons.org/licenses/by/4.0/.
- **SMHI weather data:** SMHI Open Data, Creative Commons Attribution 4.0 (CC-BY-4.0; SMHI's page says "Erkännande 4.0 SE"). Terms: https://www.smhi.se/data/om-smhis-data/villkor-for-anvandning. Source: SMHI. The files in `data/` are the CSVs as served, only compressed. The regional features are our own processing of them.
- **SLU yield data:** Swedish official forestry statistics (Sveriges officiella statistik) from Riksskogstaxeringen, the Swedish National Forest Inventory (Swedish NFI), SLU. SLU says the inventory's data are free to use ("fri att använda", https://www.slu.se/om-slu/organisation/institutioner/skoglig-resurshushallning/miljoanalys/riksskogstaxeringen/vara-data/). We found no named license, such as CC-BY, on the SLU pages we checked on 2026-12-27. Credit SLU Riksskogstaxeringen as the source. The forecasts and errors here are our own processing and are not official statistics.

## References

1. Miina J, Bohlin I, Lind T, Dahlgren J, Härkönen K, Packalen T, Tolvanen A (2021). Lessons learned from assessing the cover and yield of bilberry and lingonberry using the national forest inventories in Finland and Sweden. Silva Fennica 55(5). https://doi.org/10.14214/sf.10573
2. SVT Nyheter / TT (2017-08-06). Kall vår ställde till det för blåbären. https://www.svt.se/nyheter/inrikes/kall-var-stallde-till-det-for-blabaren
3. Bohlin I, Maltamo M, Hedenås H, Lämås T, Dahlgren J, Mehtätalo L (2021). Predicting bilberry and cowberry yields using airborne laser scanning and other auxiliary data combined with National Forest Inventory field plot data. Forest Ecology and Management 502, 119737. https://doi.org/10.1016/j.foreco.2021.119737
4. Hyyppä S et al. (2026). Optimizing bilberry yield models: Comparison of yield estimation strategies and inter-annual transferability. ISPRS Open Journal of Photogrammetry and Remote Sensing 22, 100152. https://doi.org/10.1016/j.ophoto.2026.100152
5. Miina J, Hotanen J-P, Salo K (2009). Modelling the abundance and temporal variation in the production of bilberry (Vaccinium myrtillus L.) in Finnish mineral soil forests. Silva Fennica 43. https://doi.org/10.14214/sf.181
6. Turtiainen M, Miina J, Salo K, Hotanen J-P (2016). Modelling the coverage and annual variation in bilberry yield in Finland. Silva Fennica 50(4). https://doi.org/10.14214/sf.1573
7. Selås V (2006). Explaining bank vole cycles in southern Norway 1980-2004 from bilberry reports 1932-1977 and climate. Oecologia 147, 625-631. https://doi.org/10.1007/s00442-005-0326-7
8. Boulanger-Lapointe N, Järvinen A, Partanen R, Herrmann TM (2017). Climate and herbivore influence on Vaccinium myrtillus over the last 40 years in northwest Lapland, Finland. Ecosphere 8. https://doi.org/10.1002/ecs2.1654

Data: SLU Riksskogstaxeringen, table 2.6, https://skogsstatistik.slu.se. SMHI Open Data, https://opendata.smhi.se.
