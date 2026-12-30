# Global Raw-Waveform Rogue Wave Atlas (2026): Matched-Control Evaluation of the Azevedo Inverted-Peak `r` Precursor and 1-Wave Excess Kurtosis Sensitivity

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25703046.svg)](https://doi.org/10.5281/zenodo.25703046)

![Global Raw-Waveform Rogue Wave Atlas Summary](assets/global_rogue_atlas_azevedo_test_v3_pal256.png)

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) | **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) | **License:** CC-BY-4.0  
**Date:** December 28, 2026  
**Data Sources:** Scripps Institution of Oceanography CDIP THREDDS OPeNDAP (`127` ocean deployments, `1.28 Hz` Datawell Waverider raw heave + `30-min` 1D spectra) and Australian IMOS AODN THREDDS (`8` Southern Ocean buoys, `2.50 Hz` delayed-mode raw vertical displacements)

---

## Executive Summary

We swept **15,906.0 unique, non-overlapping storm buoy-hours** (**7,635,003 unique zero-upcrossing waves**) across both hemispheres: `15,324.5 h` (`7,366,615` waves) across `127` CDIP deployments (`H_s >= 2.0 m`, clock-aligned 30-minute UTC blocks) plus `581.5 h` (`268,388` waves) across `8` Australian Southern Ocean IMOS buoys (`H_s >= 2.5 m`, non-overlapping 30-minute blocks). Applying automated physical quality-control screens to every zero-upcrossing wave with `AI_up = H_up / H_s >= 2.20`, we identified **45 QC-passing raw-waveform rogue-wave candidates** (`43` CDIP + `2` IMOS; `5.89` detections per million waves in the storm-targeted exposure) while rejecting **420 sensor/data glitches** (`410` CDIP + `10` IMOS, dominated by `319` Datawell `20.45 m` saturation spikes and `68` flag/NaN dropouts in CDIP).

Matching all **43 CDIP `AI_up >= 2.20` rogue waves** (across `31` distinct buoys) 1:2 to **85 raw-heave-verified 30-minute non-rogue storm windows** (`max AI_up < 1.85`, aligned directly to CDIP `waveTime` block starts) from the **exact same deployment**, matched on `H_s` within `+/- 15%` and separated by `>= 72 h`, we obtain two core findings:

1. **No Detectable Standalone Lift for the Azevedo et al. (2026) Inverted-Peak `r` Precursor Over Matched Storm Controls (`0 / 12` metrics survive station-clustered BH-FDR):** Computing the exact spectral crest-trough correlation `r(t)` from Azevedo et al. (*Ocean Science*, 22, 367-386, 2026, Eq. 1-2) over `[-36h, +36h]`, the authors' stated `+/- 36h` criterion (`min(r) <= 0.50` and `max(r) - min(r) >= 0.10`, which occurred in `61 / 81 = 75%` of their un-controlled four-station sample) occurs in **`25 / 43` (`58.1%`, 95% Wilson CI `43.3%-71.6%`)** of rogue-wave storms versus **`57 / 85` (`67.1%`, 95% Wilson CI `56.5%-76.1%`)** of matched non-rogue storm controls (`diff = -8.9 pp`, station-clustered bootstrap 95% CI `[-25.6, +8.1] pp`, `p_cluster = 0.308`, BH-FDR `q = 0.411`). Under strictly antecedent windows (`t_rel <= 0.0 h`, zero post-event leakage), neither dip-and-rebound `>= 0.10` (`44.2%` vs `57.6%`, `p_cluster = 0.139`, `q = 0.278`) nor the narrative dip `< 0.50` -> rebound `> 0.60` rule (`41.9%` vs `52.9%`, `p_cluster = 0.213`, `q = 0.319`) shows positive lift. Instantaneous `r(t0)` is indistinguishable (`median 0.668` vs `0.660`, `AUROC = 0.485`, paired Wilcoxon `p = 0.995`). This directly quantifies the false-positive baseline that Azevedo et al. (2026) explicitly noted as future work ("We have not quantified false positives... but we will do so in future").
2. **1-Wave Excess Kurtosis Collapse Matches Linear Gaussian Selection Arithmetic:** Across all `43` matched CDIP rogue windows (~240 waves per 30-min block), excising the single rogue upcrossing cycle drops median 30-minute excess kurtosis from **`+0.628`** (mean `+0.667`) to **`+0.069`** (mean `+0.129`), a median drop of **`+0.519`** (IQR `[0.376, 0.643]`, median relative collapse **`-84.5%`** among positive-kurtosis windows, `43 / 43` positive; IMOS Southern Ocean events show `-83.2%` and `-79.9%`). However, applying the exact same `AI_up >= 2.20` selection and 1-wave excision to purely **linear Gaussian JONSWAP Monte Carlo seas** (`gamma = 3.3`, `T_p = 10 s`, `1.28 Hz`) produces an almost identical collapse (**`+0.689 -> +0.123`**, median drop **`+0.501`**, `100%` positive; and **`-0.048 -> -0.110`** for `max AI_up < 1.85` vs observed controls **`-0.045 -> -0.094`**). Consistent with Francesco Fedele's Ocean Station Papa diagnostic (`0.3234 -> 0.1125`, `-65%`), elevated 30-minute excess kurtosis in rogue-wave windows is dominated by single-wave finite-record outlier sensitivity rather than persistent background non-Gaussianity.

