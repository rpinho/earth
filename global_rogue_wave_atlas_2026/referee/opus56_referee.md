# Referee report: Global Rogue Wave Atlas 2026, Azevedo *r* test

**The null result on `r` holds up, including under the authors' own criterion. The README still needs revision:** five confidence intervals don't match the JSON, the "Primary" test isn't the one the authors ran, and the kurtosis "confirmation" is mostly arithmetic.

**What I did**
- Recomputed the statistics from the per-event records.
- Re-fetched the CDIP spectra for all 126 windows and recomputed `r` with separate code.
- Checked the paper's test criterion against its PDF.
- Ran a linear Gaussian simulation as a kurtosis null.

This was not a strict clean room, because your personal `CLAUDE.md` was loaded. I changed nothing in the project; my scripts are in `scratch/ref_audit/`.

## 1. Do the numbers match the JSONs? Not 100%

**These match:**
- Hours, waves, the 43 + 2 rogues, basin sums and the 410-rejection ledger.
- All hit counts, odds ratios, Fisher and Mann-Whitney p-values, q-values and AUROCs.
- The binary-test CIs, the headline kurtosis numbers and the SHA256 sums.
- The rate of 5.89 per million, which is close to my Forristall estimate of about 5.6.

**Must fix: all five continuous-metric CIs differ from the JSON**

| Metric | README | JSON |
|---|---|---|
| `r(t0)` | [-0.036, +0.025] | [-0.028, +0.019] |
| Minimum `r` | [-0.002, +0.088] | [-0.006, +0.097] |
| Max rebound | **[-0.097, -0.003]** | **[-0.091, +0.009]** |
| `r(t0) - min` | [-0.101, +0.002] | [-0.103, +0.006] |
| Mean `r` | [-0.003, +0.047] | [-0.004, +0.052] |

The README's rebound interval excludes zero, but the JSON's does not. These are also CIs on mean differences, shown beside medians without a label.

**Other factual errors**
- **IMOS threshold:** the script uses `hs < 2.5` (`sweep_imos_australia.py:167`), not the "uniform" 2.0 m claimed in the README and figure.
- **IMOS processing:** its windows are not clock-aligned, and it has no QARTOD-flag or spectral-`H_s` gate. "All 10 gates" is therefore false for IMOS, and gate 10 is a diagnostic, not a gate.
- **IMOS rejections:** its 10 rejections are left out, so the total is 420, not 410.
- **Maximum acceleration:** it is 0.52g (0.5186), not 0.50g.
- **Waves per window:** the average is about 240, not "~180".
- **Rounding:** 13/42 is 31.0%, 5/84 is 6.0%, the 24 h difference is -6.0 pp, and the `278p1` collapse is -80.9%.
- **Basins:** "10 ocean basins" counts the leftover "Other" group as a basin.
- **Station:** the unnamed fourth Azevedo station is `154` (Block Island).
- **Referee claim:** the README says both referee reviews are archived, but both files in `referee/` are 0 bytes.
- **Pre-registration:** the package contains no registration record. Link one or drop the word.

I did not verify Fedele's 0.3234 → 0.1125 figures. The IMOS JSON doesn't record a station count, so "8 stations" can't be checked from it.

## 2. Is the test sound? The core is; the description is not

**The `r` calculation is correct.** It is consistent with the paper's Eqs. 1–2. My version matched every stored `r(t0)` and minimum to within 5e-5, with no hit mismatches in 126 windows.

**Red: the "Primary" rule is not the authors' test.** They used a window of ±36 h centred on the event, requiring `r` ≤ 0.5 and a difference of at least 0.1. They found it in 61 of 81 rogue waves (75%). The README's rule comes from their narrative description. I ran their criterion on this dataset:

| Criterion | Rogues | Controls | Difference (clustered 95% CI) | Fisher p |
|---|---|---|---|---|
| README primary | 18/42 | 45/84 | -10.7 pp [-28, +8] | 0.34 |
| **Authors' stated test** | **25/42 (60%)** | **58/84 (69%)** | **-9.5 pp [-28, +9]** | **0.32** |
| Same, requiring drop and recovery | 22/42 | 45/84 | -1.2 pp [-16, +16] | 1.00 |
| Drop and recovery, all before the event | 19/42 | 43/84 | -6.0 pp [-22, +11] | 0.57 |

