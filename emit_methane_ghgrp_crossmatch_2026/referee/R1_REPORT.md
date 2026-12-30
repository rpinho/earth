> Public copy. Plume IDs of candidate hits and site-specific GHGRP report histories are withheld
> (marked "withheld"); everything else is the referee's text as written. The code regenerates them from
> public data.

# Referee report, round 1 (blind, adversarial)

Repo state reviewed: commit d8bf9a0. Referee date 2026-12-15. No facility or company names appear below;
candidates are referred to by EMIT plume ID only.

## 0. Reproduction

- `./fetch_data.sh`: EPA zip downloaded, sha256 OK (895349c8…bf8345). The Natural Earth file sha256 matches
  FREEZE (3e458fc0…fdeb).
- No python with the required packages existed and `uv` was not installed, so the environment was built with
  `python3 -m venv .venv` + pip (numpy 2.0.2, scipy 1.13.1, pandas 2.3.3, openpyxl 3.1.5). Python 3.9.6.
- `PY=.venv/bin/python ./run_all.sh`: 19/19 tests pass, fast matcher = reference matcher, and the crosscheck
  passes ("1680 (plume, R) rows identical").
- `results/tier_counts.csv`, `results/controls.json`, `results/diagnostics_posthoc.json` and
  `results/plumes_all.csv` regenerated **byte-identical** to the committed versions.
- Every number in REPORT.md's tier table, R = 1/3 km sensitivity, N1, N2, N3, P2 and P1 bullets matches these
  files. The exceptions are listed below (M1, m1, m2).

