# Adversarial referee report — Global Rogue Wave Atlas 2026

**Recommendation: Major revision.**

The atlas contains a potentially valuable observational result, but its two headline scientific conclusions exceed what the experimental design establishes.

The Azevedo spectral mathematics is correct. The temporal implementation, control selection, statistical inference, and interpretation require substantial revision. The kurtosis result is particularly vulnerable to mechanical selection bias, which I reproduced independently using purely Gaussian synthetic seas.

I audited all five Python scripts, all four JSON files, the checksum manifest, README.md, and the rendered figure. I independently recalculated the principal statistics from the individual matched records, checked the published Azevedo paper, and examined the neighboring Ocean Station Papa waveform data.

All four SHA-256 checksums pass. I could not independently replay the entire remote waveform acquisition, so findings concerning the underlying measurements are distinguished from findings established directly by the archived data and code.

## 1. Summary of findings

| Component | Assessment |
|---|---|
| Azevedo Eq. 1–2 mathematics | **PASS** |
| Frequency units and bandwidth integration | **PASS**, with missing-data caveats |
| Spectral time alignment | **FAIL — critical** |
| Fidelity to Azevedo's published statistical test | **FAIL — critical** |
| Same-deployment matching | PASS for archived pairs |
| Representative non-rogue control selection | **FAIL — major** |
| Station-clustered bootstrap arithmetic | PASS |
| Matched statistical inference | **Incomplete** |
| README numerical consistency | **FAIL — five incorrect confidence intervals** |
| Uniform global detection protocol | **FAIL** |
| Physical QC implementation | **Several substantive defects** |
| Geographic classification | **FAIL** |
| Observed kurtosis reductions | PASS descriptively |
| Physical interpretation of kurtosis reductions | **FAIL — critical** |
| Global confirmation claim | **Unsupported** |

---

# 2. Azevedo et al. Eq. 1–2

## 2.1 Mathematical implementation is correct

**File:** `scripts/azevedo_r_matched_control_test.py`, lines 93–108.

