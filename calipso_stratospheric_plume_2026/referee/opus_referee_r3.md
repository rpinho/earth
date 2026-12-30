I've finished the reruns and citation checks, so here is the Round 3 result.

# Round 3 referee report

**The four items you listed are almost entirely fixed, but one citation is still wrong and three mandatory corrections from the Round 2 Codex report remain open.** None of them changes a headline finding. I reran scripts 02, 03 and 06 on the raw granules, writing to a temporary folder. Both JSONs and `REPORT.md` reproduced byte for byte.

## Your four items

| Item | Status | Evidence |
|---|---|---|
| 1. Report matches the JSONs | **Pass, one labelling gap** | All Round 2 mismatches are fixed: baselines, CIs, orbit PDRs, 2021 ratios and the 0.10-threshold months. The gap is blocker 2 below. |
| 2. Control filter | **Pass** | It uses `Profile_UTC_Time`, and the 14:53:40Z granule is now excluded. Result: 0/53 orbits, mean sAOD 0.000767, upper bound 5.50%. |
| 3. Manifest | **Pass** | All 100 L3 and 193 L2 records match the files on disk. I recomputed every size and SHA-256 with no mismatches, and each URL is unique and names its granule. |
| 4. References | **Not fully resolved** | Carr, Duchamp, Proud, the 43-49 km clarification and the V4.51/V5.00 distinction are correct. Malinina is not (blocker 1). |

## Remaining blockers

1. **Malinina et al. (2021) is misquoted.** I checked it against Crossref:
   - The title ends "OMPS-LP and **MAECHAM5-HAM**", not "ECHAM5-HAM".
   - The fourth author is **Wallis**, not "Peglow, S."
   - The pages and DOI are correct.

2. **Two detection-height months are wrong at the 0.15 threshold (Codex item D).** The table gives one month for both heights, but that month applies only to the 0.10 threshold.
   - Australia's 18.93 km is from **2020-02**, not 2020-01.
   - Raikoke's 17.49 km first occurs in **2019-08**, not 2019-09.
   - Script 03 computes `top_015_ym` but never writes it to the JSON. Save it and print both months.

3. **The L3 negative-sAOD filter is still undocumented (Codex item E).** Script 03 drops all negative sAOD values, although Codex cites NASA's valid range as -0.02 to 2.00.
   - This removes 159 of 53,509 valid cells.
   - Including them changes May 2023 Canada from 0.01195 to **0.01114**.
   - The effect elsewhere is negligible: Hunga Tonga is unchanged, and Australia's end ratio goes from 1.18x to 1.17x.
   - Either state and justify the filter, or adopt NASA's range.

4. **The "Jan 10-14" control includes Jan 15 profiles (Codex item A).** The 2022-01-14 23:43:54Z granule's 667 selected profiles were taken at about 00:14-00:22 UTC on Jan 15. That is before the 04:15 UTC eruption, so the control is still valid. Say that the window is defined by granule start time, or use Codex's strict result of 0/73 with a 4.02% upper bound.

## Minor points

- Valid-bin coverage for Sep 2022-Jun 2023 is given as 0.809-0.825, but the maximum is 0.826.
- The report says all inline numbers are generated from the JSONs. Several are typed into script 06, such as 2.268, 0.0264, "9.3 to 11.1 km" and "33.2-42.6%". Apart from the coverage range above, those I checked are correct.
- The coverage note under the Section 3 table has broken bold markup (`**L3 ... Dropout:*`).

## Needed for acceptance

Correct the citation, save and print the 0.15-threshold months, and add one sentence each on the negative-sAOD filter and the control window. No new analysis is needed if the filter is documented rather than changed.

VERDICT: REVISE