Referee-side sensitivity code: `referee/R1_scripts/` (uses the authors' `src/` matcher unchanged).

## 1. Code vs FREEZE.md, line by line

| FREEZE item | Code | Verdict |
|---|---|---|
| Haversine, R = 2 km, sensitivity 1 and 3 km, "within" = ≤ R | `emitghg.haversine_km`, `match`; KD-tree chord with 1e-12 slack, checked equal | OK |
| Joint attribution: sum CH4 of all RY facilities within R; n_fac | `match`, `fastmatch.Index.tiers`; test_joint_attribution | OK |
| Year rule: Y = year of UTC time; RY = Y if ≤ 2023 else 2023 | `report_year`, `load_plumes` | OK |
| GWP 25 (AR4) | `GWP_CH4 = 25`. Every sheet header says "GWP's from IPCC's AR4" (checked RY2010, 2015, 2016, 2023) | OK |
| r = r_sum·1000/8760 kg/h | `co2e_to_kgph` | OK |
| σ_tot = sqrt(σ_rep² + (0.5Q)²); Q_lo = max(Q − σ_tot, 0) | `sigma_tot`, `load_plumes` | OK |
| Tier B: ratio_lo ≥ 8760/720; C: 1 < ratio_lo < 12.17; D ≤ 1 | `classify` (uses exact 12.1667) | OK |
| Tier A: r_sum = 0 (CH4 blank or 0), or no RY facility but a non-RY site within R | `classify` + amendment A2 | OK (A2 is a disclosed clarification) |
| Analysis set: max point in US (Natural Earth), Q > 0 | `country_of`, `has_rate` | OK |
| Exclude Subpart W onshore production, G&B, pipelines, LDC from point matching | Done only implicitly by reading the point sheet. The point sheet contains W-ONSH rows (12, RY2011–2022) and W-LDC rows (12, RY2011–2013). None enters any match at R = 1/2/3 km | MINOR (m9) |
| NA-rate plumes "listed separately (matched, with max ppm·m only)" | Matched inside held `match_R*.csv`. No separate list, and REPORT gives no count | MAJOR (M6) |
| Controls must pass before any candidate is reported | Not honoured (see M4) | MAJOR (M4) |
| Tests "for P2/N1/N3 behaviour on synthetic data" | No such tests exist | MINOR (m4) |
| Independent second implementation, identical tiers | Yes, identical on 1,680 rows | OK (with caveats, m7) |
| P1/P2/N1/N2/N3 as specified | Implemented as written (N2 as written is degenerate, disclosed in A3) | OK as code |

The Miramar coordinate hard-coded for P1 is within 0.09 km of both GHGRP records named in FREEZE (OK).
There are no plumes inside the claimed 2022-09-13 to 2023-01-06 data gap, which is consistent with PRIOR_ART.

## 2. Findings

### FATAL

**F1. The one-sentence headline misdescribes what the 39 hits are.**
REPORT: "39 (13%) sit within 2 km of a GHGRP point facility *whose report for that year shows no methane*, or
less than 30 days' worth at the plume's lower-bound rate."
From `results/held/candidates_plumes_R2.csv` and `results/diagnostics_posthoc.json`:
- **33 of 39** hits are 2024–2026 plumes compared with the **RY2023** report, not a report "for that year".
- **All 8 tier-A hits** have n_fac = 0 (`tierA_with_no_RY_facility = 8`). They are plumes near a site that is
  *absent* from the comparison-year GHGRP list. **No hit at all** is a facility whose report shows zero methane
  (tier-A hits with n_fac > 0: 0).
- So the sentence is literally true for **5 of 39** plumes (the same-year tier-B plumes).

The authors' own PRIOR_ART pitfall 2 says to keep "non-reporter" separate from "reports ~0 CH4", and the
headline merges them. A reader, journalist or the named facilities would take the sentence to mean that 39
plumes sit on facilities that filed same-year reports showing about zero methane. That is false. The
counts are reproducible. The fix is a rewrite with no re-analysis, for example: "39 of 305 sit within 2 km of
a GHGRP point site that either reported < 30 days' worth of methane at the plume's lower-bound rate (31) or
was absent from the comparison-year list (8). Only 6 of the 39 have a same-year report (2022–23); the other
33 are 2024–26 plumes compared with the 2023 report." Until the headline is corrected, it is wrong as stated.

### MAJOR

**M1. The sector breakdown matches no produced file.** REPORT says "26 groups are oil and gas facilities …
Subpart W" and "9 groups … combustion or process CH4 only". The held facility table gives **24** Subpart-W
groups (W-PROC/W-NGTC), **1** coal-mine group (subpart FF, tier A, plume [plume ID withheld]), and **10**
"combustion/process only" groups (24 + 1 + 10 = 35). The 26 seems to be D3's `hits_with_W = 26`, which is a
*plume* count, and 9 = 35 − 26. The coal-mine group is not mentioned at all, although it is one of the few hits
in a sector whose reporting does cover fugitive CH4.

**M2. The chance expectation is a lower bound that depends on the null's scale, and REPORT presents it as a
point estimate.** "About 7.5 of those 39 would be expected by chance alignment alone" uses the frozen 20–60 km
displacement. Oil and gas infrastructure (wells, gathering lines, tanks, non-GHGRP compressors) clusters around
processing plants and compressor stations at scales well under 20 km. Moving plumes 20–60 km away takes them
out of that local cluster and understates how often a plume from a non-GHGRP source lands within 2 km of a
GHGRP point. I reran the authors' N1 code path with other displacement bands (300 realizations each,
`referee/R1_scripts/n1_displacement_scale.py`):

| displacement | null match rate | null hits (of 39 real) | chance fraction | same-year null hits (of 6) |
|---|---|---|---|---|
| 2.5–5 km | 6.8% | 15.1 | 0.39 | 2.6 |
| 5–10 km | 5.0% | 11.5 | 0.29 | 2.3 |
| 10–20 km | 3.9% | 9.3 | 0.24 | 1.6 |
| 20–60 km (frozen) | 2.9% | 7.2 | 0.18 | 1.4 |