---

## Detection Protocols & Physical QC Attrition

CDIP and IMOS were swept with separate network-specific scripts sharing the same core `AI_up = H_up / H_s >= 2.20` zero-upcrossing threshold and non-overlapping 30-minute windows (`H_s = 4 * std(z)`):

- **CDIP (`scripts/sweep_cdip_deep_scale.py`, `H_s >= 2.0 m`, clock-aligned 30-min UTC blocks, 9 QC gates + 1 kurtosis diagnostic):**
  1. `waveFlagPrimary == 1`, `xyzFlagPrimary in {1, 2}`, `>= 98%` valid in the 30-min block, `100%` valid in `+/- 65 s`.
  2. Datawell saturation limit `|z| < 20.45 m` in `+/- 65 s`.
  3. Zero stuck-sensor flatlines (`>= 4` consecutive identical `z` samples in `+/- 65 s`).
  4. Physical vertical acceleration `|a_z| = |d2z/dt2| < 1.0g` over `+/- 12` samples around crest/trough (max observed across all 45 passing events is `0.5186g`, all `< 0.55g`).
  5. Single-sample spike rejection (`T_up >= 4.0 s`; crest and trough supported by immediate neighbors `>= 0.35x`).
  6. Neighboring-wave group energy (`H_nbr_rms / H_s >= 0.45` across `+/- 5` adjacent waves).
  7. Miche steepness `H_up / L_0 < 0.142` and depth breaking `H_up / depth < 0.55`.
  8. Low-frequency drift (`< 0.04 Hz` FFT variance `< 3.0%`).
  9. Time-domain `H_s` agrees with nearest CDIP 1,600-s spectral `waveHs` within `+/- 20%`.
  *(Diagnostic 10: Tayfun-Fedele 1-wave excess kurtosis `k4_full` and `k4_excised`.)*
- **IMOS (`scripts/sweep_imos_australia.py`, `H_s >= 2.5 m`, non-clock-aligned 30-min blocks, 7 physical QC gates):** Applies gates 2-8 above plus `NaN`/fill-value checks (delayed-mode IMOS raw displacement files do not include CDIP `waveFlagPrimary` or contemporaneous spectral `waveHs` arrays).

### Automated QC Rejection Ledger (`465` Raw `AI_up >= 2.20` Triggers -> `45` Passing Candidates)

