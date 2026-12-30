> Public copy. Plume IDs of candidate hits and site-specific GHGRP report histories are withheld
> (marked "withheld"); everything else is the referee's text as written. The code regenerates them from
> public data.

# Referee report, round 2 (blind, adversarial)

Repo state reviewed: commit 8890a03 (R1 fixes in 17a5ac8). Referee date 2026-12-15. No facility or company
names appear below. Candidates are referred to by EMIT plume ID, and the published positive-control site is
called "the P1 landfill". Referee-side code is in `referee/R2_scripts/` (it reads the held files and prints IDs,
subpart codes and counts only).

## 0. Reproduction

- `./fetch_data.sh`: the EPA zip downloaded and its sha256 matched (895349c8…bf8345). The Natural Earth file
  sha256 matches FREEZE (3e458fc0…fdeb).
- Environment: `python3 -m venv .venv` + pip. Python 3.9.6, numpy 2.0.2, scipy 1.13.1, pandas 2.3.3,
  openpyxl 3.1.5, pytest 8.4.2. (uv is not installed.)
- `PY=.venv/bin/python ./run_all.sh` took about 5 minutes and exited 0. **24/24 tests pass**. The fast and
  reference matchers agree at R = 1, 2 and 3 km, and the crosscheck reports "1680 (plume, R) rows identical".
- After the run, `git status` shows **no modified tracked file**. `results/controls.json`, `tier_counts.csv`,
  `plumes_all.csv`, `diagnostics_posthoc.json`, `posthoc_r1.json` and both `r1_*.txt` regenerate
  **byte-identical** to the committed versions.
- The A4 effect on the nulls (N1 7.466 → 7.462; N2 50.04 → 49.69) matches `results/controls.json` at f0a9b2d
  vs 17a5ac8.

### Is every number in REPORT.md produced by a run file?

Checked line by line. These match `results/*.json`, `results/*.csv` or `results/r1_*.txt`:
- the tier table;
- 305 / 560 / 663 / 255;
- 39 = 31 B + 8 A, the 6 same-year (5 B + 1 A) and 33 stale;
- 53 / 8 / 244;
- R = 1 km (4, 28) and R = 3 km (8, 37);
- 8 not A/B at R = 1 km, and 3 with geom_ok false;
- 5 overpasses, and 4 plumes / 3 facilities / 3 overpasses at R = 1 km;
- sector groups 24 / 1 / 10, with 5 last reported in RY2015 and 4 of the 5 same-year groups in Subpart W;
- the NA counts 107 / 7 / 29, and 42% vs 17%;
- N1: 3.0%, 4.7%, 20%, 7.5 and 1.4;
- the sensitivity table (9.1/1.5, 11.6/2.3, 15.0/2.6) and the 19–38% range;
- N3: 95 plumes, 18 km;
- N2: 49.7, 44.3 and 40;
- P2: 85%, 40%, 0%, 75%, 99.4% and 98.9%;
- P1: 2024-08-25 and 2.9 km;
- the date range Aug 2022–Aug 2026.

These do **not** come from a non-held run output (MINOR m-b below):
- "smallest B ratio_lo is 13; median is 144" and "3 facility groups have plumes on 2 dates". These are only in
  `results/held/candidates_*.csv`. I recomputed them there and they are correct (13.0, 144.0, 3). The section
  cites `results/posthoc_r1.json`, which does not contain them.
- "RY2015 NAICS 211111/213112, per the R1 referee's check". No run file has this. I checked the RY2015 sheet:
  the five sites are 211111 ×4 and 213112 ×1. Correct.
- "power, chemical and industrial plants". This is not written anywhere. From the subpart codes (C,D; C,D|D;
  C,D|AA,C; C,G,PP,V; C,CC) it is a fair description.
- "1,680 rows". This is printed to stdout by `compare_crosscheck.py`, and `crosscheck/tiers_independent.csv` is
  git-ignored.

## 1. Status of the round-1 findings

