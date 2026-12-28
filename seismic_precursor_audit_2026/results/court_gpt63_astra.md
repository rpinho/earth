# CLEAN_ROOM independent adversarial referee report

**Recommendation — reject in its current form.**

I independently examined the implementation, parsed the complete results JSON, checked the README against it, and recomputed the principal statistics using the seven archived USGS catalogs and matched-window CSV. I did not consult other referee reports or modify any files.

The primary numerical results are reproducible. However, the strict-causality claim, matched-control exchangeability, exact-inference claim, and numerous README numbers fail verification.

## 1. Executive assessment

| Audit criterion | Finding | Assessment |
|---|---|---|
| Precursor and baseline timestamp boundaries | Correct half-open intervals | PASS |
| End-to-end zero leakage | Full-period completeness estimation uses future observations | **BLOCKER** |
| Magnitude completeness | Selected thresholds reproduce, GFT fallback misrepresented | **FAIL** |
| Gardner–Knopoff declustering | Window equations and reported counts reproduce, independence overstated | QUALIFIED |
| 1:2 control construction | Mechanical matching succeeds, asymmetric eligibility introduces confounding | **BLOCKER** |
| Aki–Utsu estimator | Conventional correction implemented, inconsistent magnitude discretization | **FAIL** |
| Permutation inference | Reproducible Monte Carlo procedure incorrectly described as exact | **FAIL** |
| Bootstrap intervals | Numerically reproducible, dependence and small-cluster limitations | QUALIFIED |
| BH-FDR | Correct adjustment of supplied primary p-values | PASS |
| JSON-to-README consistency | Multiple substantial numerical discrepancies | **BLOCKER** |
| Scientific interpretation | Causal, operational and null claims exceed evidence | **BLOCKER** |

## 2. Temporal leakage

### 2.1 Direct event-time leakage — PASS

