# Final Arbiter Ruling: Sinkholes Everywhere, Wave 2

**Basis:** I ruled on the supplied text only (REPORT.md, both briefs, three JSON snippets). I did not open the scripts or the PNG.

**Ocean 280 m deduplication: resolved by disclosure.**
- REPORT.md now states the 280 m (35-pixel) suppression in both the summary table and Section 2, and gives a rationale (sub-basins of the same depression).
- Report and JSON agree with each other and with Red's independent replay: 955 coarse, 502 eligible, 501 rejected, and 532/531 without suppression.
- The 99.8% rejection rate and the single survivor (`BF2JW2JD`, 23.57 m) are the same under both accountings, so the conclusion does not depend on the choice.

**Air JSON caveat: resolved.** The caveat now says "adjusts for raw PIREP reporting volume", names the hybrid numerator and denominator, and disclaims hazard per flight-hour. No bias-removal claim remains.

**Round 1 issues:**
- **Issues 3, 4, 6, 7:** already passed in Round 2.
- **Issues 1, 2:** now satisfied.
- **Issues 5, 8:** satisfied in every artifact shown to me, with the residuals below.

**Binding caveats:**
1. **Counts are not basins.** Neither 502 nor 532 is a count of distinct basins. Red showed some exact-floor locations share a connected basin, and the suppression is proximity-based. Any public wording must call these deduplicated candidate floor locations.
2. **Script label unverified.** Red flagged "TRAFFIC-NORMALIZED" in the Air script output. Nothing supplied shows it was changed, so confirm or fix it before release.
3. **Figure not confirmed re-rendered.** The PNG is still 335,667 bytes, the same as in Round 2. Panel 2's numbers (501/502) are now disclosed in the text, but confirm the panel's wording matches.
4. **`BF2JW2JC` appears twice** in the four downgrades (21.93 m and 20.09 m). Confirm these are two candidates in one tile, not a tile-ID typo.
5. **FGS nulls.** Per Red, rerunning the land scripts would regenerate zeros. Fix this before anyone reruns them.

**Em dashes:** zero in the supplied REPORT.md and JSON snippets. Red's zero count across 12 files predates these edits.

None of the caveats changes a headline result.

VERDICT: ACCEPT_WITH_CAVEATS