| Network & QC Gate | Rejected Triggers | Notes |
| :--- | ---: | :--- |
| CDIP: Datawell Saturation (`|z| >= 20.45 m` in `+/- 65 s`) | 319 | 77.8% of CDIP rejections |
| CDIP: Flag / NaN Dropout in `+/- 65 s` | 68 | 16.6% of CDIP rejections |
| CDIP: `H_s` vs Spectral `waveHs` Mismatch (`> 20%`) | 22 | 5.4% of CDIP rejections |
| CDIP: Low-Frequency Drift (`< 0.04 Hz >= 3%`) | 1 | 0.2% of CDIP rejections |
| IMOS: Combined Physical QC Rejections | 10 | 9 flag/NaN + 1 steepness/depth |
| **Total Rejected Glitches** | **420** | **90.3% of raw triggers rejected** |
| **QC-Passing Raw-Waveform Candidates (CDIP + IMOS)** | **45** | **43 CDIP + 2 IMOS** |

---

## Multi-Region Exposure (`15,906.0` Unique Buoy-Hours, `7,635,003` Waves)

*Note: Storm-targeted sampling is geographically imbalanced (California supplies 37.1% of exposure) and should not be interpreted as an unbiased global occurrence rate.*

| Region | Network | Deployments / Stations | Unique Buoy-Hours | Unique Upcrossing Waves | QC-Passing `AI_up >= 2.20` |
| :--- | :--- | ---: | ---: | ---: | ---: |
| California | CDIP | 50 deps | 5,903.5 | 2,826,920 | 19 |
| Hawaii | CDIP | 17 deps | 2,271.5 | 1,039,617 | 10 |
| Oregon / Washington | CDIP | 15 deps | 2,076.5 | 850,160 | 2 |
| Western / South Pacific | CDIP | 17 deps | 2,042.5 | 1,037,627 | 2 |
| US Atlantic | CDIP | 12 deps | 1,555.0 | 840,070 | 4 |
| Southern Ocean (Australia) | IMOS | 8 stations | 581.5 | 268,388 | 2 |
| Alaska / Bering | CDIP | 5 deps | 555.0 | 271,755 | 1 |
| Other (Virgin Islands / misc.) | CDIP | 6 deps | 501.5 | 289,974 | 2 |
| North Pacific (Station Papa) | CDIP | 2 deps | 335.0 | 152,929 | 1 |
| Gulf / Caribbean | CDIP | 3 deps | 84.0 | 57,563 | 2 |
| **Combined Total** | **CDIP + IMOS** | **135** | **15,906.0** | **7,635,003** | **45** |

### Notable QC-Passing Rogue-Wave Candidates (Top Highlights)

| Timestamp (UTC) | Station / Deployment | Region | `H_up` (m) | `H_s` (m) | `AI_up` | `|a_z|` (g) | 1-Wave `k4` Shift |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `2025-11-21T07:18:01Z` | CDIP `168p1_d15` | California | 10.88 | 4.18 | **2.603** | 0.37g | `+1.203 -> +0.250` (`-79.3%`) |
| `2009-12-09T10:36:40Z` | CDIP `164p1_d01` | Hawaii | 10.04 | 4.08 | **2.462** | 0.20g | `+1.358 -> +0.352` (`-74.1%`) |
| `2025-02-03T15:42:36Z` | CDIP `198p1_d11` | Hawaii | 6.42 | 2.62 | **2.450** | 0.15g | `+0.956 -> -0.069` (`-107.2%`) |
| `2017-03-06T01:14:06Z` | CDIP `227p1_d01` | US Atlantic | 5.92 | 2.46 | **2.407** | 0.37g | `+0.720 -> +0.004` (`-99.4%`) |
| `2023-03-09T06:19:21Z` | CDIP `239p1_d04` | Western/South Pacific | 7.30 | 3.05 | **2.396** | 0.43g | `+0.651 -> +0.060` (`-90.8%`) |
| `2024-12-26T07:03:52Z` | CDIP `278p1_d01` | Oregon / Washington | **18.37** | 7.81 | **2.351** | 0.42g | `+1.073 -> +0.205` (`-80.9%`) |
| `2026-03-26T11:16:39Z` | IMOS `ROBE` | Southern Ocean (SA, AU) | 8.16 | 3.62 | **2.253** | 0.50g | `+0.738 -> +0.148` (`-79.9%`) |
| `2025-08-23T22:05:31Z` | IMOS `CAPE-BRIDGEWATER` | Southern Ocean (VIC, AU) | 5.94 | 2.65 | **2.238** | 0.25g | `+0.672 -> +0.113` (`-83.2%`) |