- **This should be the headline.** The 69% rate in controls is close to the paper's 75% hit rate, so that hit rate alone does not show predictive skill.
- **The power claim is too strong.** "Rules out lift above +8 pp" holds only for the README's rule. Other reasonable versions allow up to about +16 pp.

**Conditioning and selection**
- **Storm phase is not matched or disclosed, but it looks minor.**
  - `H_s` relative to the ±36 h maximum is similar (median 0.86 for rogues, 0.89 for controls, p = 0.30), as is time to peak (p = 0.81).
  - Controls were rising slightly faster over the previous 6 h (p = 0.06).
  - Near storm peaks the README rule gives 10/27 against 30/49, so there is still no positive lift.
- **`max AI < 1.85` is acceptable for the `r` test.** It sharpens the contrast, which should favour Azevedo. It is not acceptable for the kurtosis comparison (below).
- **Control timing bug:** CDIP `waveTime` is the sample start, but `verify_non_rogue_control` (line 240) treats it as the midpoint. The checked heave overlaps its own spectrum by a median of only 30%, and by under half for 51% of controls.
- **Controls are 30-minute records.** They are not "non-rogue storm hours", and the rest of each ±36 h window was never checked for rogues.
- **Event-time leakage:** the "[-36h, 0h]" window admits spectra starting up to 15 minutes after the event. The last table row removes this, and the null stands.
- **Statistics:** the p-values behind the FDR ignore pairing and clustering. The JSON's paired Wilcoxon gives p = 0.045 (minimum `r`) and 0.025 (`r(t0) - min`), both opposite to the precursor direction. Report them.

**Red: the kurtosis result is close to a tautology.** Rogue windows are selected for one extreme wave, that wave is removed, and the comparison group is selected for having none. I applied the same recipe to purely linear Gaussian seas (one JONSWAP spectrum):

| | Full → excised (median) | Median drop | Positive drops |
|---|---|---|---|
| Observed rogues | +0.624 → +0.066 | 0.527 | 100% |
| **Linear simulation, AI ≥ 2.2** | **+0.723 → +0.151** | **0.559** | **100%** |
| Observed controls | -0.021 → -0.089 | 0.052 | 100% |
| Linear simulation, max < 1.85 | -0.068 → -0.140 | 0.063 | 100% |

- "Global confirmation" and `p = 7e-20` therefore carry almost no evidential weight.
- Attributing the +0.066 residual to bound-wave nonlinearity is unsupported, since a linear sea leaves a larger one.
- A defensible claim is that the drop is about what a linear sea with one selected extreme wave would produce.

## 3. Is it fair to Azevedo et al.? Partly

**Blue defense**
- The authors wrote: "We have not quantified false positives… but we will do so in future." The README omits this. The study fills a gap they disclosed; it does not expose a hidden error.
- The README never reports their 61/81 result or their actual criterion.
- This is not a replication. It uses AI ≥ 2.2 rather than > 2.0, `H_s` ≥ 2 m rather than > 1 m, and CDIP spectra rather than their FOWD dataset. Only 4 of the 42 rogues come from their stations (three from `098`, one from `166`).
- They also describe accompanying bandwidth and energy changes, which are untested here. The README does acknowledge this.

**Red reply:** the paper says rogues were "consistently preceded" by the pattern and calls it a "more reliable precursor". Testing that against controls is legitimate and useful.

**Court ruling:** "refutation" is not supported. "No detectable standalone lift over matched controls, in energetic seas at AI ≥ 2.2" is. Replace "Fails" and "demonstrates" with wording at that level.

## Required revisions
1. Correct the five CIs and the factual errors in section 1.
2. Make the authors' criterion the primary test, cite 61/81, and label the current rule as narrative-derived.
3. Fix the `waveTime` offset, re-verify the controls and rerun.
4. Add the linear null, and drop "global confirmation" and the bound-wave claim.
5. Disclose storm phase, the 30-minute control check and the paired p-values, and soften the +8 pp claim.
6. Quote the authors' false-positive caveat, and retitle the README and figure.
7. Remove the completed-review claim until the referee files have content, and support or drop "pre-registered".

I expect the `r` null to survive these changes, but item 3 needs a rerun to confirm it.

**VERDICT: REVISE**
