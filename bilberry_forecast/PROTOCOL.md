# Analysis protocol, written before any model was scored in this run

The problem, metric, test and bar were frozen on 2026-12-19 in our pre-registered protocol specification (an internal record, not a public registry).
The choices below were written on 2026-12-27, after the SLU yields and the SMHI station coverage had been looked at, but before any forecast in this run was scored.
An earlier exploratory pilot in the same project had already noted that a frost feature made the forecast worse, so this is not a blind confirmatory study.

- Targets: berries per m2 and total production (1000 tonnes), bilberry only, 4 regions, 2016 to 2025.
- Bar: trailing regional median (median of all earlier years for that region).
- Success: year-block bootstrap 95% CI of MAE(model) minus MAE(bar) lies entirely below zero in walk-forward. LOYO is supporting evidence only.
- Stations: 3 per region, chosen for geographic spread and complete April, May, October and November coverage in 2016 to 2025. No yield value was used in the choice. Östersund-Frösön has no daily precipitation after 2002, so Norderön, about 7 km away, supplies precipitation there.
- Station values become one regional value by a plain mean over the 3 stations.
- Features, all complete by May 31: days in May with Tmin < 0 C; lowest Tmin in May; April to May sum of max(Tmean - 5, 0); April to May precipitation sum.
- Model form: prediction = m_r * (1 + b'z), floored at 0. m_r is the training median for the region, z is the weather value centred on its regional training mean and divided by its pooled training SD. b is fitted across regions on the training relative residuals (y - m_r) / m_r. With b = 0 the model is exactly the baseline.
- Single-feature models: least squares b.
- Ridge: all 4 features, penalty lambda from {0.1, 1, 10, 100, 1000}, chosen by inner leave-one-year-out MAE inside the training years, with medians, centring and scaling refitted in each inner fold.
- Walk-forward: at least 4 earlier years, so 2020 to 2025 are scored (24 region-years). LOYO: 10 years (40 region-years).
- Persistence: the published value of the year before.
- Bootstrap: 2,000 resamples of whole years, percentile interval, seed 20261227.
- Permutation placebo: 1,000 permutations of weather years, drawn separately in each region, refitting everything. A second version uses one shared permutation for all regions, which keeps the between-region weather correlation.
- Autumn placebo: mean October to November temperature of the harvest year itself, same single-feature form.
- Influence: drop each scored year from the comparison, and separately remove each year from the whole dataset and refit.
- Sensitivity: one anchor station per region (Luleå, Östersund-Frösön, Mora, Växjö) in place of three.

Added the same day, still before any scoring, after reading Miina et al. 2021 (doi 10.14214/sf.10573):

- The Swedish inventory counted flowers and unripe berries as well as ripe ones through 2017, and only ripe berries since 2018. In 2017 it used only half of the permanent plots. So a LOYO rerun on 2018 to 2025 alone is included as a sensitivity check.

Wording edit on 2026-12-27, after scoring: internal project terms and an internal checksum in the opening lines were replaced with plain language. No analysis choice was changed.
