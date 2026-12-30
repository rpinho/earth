# FREEZE — EMIT methane plumes vs GHGRP facility reports (lane emit_methane_1215)

Frozen 2026-12-15 ~13:50 UTC, before any plume was matched to any facility. Written after
PRIOR_ART.md. Seen before freezing: the GeoJSON field names of one plume (granule 000524),
the GHGRP spreadsheet column names, the GHGRP rows for "Miramar" (to pin the positive
control), and the published Miramar numbers (Menoud et al., EGU25-16833). No plume
location was compared with any facility location. Any later change goes in
FREEZE_AMENDMENTS.md, labelled post-hoc.

## Question
Which methane plumes seen by NASA EMIT (EMITL2BCH4PLM v002) sit on US GHGRP point
facilities whose own GHGRP report for that year shows little or no methane?
A match is a **candidate for follow-up**, never evidence of misreporting. Default
explanations: intermittent events (a snapshot is not an annual mean), attribution error
(a nearby non-reporting source, a basin-level Subpart W source), calculated rather than
measured inventory methods, and reporting thresholds.

## Data (frozen versions)
- EMIT: all EMITL2BCH4PLM v002 granules whose CMR footprint intersects lon −130..−60,
  lat 14..56; listing taken 2026-12-15 (663 granules), metadata JSON per granule in
  data/raw/emit/meta/. Per plume: Plume ID, UTC time, lat/lon of max concentration,
  emission rate Q (kg/h) and its stated uncertainty σ_rep, max ppm·m, polygon.
- GHGRP: EPA "2023 data summary spreadsheets" zip (sha256 895349c8…f8345), reporting
  years 2010–2023, sheet "Direct Point Emitters" only. RY2024+ is not public as of the
  freeze (Envirofacts returns 0 rows for 2024 and 2025). CH4 converted from t CO2e with
  GWP 25 (AR4, used through RY2024).
- Country test: Natural Earth 50 m admin-0 (sha256 3e458fc0…fdeb).

## Excluded from point matching (declared)
Subpart W onshore production, gathering & boosting, transmission pipelines and LDCs:
their GHGRP "facility" is an operator × basin (or system) with one representative point.
Plumes that sit on oil and gas fields therefore usually match no point facility; they are
counted as "unmatched", never as candidates.

## Plume set
- Analysis set = plumes whose max-concentration point lies in the United States (Natural
  Earth) and that have a numeric rate Q > 0. Plumes with rate N/A are listed separately
  (matched, with max ppm·m only) and are never candidates.
- Plume year Y = year of "UTC Time Observed".
- Rate uncertainty: σ_tot = sqrt(σ_rep² + (0.5·Q)²) (σ_rep is a stated lower bound;
  inter-team COV 30–50%, Eldering et al. 2026). Q_lo = max(Q − σ_tot, 0),
  Q_hi = Q + σ_tot.

## Matching (attribution rule)
- Distance = haversine between the plume's max-concentration point and the GHGRP
  facility coordinate. Primary radius R = 2.0 km; sensitivity R = 1 km and 3 km.
- No wind-direction rule (the product carries wind speed only). Recorded flag
  `poly_km` = distance from the facility to the plume polygon; `geom_ok` = poly_km ≤ 1 km.
- Report year used: RY = Y if Y ≤ 2023 ("same-year"); RY = 2023 if Y ≥ 2024 ("stale",
  secondary). The facility list is the RY list.
- All RY point facilities within R are attributed jointly (ambiguity is not resolved by
  picking the nearest): r_sum = Σ reported CH4 (t/yr) of every facility within R,
  converted to an average rate r = r_sum·1000/8760 kg/h. n_fac recorded.
- A plume within R of a facility that is in GHGRP in some year 2010–2023 but not in the RY
  list is "on a site not reporting in RY".

## Tiers (what counts as a hit)
- **A (no reported CH4):** ≥1 RY facility within R and r_sum = 0 (CH4 blank or 0); or no RY
  facility within R but a GHGRP site (other years) within R ("not reporting in RY").
- **B (low reported):** ratio_lo = Q_lo / r ≥ 8760/720 = 12.17, i.e. the facilities'
  reported annual CH4 is less than 30 days of emission at the plume's lower-bound rate.
- **C (above reported average):** 1 < ratio_lo < 12.17. Expected for intermittent
  sources; not a candidate.
- **D (consistent):** ratio_lo ≤ 1.
- **U (unmatched):** no GHGRP point site (any year) within R.
- **Hit = tier A or B.** Primary headline = same-year hits (Y ≤ 2023) at R = 2 km.
  Stale-year hits (Y ≥ 2024 vs RY2023) are reported as a secondary table.
- Facility-level candidate table: one row per facility group with ≥1 hit, listing every
  matched plume (dates, Q ± σ_tot, ratio range, distance, n_fac, geom_ok, repeat count).

## Controls (must pass before any real candidate is reported)
- **P1 positive (published):** Menoud et al. 2025 (EGU25-16833) attribute four EMIT plumes
  (Aug 2023–Aug 2024; 1.69, 2.74, 4.79, 38.7 t/h) to the Miramar landfill, San Diego, with
  reported 2023 emissions 0.526–1.56 t/h. Pass if (a) every EMIT plume in the catalogue
  observed 2023-08-01..2024-08-31 whose max point is within 2 km of the Miramar landfill
  coordinate is attributed to GHGRP ids 1005061 and/or 1007558; (b) at least one such plume
  exists; (c) if a plume with Q ≥ 20 t/h is among them it is tier B. If the L2B catalogue
  has no quantified plume there, P1 is declared uninformative, not passed.
- **P2 injection:** 1,000 synthetic plumes at random RY2023 point facilities with reported
  CH4 > 0, positioned with 300 m Gaussian jitter. Q = 40·r → must be tier B in ≥ 95%;
  Q = 1·r → tier B in ≤ 5%. Synthetic plumes at facilities with CH4 = 0 → tier A ≥ 95%.
- **N1 displaced plumes ("shuffled locations"):** each real US plume moved 20–60 km in a
  uniform random bearing (kept only if still in the US), 1,000 realizations. Gives the
  chance-match rate and the expected number of chance hits. Real match rate must exceed
  the null 95th percentile; null mean hits / real hits is reported as the
  chance-coincidence fraction among candidates.
- **N2 facility shuffle:** facility coordinates permuted among RY facilities within the
  same state (CH4 values stay with the facility ids), 1,000 realizations: chance rate of
  tier A/B given the real plume positions.
- **N3 non-reporting land:** plumes whose max point is in Mexico or Canada. GHGRP does not
  cover them, so the expected match count is the number lying within R of a US facility
  across the border (computed); anything beyond that is a bug.

## Tests
pytest for haversine, joint attribution, unit conversion, tiers and year rule, and
for P2/N1/N3 behaviour on synthetic data. An independent second implementation of the
match (different code path) must give identical tiers on the real data.

## Referee and release
Blind clean-room referee (clean-room -- claude -p) on the repo before any claim.
Results that name companies or facilities are HELD until Ricardo approves release.
