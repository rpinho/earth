# FREEZE amendments (all made before the first complete real run; none changes a threshold)

A1 (2026-12-15, pre-result, clarification). The GHGRP summary files name the point-source sheet
"Direct Emitters" for RY2010-2017 and "Direct Point Emitters" from RY2018; same columns, same table.
Both are read. Found when the first run crashed.

A2 (2026-12-15, pre-result, bug fix found by the independent crosscheck). "Site not reporting in RY"
means a facility ID within R that is absent from the RY list. A facility that is in the RY list but
whose older coordinates fall within R (it moved or was re-geocoded) is not such a site; if no RY
facility is within R the plume is U. The first implementation counted any older coordinate; regression
test tests/test_core.py::test_moved_facility_is_not_a_nonreporting_site.
The crosscheck's other readings (crosscheck/AMBIGUITIES.md) match the primary implementation.

A3 (2026-12-15, POST-HOC; note after R2: the N2 "pass rule" in run_all.py was coded, not frozen — FREEZE specified only the output, after the first full run; no threshold changed, labelled post-hoc everywhere).
(i) src/diagnostics.py splits P2 by isolated vs co-located facilities, explaining the P2 failure.
(ii) src/candidates.py adds two interpretive labels: "scope" (does a matched facility report a subpart
covering fugitive or vented CH4: W-*, HH, TT, FF, II) and "last_ry_2015" (the RY2016 move of
gathering & boosting to basin-level reporting). These labels do not change any tier.
(iii) N2 was mis-designed (a within-state coordinate permutation keeps the set of locations, so the match
rate cannot change). Its pass criterion is void. The hit-count comparison under label shuffle is reported.

A4 (after referee R1, m9; no effect on any result). The FREEZE exclusion of basin- or system-level
segments is now enforced in code (emitghg.BASIN_RE drops point-sheet rows with W-ONSH, W-GB, W-LDC or
W-TRANS subparts: 12 W-ONSH rows RY2011–2022, 12 W-LDC rows RY2011–2013). None was within 3 km of a real plume: tier counts and
all match tables are byte-identical to the pre-A4 run. The null controls move slightly, because displaced
plumes could land near those rows: N1 chance hits 7.47 -> 7.46, N2 null mean 50.0 -> 49.7. FREEZE's statement that these segments carry
"one representative point" is softened to: their GHGRP coordinate is a reported address for an operator ×
basin (or system) report, not a site location. Whether it is a centroid, an office or a field site is not
verified here.

A5 (after referee R1, M4; POST-HOC decision, disclosed). FREEZE said controls "must pass before any real
candidate is reported". As frozen, P2 failed (85% < 95% tier B at 40×; 40% < 95% tier A at zero-CH4
facilities), N2's criterion was void (A3), and P1 was uninformative. We report the candidate COUNTS anyway,
for these reasons: (i) the P2 failure is fully explained by the frozen joint-attribution rule at co-located
facilities, which can only remove hits (isolated facilities: 99.4% and 98.9%); (ii) N1 and N3 passed.
The consequences are stated next to the results: the pipeline has no real-data positive control, and its
false-hit rate from misattribution (a non-GHGRP source within 2 km of a GHGRP point) is not measured by any
control. The named candidate table stays held.

A6 (after referee R1; POST-HOC reporting only, no tier changes). src/posthoc_r1.py adds: sector counts per
facility group, NA-rate plume categories, robustness flags (R = 1 km, geom_ok, independent overpasses) and the
F1 breakdown of hit kinds. The referee's displacement-scale (N1) and sector-stratified label-shuffle (N2)
sensitivity scripts are run as given (referee/R1_scripts/); their outputs are results/r1_*.txt.
Tier A's "site not reporting in RY" also counts, for same-year plumes, sites that appear only in later
years (m11). No current hit is of that kind: the one same-year tier-A hit's site last reported in RY2015
(site_note in the held plume table).
