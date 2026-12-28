# Round-4 referee report: final sign-off check

**All three fixes you listed are in place. I still can't sign off, because one Round-3 blocking item isn't on your list and is still open.** Astra's blocker 2 required either padded catalogs or disclosure of the coverage-restricted sensitivity. The README does neither, and that sensitivity weakens the headline PASS.

I tested in a scratch copy and changed nothing in the repo. The README regenerates byte for byte.

## Your three items

| # | Item | Status |
|---|---|---|
| 1 | No hard-coded result numbers | **Fixed.** I changed every number in the JSON and the case magnitudes in the CSV, and every reported result followed. This covers all seven named variables and the GK range (885-1010 became 898-1025). Only design constants, dates and labels stayed fixed. |
| 2 | Control exclusion `[0, +30d]` | **Fixed.** `README.md:11`, `README.md:72` and the audit code agree, and no `[-30d, 0]` control screen remains. |
| 3 | Qualifications | **Fixed as you worded them.** `README.md:72-73` covers approximate exchangeability, unpadded boundaries, and overlap in both baseline and precursor windows. `README.md:84` now says "quantize", and the shipped PNG is an indexed 256-colour file. |

## Remaining blocking defect

**The README doesn't report that the foreshock result weakens when boundary-truncated cases are removed.** `README.md:72` says only that results are "conditional on the archived regional bounding boxes". I reproduced Astra's figures and added the 150 km row:

| Cases kept | N | Primary AUROC | Primary `q` | Draws with `q < 0.05` |
|---|---:|---:|---:|---:|
| All (published) | 48 | 0.5972 | 0.0327 | 95.5% |
| Complete 150 km disk | 35 | 0.5833 | 0.0654 | 90.0% |
| Complete 300 km neighbourhood | 26 | 0.5899 | 0.1844 | 20.5% |

- **Why it blocks:** neither subset meets the README's own PASS rule, which needs primary `q < 0.05` and at least 80% of draws. This unfavourable result has been known since Round 2, but appears only in the court transcripts.
- **What it doesn't show:** this isn't evidence that truncation created the signal, since AUROC barely moves. Lower power explains part of the drop: random 26-case subsets passed in 57.5% of draws. The 20.5% is lower still, so power may not be the whole explanation.

**Required fix:**
1. Add both subsets to `run_audit.py` and the JSON.
2. Report them in the sensitivity table, and update the "All Six" heading and the "6 sensitivities" comment.
3. Qualify the headline, for example "mixed across radii and catalog-coverage restrictions".

The primary analysis doesn't need to change.

## Non-blocking notes

1. **Fixed wording:** "SURVIVES", "FAILS" and the active-region names in the headline prose are typed in, so they wouldn't follow a changed result.
2. **Figure script:** `plot_audit_figure.py` hard-codes the `N=` labels and "200-draw". The figure also says "FAIL" for the b-value, where the README says "INCONCLUSIVE (FAIL)".
3. **GK history:** `README.md:72` mentions only "early-2015 targets". Eight of the 48 cases lack enough archived history for their own GK window, which could be stated.

I would accept once the coverage sensitivity is reported. If you consider the generic boundary caveat enough, that is a decision to overrule Astra's blocker, and the README should say so.

VERDICT: REJECT
