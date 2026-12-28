# Round-3 referee report: text and consistency check

**Most Round-2 corrections are in, but two blocking defects remain.** The generator still contains hard-coded result numbers, and the revised README states two eligibility details wrongly. These are text and generator fixes; no re-analysis is needed.

I tested in a scratch copy (`/tmp/r3ref.t0FB`) and changed nothing in the repo. I did not re-run the full audit this round.

| # | Required correction | Status |
|---|---|---|
| 1a | Non-NA `M_c` range | **Resolved.** It is computed from the JSON, reads 4.3-4.7, and changes when the JSON changes. |
| 1b | Zero hard-coded numbers | **Not resolved** (B1) |
| 2 | Headline, PASS rule, `q<0.0001`, b-value verdict, shared 48 cases | **Resolved.** R=100 km (q = 0.0943) and R=250 km (q = 0.0495) match the JSON. |
| 3 | Eligibility, truncation, overlap and draw qualifications | **Partly resolved.** All four are present, but the eligibility text has errors (B2). |
| 4a | `pal256` ffmpeg step | **Resolved.** The documented steps reproduce the shipped figure pixel for pixel. |
| 4b | Premature Round-2 claim | **Resolved.** It has been removed. |

The README also regenerates byte for byte from the current JSON.

## Blocking defects

**B1. Hard-coded numbers remain in `generate_readme.py`, whose docstring claims "ZERO hard-coded numbers".**

I changed the case counts, draw count, Alaska `M_c` and active-region count in a scratch JSON. These literals did not follow:
- **Line 85:** "2 active regions", although the JSON has `n_active_regions`.
- **Lines 87, 89 and 204:** "200" draws, plus "48 cases" on line 89. The README would then contradict its own summary.
- **Line 178:** `M_c <= 2.2`.
- **Lines 179-180:** "62 cases" and "80 events".
- **Line 197:** "2 North American regions".

Two more are typed in by hand: the `0.1`-unit `M_c` offset and its three regions (line 147), and "885-988 days" (line 195). Astra's Round-2 report had already named the active-region count and the 62/80 labels. Apart from 885-988, the current values are correct.

**B2. The eligibility text has two factual errors.**
- **Control screen reversed (`README.md:11`, generator line 79):** it gives the non-mainshock screen as `[-30d, 0]`. The code excludes an M≥6.5 in the *following* 30 days, `[0, +30d]`, as `README.md:72` correctly says. The README therefore contradicts itself.
- **Wrong Gardner-Knopoff range (`README.md:72`):** "~885-988 days" stops at M8.0, but the primary cases reach M8.3, which gives about 1,010 days. I called this figure correct in Round 2; that was my mistake.

## Non-blocking notes

1. **Overlap is understated.** `README.md:73` mentions shared events only in the 365-day baselines. I count 667 events shared across triplets, 20 of them in more than one triplet's 30-day precursor window.
2. **The eligibility gap could be quantified.** 15 of 96 controls would fail the Gardner-Knopoff screen applied to cases, matching Astra's count.
3. **"Lossless" is wrong for the PNG step (`README.md:84`).** The raw figure has 2,349 colours, and reducing it to 256 alters 3.7% of pixels.
4. **The figure labels the b-value result "FAIL"**, while the README table says "INCONCLUSIVE (FAIL)".

## Required for acceptance

1. Generate the B1 values from the JSON, or remove them from the prose.
2. Change `[-30d, 0]` to `[0, +30d]` on generator line 79.
3. Correct the range to about 885-1,010 days, ideally computed from the case magnitudes.
4. Regenerate the README.

The scientific conclusions are unaffected, and I would accept after a check of those lines alone.

VERDICT: REJECT
