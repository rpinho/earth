# Round-2 CLEAN_ROOM adversarial referee report

**Recommendation — reject pending targeted corrections.** V2 resolves most of the serious Round-1 defects. The primary numerical results reproduce independently, and the revised interpretation is substantially more defensible. Two blocking issues remain under the requested acceptance standard.

I independently reconstructed the analysis from the seven archived USGS catalogs, verified their checksums, recomputed the matched-window features, evaluated the exact permutation distributions using integer-count arithmetic, replayed the 200 control draws, and checked the bootstrap intervals and README generation. No repository files were modified.

## 1. Acceptance checklist

| Criterion | Assessment |
|---|---|
| Strictly historical 2014 Mc calibration | **PASS** |
| Explicit GFT90 success/failure and fallback | **PASS** |
| Consistent magnitude rounding and discrete b-value MLE | **PASS** |
| Symmetric 365-day/300-km exclusion | **PASS within archived coverage** |
| Full historical case-control exchangeability | **BLOCKER** |
| 200-draw control robustness | **PASS** |
| Fixed controls across sensitivities | **PASS** |
| Exact conditional DP and unrounded-p BH adjustment | **PASS with minor qualification** |
| Fully programmatic JSON-to-README numerical consistency | **BLOCKER** |
| Dense subgroup and b-value attrition disclosure | **PASS** |
| Retrospective geophysical framing | **PASS with qualifications** |

## 2. Independent numerical reproduction

All 144 primary matched windows reproduced, including their timestamps, coordinates, event counts, discrete b-values and spatial features.

The independently reconstructed selection sequence is **80 raw mainshocks → 62 GK-declustered → 48 symmetric-eligible → 96 matched controls**.

### Primary inference

| Metric | Cases / controls | AUROC | Exact one-sided p | BH q |
|---|---:|---:|---:|---:|
| Foreshock rate ratio | 48 / 96 | 0.5972 | 0.010901 | 0.032703 |
| Epicentral migration | 33 / 63 | 0.5863 | 0.071315 | 0.106972 |
| b-value drop | 11 / 22 | 0.4091 | 0.800380 | 0.800380 |

All reported primary, diagnostic and sensitivity permutation probabilities reproduced to numerical precision using the archived scoring convention. The bootstrap intervals and operating metrics also reproduced.

### Control-resampling robustness

| Metric | Median AUROC | 2.5–97.5% range | Draws passing BH |
|---|---:|---:|---:|
| Rate ratio | 0.6421 | 0.5973–0.6807 | 191/200 |
| Migration | 0.5676 | 0.4916–0.6534 | 18/200 |
| b-value drop | 0.4194 | 0.2973–0.5621 | 0/200 |

The migration downgrade is justified. The b-value result is correctly described as inconclusive.

## 3. Blocking defects

### B1. Historical eligibility remains asymmetric beyond 365 days

The specified 365-day exclusion is correctly implemented in both arms. All 48 cases and 96 controls satisfy it within the available catalogs.

