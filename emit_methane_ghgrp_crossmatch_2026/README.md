# Which EMIT methane plumes sit on US facilities that report little or no methane to EPA?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25244657.svg)](https://doi.org/10.5281/zenodo.25244657)

The question: NASA's EMIT imaging spectrometer on the ISS has published methane plumes with emission rates
(EMITL2BCH4PLM v002). Which of those plumes over the US sit within 2 km of a facility whose own report to EPA's
Greenhouse Gas Reporting Program (GHGRP) shows no methane, or much less than the plume, for that year?

We matched every quantified US plume to GHGRP point facilities (reporting years 2010–2023, the latest public).
`FREEZE.md` fixed the radius, the attribution rule, the thresholds and the controls before any plume was compared
with any facility. Deviations are listed in `FREEZE_AMENDMENTS.md`; A3, A5 and A6 came after the results and are
labelled post hoc.

This release has counts only. It names no facility or operator.

## What we found

**39 of 305 quantified US plumes (Aug 2022–Aug 2026) sit within 2 km of a GHGRP point site that either reported less
than 30 days' worth of methane at the plume's lower-bound rate (31 plumes) or was absent from the comparison-year
GHGRP list (8 plumes).**

| | plumes | A: absent / zero | B: < 30 days' worth | C | D | U: no GHGRP site | no rate |
|---|---|---|---|---|---|---|---|
| same-year report (2022–23) | 162 | 1 | 5 | 2 | 0 | 57 | 97 |
| 2024–26 plumes vs the 2023 report | 398 | 7 | 26 | 12 | 8 | 187 | 158 |

- None of the 39 is a facility that filed a report showing zero methane. 5 of the 8 absent sites last reported in
  2015; from 2016 EPA moved gathering and boosting to basin-level reports, so they most likely report inside a basin
  total now.
- Only 6 of the 39 have a report from the same year. The other 33 are compared with the 2023 report, because GHGRP
  data after 2023 aren't public.
- Chance alignment alone gives about 7.5 of the 39 (plumes moved 20–60 km at random), and 9 to 15 at shorter
  distances.
- The strictest subset: a same-year report from an oil and gas facility that reports leaked and vented methane under
  Subpart W, and a plume rate more than 30 days' worth at its lower bound. That is 5 plumes in 4 overpasses, and 3
  plumes at 2 gas processing plants at 1 km.
- 107 of the 255 US plumes without a rate (42%) sit within 2 km of a GHGRP facility, against 17% of the plumes with a
  rate. Plumes on facilities are more often unquantified, so they can't be tested here.

![Real plume positions vs chance alignment](results/fig_hits_vs_chance.png)

## What this is and isn't

- A plume on a facility is a candidate for follow-up. It is not evidence that anyone misreported. A plume is a
  snapshot of about a second; the source may be a nearby well or line reported at basin level; GHGRP numbers are
  mostly calculated, not measured; power and chemical plants don't report leaked gas at all; and facilities may stop
  reporting legally below the threshold or after closing.
- Misattribution to a nearby GHGRP point is not measured by any control.
- The injection control failed its frozen bar (85% recovered at 40x against 95%). At isolated facilities it recovers
  99.4%; the misses are at clustered sites, where the frozen rule adds every neighbour's methane. We went ahead anyway
  (amendment A5). The facility-shuffle control was badly designed and its pass rule is void (A3).
- There is no real-data positive control. The published case we froze (the Miramar landfill, Menoud et al. 2025) has
  only one plume in the public catalogue, with no rate.
- Mexico and Canada plumes (95) match nothing, as they should, and a second matcher written only from `FREEZE.md`
  agrees on all 1,680 plume and radius pairs.
- It is not peer-reviewed. A blind AI referee (Claude, clean room) checked it in two rounds: FAIL on the headline
  wording, then PASS with no fatal issues. Its reports, with candidate plume IDs withheld, and our responses are in
  `referee/`.

Details, all numbers and the controls are in `REPORT.md`.

## Reproduce

Python 3 with numpy, scipy, pandas, openpyxl and pytest. `./fetch_data.sh` downloads the EPA GHGRP summary
spreadsheets and the Natural Earth country outlines (both sha256 checked). The EMIT plume metadata are in `data/raw/emit/meta/`; `src/fetch_emit.py` refetches
them with an Earthdata token. Then `PY=python3 ./run_all.sh` runs the tests, the controls, the match and the
independent crosscheck. The run writes a facility-level table to `results/held/`, which is not part of this release.

## Files

`FREEZE.md`, `FREEZE_AMENDMENTS.md`, `REPORT.md`, `PRIOR_ART.md`, `src/` (matcher, controls, post hoc diagnostics),
`tests/`, `crosscheck/` (the independent matcher), `results/` (counts and controls), `data/` (EMIT plume metadata), `referee/`.

## Credits

AI agents (Claude) did the analysis; I directed it. Data: NASA EMIT L2B methane plume complexes v002
(doi:10.5067/EMIT/EMITL2BCH4PLM.002, LP DAAC), US EPA GHGRP, Natural Earth. Prior work: Thorpe et al. 2023;
Cusworth et al. 2022, 2024, 2026; Duren et al. 2019; Nesser et al. 2024; Menoud et al. 2025.