---

## Matched-Control Evaluation of Azevedo et al. (2026) Crest-Trough Correlation `r`

Following Azevedo et al. (*Ocean Science*, 22, 367-386, 2026, Eq. 1-2), we computed `r(t)` at every valid 30-minute CDIP spectral block (`m0 = sum(S(f) df)`, `m1 = sum(f S(f) df)`, `T_bar = m0 / m1`, `tau = T_bar / 2`, `r = sqrt(rho^2 + Omega^2) / m0`). All antecedent windows strictly enforce `t_rel <= 0.0 h` (zero post-event leakage), and all matched controls are verified directly on the 30-minute raw heave block starting at CDIP `waveTime`.

### Binary Precursor Criteria (`N = 43` Rogue Storms across `31` Buoys vs `N = 85` Matched Controls)

| Precursor Criterion | Rogues (`N=43`) | Controls (`N=85`) | Diff (pp) | Station-Cluster 95% CI | `p_cluster` | `p_wilcoxon` | BH-FDR `q` |
| :--- | ---: | ---: | ---: | :--- | ---: | ---: | ---: |
| **Azevedo Stated `+/- 36h`** (`min <= 0.50` & `range >= 0.10`) | **25/43 (58.1%)** | **57/85 (67.1%)** | **-8.9** | `[-25.6, +8.1] pp` | 0.308 | 0.254 | 0.411 |
| Strictly Antecedent `[-36h, 0h]` (`dip <= 0.50` -> `reb >= 0.10`) | 19/43 (44.2%) | 49/85 (57.6%) | -13.5 | `[-31.0, +4.1] pp` | 0.139 | 0.175 | 0.278 |
| Narrative `[-36h, 0h]` (`dip < 0.50` -> `reb > 0.60`) | 18/43 (41.9%) | 45/85 (52.9%) | -11.1 | `[-27.4, +6.1] pp` | 0.213 | 0.155 | 0.319 |
| Narrative Strict `[-36h, 0h]` (`dip < 0.50` & `r(t0) > 0.60`) | 10/43 (23.3%) | 37/85 (43.5%) | -20.3 | `[-36.1, -3.5] pp` | 0.028 | 0.032 | 0.167 |
| Narrative `[-24h, 0h]` (`dip < 0.50` -> `reb > 0.60`) | 15/43 (34.9%) | 36/85 (42.4%) | -7.5 | `[-23.9, +10.0] pp` | 0.388 | 0.351 | 0.465 |
| Narrative `[-12h, 0h]` (`dip < 0.50` -> `reb > 0.60`) | 6/43 (14.0%) | 19/85 (22.4%) | -8.4 | `[-20.2, +3.5] pp` | 0.166 | 0.289 | 0.284 |
| Narrative `[-6h, 0h]` (`dip < 0.50` -> `reb > 0.60`) | 2/43 (4.7%) | 6/85 (7.1%) | -2.4 | `[-8.5, +4.7] pp` | 0.555 | 0.564 | 0.563 |

### Continuous `r` Metrics (Station-Clustered 95% CIs on Mean Difference)

| Continuous Metric | Rogue Median (Mean) | Control Median (Mean) | Mean Diff | Station-Cluster 95% CI | AUROC | `p_wilcoxon` | BH-FDR `q` |
| :--- | ---: | ---: | ---: | :--- | ---: | ---: | ---: |
| Instantaneous `r(t0)` | 0.668 (0.659) | 0.660 (0.666) | -0.0070 | `[-0.0330, +0.0168]` | 0.485 | 0.995 | 0.563 |
| Minimum `r` in `[-36h, 0h]` | 0.519 (0.491) | 0.465 (0.442) | +0.0488 | `[-0.0046, +0.1047]` | 0.603 | 0.032 | 0.167 |
| Max Rebound `delta-r` in `[-36h, 0h]` | 0.171 (0.214) | 0.286 (0.262) | -0.0478 | `[-0.1008, +0.0036]` | 0.383 | 0.026 | 0.167 |
| `r(t0) - min(r)` in `[-36h, 0h]` | 0.123 (0.168) | 0.257 (0.224) | -0.0558 | `[-0.1118, +0.0000]` | 0.393 | 0.008 | 0.167 |
| Mean `r` in `[-36h, 0h]` | 0.635 (0.630) | 0.614 (0.605) | +0.0251 | `[-0.0018, +0.0505]` | 0.584 | 0.067 | 0.167 |

