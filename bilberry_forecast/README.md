# Can spring weather predict Sweden's wild bilberry yield?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25699722.svg)](https://doi.org/10.5281/zenodo.25699722)


**Not in this test.** No spring weather model reliably beat the median of each region's earlier years on official data for 2016 to 2025. This is a null result.

| Target | Walk-forward MAE of the bar | Best weather model | Its MAE | Difference | 95% CI |
|---|---:|---|---:|---:|---:|
| Density (berries/m2) | 3.83 | Median + April to May GDD > 5 C | 3.97 | +0.13 | [-0.06, +0.45] |
| Production (1000 tonnes) | 58.6 | Median + ridge, all 4 features | 57.1 | -1.5 | [-5.3, +0.7] |

MAE is the mean absolute error on 24 region-years: 4 regions, 2020 to 2025, each forecast from earlier years only. A negative difference is better than the bar, but the interval has to be entirely below zero to count. The table shows the best of 5 weather models for each target.

- The bar is the trailing regional median. The models add May frost days, May minimum temperature, April to May warmth, April to May rain, or all four with ridge regression.
- The trailing regional mean, with no weather in it, was not in the protocol. In walk-forward it had a lower MAE than all five median-anchored weather models on both targets: 3.30 on density and 54.9 on production. Against the median, its interval is below zero on density (-0.53, [-0.79, -0.28], better in 6/6 years) but not on production (-3.7, [-8.7, +2.7]).
- That order does not hold in leave-one-year-out (LOYO) tests. There the mean was worse than the median on both targets. Ridge had a lower MAE than the mean on density (3.69 against 3.83), and so did ridge, rain and frost days on production (51.1, 52.4 and 52.3 against 54.2). This run did not test weather added to a mean anchor.
- The plan was prespecified (internal, not publicly registered) in two steps: the problem, metric, test and bar on 2026-12-19, and the detailed choices in `PROTOCOL.md` on 2026-12-27, before any model in this run was scored. This was not a blind test. An earlier exploratory pilot had already seen the yields, noted that May frost made the density forecast worse, and scored the trailing mean on density.
- LOYO tests on 40 region-years also found no weather model that beat the median.
- There are only 10 seasons, and 4 large regions. A small effect, or frost damage at one site, could easily be missed.
- The production results depend a lot on one year, 2018. The details are in [REPORT.md](REPORT.md).

## Run it

```
pip install numpy
python3 fetch_data.py && python3 analyze.py && python3 verify.py
```

`fetch_data.py` checks the files in `data/` against their SHA-256 checksums, and downloads them if they are missing. `python3 fetch_data.py --refresh` downloads everything again. The analysis and the checks take a few seconds each and need Python 3.10 or later.

`verify.py` rebuilds the weather features and MAE differences from the raw files with separate code, and checks the main intervals and the single-feature p values. It also tests for leakage: replacing the target year's yield and all later data leaves the forecasts unchanged. The target year's April to May weather is kept, because it is a model input.

## Files

- `REPORT.md`: full report, with regional tables, controls and limitations
- `PROTOCOL.md`: the detailed choices, prespecified (internal, not publicly registered) on 2026-12-27, before scoring but after the yields had been seen
- `results.json`: every number, with data URLs, retrieval times and checksums
- `fetch_data.py`: downloads and checks the data
- `analyze.py`: the analysis, writes `results.json`
- `verify.py`: the separate checks described above
- `data/`: raw files from SLU and SMHI (the CSVs are gzipped)

## Data and licenses

- Code and report: CC-BY-4.0, https://creativecommons.org/licenses/by/4.0/
- Weather: SMHI Open Data, corrected daily archive, https://opendata.smhi.se. CC-BY-4.0, credit SMHI and say if you changed the data. Terms: https://www.smhi.se/data/om-smhis-data/villkor-for-anvandning
- Yield: SLU Riksskogstaxeringen (Swedish National Forest Inventory), table 2.6, https://skogsstatistik.slu.se. These are Swedish official forestry statistics (Sveriges officiella statistik). SLU says the inventory's data are free to use, and we found no named license. Credit SLU Riksskogstaxeringen as the source.

The CSVs in `data/` are unchanged apart from compression. The regional weather features, forecasts and errors are our own processing, not official statistics.

## Disclosure

Unrefereed open-science study directed by Ricardo Pinho (ORCID 0009-0006-2744-2599) and executed with AI research agents. Not a peer-reviewed journal article.