[`scripts/run_audit.py:184–208`](scripts/run_audit.py#L184) correctly implements

\[
W_{\mathrm{pre}}=[t_0-30d,t_0)
\]

\[
W_{\mathrm{base}}=[t_0-365d,t_0-30d).
\]

The initial mask excludes timestamps at or beyond \(t_0\). The subsequent partition places the exact −30-day boundary exclusively in the precursor window. The mainshock identifier is additionally excluded.

I independently reconstructed all **186 primary windows** from the archived catalogs. Every reported precursor, seven-day and baseline count reproduced.

The baseline duration is correctly calculated as 335 days.

### 2.2 Future-dependent completeness estimation — BLOCKER

[`run_audit.py:456–463`](scripts/run_audit.py#L456) estimates one regional \(M_c\) using the entire 2014–2026 catalog, then applies that threshold retrospectively to every window.

Consequently, observations occurring after the target earthquake influence which earlier earthquakes enter the features.

I reran the supplied completeness estimator using only observations strictly preceding each window's own reference time.

| Observed consequence | Count |
|---|---:|
| Windows with a different historical-only \(M_c\) | 46/186 |
| Cases with a different historical-only \(M_c\) | 13/62 |
| Cases whose included events actually change | 12/62 |
| Controls whose included events actually change | 28/124 |

Examples follow.

| Mainshock | Published \(M_c\) | Historical-only \(M_c\) | Published pre/base | Historical-only pre/base |
|---|---:|---:|---:|---:|
| `usb000tpvj` | 4.6 | 4.7 | 1 / 32 | 0 / 23 |
| `us20005iis` | 4.6 | 4.9 | 12 / 3 | 5 / 3 |
| `us7000n05d` | 4.4 | 4.5 | 7 / 67 | 4 / 33 |
| `us700098qd` | 4.4 | 4.6 | 2 / 10 | 2 / 5 |

This is empirically consequential look-ahead contamination. The timestamp assertion cannot detect it.

A fixed threshold estimated on an independent historical calibration period, or a strictly historical rolling estimator with an explicit matching rule, is required for the claimed causal evaluation.

### 2.3 Future epicenter conditioning affects every metric

The README recognizes this limitation for migration but incorrectly describes inter-event clustering as purely causal.

[`run_audit.py:194–196`](scripts/run_audit.py#L194) first selects earthquakes inside a disk centered on the eventual mainshock coordinates. Every subsequent feature inherits that selection, including the rate ratio, b-value and pairwise clustering.

Pairwise distances eliminate direct dependence on the epicenter **inside the distance statistic**. They retain dependence through spatial event selection.

Furthermore, Haversine distances between latitude/longitude coordinates measure epicentral surface separation. Calling this hypocentral migration is physically inaccurate because depth is absent.

The study supports retrospective, epicenter-conditioned discrimination. It does not establish prospective spatial forecasting performance.

## 3. Magnitude completeness and filtering

### 3.1 Selected thresholds reproduce

I independently reproduced the regional MAXC estimates, selected thresholds, split-period thresholds and JSON filtered-event counts.

The actual downstream filtering at [`run_audit.py:463`](scripts/run_audit.py#L463) correctly enforces the selected threshold, with a negligible floating-point tolerance.

### 3.2 GFT90 silently reports a failed test as successful

[`run_audit.py:84–102`](scripts/run_audit.py#L84) initializes

```python
mc_gft90 = mc_maxc_corr
```

If every candidate fails the goodness-of-fit criterion, this value remains unchanged and is subsequently reported as `mc_gft90`.

**Iceland demonstrates the defect directly.**

| Candidate magnitude | GFT residual |
|---:|---:|
| 4.5 | 10.58% |
| 4.6 | 12.43% |
| 4.7 | 12.81% |
| 4.8 | 16.82% |
| 4.9 | 22.30% |

No eligible candidate achieves the required residual of at most 10%.

Nevertheless, [`audit_results.json:104–113`](results/audit_results.json#L104) reports `mc_gft90 = 4.7`.

The correct GFT result is unavailable or failed. A fallback threshold of 4.7 may be retained if explicitly identified as such.

Iceland contributes no mainshocks, so this particular failure does not change the primary AUROCs. It still invalidates the completeness reporting.

### 3.3 Inconsistent magnitude discretization

The implementation uses three inconsistent conventions.

- Completeness estimation rounds magnitudes to one decimal.
- Catalog filtering uses unrounded magnitudes.
- The b-value calculation applies the same 0.1-unit bin correction to those unrounded magnitudes.

California/Nevada illustrates the scale of the discrepancy.

| Filtering convention | Retained events |
|---|---:|
| Raw magnitude ≥ 1.8 | 80,696 |
| Magnitude rounded to 0.1 ≥ 1.8 | 87,461 |
| Difference | **6,765** |

Among the 80,696 retained California/Nevada events, **59,391** have magnitudes off the assumed 0.1 grid.

Seventeen of the 45 windows entering the primary b-value comparison contain off-grid magnitudes.

The manuscript needs a coherent magnitude-resolution model, including treatment of different magnitude types.

### 3.4 Stationarity is inadequately established

The split-period calculations are descriptive checks. They reveal material differences in Japan, Chile and the Mediterranean.

In particular, the Mediterranean estimate changes from 4.6 to 4.4. Applying 4.4 throughout incorporates events below the earlier period's own estimated completeness threshold.

Regional estimates also do not establish local completeness inside each 150 km disk or during intense seismic sequences.

## 4. Gardner–Knopoff declustering and matched controls

### 4.1 Declustering equations — qualified pass

The distance and time equations in [`run_audit.py:111–120`](scripts/run_audit.py#L111) agree with the commonly implemented Gardner–Knopoff windows, as documented in [OpenQuake](https://docs.openquake.org/oq-engine/3.5/_modules/openquake/hmtk/seismicity/declusterer/distance_time_windows.html).

I independently reproduced the complete retained mainshock set.

| Quantity | Independently verified |
|---|---:|
| Raw M ≥ 6.5 earthquakes | 80 |
| Excluded earthquakes | 18 |
| Retained mainshocks | 62 |
| Matched controls | 124 |

Several qualifications remain.

**Insufficient historical initialization.** At magnitude 6.5, the temporal window is approximately 885 days. At magnitude 8.0, it approaches 988 days. The archive supplies only 365 days of history before January 2015. Early targets may therefore have missing pre-2014 parents.

**Magnitude tolerance.** The claim that a smaller event can never mask a strictly larger earthquake is logically false under `mi >= mj - 0.05`. A sufficiently small magnitude difference permits precisely that outcome. The archived large-event magnitudes happen to avoid this issue.

**Modified declustering.** Previously flagged aftershocks remain eligible as parents. Only M ≥ 6.5 events undergo classification. The smaller-event feature catalog remains clustered. The method should be identified as a specific causal, large-event-only GK variant.

### 4.2 Spatial boundary truncation

The regional catalog rectangles lack explicit spatial padding for the subsequent analysis disks and control-exclusion searches.

I found that:

- **14/62** case centers lie within 150 km of a catalog boundary.
- **25/62** lie within 300 km of a catalog boundary.

Consequently, some feature disks are incomplete and some control exclusions cannot inspect the entire claimed 300 km neighborhood.

Identical case/control coordinates mitigate part of the disk truncation problem. They cannot establish that excluded nearby large earthquakes outside the downloaded rectangle are absent.

### 4.3 Mechanical 1:2 control matching — PASS

I verified identical coordinates, region and selected \(M_c\), exactly two controls per case, and compliance with the specified exclusion buffer within the available catalogs.

The minimum separation between sibling controls was approximately 136.32 days. No primary triplet required buffer relaxation.

### 4.4 Asymmetric control eligibility — BLOCKER

This is the most serious statistical design defect.

[`run_audit.py:495–538`](scripts/run_audit.py#L495) rejects every control occurring within the preceding 365 days following any nearby M ≥ 6.5 earthquake inside 300 km. It also rejects controls with such an earthquake in the following 30 days.

Cases undergo a substantially different eligibility rule based on magnitude-dependent GK windows.

The observed asymmetry is substantial.

| Exposure | Cases | Controls |
|---|---:|---:|
| Previous M ≥ 6.5 within 300 km and 365 days | **14/62** | **0/124** |
| Previous M ≥ 6.5 inside the actual 150 km feature disk during the preceding year | **7/62** | **0/124** |
| Previous M ≥ 6.5 inside the actual precursor window and disk | **2/62** | **0/124** |

For example, `us6000sxwq` has a preceding M7.4 earthquake approximately 25.15 days earlier and 138.8 km away. That earthquake and its surrounding sequence enter the case's precursor features. An equivalent control would be rejected automatically.

The problem extends beyond direct inclusion of large events. Their aftershock sequences affect both numerator and denominator of the rate ratio and can influence migration, clustering and b-values.

The bias need not always increase AUROC. Earlier sequences can elevate the baseline and suppress a case's rate ratio. The direction requires empirical investigation.

**The control design does not establish within-set exchangeability.** A valid matched permutation calculation requires a defensible null under which the case label could be reassigned within each eligible set. The asymmetric history restrictions undermine that assumption.

Future-event exclusion can define a retrospective negative outcome. The historical eligibility rules still need to be aligned across cases and controls.

### 4.5 Sensitivity analyses redraw controls

The README at line 55 attributes the AUROC increase from 0.6739 to 0.7029 to retaining the 18 aftershocks.

I independently replayed control sampling. The undeclustered run preserves only **22 of the original 124 case-associated control timestamps**.

The same random seed does not preserve matching because additional events, rejection attempts and subsampling consume the random-number stream differently.

| Comparison | Rate-ratio AUROC |
|---|---:|
| Original 62 cases and original controls | 0.6739 |
| Same 62 cases with controls from undeclustered run | 0.6513 |
| Original 62 triplets plus the 18 additional triplets | 0.7200 |
| Published undeclustered run | 0.7029 |

Thus, the published +2.9-point comparison combines population changes and control resampling.

The radius sensitivities also change the control exclusion radius, from 200 km to 500 km, because the implementation uses twice the feature radius.

These sensitivity analyses cannot isolate the effects attributed to them.

## 5. Statistical mathematics

### 5.1 Aki–Utsu b-value

[`run_audit.py:53–64`](scripts/run_audit.py#L53) correctly implements the conventional half-bin-corrected estimator

\[
\hat b =
\frac{\log_{10}e}
{\overline M-M_c+\Delta M/2}.
\]

The Shi–Bolt standard-error expression is also algebraically correct.

I reproduced the reported b-values using the implementation's actual magnitude inputs.

However, the half-bin correction is an approximation for discretized magnitudes. The exact geometric-distribution MLE for properly binned observations is

\[
\hat b_{\mathrm{discrete}}
=
\frac{1}{\Delta M}
\log_{10}\left(1+\frac{\Delta M}{\overline M-M_c}\right).
\]

This distinction is documented by [Tinti and Gasperini (2024)](https://cris.unibo.it/retrieve/f8f6a0d6-03be-413e-824d-ea23126faf15/125-Tinti_Gasperini_2024.pdf).

Describing the implementation as the conventional corrected Aki–Utsu estimator is defensible. Claiming exact binned likelihood estimation is not. The inconsistent magnitude discretization identified above is the more consequential problem.

### 5.2 AUROC and permutation tests

The Mann–Whitney rank conversion and handling of ties are correct. The implementation correctly selects one case per retained matched set during each random reassignment.

The plus-one Monte Carlo correction is also correct.

However, [`run_audit.py:347–369`](scripts/run_audit.py#L347) performs **10,000 random permutations**, despite repeated descriptions of exact inference.

I independently computed the complete conditional permutation distributions using dynamic programming over doubled midranks, preserving the actual matched-set sizes and ties.

| Primary metric | Published Monte Carlo p | Exact conditional p | Exact BH q |
|---|---:|---:|---:|
| Rate ratio | 0.00010 | **0.000018526** | 0.000055577 |
| Migration | 0.00830 | **0.008000327** | 0.012000490 |
| b-value drop | 0.75572 | **0.757393856** | 0.757393856 |

The rate-ratio result of 0.00010 is the Monte Carlo resolution floor, corresponding to zero sampled exceedances.

The primary rejection decisions remain unchanged under exact enumeration of the assumed permutation model. That agreement does not resolve the underlying exchangeability defect.

The two-sided calculation also assumes symmetry around 0.5. With uneven matched-set sizes, the conditional permutation expectation can differ from 0.5. For migration, I calculated an expected AUROC of 0.4969364. The two-sided specification requires explicit justification.

### 5.3 Missingness and effective matching

The evaluation code retains sets with one case and at least one finite control. Consequently, the analyses are not uniformly 1:2.

| Metric | Cases | Controls | Complete 1:2 sets | Remaining 1:1 sets |
|---|---:|---:|---:|---:|
| Rate ratio | 62 | 124 | 62 | 0 |
| Migration | 45 | 81 | 36 | 9 |
| b-value drop | 15 | 30 | 15 | 0 |
| Clustering | 36 | 62 | 26 | 10 |

Selection depends directly on local seismic activity, which is itself associated with the tested hypothesis.

The b-value result therefore describes a selected high-activity subgroup. It cannot support a general absence-of-effect conclusion across all 62 mainshocks.

### 5.4 Bootstrap confidence intervals

I independently replayed the random-number sequence and recomputed the bootstrap AUROCs using multiplicity-weighted case/control comparison matrices.

**All primary and diagnostic bootstrap intervals reproduced exactly to the stored precision.** The reported sensitivity intervals also reproduced.

The implementation nevertheless has important inferential limitations.

- I identified **2,302 distinct catalog events** reused across different primary matched sets.
- Of those, 17 appear in precursor windows belonging to multiple sets.
- Resampling triplets independently does not preserve those cross-triplet dependencies.
- The rate and migration analyses have only six active regional clusters.
- The primary b-value analysis has just **two active regional clusters**, California/Nevada and Alaska.

With two clusters, drawing two regions with replacement produces only three distinct regional compositions. The resulting region-bootstrap interval has extremely limited resolution and weak support for nominal 95% coverage.

The arithmetic passes. The implied precision warrants considerably stronger qualification.

### 5.5 BH-FDR

The reverse cumulative-minimum algorithm in [`run_audit.py:268–280`](scripts/run_audit.py#L268) is correct.

For the supplied one-sided primary p-values, the published adjusted values reproduce.

| Metric | Published p | Recomputed BH q |
|---|---:|---:|
| Rate ratio | 0.00010 | 0.00030 |
| Migration | 0.00830 | 0.01245 |
| b-value drop | 0.75572 | 0.75572 |

The code rounds p-values before adjustment. This is unnecessary and should be corrected, although it does not change the reported primary decisions here.

BH adjustment covers three primary tests separately within each specification. It supplies no general multiplicity protection across all diagnostic and sensitivity analyses. Its inferential validity also depends on the validity and dependence structure of the underlying p-values.

## 6. Exact JSON-to-README reconciliation

### 6.1 All seven filtered regional counts are wrong

Compare [`README.md:36–43`](README.md#L36) with [`audit_results.json:19–118`](results/audit_results.json#L19).

| Region | README events ≥ \(M_c\) | JSON and independent recount | README error |
|---|---:|---:|---:|
| California/Nevada | 70,581 | **80,696** | −10,115 |
| Alaska | 94,087 | **104,250** | −10,163 |
| Japan | 4,837 | **3,716** | +1,121 |
| Chile | 6,419 | **5,720** | +699 |
| New Zealand | 1,105 | **889** | +216 |
| Mediterranean | 1,158 | **2,127** | −969 |
| Iceland | 140 | **194** | −54 |
| **Total** | **178,327** | **197,592** | **−19,265** |

The raw total of 317,648 is correct. The filtered total is understated by approximately 9.75%.

### 6.2 Every diagnostic row contains incorrect numbers

Compare [`README.md:24–26`](README.md#L24) with [`audit_results.json:365–511`](results/audit_results.json#L365).

| Diagnostic | Statistic | README | Correct JSON |
|---|---|---:|---:|
| Clustering | Triplet CI | [0.4275, 0.6596] | **[0.4239, 0.6594]** |
| Clustering | Region CI | [0.4275, 0.7195] | **[0.4614, 0.7212]** |
| Clustering | AUPRC | 0.4241 | **0.4284** |
| Clustering | FPR at ≥50% recall | 48.4% | **46.8%** |
| Seven-day rate | Triplet CI | [0.5171, 0.6844] | **[0.5312, 0.6738]** |
| Seven-day rate | Region CI | [0.5256, 0.6929] | **[0.5479, 0.6371]** |
| Seven-day rate | AUPRC | 0.5173 | **0.5036** |
| Seven-day rate | FPR at ≥50% recall | 40.3% | **38.7%** |
| Poisson Z | Triplet CI | [0.5618, 0.7302] | **[0.5531, 0.7436]** |
| Poisson Z | Region CI | [0.5611, 0.7308] | **[0.5380, 0.7708]** |
| Poisson Z | AUPRC | 0.5784 | **0.5654** |
| Poisson Z | FPR at ≥50% recall | 31.5% | **25.0%** |
| Poisson Z | Recall at ≤10% FPR | 32.3% | **29.0%** |

These discrepancies exceed rounding differences.

The three primary result rows and the displayed sensitivity AUROCs and adjusted p-values agree with the JSON at their published precision.

### 6.3 Incorrect b-value eligibility statement

[`README.md:66`](README.md#L66) states that 15/62 mainshocks achieved \(N_{\mathrm{pre}}\ge10\).

The archived data give the following selection sequence.

| Criterion | Cases |
|---|---:|
| \(N_{\mathrm{pre}}\ge10\) | **21** |
| Additionally \(N_{\mathrm{base}}\ge20\) | **19** |
| Additionally at least one eligible matched control | **15** |

The README conflates the raw count threshold with the final matched analysis population.

### 6.4 Omitted sensitivity

The dense-catalog subgroup analysis is present in the JSON but absent from the README sensitivity table.

| Dense CA/NV + Alaska subgroup | AUROC | One-sided p |
|---|---:|---:|
| Rate ratio | 0.5970 | 0.13989 |
| Migration | 0.5509 | 0.28227 |
| b-value drop | 0.4378 | 0.75402 |

This subgroup contains only 19 cases for the rate analysis. Its results are relevant to claims of robustness across catalog quality and should be disclosed with appropriate uncertainty.

## 7. Scientific overclaiming

The following statements require substantive revision.

| README claim | Referee assessment |
|---|---|
| “Strictly causal” | Future-dependent completeness and retrospective spatial selection invalidate this characterization. |
| “Statistical foreshock triggering is real” | An observed retrospective association cannot establish physical triggering. |
| “ETAS / Omori-rate” | The statistic is an empirical count-rate ratio with a 0.5 baseline pseudocount. No ETAS model or Omori exponent is fitted. |
| “Purely causal inter-event clustering” | Spatial event selection still uses the future epicenter. |
| “Discrimination collapses to chance” | Failure to reject the null does not establish equivalence to chance. The clustering analysis also uses a different population. |
| “Remains null across every sensitivity check” | The outcome is insufficient evidence for the specified directional alternative. Small sample sizes and wide intervals permit meaningful effects. |
| “Operational false-alarm rates” | The reported FPR is an in-sample conditional rate among selected controls. Operational alarm performance requires prospective evaluation against representative background windows. |
| “Independent mainshocks” | The declustering procedure cannot guarantee independence, particularly with incomplete historical initialization and overlapping event histories. |
| “Exact stratified inference” | The published procedure uses Monte Carlo sampling. |

The 0.5788 rate-ratio average precision is also conditional on the artificial 1:2 case/control prevalence. It cannot be interpreted as real-world earthquake alarm precision.

## 8. Minimum requirements for reconsideration

1. Eliminate future-dependent completeness calibration and rerun all analyses.
2. Correct the GFT fallback and specify consistent magnitude discretization.
3. Fetch sufficient historical and spatial padding for GK classification and control exclusion.
4. Harmonize historical eligibility between cases and controls, with explicit treatment of prior large-event exposure.
5. Preserve shared control timestamps across sensitivity analyses wherever eligible.
6. Reassess uncertainty under overlapping event histories and sparse regional clusters.
7. Use exact conditional permutation distributions or accurately label the Monte Carlo procedure.
8. Regenerate README numerical tables directly from the JSON and include all sensitivity analyses.
9. Restrict conclusions to retrospective associations supported by the corrected design.

**Bottom line.** The code produces reproducible retrospective discrimination statistics, and the primary rate-ratio association merits further investigation. The present design cannot substantiate its advertised zero-leakage, exchangeable-control or operational conclusions. The numerous independently confirmed README discrepancies alone are sufficient grounds for rejection under the requested standard.

VERDICT: REJECT