The finer bands partly count real neighbouring facilities too, so they are not "the right answer" either. But
"about a fifth" is the most favourable end of a range running from 18% to 39%. Neither null measures
**attribution error** (a real non-GHGRP source within 2 km of a GHGRP point), which REPORT itself lists as a
default explanation and which is the main threat to every candidate. The same-year claim ("6 plumes at 5
facilities, against 1.4 expected") rests on 5 independent overpasses (m5), of which 4 survive at R = 1 km,
against 1.4–2.6 expected. Required: report the frozen value as the frozen value, add this sensitivity, and
state plainly that misattribution is not quantified.

**M3. The N2 post-hoc interpretation is unsupported.** REPORT: "plumes sit on facilities that report *more*
methane than random facilities in the same state. GHGRP reporting tracks the real emitters on average."
When the label shuffle is stratified by sector as well as (RY, state) (Subpart W / landfill HH-TT / coal FF /
power D / other; `referee/R1_scripts/n2_sector_stratified.py`, 200 realizations), the null mean drops from
49.8 (p5 45, P(null ≤ 39) = 0.000) to **44.1 (p5 39, P(null ≤ 39) = 0.065)**. Most of the gap is sector
composition. 12 of the 22 C/D matches are landfills (HH) and 2 are coal mines (FF), which report large CH4
by construction. Moving their CH4 onto random same-state facilities (mostly power and industrial plants
reporting little CH4) creates B hits. That says nothing about whether reports track emitters. Delete the
sentence, or replace it with the stratified result and label it post-hoc.

**M4. The frozen control gate was not met, and REPORT does not say so.** FREEZE: "Controls (must pass before
any real candidate is reported)". Results: P2 **fails** as frozen (85% < 95%; 40% < 95%), N2 **fails**
(criterion voided post-hoc in A3), and P1 is **uninformative**. REPORT still reports candidate counts and
characterizes the candidates, and `src/candidates.py` builds the candidate table. A3 voids N2's criterion but
neither amends the gate nor accepts the P2 failure. Either add an explicit, labelled post-hoc amendment
("we proceed despite P2 failing because …") or withhold the candidate counts. Also, with P1 uninformative
**the pipeline has no real-data positive control**: it has never been shown to recover a known
under-reporting case in real EMIT data. "What this does and doesn't show" must say this.

**M5. P2's post-hoc reading overclaims.** "So the method is conservative: it drops hits at clustered sites and
doesn't create them." P2 places synthetic plumes on the facility itself, with Q set from that facility's own
reported rate. At 40×, ratio_lo = 20 by construction, and at 1×, ratio_lo = 0.5 by construction. It tests
arithmetic and the joint sum, not false positives. Joint attribution can only remove B hits, which is fine, but
the method creates false hits whenever a plume from a non-GHGRP source lands within R of a low-reporting
facility, and P2 cannot test that. Also, "Every miss comes from co-located facilities" is contradicted by
`diagnostics_posthoc.json`: 0.6% of injections at *isolated* positive-CH4 facilities and 1.1% at isolated zero
facilities miss (jitter brings in neighbours at 2–3 km).

**M6. Rate-NA plumes at facilities are omitted. This is a large selection effect.** From `held/match_R2.csv`:
**107** NA-rate US plumes lie within 2 km of a report-year GHGRP facility (29 same-year), plus 7 near non-RY
sites only. Only **53** rated plumes do. 42% of NA plumes are at facilities, against 17% of rated plumes. So
facility-sited plumes (complexes, area sources such as landfills, multiple origins) are disproportionately
unquantified and drop out of the 305-plume frame. FREEZE requires that NA plumes be "listed separately
(matched, with max ppm·m only)", and PRIOR_ART pitfall 6 warns against dropping them silently. REPORT gives
only the totals (97/158). Required: report the counts by tier-like category (n_fac > 0, non-RY site, U) and
add the selection effect to "What this doesn't show".

### MINOR

- **m1.** "61 (20%) are within 2 km of a report-year GHGRP point facility": only **53** have a report-year
  facility within 2 km. The other 8 (tier A) are near non-RY sites only.
- **m2.** "244 match nothing (mostly oil and gas fields, whose wells report at basin level)": no output
  classifies U plumes by basin or land use. Either support it (e.g. with a basin polygon count) or soften it.
- **m3.** The "combustion/process only" bullet says a leak "isn't covered by their GHGRP reporting at all".
  But 5 of those 10 groups are the RY2015 sites that the next bullet says now "most likely report inside a basin
  total", where a leak *would* be covered under Subpart W G&B. The two bullets contradict each other. (Their
  RY2015 NAICS codes are O&G: 211111 ×4, 213112 ×1, so the G&B story is plausible.) The `scope` label's
  fugitive list also omits Subpart Y (refineries report some vented and fugitive CH4). This has no effect now
  because no refinery matched.
- **m4.** FREEZE requires pytest for P2/N1/N3 behaviour on synthetic data. There are none.
  `test_pip_square_with_hole` contains no hole.
- **m5.** [plume ID withheld] and [ID withheld] are one overpass at one facility, so the same-year "6 plumes" are 5
  independent observations. REPORT does not report the FREEZE robustness flags. **3 of 39** hits fail `geom_ok`.
  **8 of 39** are not A/B at R = 1 km, including **2 of the 6 same-year hits** ([plume ID withheld] and [ID withheld];
  [ID withheld] also fails geom_ok and is 1.88 km away). A reader should be told that the same-year evidence is 4 plumes
  (3 facilities) at R = 1 km.
