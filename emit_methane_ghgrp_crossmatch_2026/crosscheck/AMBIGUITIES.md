# Ambiguities hit by the independent implementation (crosscheck/match_independent.py)

Each item: what FREEZE.md leaves open, and the choice made here (literal reading where possible).

1. **Sheet name.** FREEZE says sheet "Direct Point Emitters" only. In the 2010-2017 files that
   sheet is called "Direct Emitters" (renamed from RY2018 on). Choice: use "Direct Emitters" for
   2010-2017 as the same table; without it there would be no 2010-2017 sites at all.
2. **Facility that moved (RY-listed id, other-year coordinate within R, RY coordinate outside R).**
   Tier A's second clause needs a site "not reporting in RY" (Matching section: in GHGRP in some
   year but *not in the RY list*), so it is not A. Tier U needs "no GHGRP point site (any year)
   within R", so literally it is not U either. Neither tier fits. Choice: U, since site identity is
   taken by Facility Id and that facility's RY location is outside R. Occurs for 4 plumes at
   R = 1 km, 4 at R = 2 km, 5 at R = 3 km (counted in the script output). This is the most likely
   source of disagreement with the primary implementation.
3. **"Not reporting in RY" for stale plumes (Y >= 2024).** Applied literally with RY = 2023: a
   site in 2010-2022 but absent from RY2023 within R gives tier A for stale plumes too.
4. **B threshold.** "ratio_lo >= 8760/720 = 12.17". Used the exact 8760/720 = 12.1667, not the
   rounded 12.17. C is 1 < ratio_lo < 8760/720.
5. **Ratio when r_sum = 0.** Undefined; tier A takes precedence and ratio_lo is left blank.
6. **Ratio with Q_lo = 0 and r > 0.** ratio_lo = 0, so tier D.
7. **CH4 blank.** Treated as 0 in r_sum (FREEZE: "CH4 blank or 0"). A facility with blank CH4 still
   counts in n_fac.
8. **Q > 0 vs rate N/A.** Plumes with non-numeric rate, or numeric Q <= 0, get tier "NA" (none
   with Q <= 0 exist in this catalogue). For NA plumes n_fac/r_sum are still computed; Q-derived
   columns are blank.
9. **sigma_rep missing while Q numeric.** Would be taken as 0 (did not occur: all 344 numeric Q
   have numeric uncertainty).
10. **Distance boundary.** "within R" taken as distance <= R.
11. **Point-in-polygon.** Even-odd ray casting over all rings (outer and holes) of each polygon of
    the USA MultiPolygon; a point counts as US if it is inside any polygon. Points exactly on an edge
    are not specially handled.
12. **Facility rows without coordinates** would be dropped (none found). Facility Ids are unique
    within each year's sheet, so no within-year de-duplication rule was needed.
13. **Output columns.** The requested column list has no radius column although there is one row per
    (plume_id, R); an `R_km` column was added after plume_id.