| R1 item | Status | Evidence |
|---|---|---|
| **F1** headline | **Resolved** | The headline now separates B (31) from A (8), states that all 8 A are absent-from-list sites and that 0 hits report zero CH4, and gives the 6/33 same-year/stale split. Every count matches `posthoc_r1.json` (F1_hits_by_kind). One residual wording problem about tier A is raised as M2 below. |
| **M1** sector counts | Resolved (small residual) | 24/1/10 = `posthoc_r1.json` M1_groups_by_sector. Residual: 2 of the 24 "Subpart W" groups are tier-A sites that did not report at all in the comparison year (m-d). |
| **M2** chance expectation scale | Resolved | The frozen 7.5 is kept and labelled. The R1 displacement table is reproduced from the R1 script, and my rerun gives the same values within Monte Carlo noise. "Misattribution not measured by any control" is stated twice. |
| **M3** N2 interpretation | Resolved (wording residual) | The unsupported sentence is deleted and the stratified result added, labelled post-hoc. "Most of that gap is sector composition" overstates: stratifying removes 5.6 of the 10.9-hit gap (49.9 → 44.3, same script), about half (m-e). |
| **M4** control gate | Resolved | A5 is an explicit, labelled post-hoc decision to report counts despite P2 failing. "No real-data positive control" appears in REPORT, and the named table stays held. The decision is disclosed, not hidden. |
| **M5** P2 overclaim | Resolved | REPORT now says P2 "tests the arithmetic and the joint sum, not false positives". The isolated-facility misses (0.6%, 1.1%) are acknowledged ("about 1%"). |
| **M6** NA plumes | Resolved | 107 RY-facility, 7 non-RY-only and 141 no-site NA plumes; 42% vs 17%; the selection effect is stated in Results and in "doesn't show". `held/match_R2.csv` lists NA plumes with max_ppmm. |
| m1 (53 not 61) | Resolved | `posthoc_r1.json`: 53 / 8 / 244. |
| m2 (U "mostly O&G") | Resolved | Softened to "may explain many … doesn't classify them". |
| m3 (scope contradiction; Subpart Y) | Partly resolved | The contradiction is gone: the 10 are split into 5 RY2015 sites and 5 others, verified by subpart codes. The `scope` label still omits Subpart Y. This has no effect now, because no refinery matched, and the response does not mention it. |
| m4 (control tests; hole test) | Partly resolved | `test_country_of_polygon_with_hole` now has a real hole. The new P2/N1/N3 tests re-implement control logic on synthetic grids and do not exercise the control code in `run_all.py` (`inject`, the N1 loop, the N3 `pass_` expression). `test_basin_level_rows_excluded` tests the regex, not `load_ghgrp` as its comment says. |
| m5 (robustness flags) | Resolved | All flags reported. I verified them: [ID withheld] and [ID withheld] are U at R = 1 km, [ID withheld] and [ID withheld] fail geom_ok, and [ID withheld]/[ID withheld] are one overpass. |
| m6 (MARS claim; citation) | Resolved | Menoud et al. is in PRIOR_ART §1.7 with the abstract wording. PRIOR_ART says the abstract doesn't state whether the plumes are in L2B, and REPORT no longer asserts that they aren't. |
| m7 (crosscheck independence) | Partly resolved | The caveats are in REPORT. "Written from FREEZE.md alone" is still an unverifiable assertion in REPORT. I confirmed that the crosscheck does **not** apply the A4 filter, yet it still matches on every row. That independently confirms A4 changed no real-data tier. |
| m8 (provenance) | Partly resolved | A provenance note was added. But "Later steps are committed one at a time" (REPORT) and "steps now committed one at a time" (R1_RESPONSE) do not describe the revision: the A4 code change, the rerun, `posthoc_r1.py`, the new tests and the rewritten REPORT all landed in one commit (17a5ac8). `logs/run_all_r1.log` shows "19 passed", so the committed log predates the final 24-test suite (m-g). |
| m9 (exclusion in code) | Resolved | `BASIN_RE` filter. I verified 24 rows (W-ONSH 12, RY2011–2022; W-LDC 12, RY2011–2013; no W-GB or W-TRANS). The nearest is **21.5 km** from any plume in the catalogue. The crosscheck without the filter matches on every row. |
| m10 (caveats) | Resolved | "At least ±50%", no non-detections, detection-selection bias and stale facility status are all in "doesn't show". |
| m11 (later-year sites) | Resolved | Noted in A6. I verified that the one same-year tier-A hit ([plume ID withheld], RY2023) is near a site that reported only in RY2010–2015, so it is not a later-year-only site. |
| m12 (STATUS) | Resolved | STATUS is current. |
| PRIOR_ART: GWP tag | Resolved | Now [SECONDARY] with the sheet-header check. I confirmed the RY2015 header reads "GWP's from IPCC's AR4". |
| PRIOR_ART: representative point | Resolved | Softened in A4. REPORT no longer asserts it, and FREEZE is left frozen, which is correct. |
| PRIOR_ART: Thorpe "1 km" | Resolved | Marked UNVERIFIED. |
| PRIOR_ART: Menoud missing | Resolved | Added (§1.7 and the reference list). |
| PRIOR_ART: Cusworth 2026 tag | Not addressed | Still [READ]. The response does not mention it. I can't check it offline either. Low stakes, since it supports only a caveat. |