- **m6.** P1 bullet: "Their plumes came via UNEP MARS processing, not the L2B list". No repo source supports
  this. Menoud et al. (EGU25-16833), the source of the only positive control, is absent from PRIOR_ART's
  reference list, so its four plume rates and "reported 0.526–1.56 t/h" are uncited.
- **m7.** The crosscheck is only partly independent. It shares the data conventions (sheet choice, CH4
  column, blank = 0, NE USA polygon), the primary was changed to agree with it (A2), and it covers only the
  real-data tiers, not the controls. "Written without reading src/" cannot be verified from the repo.
- **m8.** Provenance: FREEZE was committed 13:47:37 UTC. All code, the run, amendments A1–A3, the crosscheck and
  REPORT arrived in **one** commit 9 minutes later. Git history therefore cannot corroborate that A1/A2 were
  "pre-result". Commit at each step in future rounds.
- **m9.** The FREEZE exclusion of Subpart W onshore production and LDC "facilities" is not enforced in code;
  it relies on the sheet selection, and the point sheet does contain a few W-ONSH and W-LDC rows. There is no
  effect today, but filter them explicitly.
- **m10.** "We use ±50%" should read "at least ±50%" (added in quadrature to the stated uncertainty). Add these
  to "What this doesn't show": (a) the L2B catalogue has no non-detections, so persistence and revisit
  frequency at candidate sites cannot be estimated, and "single snapshot" understates this; (b) selection on
  detection biases Q upward near the detection limit; (c) for stale plumes, facility status in 2024–26
  (construction, closure, ownership, re-permitting) is unknown.
- **m11.** Tier A's "not reporting in RY" rule for same-year plumes also counts sites that only appear in
  *later* years (e.g. a 2022 plume near a site first listed in 2023). This is minor and does not affect the
  current hits.
- **m12.** STATUS.md is stale (code, run and candidates are unchecked although done).

### PRIOR_ART.md

- The [READ]/[SECONDARY] tags are inconsistent. The AR5 GWP rule (89 FR 31802) is "[READ …]" in §1.5 but
  "[SECONDARY]" in the reference list.
- FREEZE asserts as fact that basin-level Subpart W "facilities" have "one representative point", while
  PRIOR_ART pitfall 1 marks this UNVERIFIED. Verify it, or soften FREEZE's wording in an amendment.
- "Thorpe et al. 2023 … notes that attribution gets hard below about 1 km": I could not confirm this from the
  abstract-level citation given. Mark it UNVERIFIED or quote it.
- Menoud et al. is missing from the reference list (see m6).
- The bibliographic details I could check from memory (Duren 2019 *Nature* 575:180; Cusworth 2021 *ESTL*
  8:567; Cusworth 2022 *PNAS*; Cusworth 2024 *Science* adi7735; Jacob 2022 *ACP* 22:9617; Nesser 2024 *ACP*
  24:5069; Sherwin 2024 *Nature* 627:328; Subpart W final rule May 2024; AR5 GWPs from RY2025) look right.
  Items dated 2026 (Cusworth 2026, Eldering 2026, Batchu 2026, the Nov 2026 rescission proposal) could not be
  checked offline. They are appropriately tagged except Cusworth 2026, which is tagged [READ].
- The "no public, reproducible EMIT × GHGRP cross-match" claim is suitably hedged as search-limited.

## 3. Wording that implies wrongdoing or overclaims

- The headline (F1) is the main problem: it implies same-year reports of about zero methane.
- The N2 sentence (M3) and P2's "doesn't create them" (M5) overclaim in the other direction.
- Otherwise the tone is careful. "Candidate for follow-up, not evidence of misreporting" is stated, and the
  default explanations are listed. Keep that caveat next to any future named table, as PRIOR_ART pitfall 12
  says.

## 4. What is solid

The numbers reproduce exactly. The frozen rules are implemented faithfully. Two matchers agree on every row.
The post-hoc material is mostly labelled as such. N1 at the frozen scale clearly separates real from displaced
plumes (20% vs 3% match rate). The analysis does not need to be redone: F1 and M1 are text corrections, and
M2–M6 need additional reporting and one explicit amendment.

VERDICT: FAIL