### Scope Caveats & Fair Comparison with Azevedo et al. (2026)
- **Not a direct replication:** Azevedo et al. (2026) studied `AI > 2.0` events down to `H_m0 >= 1.0 m` at four specific CDIP stations (`098`, `154`, `162`, `166`) using the FOWD archive, and also examined co-occurring spectral bandwidth narrowing and `0.25-1.5 Hz` relative energy shifts. Our study evaluates standalone `r` in energetic storm seas (`H_s >= 2.0 m`, `AI_up >= 2.20`) across `31` CDIP buoys.
- **Control verification scope:** Controls are raw-heave-verified to have `max AI_up < 1.85` on the matched 30-minute window itself (intermediate `1.85 <= AI_up < 2.20` windows were excluded to sharpen contrast, which favors finding a positive `r` signal if one exists); the surrounding `+/- 36h` control hours were not exhaustively scanned for rogues, and storm phase was not explicitly matched.
- **1-wave kurtosis interpretation:** Because conditioning a 30-minute record on `AI_up >= 2.20` mechanically elevates fourth-moment sample kurtosis, our linear Gaussian JONSWAP simulation (`+0.689 -> +0.123`, drop `+0.501`) reproduces the observed rogue collapse (`+0.628 -> +0.069`, drop `+0.519`). Thus, the drop demonstrates finite-record sensitivity to a single extreme wave rather than proving background non-Gaussian dynamics.

---

## Repository Contents & Verification

- `scripts/discover_cdip.py`: Discovers open CDIP archive deployments (`depth >= 30 m`) with raw 1.28 Hz XYZ + 1D spectra.
- `scripts/sweep_cdip_deep_scale.py`: Non-overlapping 30-min UTC clock-aligned CDIP sweeper (`127` deployments, `15,324.5 h`, `7,366,615` waves).
- `scripts/sweep_imos_australia.py`: Southern Hemisphere Australian IMOS raw-displacement sweeper (`8` stations, `581.5 h`, `268,388` waves).
- `scripts/azevedo_r_matched_control_test.py`: Exact Azevedo et al. (2026) Eq. 1-2 `r(t)` computation, 1:2 matched-control verification, station-clustered bootstrap CIs, BH-FDR correction, and linear Gaussian JONSWAP kurtosis null.
- `scripts/render_atlas_summary.py`: Reproducible renderer for `assets/global_rogue_atlas_azevedo_test_v3_pal256.png`.
- `data/`: Machine-readable JSON outputs and `SHA256SUMS.txt`.
- `referee/`: Full archived independent cross-lab adversarial referee reports from `Claude Opus 5.6` (`referee/opus56_referee.md`) and `GPT-6.3 Astra` (`referee/gpt63_astra_redteam.md`), whose v1 `REVISE` findings drove every fix in this v2 release.

## Verification & AI Disclosure

This is an unrefereed open-science study directed by Ricardo Pinho and executed with AI research agents. Its v1 code, statistical tests, and framing underwent independent cross-lab adversarial red-teaming by `Claude Opus 5.6` and `GPT-6.3 Astra` (both archived in `referee/`); every critical defect identified in those reviews (exact Azevedo `+/- 36h` criterion, CDIP `waveTime` alignment, zero post-event leakage, linear Gaussian kurtosis null, exact JSON-verified CIs, and fair scope framing) was implemented and re-verified in this v2 release. It is not a peer-reviewed journal article.