## 2. New findings

### FATAL

None.

### MAJOR

**M1 (new, introduced by the revision). REPORT calls a named facility "a known under-reporting case".**
The P1 bullet names the P1 landfill and then says the pipeline "has not been shown to recover a known
under-reporting case in real EMIT data". This wording was adopted from the R1 report. What the cited source
supports (PRIOR_ART §1.7, abstract) is four snapshot plume rates (1.7–38.7 t/h) above an annual reported
average of 0.53–1.56 t/h computed by EPA methods. By this project's own rules that is "observed > reported"
(PRIOR_ART pitfall 11: "A low report means 'the method yields low', not fraud. Use neutral wording"). It is
also exactly what the REPORT says a hit is *not*: "not evidence of misreporting". This is the only facility
named in the counts-only REPORT, and the sentence attaches a wrongdoing-implying label to it.
Fix: "…has not been shown to recover a published case of observed emissions far above the reported average".

**M2 (missed in R1). The tier-A hits are called "missing" from the GHGRP list, and REPORT drops the frozen
default explanation that covers them.** FREEZE lists "reporting thresholds" among the default explanations.
REPORT's list ("What this does and doesn't show") omits it, and so did the R1 version. Yet the 8 tier-A hits
(20% of the headline 39) are exactly the cases thresholds and exits explain. Per site (from the held table and
the raw sheets):
- 5 combustion-only O&G sites ([plume ID withheld], [ID withheld], [ID withheld], [ID withheld], [ID withheld]). They [site-specific report values withheld]
  stopped after RY2015. REPORT explains these with the RY2016 gathering & boosting change.
- 1 subpart-FF coal-mine site ([ID withheld]). Its reported CH4 fell steeply [site-specific values and years withheld],
  and it has been absent since. That pattern fits closure or a drop below threshold. Mines that have
  stopped producing are generally outside GHGRP's underground coal mine source category.
- 2 Subpart-W processing sites. [site-specific reporting years and values withheld].

GHGRP lets facilities stop reporting legally: after several consecutive years below 25 kt CO2e (or 15 kt), or
when operations cease. The RY2023 sheet is also a snapshot ("reported … as of 8/16/2024"). The headline's
"was missing from the comparison-year GHGRP list" reads as a failure to file. "Absent from" is neutral, and the
body already uses it. Fixes:
- (i) say "absent from" everywhere;
- (ii) restore "reporting thresholds, the GHGRP off-ramp, closure, and late filing" to the default explanations;
- (iii) in the headline, say that 5 of the 8 are RY2015 sites likely now inside basin-level reports, and that
  none of the other 3 has been checked for closure or threshold exit.

Until this is done, tier A, and the held named table, carry an implication the data cannot support.

### MINOR

- **m-a. The headline carries no control caveat.** It gives the chance expectation but not the two facts that
  bound interpretation: the P2 gate failed as frozen (and proceeding is a post-hoc decision, A5), and there is no
  real-data positive control. Misattribution, which REPORT calls "the main threat to every candidate", is also
  unmeasured. All three are in the body. A one-clause addition to the headline would stop the headline being
  read as "39 − 7.5 ≈ 31 real cases".
- **m-b. Some REPORT numbers come from held files, the R1 referee or stdout** (listed in §0). They are correct,
  but a reader can't check them without the held table. `posthoc_r1.json` is non-identifying, so add these
  counts to it: the B ratio_lo minimum and median, groups with more than one date, NAICS counts, and the
  sub-labels of the "other 5". Also persist the crosscheck row count.
