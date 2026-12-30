I'm wrapping up the sign-off: I've recomputed the figures from the raw granules and am now giving the result.

**Items 1-3 are fixed. Item 4 is not: the broken markup is still there.**

| Item | Status | Evidence |
|---|---|---|
| 1. Malinina citation | **Pass** | Title, authors (including Wallis, S.), pages and DOI match Crossref. |
| 2. 0.15-threshold months | **Pass** | Script 03 saves the field, and the JSON and `REPORT.md` agree. Both months are printed, including Australia 2020-01 / 2020-02 and Raikoke 2019-09 / 2019-08. |
| 3. Filter and control window | **Pass** | From the raw files I get 159 of 53,509 cells, May 2023 Canada 0.01195 vs 0.01114, and Australia 1.18x vs 1.17x. The 23:43:54Z granule has 667 profiles at 00:14-00:22 UTC. The upper bound for 0/73 is 4.02%. |
| 4. Wording and markup | **Fail** | The 0.809-0.826 range is correct. The other two parts need the edits below. |

`REPORT.md` also regenerates byte for byte from script 06.

**To fix, in `scripts/06_generate_report.py`, then regenerate:**
1. **Markup (blocking), line 140:** `**L3 Apr-Aug 2022 Coverage Dropout:*` is the same string flagged in Round 3, and it renders with a stray asterisk. Use `\* **L3 Apr-Aug 2022 Coverage Dropout:**`, which keeps the footnote marker.
2. **Inline-number sentence (small):** the report now says "all summary tables and primary metrics" are generated from the JSONs. The peak sAOD (2.268) and peak backscatter (0.0264) in finding 2 are still typed in at line 99. The values are correct, so either fill them from the JSON or say "summary tables and most metrics". The script's docstring (lines 3-5) makes the same overclaim.

**Not blocking:** no script in `scripts/` computes the 159-cell count or the 0.01114 value; they are typed into script 06. Adding that check to script 03 would make them reproducible.

`referee/codex_referee_r3.md` was still empty when I checked, so this sign-off does not include a Codex Round 3 result.

VERDICT: REVISE