However, [run_audit.py:627](scripts/run_audit.py#L627) additionally requires cases to survive Gardner–Knopoff classification. [Control sampling](scripts/run_audit.py#L504) imposes no corresponding longer-term restriction.

I applied the same GK parent criterion to each control using its matched mainshock magnitude as the hypothetical target magnitude.

**15 of 96 primary controls would fail that additional historical criterion.** Thirteen occur inside the GK shadow of their own matched mainshock.

For example, the first control of `nc75095651` occurs approximately 714 days after its M7.0 case at identical coordinates. The corresponding GK temporal window is approximately 918 days.

An independent sensitivity replacing GK-ineligible controls while preserving eligible controls produced the following results across 200 draws.

| Design | Median rate AUROC | BH passes |
|---|---:|---:|
| Published v2 | 0.6421 | 191/200 |
| Additional matched GK eligibility | 0.6376 | 183/200 |

The rate association survives this correction encouragingly. Nevertheless, the README's claim that historical eligibility bias has been eliminated is too strong, and within-set exchangeability remains insufficiently established.

### B2. README generation is not fully programmatic

The archived README regenerates **byte-for-byte** from the generator. All numerical result tables agree with the JSON at their displayed precision.

However, the stronger requirement of fully programmatic numerical reporting fails.

| Location | Remaining defect |
|---|---|
| [generate_readme.py:61](scripts/generate_readme.py#L61) | `191/200` is hard-coded. |
| [generate_readme.py:63](scripts/generate_readme.py#L63) | Two active regions are hard-coded. |
| [generate_readme.py:150–151](scripts/generate_readme.py#L150) | Sensitivity labels hard-code 62 and 80 cases. |
| [generate_readme.py:167](scripts/generate_readme.py#L167) | Hard-coded regional Mc range and b-value sample counts. |

I tested the generator in memory with a modified success fraction of 0.90. It produced the contradictory text **“90.0% (191/200)”**.

There is also an existing numerical inconsistency in [README.md:71](README.md#L71). The reported non-North-American Mc range is `4.4–4.8`, whereas the selected regional values in the JSON span **4.3–4.7**.

Finally, [README.md:85](README.md#L85) declares that all blocking defects were fixed and re-audited. Both referenced Round-2 reports were empty at inspection time. The conclusion of independent review should not be predetermined by the generator.

## 4. Other material qualifications

### Spatial and historical coverage

The Round-1 padding requirement remains unresolved.

- **13/48** primary centers have truncated 150-km feature disks.
- **22/48** have truncated 300-km exclusion neighborhoods.
- Eight primary cases lack sufficient archived history even for the GK duration associated with their own magnitude.

I repeated the analysis using only the 26 centers with complete 300-km spatial coverage.

| Rate-ratio result | Full sample | Interior subset |
|---|---:|---:|
| Primary AUROC | 0.5972 | 0.5899 |
| Primary exact p | 0.010901 | 0.061451 |
| Primary BH q | 0.032703 | 0.184352 |
| 200-draw median AUROC | 0.6421 | 0.6145 |
| Draws passing BH | 95.5% | 20.5% |

This is an exploratory sensitivity. Reduced power and changed geographical composition prevent attribution of the difference specifically to boundary bias. It nevertheless warrants disclosure.

### Completeness and b-value estimation

The historical calibration fix is genuine. The descriptive post-2014 Mc calculation does not influence filtering.

New Zealand correctly fails GFT90, with its best eligible residual approximately 10.166%. Iceland now legitimately passes using 2014 alone, with a residual approximately 9.995%.

The discrete geometric MLE is correct. The b-value attrition sequence independently reproduces as **48 → 13 → 12 → 11**.

Local completeness remains uncertain. Applying the same estimator within individual 150-km disks using only 2014 data produced higher local Mc estimates in eight of 26 estimable locations. Regional calibration should be acknowledged as an approximation.

### Exact inference and numerical precision

The DP recurrence is correct, including unequal matched-set sizes. BH receives unrounded primary p-values.

Two minor numerical issues remain.

- Mathematically identical rate ratios can acquire different floating-point ranks. Correcting one such tie changes primary rate AUROC from 0.5972 to 0.5973 and p from 0.010901 to 0.010771. The decision is unchanged.
- The undeclustered rate-ratio sensitivity displays `q=0.0000`, although the actual adjusted probability is approximately \(1.2982\times10^{-7}\). Scientific notation would avoid suggesting a zero probability.

### Dependence and uncertainty

I identified **667 distinct catalog earthquakes reused across primary matched sets**, including 20 appearing in multiple precursor windows. The triplet bootstrap and independent within-set permutation model do not preserve all these dependencies.

Suppressing the two-region b-value bootstrap interval is appropriate. The remaining intervals still warrant explicit dependence and small-cluster qualifications.

## 5. Scientific interpretation

The principal Round-1 overclaims have been corrected.

- Retrospective epicenter-conditioned discrimination is explicitly acknowledged.
- Epicentral migration is correctly classified as failed and non-robust.
- The b-value result is appropriately inconclusive.
- The dense CA/NV + Alaska result is disclosed alongside the headline finding, with AUROC 0.6244 and exact p 0.078121.
- Conditional operating characteristics are distinguished from prospective earthquake-alarm performance.
- Unsupported ETAS and physical-triggering claims have been removed.

The defensible scientific conclusion is that the empirical rate ratio exhibits a reproducible retrospective association across most control draws under the specified design. Its robustness to catalog coverage and broader eligibility choices remains incompletely established.

## 6. Required corrections for acceptance

1. Harmonize the additional GK historical eligibility criterion or justify and explicitly qualify the resulting exchangeability assumption.
2. Remove hard-coded numerical findings from the README generator and correct the Mc range.
3. Address spatial and temporal catalog padding, or report the corresponding coverage-restricted sensitivity and narrow the claims.
4. Disclose cross-triplet dependence and distinguish control-draw robustness from independent replication.
5. Remove the premature declaration of successful Round-2 adjudication.

**V2 is a substantial improvement.** The rate-ratio association merits continued investigation, and the central statistical calculations are reproducible. The remaining eligibility asymmetry and demonstrably incomplete programmatic reporting prevent unconditional acceptance under the requested standard.

VERDICT: REJECT