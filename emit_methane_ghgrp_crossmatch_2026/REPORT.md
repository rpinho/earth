# EMIT methane plumes vs what US facilities report to EPA (GHGRP)

Lane emit_methane_1215, 2026-12-15 (revised after referee R1). Frozen design: FREEZE.md; amendments
A1–A6 in FREEZE_AMENDMENTS.md (A3, A5 and A6 are post-hoc and labelled). This report gives counts only.
The facility-level candidate table names facilities and operators. It lives in results/held/ (git-ignored)
and is HELD until the owner approves release.

## Headline
Of 305 quantified EMIT methane plumes over the US (Aug 2022–Aug 2026), 39 sit within 2 km of a GHGRP point
site that either reported less than 30 days' worth of methane at the plume's lower-bound rate (31 plumes) or
was absent from the comparison-year GHGRP list (8 plumes; none of the 39 is a facility that filed a report
showing zero methane). Of those 8, 5 are sites last listed in RY2015 that most likely now report inside
basin-level totals; the other 3 have not been checked for closure or a legal exit below the reporting
threshold. Only 6 of the 39 have a same-year report (2022–23): 5 plumes at facilities reporting
less than 30 days' worth, and 1 at a site absent from that year's list. The other 33 are 2024–26 plumes
compared with the 2023 report, because GHGRP data after 2023 aren't public. Chance alignment alone would
give 7.5 of the 39 at the frozen null scale, and 9–15 at shorter displacement scales (see Controls).
Misattribution to a nearby GHGRP point is not measured, the injection control failed as frozen (we proceed
under post-hoc amendment A5), and there is no real-data positive control.
The strictest subset: tier B at a facility that reports Subpart W fugitive or vented CH4 in the same year.
That is 5 plumes in 4 overpasses, and only 3 plumes at 2 gas-processing facilities (2 overpasses) at R = 1 km.
The N1 null expects 1.4–2.6 same-year hits of any kind.

## Data
- EMIT L2B methane plume complexes v002 (LP DAAC, doi:10.5067/EMIT/EMITL2BCH4PLM.002): 663 plumes in the
  lon −130..−60, lat 14..56 box. 560 have their max-concentration point in the US, and 305 of those have a
  numeric emission rate. The other 255 are "NA" (complexes, area sources, weak wind).
- EPA GHGRP summary spreadsheets, RY2010–2023 (the latest public; RY2024+ was not published as of 2026-12-15),
  point-source sheet only. Basin- and system-level Subpart W segments (onshore production, gathering &
  boosting, pipelines, LDCs) can't be point-matched and are excluded (A4).

## Method (frozen)
Each plume's max-concentration point is compared with the GHGRP facility coordinates, at radius R = 2 km
(1 and 3 km as sensitivity checks). All report-year facilities within R are attributed jointly, with their
CH4 summed. Rate uncertainty σ = sqrt(σ_stated² + (0.5 Q)²), i.e. at least ±50%, and Q_lo = Q − σ.
Tiers:
- A: a facility within R reports zero CH4, or a GHGRP site within R is not in that year's list.
- B: reported annual CH4 < 30 days at Q_lo (ratio ≥ 12.17).
- C: above the reported average but below B.
- D: consistent.
- U: no GHGRP point site within R.

Plumes from 2024–26 are compared with RY2023 ("stale", secondary).

## Results (R = 2 km)
| | plumes | A | B | C | D | U | NA rate |
|---|---|---|---|---|---|---|---|
| same-year (2022–23) | 162 | 1 | 5 | 2 | 0 | 57 | 97 |
| stale (2024–26 vs RY2023) | 398 | 7 | 26 | 12 | 8 | 187 | 158 |

What the 39 hits are (results/posthoc_r1.json):
- Tier B (31: 5 same-year, 26 stale): sites whose report for the comparison year is below 30 days' worth at
  Q_lo. The smallest B ratio_lo is 13; the median is 144.
- Tier A (8: 1 same-year, 7 stale): all 8 are sites *absent* from the comparison-year list. No hit is a
  facility reporting zero CH4.

