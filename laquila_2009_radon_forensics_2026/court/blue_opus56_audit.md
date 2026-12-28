# Blue Team audit: L'Aquila 2009 radon and foreshock forensics

**Scope:** I read `REPORT.md`, the four analysis scripts, `make_figure.py`, the figure, `stations.csv` and part of the PTRL radon file. I also read the four JSON files the scripts write, but only the summary and station blocks of the radon JSON, not its full curve arrays. I couldn't list `results/`, so I can't rule out other files there. I couldn't execute code: nothing was re-run, and figures marked † are my hand calculations. I didn't check the literature claims in section 1.1 against their sources.

**Overall:** The core tables match the JSON, and I found no post-mainshock events in any statistic. The problems are one unsupported headline number, a mislabelled column, and conclusions that go beyond the tests.

## 1. REPORT vs JSON

**Matches:**
- Section 2.1 table and tests
- Section 2.2 table and the listed false alarms
- Station ASS, `p` and `q` values
- Waveform statistics
- 15,561 station-days
- Clopper-Pearson interval†

**[BLOCKING] B1. The probability jump has no source (Conclusion 2).**
- "~0.04% to ~20%" and "more than two orders of magnitude" appear in no script or JSON I read.
- No time horizon or area is given. The 20% is a 30-day, 35 km PPV per alarm episode, fitted in-sample from one hit.
- **Fix:** compute both numbers over the same window and area with an interval, or delete the claim.

**[BLOCKING] B2. The target-day column is mislabelled (section 1.2).**
- "Declustered `M>=4` Days" actually shows the detrended test's post-warmup `n_eq_days`.
- The raw ASS values sit beside the wrong `n` for four stations:

| Station | Shown | Raw test `n` | Declustered total |
|---|---:|---:|---:|
| CTTR | 13 | 14 | 16 |
| CMPL | 3 | 4 | 6 |
| FRME | 5 | 11 | 13 |
| MURB | 4 | 4 | 8 |
| PTRL | 0 | N/A | 1 |
| NRCA | 4 | 10 | 12 |
| SSFR | 6 | 6 | 10 |

- **Fix:** give separate `n` columns for the raw and detrended tests.

**[MINOR]**
- **M1. PTRL footnote:** the 180-day warmup can't explain the missing raw test, which needs only 30 prior days. The file has about 24 days of readings between 9 July and 3 December 2010. The only Rule 1 trigger I found in range is 28 August 2010, so a data gap is the likely cause.
- **M2. Network mean:** the mean `R^2` of 0.333 covers 7 stations but sits in a "6 eval." row. The 6-station mean is 0.345†.
- **M3. Permutation count:** "2,000 permutations" holds only for CTTR and FRME. The others used all available shifts, from 1,068 to 1,930.
- **M4. CTTR distance:** it is about 10.9 km from the Amatrice epicenter†, not 10 km.
- **M5. "40 / 40" waveforms:** the JSON stores only the 40 decoded. The script silently skips failures, and its 15 km cutoff isn't stated.
- **M6. Rounding:** mean raw ASS is `+0.022` in the figure and `+0.023` in the Conclusion.
- **M7. Rule 2 diagnostics:** two episodes show `n_90d` of 29 and 9 against a threshold of 30. The code saves the first checkpoint, not the one that fired. The counts are unaffected.

## 2. Leakage

**Passes:**
- **L'Aquila windows:** all are strictly before the mainshock.
- **21-year checkpoints:** they use only past events and stop 1 hour before a hit. L'Aquila fires on 31 March, so that cap doesn't affect the primary result.
- **Radon:** the z-scores are shifted by one day, Ridge trains only on earlier rows, and alarms cover `t+1` to `t+14`.

**[BLOCKING] B3. Hindsight in the "reassurance" verdict.**
- The figure puts the Commission meeting at 31 March 18:00 UTC. The 9x rate, depth, distance and `p = 0.0042` results use data up to 6 April.
- They can't show what was indefensible on 31 March.
- The 31 March 13:38 checkpoint (`b` 1.074 to 0.689, `n_post = 44`) was in principle computable by then.
- **Fix:** rerun the tests truncated at the meeting time, or drop the normative claim.

