# Round-2 referee report: seismic_precursor_audit_2026 (v2)

**The science now holds, but I can't certify criterion 4.** The README's `M_c` range outside California/Nevada and Alaska contradicts its own table. That is a one-line text fix, with no re-analysis needed.

I worked on a scratch copy and changed nothing in the repo:
- **Replay:** I re-ran the audit's own functions and seeds in parallel pieces, not `run_audit.py` end to end. All 800 JSON values compared matched, and the matched-window CSV was identical.
- **Independent check:** my own implementation reproduced the three primary AUROCs, exact p-values and q-values.

## Round-1 defects

| # | Item | Status |
|---|---|---|
| 1 | 2014-only `M_c`, GFT90 flag, rounding, exact b-value estimator | **Resolved** |
| 2 | Symmetric eligibility, 200 draws, fixed controls | **Resolved** |
| 3 | Exact p-values, BH-FDR on unrounded p | **Resolved** |
| 4 | 100% JSON-to-README consistency | **Not resolved** |
| 5 | Honest framing | **Resolved**, wording notes below |

**1. Completeness and b-value**
- Calibration uses only pre-2015 events, and New Zealand's GFT90 failure is now reported as a failure.
- Rounding comes before filtering, and the b-value formula is the correct discrete estimator.

**2. Controls**
- Within the archived catalogs, no case or control has an M≥6.5 within 300 km in the prior 365 days. No control has one in the following 30 days.
- Controls are reused unchanged for the 100 km, 250 km, shallow and dense-catalog runs.
- Against a global USGS M≥6.5 list from 2011, no case has a missed prior event or missed Gardner-Knopoff parent. One of 96 controls (`us10003y71_ctrl1`, Japan) has a prior event outside the download box, which is negligible.

**3. Inference**
- With random control windows posing as cases, p < 0.05 occurred in 6.0% (rate ratio) and 4.5% (migration) of 400 trials. The test is therefore well calibrated.

**5. Framing**
- The design is described as retrospective and epicenter-conditioned, migration is marked FAIL, and the b-value result is called inconclusive.

## Blocking defect

**B1. The README gives a wrong `M_c` range (`README.md:71`, hardcoded at `generate_readme.py:167`).**
- It says `M_c = 4.4-4.8` outside California/Nevada and Alaska.
- The JSON and the README's own table give **4.3 to 4.7**: Mediterranean 4.3, Chile and New Zealand 4.4, Japan and Iceland 4.7.
- If 4.4-4.8 is meant as a literature value for the global catalog, it needs a citation and separate wording.
- It affects no result. But Round 1 required every README number to come from the JSON, and this one doesn't and is wrong.

The other hardcoded figures (191/200, 11 cases, 62, 80, 1.8, 2.2, 885-988 days) are correct. They should still be generated from the JSON.

## Does the rate-ratio result hold?

Mostly yes. I drew 200 fresh control sets with my own code:

| Setup | Median AUROC | Draws with q < 0.05 |
|---|---:|---:|
| Primary (150 km) | 0.641 | 92.5% |
| Radius 100 km | 0.624 | 82.5% |
| Radius 250 km | 0.616 | 73.0% |
| `M_c` raised by 0.2 / 0.3 / 0.5 | 0.644 / 0.614 / 0.625 | 97.0% / 84.5% / 94.0% |
| Without Mediterranean (weakest region drop) | 0.613 | 57.0% |
| Dense catalogs only (15 cases) | 0.649 | 8.0% |

Migration stays weak throughout, passing in 6.5% of draws in the primary setup.

## Non-blocking corrections

1. **"SURVIVES robustly" is too broad.** It holds across control draws. With the seeded controls, 100 km fails (q = 0.094) and 250 km barely passes (q = 0.0495). Say this in the headline, not only in the table.
2. **The figure step is misdescribed.** `plot_audit_figure.py` writes `..._raw.png`, not the `..._pal256.png` the README claims. The conversion step is missing. The figure's numbers do match the JSON.
3. **The court statement is premature.** `README.md:85` says all blocking defects were fixed and re-audited, but both v2 court files were empty when I checked.
4. **The PASS rule is undisclosed.** The code also requires at least 80% of draws to pass, which the README never states.
5. **Some thresholds may be low.** Selected `M_c` is 0.1 below the 2015-26 estimate in Chile, New Zealand and the Mediterranean. The README tabulates this without comment; my raised-`M_c` runs suggest it doesn't matter.
6. **Smaller wording points:**
   - Show `q=0.0000` as `q<0.0001`.
   - Mark the b-value table verdict "inconclusive", not just "FAIL".
   - Say that all 200 draws share the same 48 cases.

## Required for acceptance

Correct the `M_c` range, preferably by generating it from the JSON, then regenerate the README. I would then accept on a text check alone. Corrections 1 to 3 should go in the same edit.

VERDICT: REJECT