Of the 305 quantified plumes:
- 53 have a report-year GHGRP point facility within 2 km.
- 8 have only a site from other years within 2 km.
- 244 match nothing. Oil and gas wells report at basin level, which may explain many of these, but this
  analysis doesn't classify them.

Robustness:
- At R = 1 km the counts are 4 same-year and 28 stale. At R = 3 km they are 8 and 37.
- 8 of the 39 hits are not A/B at R = 1 km.
- 3 of the 39 hits have the facility more than 1 km from the plume outline (geom_ok false).
- The 6 same-year hits are 5 independent overpasses. At R = 1 km they shrink to 4 plumes at 3 facilities
  (3 overpasses).
- 3 facility groups have plumes on 2 dates; the rest are single snapshots.

Hits by facility type (35 facility groups; post-hoc labels):
- **24** are Subpart W oil and gas sites (gas processing plants and transmission compressor stations). 22 of
  them report fugitive and vented methane in the comparison year. The other 2 are processing sites absent from
  the RY2023 list. 4 of the 5 same-year groups are here.
- **1** is a subpart FF (coal mine methane) site absent from the comparison-year list. Its reported CH4 fell
  steeply before it left, a pattern consistent with closure or a drop below the threshold. Its self-reported
  NAICS is a surface-mining code.