I checked the implementation against the published [Azevedo et al. (2026), Ocean Science, 22, 367–386](https://os.copernicus.org/articles/22/367/2026/).

The implemented quantity is

\[
m_j=\sum_i f_i^j S_i\Delta f_i,
\qquad
\bar T=T_{m01}=\frac{m_0}{m_1},
\]

\[
\tau=\frac{\bar T}{2},
\]

\[
r=\frac{\left|\sum_i S_i\Delta f_i
e^{\,2\pi i f_i\tau}\right|}{m_0}.
\]

This agrees with the paper.

| Quantity | Implementation | Verdict |
|---|---|---|
| Frequency | Hz | Correct |
| Spectral density | m²/Hz | Correct |
| Bin width | `waveBandwidth`, Hz | Correct |
| \(m_0\) | \(\sum S_i\Delta f_i\) | Correct |
| \(m_1\) | \(\sum f_iS_i\Delta f_i\) | Correct |
| Mean period | \(m_0/m_1\) | Correct |
| Lag | \(T_{m01}/2\) | Correct |
| Phase | \(2\pi f\tau\) | Correct |
| Normalization | Divide by \(m_0\) | Correct |

CDIP metadata confirms the frequency and bandwidth units and spectral-density convention. [CDIP spectral metadata](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/realtime/187p1_rt.nc.html)

I independently tested the function on six archived Papa spectra against a separately implemented complex-exponential calculation. Maximum absolute disagreement was **\(2.22\times10^{-16}\)**.

A monochromatic spectrum returned \(r=1\), and an equal-energy two-frequency cancellation example returned approximately zero.

**There is no missing \(2\pi\), incorrect frequency conversion, or bandwidth weighting error here.**

## 2.2 Spectral validity caveats

Lines 96–99 silently replace negative and nonfinite spectral densities with zero.

This can change both the estimated mean period and the correlation for incomplete spectra.

Other omissions include:

- No explicit validation of frequency-cell widths.
- No spectral-bin QC using `waveFrequencyFlagPrimary`.
- No check of reconstructed \(4\sqrt{m_0}\) against the corresponding reported spectral height.
- No minimum spectral-energy coverage requirement.
- No harmonization of instrument-dependent frequency bands.

The inventory contains **163 deployments with 64 frequency bins and 46 with 100 bins**. The equation remains valid across both, but comparable spectral support needs verification.

---

# 3. Critical temporal leakage

## 3.1 The implemented precursor window is different from the published README window

**File:** `azevedo_r_matched_control_test.py`, lines 114 and 125.

```python
pre36 = valid & (t_rel_h >= -36.5) & (t_rel_h <= 0.25)
```

The actual interval is

\[
[-36.5\,\mathrm h,+0.25\,\mathrm h].
\]

The README repeatedly claims \([-36,0]\).

The same expansion applies to the shorter windows.

| Advertised | Implemented |
|---|---|
| −36 to 0 h | −36.5 to +0.25 h |
| −24 to 0 h | −24.5 to +0.25 h |
| −12 to 0 h | −12.5 to +0.25 h |
| −6 to 0 h | −6.5 to +0.25 h |

This is consequential for an early-warning claim.

## 3.2 CDIP `waveTime` denotes the spectral sample start

CDIP explicitly documents `waveTime` as the UTC sample start time. Spectral processing intervals are supplied through `waveTimeBounds`.

See the archive examples for [1,600-second spectra](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/archive/100p1/100p1_d18.nc.html) and [1,800-second spectra](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/archive/233p1/233p1_d02.nc.html).

The script uses

```python
t_rel_h = (wt_sub - t_center) / 3600.0
```

without fetching the interval bounds.

Consequently:

- A spectrum timestamped immediately before a rogue crest may contain the rogue wave and subsequent observations.
- A spectrum beginning 15 minutes after the crest can be admitted.
- With a 1,600-second analysis interval, admitted data can extend approximately **41 minutes 40 seconds after the event**.
- With a 1,800-second interval, the potential extension reaches 45 minutes.

The purported precursor can therefore contain information from the outcome itself.

**Required correction:** In the causal analysis, include only spectral intervals whose end time precedes the decision time, with an explicitly specified forecast lead.

## 3.3 Case and control time origins are asymmetric

Cases are anchored to the individual rogue crest. Controls are anchored to a spectral start timestamp.

The control heave extraction uses, at line 240,

```python
t_w0 = round((t_ctrl - 900.0) / 1800.0) * 1800.0
```

This introduces a Python half-to-even rounding problem.

Among the 84 archived controls:

- 58 spectral timestamps lie exactly on half-hour boundaries.
- 29 of those controls use a heave block starting at the anchor.
- 29 use the preceding heave block.
- The remaining 26 have irregular offsets.

For some controls, the spectrum anchoring the analysis starts when the verified non-rogue heave interval ends.

This undermines the temporal comparability of the groups.

A defensible design would anchor both classes to equivalent heave-block boundaries or assign controls matched pseudo-event offsets.

## 3.4 Additional timing defects

- `r_at_t0` uses the nearest valid timestamp without a maximum permissible distance.
- The strict test uses `rw[-1]`, which need not equal the nearest-to-zero value.
- These two strict definitions happen to agree in the saved dataset, but agreement is not guaranteed.
- The hourly composite averages every spectral estimate within ±0.6 hours. This is overlapping smoothing, despite the comment describing interpolation.
- A control can qualify with only 40 pre-event blocks.
- The archived control series include records with just 58 and 60 pre-event blocks, and several incomplete post-event curves.
- The deployment selection requires only six hours of subsequent spectral availability, despite the advertised 36-hour post-event composite.

Twenty cases and 77 controls contain 74 pre-event spectral records. A complete regular half-hour grid over exactly 36 hours inclusive contains 73.

The raw spectral timestamps and interval bounds are absent from the result JSON, preventing exact retrospective correction.

## 3.5 Probable historical filter-delay error

**File:** `sweep_cdip_deep_scale.py`, lines 117–119 and 315.

The delay subtraction convention is correct when the metadata is valid.

However, CDIP's own [CDIPpy implementation](https://ucsd-sio-cdip.github.io/CDIPpy/api/) explicitly handles historical Mark I filter-delay fill values as zero.

The atlas does not.

For event `087p1_d01`, reconstructing the time base from the stored crest index gives

\[
t_{\mathrm{crest}}-\frac{i_{\mathrm{crest}}}{f_s}
=\text{1995-10-12 08:16:39.990 UTC}.
\]

The [deployment metadata](https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/archive/087p1/087p1_d01.nc.html) gives coverage beginning at 08:00 UTC and specifies a filter-delay fill value of `-999.99`.

The difference is exactly **999.99 seconds**.

This strongly indicates that the missing filter delay was subtracted as a real negative delay. Verify the native scalar metadata before retaining this event and its controls.

---

# 4. Matched-control selection bias

## 4.1 What genuinely passes

I independently checked the archived pairs.

| Check | Result |
|---|---:|
| Matched cases | 42 |
| Controls | 84 |
| Cases with exactly two controls | 42/42 |
| Distinct station identifiers | 31 |
| Distinct deployments | 32 |
| Maximum control AI | 1.8194 |
| Maximum spectral-height mismatch | 9.68% |
| Exact reported spectral-height matches | 59/84 |
| Minimum same-deployment control-to-case separation | 74.07 h |
| Minimum same-deployment control-to-control separation | 75.50 h |

The archived results satisfy their principal spectral-height and separation constraints.

## 4.2 The controls are unusually quiet conditional on wave height

**File:** `azevedo_r_matched_control_test.py`, lines 268–272.

```python
if max_ai >= 1.85:
    return None
```

The case definition requires \(AI\ge2.20\), whereas controls require every wave to remain below 1.85.

The entire intermediate population is excluded.

This matters because crest-trough correlation, bandwidth, wave period, spectral shape, and the number of waves per block can influence the distribution of maximum AI.

Conditioning on a low maximum therefore alters the distribution of the predictor being tested.

The bias direction for the inverted-peak result cannot be determined from the current data. It may exaggerate or attenuate group differences.

The reported **53.6%** is the prevalence among specially selected low-maximum controls. Calling it the generic storm baseline is unsupported.

**Required sensitivity analyses**

- All eligible blocks with maximum AI below 2.20.
- Maximum AI below 2.00.
- Maximum AI below 1.85.
- The excluded intermediate group separately.
- Random or risk-set sampled controls with no unusually low maximum requirement.

## 4.3 Hs matching is less uniform than advertised

The initial match uses `hs_cdip_m`. The subsequent raw-heave acceptance criterion is ±20% of the **case spectral target**, rather than ±15% of the case time-domain height.

I found:

| Diagnostic | Result |
|---|---:|
| Controls with raw \(H_s<2.0\) m | **4** |
| Minimum control raw \(H_s\) | 1.9014 m |
| Raw-height matches outside ±15% | **3** |
| Largest negative raw-height mismatch | −16.54% |
| Largest positive raw-height mismatch | +16.07% |
| Median absolute raw-height mismatch | 3.47% |

The spectral matching is reasonably tight. The claimed uniform raw-height eligibility is false.

As a sensitivity check, removing complete matched sets containing any raw-height failure leaves **37 cases and 74 controls**, with primary hits of **16/37 versus 41/74**.

The qualitative negative direction persists in this subset.

## 4.4 Matching Hs may condition on the rogue itself

The case block's significant height contains variance contributed by the extreme wave.

Matching the resulting height can select controls whose underlying background sea state is stronger than that of the cases.

This can induce association through a shared outcome-dependent matching variable.

Repeat the analysis using strictly antecedent spectral height, an independent surrounding estimate, and a sensitivity estimate excluding the extreme cycle.

## 4.5 Case and control sampling frames differ

Cases are discovered within the largest 12-hour storm segments, selected around up to 14 deployment-specific high-Hs peaks.

Controls are searched throughout the deployment.

Consequently, height-matched cases and controls need not occupy equivalent storm phases.

Other uncontrolled variables include:

- Storm growth and decay.
- Antecedent Hs trajectory.
- Wind-sea versus swell partition.
- Season.
- Peak and mean wave periods.
- Number of waves per block.
- Directional spreading.
- Relative depth.
- Storm duration and storm identity.

Of the 84 controls, **72 occur in a different calendar month from their case**, and 21 differ by at least three months using circular calendar distance.

Same-deployment matching is useful but insufficient to establish equivalent storm dynamics.

## 4.6 The missing 43rd event

The excluded event is identifiable exactly.

| Field | Value |
|---|---|
| Station | Satan Shoal, Florida |
| Deployment | `244p1_d07` |
| Timestamp | 2026-05-26T11:11:20Z |
| AI | 2.2127 |
| Wave height | 4.6823 m |
| Block Hs | 2.1161 m |

The retained event is at **11:11:13Z**, only **6.640625 seconds earlier**.

Both events share the same 30-minute block.

Therefore, the 43 CDIP wave detections correspond to **42 distinct CDIP event blocks**.

Using one representative per block is scientifically defensible. The implementation does not explicitly enforce this rule. It greedily allocates controls in event order, and silently discards events for which processing or matching fails.

The exact exclusion mechanism is unrecorded.

More seriously, both Satan Shoal records contain physically impossible centered heights.

| UTC | `hs_cen_m` | `ai_cen` |
|---|---:|---:|
| 11:11:13 | **897.4700** | 0.0053 |
| 11:11:20 | **867.4591** | 0.0054 |

The centered-height calculation at `sweep_cdip_deep_scale.py:310–313` ignores the validity mask and can incorporate fill values.

The event block may still contain genuine waves. Its surrounding record requires direct inspection before publication.

## 4.7 Storm independence

Two retained `098p1_d23` events are separated by only **32.47 hours**. Their precursor histories overlap.

The 72-hour exclusion applies to controls relative to detected events and other controls, without enforcing equivalent case-to-case independence.

I also found two California controls from different stations at exactly `2025-03-14T04:00:00Z`.

Station clustering accounts for within-station dependence but cannot resolve shared storms across neighboring stations.

The correct unit should be explicitly defined as a wave, block, station-event, or independently identified meteorological storm.

---

# 5. Statistical inference

## 5.1 Recalculation of the primary result

The archived contingency table is:

| | Inverted peak | No inverted peak |
|---|---:|---:|
| Cases | 18 | 24 |
| Controls | 45 | 39 |

Independent recalculation gives:

- Case prevalence **42.8571%**
- Control prevalence **53.5714%**
- Difference **−10.7143 percentage points**
- Marginal odds ratio **0.6500**
- Fisher exact \(p=0.3447846\)
- BH-adjusted \(q=0.5746410\)
- Station bootstrap interval **[−27.91, +7.69] pp**

These agree with the archived results.

## 5.2 The primary p-values ignore the matched design

The principal statistical tests are:

- Ordinary Fisher exact tests for binary outcomes.
- Ordinary Mann–Whitney tests for continuous outcomes.

Neither incorporates matched-set dependence or repeated station sampling.

The script additionally computes paired Wilcoxon tests and cluster bootstrap quantities, but the README emphasizes the unpaired results.

I independently calculated the conditional matched odds ratio for the primary outcome:

\[
\widehat{OR}_{\rm conditional}\approx0.630.
\]

The direction is similar. Nevertheless, the appropriate primary inference should use matched conditional logistic regression or a suitably clustered matched-set randomization procedure.

The current AUROCs also pool comparisons across unrelated stations and deployments.

For example, instantaneous \(r\) has pooled AUROC **0.483**, whereas its within-set concordance is **0.524**. Neither demonstrates convincing discrimination, but the distinction matters.

## 5.3 Bootstrap

The supplied station-clustered bootstrap reproduces exactly from the saved pair order and random seed.

Its limitations include:

- Only 31 station clusters.
- Dependence between stations exposed to the same storm.
- Percentile intervals without explicit small-cluster calibration.
- Results depending on asynchronous deployment completion order.
- A bootstrap tail-count calculation that should not be interpreted as an exact null-hypothesis test.

The README claims that the primary interval rules out positive lift exceeding eight percentage points.

That statement is too strong.

My 100,000-replicate recomputations yielded upper endpoints around **+7.9 to +8.1 pp**, depending on seed.

Even a perfectly estimated bootstrap interval would remain conditional on the selected control population, timing definition, and sampling assumptions.

## 5.4 BH-FDR

The BH implementation is mathematically correct. I reproduced the ten adjusted values.

However:

- The input p-values come from predominantly unmatched tests.
- The tests are strongly dependent.
- The correction does not cover unreported protocol exploration.
- Failure to reject ten null hypotheses does not establish zero predictive information.

The defensible conclusion is that **none of the ten reported tests reached the specified adjusted significance threshold**.

---

# 6. Exact README versus JSON numerical audit

## 6.1 Aggregate counts

| Quantity | README | Recalculated | Status |
|---|---:|---:|---|
| CDIP deployments swept | 127 | 127 | PASS |
| CDIP hours | 15,324.5 | 15,324.5 | PASS |
| CDIP waves | 7,366,615 | 7,366,615 | PASS |
| CDIP detections | 43 | 43 | PASS |
| IMOS hours | 581.5 | 581.5 | PASS |
| IMOS waves | 268,388 | 268,388 | PASS |
| IMOS detections | 2 | 2 | PASS |
| Combined hours | 15,906.0 | 15,906.0 | PASS |
| Combined waves | 7,635,003 | 7,635,003 | PASS |
| Combined detections | 45 | 45 | PASS |
| Detections per million | 5.89 | 5.893907 | PASS |
| CDIP rejected triggers | 410 | 410 | PASS |
| CDIP raw triggers | 453 | 453 | PASS |
| CDIP rejection percentage | 90.5% | 90.5077% | PASS |
| Maximum acceleration | **0.50g** | **0.5186g** | **FAIL** |

All ten geographic table rows reproduce their archived numeric totals, subject to the geographic classification defects below.

The IMOS JSON reports 38 contributing files. It does not preserve sufficient per-station exposure information to independently confirm that all eight configured stations contributed accepted hours.

The combined figure of 135 also mixes deployments with stations.

## 6.2 QC ledger

The four nonzero CDIP rejection categories and percentages reproduce.

| Category | Count | Recomputed share |
|---|---:|---:|
| Saturation category | 319 | 77.805% |
| Flag/NaN | 68 | 16.585% |
| Spectral mismatch | 22 | 5.366% |
| Low-frequency drift | 1 | 0.244% |

The numerical ledger is correct.

Calling all 410 rejected detections confirmed sensor glitches is unjustified. The IMOS sweep separately reports ten rejected candidates, including nine low-frequency failures and one steepness/depth failure.

## 6.3 Five incorrect continuous confidence intervals

**README lines 92–96 contain five substantive numerical errors.**

I reproduced the archived intervals independently from all 42 matched sets.

| Metric | README 95% CI | Correct JSON/bootstrap 95% CI |
|---|---|---|
| \(r(t_0)\) | [−0.036, +0.025] | **[−0.0276, +0.0190]** |
| Minimum \(r\) | [−0.002, +0.088] | **[−0.0059, +0.0971]** |
| Maximum rebound | [−0.097, −0.003] | **[−0.0910, +0.0086]** |
| \(r(t_0)-r_{\min}\) | [−0.101, +0.002] | **[−0.1026, +0.0060]** |
| Mean \(r\) | [−0.003, +0.047] | **[−0.0037, +0.0516]** |

The maximum-rebound discrepancy is especially important. The README interval excludes zero, while the actual clustered interval includes zero.

The continuous intervals also estimate **differences in means**, despite appearing adjacent to medians and AUROCs. The estimand needs an explicit label.

## 6.4 Other numerical discrepancies

| README item | Correction |
|---|---|
| Strict 13/42 = 30.9% | **31.0%** with conventional nearest rounding |
| 24-hour difference −5.9 pp | **−6.0 pp** from the exact counts |
| 6-hour controls 5/84 = 5.9% | **6.0%** |
| `278p1_d01` reduction 80.8% | **80.9%** from archived 80.86% |
| All CDIP records 1.28 Hz | **33 detections at 1.28 Hz and 10 at 2.56 Hz** |
| Maximum acceleration 0.50g | **0.52g** |
| Approximately 180 waves per block | Combined exposure implies **240.0 waves per block** on average |
| 84 verified control hours | **84 half-hour blocks**, equivalent to 42 hours |
| Uniform minimum Hs of 2.0 m | IMOS implementation uses **2.5 m** |
| 10 rejecting QC gates | Ninth CDIP rejection category plus a non-rejecting diagnostic |

The eight event highlight timestamps, stations, heights, significant heights, AI values, accelerations, and kurtosis values otherwise agree with the underlying records at approximately the displayed precision. A few last-digit rounding choices are inconsistent.

I also reproduced the binary hit counts, reported marginal odds ratios, principal p-values, BH corrections, kurtosis summary statistics, and all six composite quantile series within archived rounding precision.

The supplied checksums establish file integrity. They do not validate the physical observations or the protocol.

---

# 7. Kurtosis collapse — critical mechanical selection bias

## 7.1 The arithmetic is correct

The implementation estimates the conventional biased finite-sample excess kurtosis

\[
\widehat{\kappa}_4=
\frac{\frac1N\sum_i(z_i-\bar z)^4}
{\left[\frac1N\sum_i(z_i-\bar z)^2\right]^2}-3.
\]

I reproduced the archived summary.

| Statistic | Cases | Controls |
|---|---:|---:|
| Median full kurtosis | +0.6238 | −0.0214 |
| Median excised kurtosis | +0.0663 | −0.0893 |
| Median reduction | +0.5267 | +0.0524 |
| Mean reduction | +0.5411 | +0.0593 |
| Positive reductions | 42/42 | **84/84** |

The mean reduction difference is 0.4817, with bootstrap interval [0.4198, 0.5488].

The Mann–Whitney statistic is the maximum possible value, \(U=3528\), giving the reported approximate p-value of \(7.076\times10^{-20}\).

Every case reduction exceeds every control reduction.

However, this extraordinary separation is exactly where the experimental design becomes problematic.

## 7.2 Why the experiment is mechanically biased

Cases are selected using

\[
H_{\rm up}\ge 2.2H_s=8.8\sigma.
\]

Thus at least one excursion within the selected crest-trough pair must have magnitude at least \(4.4\sigma\).

The fourth-power contribution of a single such sample is at least

\[
4.4^4=374.8
\]

in standardized units.

The subsequent analysis removes precisely the exceptionally influential cycle used to select the case.

Meanwhile, controls are explicitly restricted to

\[
H_{\max}<7.4\sigma.
\]

Removing their largest cycle is expected to have a substantially different influence on the fourth moment.

Variance renormalization and recentering complicate the exact effect, so a positive reduction is not a mathematical certainty for every conceivable waveform. The selection nevertheless strongly favors larger reductions in cases.

This is an endogenous comparison.

The underlying problem has also been recognized in earlier observational research, including [Christou and Ewans, Field Measurements of Rogue Water Waves](https://journals.ametsoc.org/view/journals/phoc/44/9/jpo-d-13-0199.1.xml) and [Cattrell et al., 2018](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2018JC013958).

## 7.3 Independent Gaussian falsification experiment

I generated **200,000 synthetic 30-minute Gaussian sea-surface records**, divided equally between two spectral widths.

The experiment used:

- Sampling frequency of 1.28 Hz.
- 2,304 samples per block.
- Gaussian white noise passed through a linear spectral filter.
- Spectral peak at 0.1 Hz.
- Spectral standard deviations of 0.0125 and 0.025 Hz.
- The atlas's discrete zero-upcrossing convention.
- Identical case and quiet-control AI thresholds.
- Removal of the maximum-height wave cycle.
- Recalculation of excess kurtosis after excision.
- Random seed 2026.

There was no nonlinear wave-generation mechanism in this experiment.

| Gaussian spectral width | Selected extreme blocks | Median case drop | Median control drop | Positive case drops |
|---|---:|---:|---:|---:|
| 0.0125 Hz | 362 | 0.5514 | 0.0706 | 362/362 |
| 0.0250 Hz | 182 | 0.6006 | 0.0678 | 182/182 |
| **Observed CDIP** | **42** | **0.5267** | **0.0524** | **42/42** |

For the broader synthetic spectrum, median full and excised kurtosis were approximately **0.663 and 0.026**.

The resemblance to the observed result is striking.

These illustrative simulations do not preserve each observed spectrum or model the full instrument and QC process. They establish that the central qualitative result can arise in an entirely linear Gaussian sea.

**The observed positive reduction and its case-control separation cannot independently establish a physical mechanism.**

## 7.4 The residual background difference is substantial

The README characterizes the remaining difference as slight.

I independently calculated:

| Residual statistic | Result |
|---|---:|
| Case excised median | +0.0663 |
| Control excised median | −0.08935 |
| Median difference | **+0.15565** |
| Mean difference | **+0.18517** |
| Station-bootstrap 95% CI on mean difference | **[+0.11776, +0.26480]** |
| Cases with positive residual kurtosis | 32/42 |
| Cases with residual kurtosis above 0.2 | 13/42 |
| Cases with residual kurtosis above 0.3 | 7/42 |

This residual deserves investigation.

It could reflect positive physical non-Gaussianity, finite-sample behavior, spectral bandwidth differences, residual wave-group structure, or the downward bias introduced by deliberately choosing low-maximum controls.

The current design cannot distinguish these explanations.

## 7.5 The 84.7% figure needs qualification

The code actually conditions the relative reduction on `k4_full > 0.05`, despite the README describing positive-kurtosis windows generally.

All 42 matched cases satisfy the stricter threshold, so the published median is numerically unaffected here.

Ten cases have a reduction greater than 100%, because their excised kurtosis becomes negative.

The metric is a relative change in an estimator. It cannot be interpreted as a percentage attribution of physical non-Gaussianity to the rogue wave.

## 7.6 Ocean Station Papa benchmark mismatch

I independently recalculated the Papa result from the neighboring repository's archived raw waveform.

| Papa 2022 window | Full | Excised | AI |
|---|---:|---:|---:|
| 60-minute centered | 0.323398 | 0.112307 | 2.0527 |
| 30-minute centered | 0.187919 | −0.271533 | 2.0478 |

The README benchmark of `0.3234 → 0.1125` corresponds approximately to the **60-minute centered** analysis.

The atlas uses 30-minute clock-aligned windows and AI ≥2.20.

The Papa example fails that AI criterion under both centered estimates.

The result should be described as a related diagnostic observed under different windowing and selection conditions. Its attribution to Fedele also requires a traceable primary citation or documented correspondence.

The [Tayfun–Fedele framework](https://pmc.ncbi.nlm.nih.gov/articles/PMC5593948/) concerns nonlinear extreme-wave distributions and cumulants. A leave-one-wave-out kurtosis calculation alone does not validate that framework.

---

# 8. Script-level physical QC and reproducibility defects

## `scripts/discover_cdip.py`

1. **Incomplete discovery.** Only the latest two deployments per station are inspected.
2. Only station identifiers matching three digits followed by `p1` are discovered.
3. Sample rate is not checked during discovery.
4. Geographic classification uses fragile string matching.
5. Missing longitude and nonfinite depth are insufficiently validated.
6. Exceptions silently suppress failed discoveries.

### Confirmed geographic misclassification

Line 54 contains:

```python
or "au" in nl
```

This classifies Hawaiian names containing that letter sequence as Western/South Pacific.

Eight deployments in the selected panel are affected, including stations `146p1`, `187p1`, `202p1`, and `239p1`.

The highlighted `239p1_d04` rogue occurred at **Kaumalapau Southwest, Lanai, Hawaii**, at 20.75022° N, 157.003° W.

It is incorrectly reported as Western/South Pacific.

Correcting that event alone changes the Hawaiian event count from 10 to 11 and the Western/South Pacific count from two to one.

Other defects include:

- St. Petersburg Offshore and Pulley Ridge in the Gulf classified as US Atlantic.
- Puerto Rico detections recorded under the misleading Other geographic description.
- Canadian deployments grouped into US regional labels.
- Mexican waters grouped into California.
- Inland-water candidates surviving the nominal ocean filter.

The selected US Atlantic panel has 13 deployments and includes both [Schuyler Reef](https://www.ndbc.noaa.gov/station_page.php?station=45195) and [Oswego](https://www.ndbc.noaa.gov/station_page.php?station=45215), both inland stations. The sweep reports 12 successful deployments in that category. Consequently, at least one inland deployment necessarily contributed under the saved inventory and selection logic.

The claim of exclusively oceanic exposure requires correction.

## `scripts/sweep_cdip_deep_scale.py`

### Detection and QC defects

| Lines | Finding |
|---|---|
| 55–75 | Name-based inland exclusion misses identifiable lake stations. |
| 143–150 | Deliberate maximum-Hs storm sampling prevents representative global occurrence estimation. |
| 205–210 | Spectral height is selected by proximity to block midpoint using spectral start timestamps. |
| 213–222 | Exposure is counted before several candidate-level QC checks. |
| 217–227 | Crossings are detected on zero-filled data, while heights use potentially invalid original samples. |
| 225–226 | Successive wave slices share a nonpositive crossing sample, potentially contaminating adjacent wave trough estimates. |
| 242–257 | QC rejection categories depend on gate ordering. |
| 249–250 | ±65-second neighborhoods can be truncated at acquisition boundaries. |
| 253–254 | Large fill values can be classified as physical saturation. |
| 261 | Four identical differences imply five identical samples, conflicting with README's four-sample rule. |
| 265–268 | Fixed sample-count acceleration neighborhoods have different physical durations at 1.28 and 2.56 Hz. |
| 273 | Rounded 4-second threshold permits 3.90625-second waves at 1.28 Hz. |
| 278 | Neighbor-support requirement applies only when the extremum exceeds 0.5 m. |
| 282–284 | Incomplete neighbor sets are permitted. |
| 288–290 | Deep-water wavelength is substituted for finite-depth dispersion in the steepness check. |
| 294–299 | Untapered FFT and zero-filled gaps can affect low-frequency rejection. |
| 303–306 | Zero-filled invalid observations enter fourth-moment estimates. |
| 310–313 | Invalid samples enter centered Hs, producing the confirmed absurd values. |

Additional concerns:

- QARTOD code 2 means unevaluated and should be distinguished from positively assessed good samples.
- A fixed acceleration threshold is sensitive to instrument response and sampling frequency.
- The nominal 20.45 m test is a magnitude screen. Its rejection count does not establish that 319 individual physical sensor saturations occurred.
- The steepness criterion is a heuristic approximation. A finite-depth Miche calculation requires the depth-dependent wavelength and \(\tanh(kh)\).
- Neighbor-energy filtering may systematically reject genuinely isolated extreme waves.
- Candidate-level physical rejection combined with less restrictive denominator counting complicates occurrence-rate inference.
- The JSON discards per-deployment exposure, failed downloads, rejected-event details, and zero-yield records.

Nine of the 43 CDIP detections have reported spectral AI below 2.20. This is compatible with the declared time-domain criterion but demonstrates threshold sensitivity.

## `scripts/sweep_imos_australia.py`

The IMOS implementation is materially different from the CDIP protocol.

1. **Line 167 requires \(H_s\ge2.5\) m**, contradicting the uniform 2.0 m claim.
2. Windows start at arbitrary chunk indices selected by `np.linspace`, without UTC half-hour alignment.
3. Only selected six-hour chunks from selected files are examined.
4. The nominal winter-file selection falls back to the latest files, including nonwinter observations.
5. The confirmed Robe detection occurred in March.
6. No equivalent instrument QC flag processing is implemented.
7. No equivalent spectral-height consistency gate is applied.
8. Station depths are hardcoded.
9. Sampling frequency is inferred from the first few timestamps, with no full-record cadence verification.
10. The acceleration neighborhood is ±10 seconds, differing from the CDIP ±12-sample protocol.
11. The low-frequency and saturation screens are not instrument-specific.
12. The saturation rejection counter is initialized but never incremented separately.
13. The local \(r\) calculation uses Welch estimation restricted to 0.03–0.60 Hz.
14. Its comment describes four Welch segments, whereas a 1,800-second record with 256-second windows and 50% overlap produces 13.
15. Per-file and per-station successful exposure is discarded.
16. No explicit cross-file duplicate-time check is retained.
17. No IMOS matched controls exist.

The IMOS events are valuable supplementary observations. Two selected events cannot establish global transportability of the matched result.

## `scripts/render_atlas_summary.py`

The figure reproduces the numerical arrays, including the composite quantiles.

Its presentation nevertheless inherits several scientific errors:

- Hardcoded failure and global-confirmation conclusions.
- Hardcoded 410 sensor glitches.
- Hardcoded uniform Hs eligibility.
- Hardcoded CDIP sample rate.
- Hardcoded sample counts and 100% positive reduction.
- Unmatched Wilson intervals displayed for matched observations.
- A Papa benchmark drawn from a different analysis duration.
- Geographic labels inherited from the faulty classifier.
- Fixed axis limits that may hide future observations.
- Four actual panels despite the three-panel docstring.

The claim of lossless palette conversion is also technically imprecise. PNG encoding is lossless after palette creation, but reducing a full-color plot to 256 colors generally changes pixel values.

---

# 9. Fairness to Azevedo et al. — Blue defense

**This is the most important literature-framing correction.**

The published article's statistical validation is more nuanced than the atlas suggests.

In [the paper's specific-event statistical analysis](https://os.copernicus.org/articles/22/367/2026/#section4), Azevedo et al. report:

- Four stations, `098`, `154`, `162`, and `166`.
- Observations from 2015–2021.
- 81 rogue waves.
- 61 agreeing events, approximately 75%.
- A search spanning 1.5 days before and after the event.
- An inverted feature reaching \(r\le0.5\) with a variation of at least 0.1.

Their descriptive discussion emphasizes rapid recovery, often past 0.6. Their reported 61/81 operational criterion differs from the atlas's strict ordered threshold crossing.

They explicitly acknowledge that false-positive frequencies remain unquantified.

| Dimension | Azevedo et al. | Atlas |
|---|---|---|
| Input | FOWD products | CDIP spectral products |
| Stations | Four specified | 31 matched stations |
| Period | 2015–2021 | 1995–2026 |
| Rogue threshold | Relative height >2 | AI ≥2.2 |
| Minimum sea state | Approximately 1 m | 2 m for CDIP |
| Statistical pattern | Minimum ≤0.5 and variation ≥0.1 | Dip <0.5 followed by >0.6 |
| Search interval | Event-centered 72 hours | Nominal antecedent 36 hours |
| Joint spectral evolution | Discussed | Untested |
| Matched negative controls | Not quantified | Included with restrictive selection |

Only four matched atlas cases come from the original four stations, and **none of those four occurred during the original 2015–2021 study period**.

The atlas therefore provides an external test of a related operational hypothesis.

It does not reproduce the original 61/81 analysis.

### What criticism remains fair?

Azevedo et al. have not demonstrated specificity, prospective discrimination, operational false-alarm frequency, or useful forecast skill through their reported event-only agreement percentage.

Adding matched negative controls directly addresses an important weakness.

The atlas's negative direction is scientifically interesting and deserves publication after methodological correction.

### What criticism is unfair?

The following claims overreach:

- The original published hypothesis has been falsified.
- The original inverted-peak criterion has undergone an exact replication.
- The correlation parameter contains no predictive information.
- All evolving storms have a 53.6% precursor prevalence.
- The results disprove the proposed multivariate spectral transition mechanism.

The paper itself also warrants criticism for interpreting retrospective event-centered pattern agreement as evidence supporting early warning. The atlas should address this limitation through a strictly prospective protocol.

---

# 10. Other unsupported claims and missing caveats

### “Pre-registered”

No timestamped registration, immutable protocol, registration identifier, or dated analysis plan is included.

Remove this claim unless documentary evidence is supplied.

### “Global occurrence rate”

The calculated 5.89 detections per million waves is correct for the selected exposure denominator.

Storm-peak sampling, heterogeneous networks, geographic imbalance, and candidate-dependent QC prevent interpreting it as an unbiased global population rate.

California alone supplies about 37% of the combined exposure.

### “Consistent with Tayfun–Forristall extreme-value theory”

No quantitative model comparison is provided.

There is no specified predicted exceedance probability, spectrum-conditioned calculation, parameter estimation, uncertainty interval, or goodness-of-fit test.

The theoretical-consistency claim should be removed pending an explicit analysis.

### “Verified rogue waves”

Automated QC-passing candidates is a more defensible description until the raw records and anomalous deployments have been inspected.

### “Complete machine-readable outputs”

The JSON files omit information necessary to reconstruct important parts of the analysis, including:

- Failed acquisition logs.
- Per-deployment and per-station exposure.
- Individual rejection records.
- Native spectral interval bounds.
- Full half-hour \(r\) series.
- Candidate-control attrition.
- Control heave-block timestamps.
- Control wave counts.
- Storm identifiers.
- There is no explicit exclusion record for the unmatched case.

### “Independent cross-lab adversarial red-teaming archived in referee/”

Both referee Markdown files were empty at the time of inspection.

That statement is premature.

---

# 11. Minimum required revisions before acceptance

### Priority 1 — Scientific validity

1. Recompute all spectral metrics using native `waveTimeBounds` and strictly antecedent information.
2. Align case and control timestamps symmetrically.
3. Reproduce the actual published Azevedo statistical criterion separately from the proposed prospective variant.
4. Construct controls from the same eligible storm sampling frame.
5. Include the intermediate-AI control population.
6. Deduplicate cases explicitly by block and assess storm-level dependence.
7. Replace primary unmatched inference with matched, cluster-aware inference.
8. Run spectrum-preserving Gaussian or phase-randomized surrogate experiments for the kurtosis analysis.

### Priority 2 — Physical and data integrity

9. Inspect Satan Shoal and correct the invalid centered-Hs calculation.
10. Verify historical CDIP filter-delay fill values.
11. Correct geographic classifications and exclude inland observations from ocean-only statistics.
12. Harmonize or explicitly separate the CDIP and IMOS detection protocols.
13. Preserve per-station exposure, raw interval metadata, rejection logs, and failed download records.

### Priority 3 — Publication accuracy

14. Correct all five continuous confidence intervals and remaining numerical discrepancies.
15. Revise the figure and README together.
16. Remove undocumented preregistration, global confirmation, and theoretical-agreement claims.
17. Archive a reproducible analysis environment and deterministic data manifest.

---

# 12. Suggested scientifically defensible conclusion

> Among 42 selected CDIP rogue-wave blocks and 84 same-deployment, height-matched low-maximum controls, the tested dip-and-recovery pattern occurred in 42.9% and 53.6% of observations, respectively. No reported correlation metric reached significance after the specified multiple-testing correction. These exploratory results motivate a prospective evaluation of inverted-peak specificity using temporally aligned controls.
>
> Removing the selected extreme wave substantially reduced sample excess kurtosis in every matched case. Comparable reductions arose in Gaussian surrogate records subjected to the same extreme-wave selection. The result demonstrates the sensitivity of finite-record kurtosis to individual extreme cycles. Further analysis is required to isolate the contribution of physical background non-Gaussianity.

## Final referee assessment

The strongest contribution is the attempt to introduce matched negative controls into an influential event-centered precursor hypothesis.

The most serious weakness is the interpretation of a mechanically selected fourth-moment reduction as global physical confirmation. The independent Gaussian counterexample directly undermines that interpretation.

The spectral equation itself survives adversarial inspection. The current implementation and scientific framing do not.

**VERDICT: REVISE**