- **m-c. The most informative subset is never assembled.** The evidence can be summarised per plume. 26 of the
  39 hits are tier B at a facility that reports Subpart W fugitive or vented CH4 in the comparison year. Only 5
  of them are same-year: [ID withheld]/[ID withheld] (one overpass), [ID withheld], [ID withheld] and [ID withheld]. At R = 1 km that shrinks to 3 plumes
  at 2 gas-processing facilities in 2 overpasses ([ID withheld], [ID withheld], [ID withheld]). For comparison, the N1 null expects
  1.4–2.6 same-year hits of *any* kind, depending on scale. The other same-year R = 1 km survivor is [ID withheld], the
  RY2015 site. REPORT gives all the ingredients but leaves the reader to combine them. A one-line statement
  would prevent overreading of "6 same-year".
- **m-d. "24 are oil and gas facilities that report fugitive and vented methane under Subpart W" is not true of
  all 24.** Two of them ([ID withheld], [ID withheld]) are tier-A sites with no report in the comparison year. Say "22 report …;
  2 more are Subpart-W processing sites absent from the RY2023 list".
- **m-e. N2: "most of that gap is sector composition".** About half (5.6 of 10.9 hits in the R1 script; the
  frozen-run gap is 10.7). REPORT also omits that the real count still sits at the stratified null's 5th
  percentile (P(null ≤ 39) = 0.050). Report both, or say "about half".
- **m-f. N2 had no frozen pass criterion.** FREEZE specifies N2's output ("chance rate of tier A/B given the
  real plume positions") but no pass rule. The rule in `run_all.py` (`real_match > null_match_p95`) was added
  in code without disclosure. A3, A5 and REPORT then call it the "frozen criterion" that is void or failed. The
  effect is only on framing, because the frozen N2 *output* (49.7 vs 39) is reported. Say "the pass rule
  coded for N2 (not in FREEZE) is void".
- **m-g. Provenance claims for the revision are inaccurate** (see m8 above). Correct the sentence, and log the
  final 24-test run.
- **m-h. Test coverage of the control code.** See m4 above. Factor `inject`, the N1 displacement and the N3
  pass rule into functions and test those. Make the A4 test call `load_ghgrp` on a small synthetic workbook, or
  rename it.
- **m-i. The coal-mine group's label.** REPORT says "underground coal mine (subpart FF)". FF does define an
  underground mine, but the site's self-reported NAICS (212111) is the surface-mining code. Keep "subpart FF
  site" and drop "underground", or note the conflict.
- **m-j. PRIOR_ART housekeeping.** §1.7 comes after §4. The Cusworth 2026 [READ] tag is unaddressed. Subpart Y
  is still missing from the `scope` fugitive list (no effect today).
- **m-k. "42% of NA plumes" is ambiguous.** It follows "107 … and 7 more". 42% is 107/255; 107 + 7 would give
  45%. The comparison with 17% (53/305) is like for like. Say "107 (42%)".

## 3. Code vs FREEZE.md and FREEZE_AMENDMENTS.md (changes in this revision)

- The only change to analysis code in 17a5ac8 is the A4 filter in `emitghg.load_ghgrp`, which is disclosed.
  `run_all.py`, `candidates.py` and `diagnostics.py` are unchanged. `posthoc_r1.py` is new and labelled post-hoc
  (A6), and computes counts only. `run_all.sh` adds the post-hoc and R1-script steps.
- A4, A5 and A6 are labelled. A5 relaxes a frozen gate after seeing the results. It is disclosed, justified,
  and the named table stays held. I accept it as a disclosed deviation, not a hidden one.
- I found no undisclosed post-hoc change to tiers, thresholds, radii, the year rule or the plume set. Two
  matchers (one without the A4 filter) agree on all 1,680 rows.
- The one code-vs-FREEZE discrepancy not previously noted is the N2 pass rule (m-f).

## 4. Wording that implies wrongdoing or overclaims

- "known under-reporting case" applied to a named facility (M1).
- "missing from the comparison-year GHGRP list" for tier A, with no threshold or exit caveat (M2).
- "most of that gap" for N2 (m-e), and the 24-group Subpart W sentence (m-d). These are minor overstatements.
- Otherwise the revised REPORT is careful. It keeps "candidate for follow-up, not evidence of misreporting",
  states that misattribution is unmeasured, admits there is no real-data positive control, and describes the
  stale-year problem plainly.

## 5. What is solid

The pipeline reproduces byte-for-byte from the fetch, and 24 tests pass. The round-1 FATAL headline error is
fixed, and the new headline is numerically exact. Every R1 MAJOR is addressed with reproducible outputs. A4
provably changed no real-data result. The remaining problems are wording and reporting fixes; none needs
re-analysis.

VERDICT: PASS