- **10** have point-sheet reports covering only combustion or process CH4. Of these:
  - 5 are oil and gas sites (RY2015 NAICS 211111/213112, per the R1 referee's check) that last reported in RY2015. From RY2016, EPA moved
    gathering & boosting to basin-level reports, so they most likely now report inside a basin total, where
    a leak *would* be covered but can't be matched to a point.
  - The other 5 (power, chemical and industrial plants) report no fugitive gas-handling CH4 at their point
    facility. So "low reported" there says little, and the plume may come from a neighbouring gas facility
    that isn't in GHGRP.

Unquantified plumes, a selection effect: 107 of the 255 NA-rate US plumes (29 same-year) lie within 2 km of a
report-year GHGRP facility: 107 of 255 (42%), against 53 of 305 (17%) for rated plumes. Another 7 lie near
non-RY sites only. Plumes sitting on facilities (complexes, landfills, multiple origins) are disproportionately
unquantified, so they can't be tiered and drop out of the 305-plume frame.

## Controls
- **N1 displaced plumes (passes as frozen):** plumes moved 20–60 km at random, 1,000 times. The chance match
  rate is 3.0% (95th percentile 4.7%), against 20% for the real plumes. Expected chance hits are 7.5 of 39,
  and 1.4 of the 6 same-year hits.
- **N1 displacement-scale sensitivity (referee R1 script, post-hoc):**

  | displacement | null hits | of the 6 same-year |
  |---|---|---|
  | 10–20 km | 9.1 | 1.5 |
  | 5–10 km | 11.6 | 2.3 |
  | 2.5–5 km | 15.0 | 2.6 |

  The chance fraction runs from 19% to 38% depending on scale. Shorter scales partly count real neighbouring
  facilities, so no band is "the right answer".
- **Not measured by any control:** misattribution, i.e. a real non-GHGRP source (a well pad, a gathering
  line, a non-reporting station) within 2 km of a GHGRP point. It is the main threat to every candidate.
- **N3 non-reporting land (passes):** 95 plumes in Mexico and Canada. None is within 18 km of a US facility,
  and none matched.
- **N2 facility shuffle (the pass rule coded for N2 was not in FREEZE and is void, A3):** shuffling coordinates among facilities in the same
  state keeps the set of locations, so the match rate can't change. Read as a label shuffle, it gives 49.7
  expected hits against 39 real. Stratifying the shuffle by sector as well (referee script, post-hoc) gives
  44.3 (5th percentile 40; P(null ≤ 39) = 0.05), so about half of that gap is sector composition: landfills and coal mines report large
  CH4. This control says nothing about whether GHGRP reports track emitters.
- **P2 injection (fails as frozen; we proceed per post-hoc amendment A5):**
  - At 40× the reported rate, 85% of injections are tier B, against a frozen bar of 95%.
  - At zero-reporting facilities, 40% are tier A.
  - At 1× the reported rate, 0% are tier B.
  - Post-hoc split by isolation: at isolated facilities (75% of the 2023 list), 99.4% are B and 98.9% are A.
    Most of the remaining misses come from co-located facilities, whose CH4 the joint rule adds in. Jitter
    also pulls in a neighbour 2–3 km away in about 1% of cases.

  P2 places plumes on the facility with Q set from that facility's own report. So it tests the arithmetic
  and the joint sum, not false positives. Joint attribution can only remove hits. The false hits that
  misattribution would create are not tested.
- **P1 published positive control (uninformative):**
  - Menoud et al. (EGU25-16833) report four EMIT plumes at the Miramar landfill (Aug 2023–Aug 2024),
    detected and quantified through UNEP IMEO's MARS.
  - The public L2B catalogue has one plume there (2024-08-25): it has no rate and lies 2.9 km from the GHGRP
    coordinate.
  - So **the pipeline has no real-data positive control**: it has not been shown to recover a published
    case of observed emissions far above the reported average in real EMIT data. This case also warns that R = 2 km can miss large landfills
    whose GHGRP point is off-centre.
- **Independent re-implementation:** a second matcher written from FREEZE.md alone (crosscheck/) gives
  identical tiers, facility counts and ratios on all 1,680 (plume, R) rows, and the fresh-clone rerun is
  byte-identical. Caveats:
  - The crosscheck found one bug in the primary code (A2), and the primary was then changed to agree with it.
  - It shares the data conventions (sheet, CH4 column, blank = 0, country polygons).
  - It covers the real-data tiers, not the controls.

## What this does and doesn't show
- A hit is a candidate for follow-up, not evidence of misreporting. Default explanations:
  - an intermittent event (an EMIT plume is a ~1 s snapshot; Cusworth et al. 2026 found only 18 of 500+
    Permian super-emitters persistent);
  - a neighbouring source reported at basin level, or not at all;
  - calculated rather than measured inventory methods;
  - reporting scope (combustion-only reporters);
  - reporting thresholds and the GHGRP off-ramp (a facility may stop reporting after several years below
    25,000 or 15,000 t CO2e, or when it ceases operation), closure, and late filing (the RY2023 sheet is a
    snapshot as of 2024-08-16);
  - the RY2016 move of gathering & boosting to basin reports.
- Chance alignment accounts for roughly a fifth to two-fifths of the hits, depending on the null's scale.
  Misattribution is not quantified.
- 33 of 39 hits are "stale": 2024–26 plumes compared with the 2023 report. For those, facility status in
  2024–26 (construction, closure, ownership, re-permitting) is unknown.
- The L2B catalogue lists detections only, never non-detections. So persistence and revisit frequency at a
  site can't be estimated, and "single snapshot" understates how little is known about duration.
- Selection on detection biases Q upward near the detection limit.
- The EMIT rate uncertainty stated in the product is a lower bound. We use at least ±50%.
- The L2B catalogue is curated and incomplete, and plumes without a rate (disproportionately those on
  facilities) can't be tiered.

## Prior art
See PRIOR_ART.md. No public, reproducible cross-match of EMIT L2B plumes to GHGRP facilities was found;
that search is limited by paywalls and grey literature. Closest work: Cusworth et al. 2024 (*Science*:
aircraft over landfills, measured ~1.4× GHGRP) and Nesser et al. 2024.

## Provenance note
FREEZE.md was committed before any matching. The code, the first run, amendments A1–A3 and this report then
landed in one commit, so git history alone can't show that A1/A2 were made before results. A1 was forced
by a crash, and A2 came from the crosscheck (its AMBIGUITIES.md item 2). After referee R1, the fixes landed
in one commit (17a5ac8) and the R2 prompt in the next. The R2 wording fixes are the commit after that.