**[MINOR]**
- **M8. "Blind" test:** Rule 3 was tuned on L'Aquila, so its only hit is built in. Report 0 of 4 excluding L'Aquila, and drop "blind".
- **M9. Scan dates:** triggers are scanned from 2005-04-01 to 2026-11-01, not the full stated range.

## 3. Statistical methods

**Passes:**
- The `b` estimator is the correct geometric MLE.
- `M_c = 1.5` follows from the stated MAXC + 0.2 rule.
- The circular-shift `p` formula and BH procedure are correct.

**[BLOCKING] B4. The `b`-value drop is not robustly established.**
- **Selection:** the split is placed at the `M 4.0`, and that event is counted in the late sample. Without it, late `b` is about 0.767 and the drop about 0.30†. The permutation test ignores this selection and event clustering.
- **Completeness:** `M_c` was estimated on the pooled sample, not for the post-`M 4.0` burst. In panel C, late counts per bin look roughly flat from 1.5 to 2.0, which suggests missing small events. That would bias `b` low.
- **In its favour:** Track 2B still shows a drop at `M_c = 2.0` (1.313 to 0.799).
- **Fix:** exclude the `M 4.0`, estimate `M_c` per window, and report `p` at 1.8 and 2.0.

**[MINOR]**
- **M10. Gaps:** shifts are applied after removing invalid days, so autocorrelation is not "fully" preserved across gaps.
- **M11. "Exact":** 10,000 random permutations are Monte Carlo, and the SE is Shi-Bolt rather than a discrete-exact form.
- **M12. ASS identity:** ASS equals AUROC - 0.5 only up to a factor of `1 - k/m`. The effect is negligible.
- **M13. Declustering:** it keeps the first event in a cluster, not the largest, so the Norcia `Mw 6.5` may be dropped. NRCA's detrended test also starts after the 2016 mainshocks. List the target dates used.

## 4. Fairness and rigor

**[BLOCKING] B5. The radon conclusions are too strong.**
- "Fails **prospective** Molchan testing" is wrong, because this is a retrospective test.
- With 3 to 13 targets per station and null SDs of 0.08 to 0.16, power is low. The result is "no skill detected", not proof that radon fails.
- "Radon did not predict L'Aquila" can't rest on IRON data, which begin after the earthquake.
- "**Meteorology alone** explains 59.9%" is wrong, because the model also includes four seasonal terms and may include station temperature and humidity.
- "Soil radon" misdescribes the sample: 4 of 7 stations are indoor, 1 is a shelter and 2 are boreholes.

**[BLOCKING] B6. The precursor claims are too strong.**
- The rate fell from about 28.9/day† before the final 72 hours to 12.33/day within them. That pattern also fits decaying `M 4.0` aftershocks, and the report never discusses it.
- Distance IQR widened again to 1.56 km in the final 72 hours.
- The median distance shift is only 0.32 km. "Locked" depths near 10 km also differ from the 8.3 km mainshock depth. Location uncertainty isn't addressed.
- "Identical-looking" false alarms is unfair: Spoleto and Falerone already had `b` below 0.90 beforehand, and Spoleto's drop was only 0.06.
- **Fix:** describe these as retrospective anomalies consistent with foreshocks, and compare them with an ETAS or Omori model.

**[MINOR]**
- **M14. Out-of-sample PPV:** Caveat 1 says it must be 20% or lower. That doesn't follow, and the report's own interval reaches 71.6%.
- **M15. Repeating earthquakes:** "genuine multiplets" rests on one station and component, using absolute correlation. The JSON supports only a maximum CC per period. The "tripling" is 2 of 171 versus 7 of 210 pairs, untested.
- **M16. Reproduction:** scripts hard-code an absolute path, and the step producing the `pal256` figure isn't listed.
- **M17. Giuliani claims:** the Sulmona warning and legal complaint concern a named living person. Add a pinpoint citation for each.

**Names and dashes:** I saw no em dashes in the files I read in full. The only people named are the author, cited researchers and Giuliani, who is a public figure in this case.

## Required before acceptance
Resolve B1 to B6. B1, B2 and B5 need only text or table edits. B3 and B6 can be fixed by rewording or by new analysis, while B4 needs a short rerun. The 0/6 radon result and the 1-in-5 alarm count can stand once reworded.

**BLUE VERDICT: REVISE**