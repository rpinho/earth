# Norwegian wildcats: does an earlier discovery nearby improve the forecast?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25699687.svg)](https://doi.org/10.5281/zenodo.25699687)


Unrefereed open-science study directed by Ricardo Pinho (ORCID 0009-0006-2744-2599) and executed with AI research agents. Not a peer-reviewed journal article.

**Not in a way we could confirm.** Wildcats within 10 km of an earlier discovery do find oil more often. But the gain in forecast accuracy is not clearly different from zero for wells completed in 2023-2025, and much of it remains when the discovery labels are shuffled among earlier wells. Drilling density could account for much of the signal, and base-rate drift for part of it, but these tests do not prove either. The intervals are wide and could hide a modest discovery-specific effect.

| Period | Outcome | Baseline Brier | Distance rule Brier | Improvement | Year-block 95% CI | Cell-block 95% CI |
|---|---|---:|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 0.2494 | 0.2447 | +0.0047 | -0.0023 to +0.0110 | -0.0016 to +0.0104 |
| Development 2013-2022 | Oil-bearing | 0.2022 | 0.1930 | +0.0092 | +0.0025 to +0.0164 | +0.0021 to +0.0163 |
| Holdout 2023-2025 | All discoveries | 0.2626 | 0.2511 | +0.0115 | -0.0062 to +0.0226 | -0.0046 to +0.0237 |
| Holdout 2023-2025 | Oil-bearing | 0.2310 | 0.2164 | +0.0146 | -0.0005 to +0.0214 | -0.0032 to +0.0288 |

Lower Brier is better, and a positive improvement favours the distance rule. The baseline is the past success rate of planned initial wildcats. The distance rule uses the past rate of wells in the same group, within 10 km of an earlier discovery or not. Both use only wells completed more than 365 days before each new well was entered. Development has 305 wells and the holdout has 74.

The development oil-bearing interval clears zero, but its year blocks are only 10 years. Percentile bootstraps with so few blocks tend to be too narrow.

**Base-rate drift.** Recent wells succeeded more often than the past rate, so the baseline forecast too low. The distance rule forecasts higher on average, which earns a better score by itself.

| Period | Outcome | Observed rate | Baseline mean forecast | Distance rule mean forecast | Share of improvement from the higher mean |
|---|---|---:|---:|---:|---:|
| Development 2013-2022 | All discoveries | 44.3% | 39.0% | 41.2% | 39% |
| Development 2013-2022 | Oil-bearing | 27.9% | 24.4% | 27.4% | 13% |
| Holdout 2023-2025 | All discoveries | 51.4% | 40.1% | 42.9% | 48% |
| Holdout 2023-2025 | Oil-bearing | 33.8% | 25.4% | 29.2% | 34% |

For all discoveries in the holdout, the distance rule (0.2511) scored slightly worse than always forecasting 50% (0.2500).

**Other thresholds.** 10 km was fixed in advance. For oil-bearing discoveries in the holdout, the year-block interval is above zero at 5, 12, 20 and 40 km. That does not rescue the primary test. The intervals rest on three years, nothing is adjusted for multiple comparisons, the far groups beyond 10 km have only 3 to 14 wells, and the cell-block interval is above zero only at 12 km. The project first looked at 12 km after the holdout had been scored at 10 km. See section 5a of the report.

**Controls, oil-bearing discoveries**

| Check | Development | Holdout |
|---|---:|---:|
| Improvement, distance to a discovery | +0.0092 | +0.0146 |
| Improvement, distance to any non-discovery wellbore | +0.0082 | +0.0223 |
| Improvement, distance to a dry or shows-only initial wildcat | +0.0049 | +0.0152 |
| Improvement kept after shuffling labels, all earlier wellbores | 93% | 108% |
| Permutation p-value, all earlier wellbores | 0.387 | 0.599 |
| Improvement kept after shuffling labels, initial wildcats only | 90% | 83% |
| Permutation p-value, initial wildcats only | 0.340 | 0.316 |

None of the differences between the discovery rule and these placebos has an interval that excludes zero.

**Why there are two shuffles.** Appraisal wells and sidetracks follow discoveries, so well locations and density partly encode past success. Shuffling labels among all earlier wellbores moves some of them onto those wells, which can make density look better than it is. The wildcats-only shuffle avoids that. For all discoveries it kept 76% of the improvement in development and 57% in the holdout, against 82% and 77% with all wellbores.

The wildcats-only percentages use a slightly different denominator, because the real rule is also rescored with initial wildcats as the only earlier wells. For oil-bearing discoveries that improvement is +0.0094 in development and +0.0144 in the holdout, not the +0.0092 and +0.0146 in the table. For all discoveries it is +0.0051 and +0.0114.

**Read this before citing the holdout.** An earlier stage of this project had already scored the same 74 wells with the same rule, and its primary test failed. This run reproduces that result and adds the controls. It is not a fresh confirmation.

**The development result was not independent either.** The 10 km rule and the oil-bearing outcome came from an earlier pilot on the same 305 development wells. The development intervals do not account for that choice.

**Review.** The blind adversarial review of this study was performed by an AI model. It was not human peer review.

Full tables, sensitivity checks and limitations are in [REPORT.md](REPORT.md).

## Reproduce

Needs Python 3.9+ and NumPy.

```
python3 fetch_data.py && python3 analyze.py
```

`fetch_data.py` verifies the included snapshot against its SHA-256. If the CSV is missing it downloads the current table and warns if SODIR has changed any value used here. `--refresh` forces a new download. `analyze.py` writes `results.json`.

Optional checks with separate code:

```
python3 verify.py
uv run --no-project --with pandas,scikit-learn python verify_models.py
```

## Limits

- The wide intervals could hide a modest discovery-specific effect. Not finding one here does not show that there is none.
- Discovery labels come from the December 2026 table and may have been revised since each well was drilled.
- Success frequency is not volume, commercial value or profit.
- Exploring near existing fields is an established industry strategy. These wells were chosen by operators, so the result says nothing about untested areas.

## Data

Norwegian Offshore Directorate (SODIR) [FactPages](https://factpages.sodir.no/en/wellbore/tableview/exploration/all), exploration wellbore table, retrieved 2026-12-27T22:04:36Z, 2,205 rows. Used under the [Norwegian Licence for Open Government Data](https://data.norge.no/nlod/en).

SHA-256: `80b17c8e81223d41126c4fd8581664a69546e06bcdb4156fdef75c27da0d1af3`

## License

- **Code and text of this study:** [Creative Commons Attribution 4.0 International (CC-BY-4.0)](https://creativecommons.org/licenses/by/4.0/). Credit Ricardo Pinho.
- **SODIR data** in `data/`: not covered by CC-BY-4.0. It stays under the [Norwegian Licence for Open Government Data (NLOD)](https://data.norge.no/nlod/en). Credit the Norwegian Offshore Directorate.
