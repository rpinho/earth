# Multi-Modality Pre-Eruption Detection and Primary Fact-Check of Kilauea Episode 59 (December 28, 2026)

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25775700.svg)](https://doi.org/10.5281/zenodo.25775700)

**Author:** Ricardo Pinho, PhD (ORCID: `0009-0006-2744-2599`)  
**Study Date:** December 29-30, 2026  
**Code & Data:** Reproducible from primary public open-science archives (USGS HVO, EarthScope FDSN, UNR Nevada Geodetic Lab, NOAA GOES-18 AWS S3, NOAA NEXRAD AWS S3, INGV FDSN)

---

## Executive Summary

1. **Primary Fact-Check of User-Supplied Viral Episode 59 Claims (`@KaptanHindustan`, Dec 29, 2026):**
   *(Note: We audited the user-supplied claim values directly against primary USGS HVO records; the original X post's verbatim text and publication timestamp were not scraped directly.)* Every core figure matches the preliminary USGS HVO Status Report (`DOI-USGS-HVO-2026-12-28T18:46:03+00:00`, Dec 28, 10:38 AM HST) and the next-morning HVO Daily Update (`DOI-USGS-HVO-2026-12-29T18:43:47+00:00`, Dec 29, 9:05 AM HST): **2-hour duration** (`6:15-8:15 AM HST`, confirmed shortest fountain duration since Dec 2024 in the Dec 29 Daily Update and Table 2), **1,580 m^3/s** preliminary peak effusion rate (Dec 28 Status Report; Dec 29 Daily Update separately reports "nearly 2,000 cubic yards (1,600 cubic meters) per second", record high), **23,000 ft (7,000 m)** plume, and **6.2 million m^3** lava volume (described as tiltmeter-derived in the Dec 29 Daily Update). However, the **650 ft (200 m)** fountain height was **explicitly revised upward by +36% to 885 ft (270 m)** in the Dec 29 Daily Update (which also revised average effusion rate from 460 to 550 m^3/s; USGS Table 2 separately lists 250 m).
2. **Can Real-Time Open Multi-Modality Sensors Detect Kilauea Eruptions BEFORE Sustained Lava Fountaining?**
   **Yes.** Using strictly causal real-time streaming features with exact train/replay parity and a +15 min GOES-18 scan-end buffer across **20 Kilauea fountaining episodes (`EP40-EP59`, Jan-Dec 2026)** and **20 time-of-day-matched mid-pause quiet control windows (`N = 40`)**:
   - **Primary 2-Sensor Real-Time Streaming Fusion (`Seismic HF/LF + GOES-18 Thermal`, zero learned weights, zero GPS latency or deflation confound):**
     - **LOPO-CV + Exact Online Replay (`N = 40`):** **`AUROC = 1.0000`**, **`PR-AUC = 1.0000`**, **`TP = 20/20 (100%)`** (95% Clopper-Pearson CI `[83.2%, 100%]`), **`FP = 0/20 (0%)`** (95% Clopper-Pearson CI `[0%, 16.8%]`), median lead time **`205 min (3.4 h)`** (IQR `105-679 min`), Episode 59 lead **`165 min (2.75 h)`** before 6:15 AM HST. *(Note: this 2-sensor subset was selected exploratorily after observing wind noise in single-sensor infrasound and deflation confounding in 10-day GPS.)*
     - **Strict Chronological Forward Split (`Train EP40-54 -> Test EP55-59`, `N = 10`):** **`AUROC = 1.0000`**, **`TP = 5/5 (100%)`** (95% Clopper-Pearson CI `[47.8%, 100%]`), **`FP = 0/5 (0%)`** (95% Clopper-Pearson CI `[0%, 52.2%]`).
   - **Why Single Sensors Fail Alone:**
     - **Seismic Naive RSAM (`1-5 Hz`):** FAILS pre-eruption (`AUROC = 0.5250`, `0/20` TP), though strongly co-eruptive (`AUROC = 0.9775` during fountaining).
     - **Infrasound (`HV.AHUD.01.HDF`):** Wind-masked pre-eruption (`AUROC = 0.5025`, `0/20` TP), though strongly co-eruptive (`AUROC = 0.9000`).
     - **Orbital Thermal (`GOES-18 ABI-L2-FDCF`):** Strong pre-eruption (`AUROC = 0.8900`, `16/20` online TP, `1/20` FP), catching precursory overflows from 35,786 km (`2.93 GW` at `-180 min`, peaking at `8.87 GW` at `-20 min` before Episode 59; `16.38 GW` peak during fountaining), with no pre-onset FDCF fire detection on 4/20 episodes (`EP42, 44, 47, 48`; cause undetermined without cloud-mask audit).
     - **Seismic Spectral Shift (`HV.RIMD..HHZ`, `5-15 Hz / 1-5 Hz` 30-min causal median):** Strong pre-eruption (`AUROC = 0.9875`, `16/20` online TP, `1/20` FP, median lead `590 min`), catching all 4 episodes with no pre-onset GOES-18 FDCF detection; on Episode 59 `HV.RIMD` remained below the strict 12h control max online, while independent station `HV.BYL..HHZ` (2.5 km E) showed a `2.32x` higher `[-2h, -5m]` `HF/LF` ratio on EP59 (`0.0857`) vs CTRL59 (`0.0369`).
   - **Geodetic Audit Finding (UNR IGS20 Daily GPS, `date_end <= T0 - 12h`):** Naive 10-day GPS radial differences (`AUROC = 0.8825`) are **confounded** because 18/20 mid-pause controls span the prior episode's deflation step; a shorter 3-day inflation rate yields `AUROC = 0.3250` (and `CTRL47`'s 3-day interval still overlaps Episode 46). Excluding daily GPS from the real-time detector eliminates both publication latency and deflation confounding while achieving `20/20 TP, 0/20 FP`.
   - **5th Modality (NOAA NEXRAD `PHWA` Doppler Radar):** Detects the Episode 59 tephra column at **`68.5 dBZ`** with `20 dBZ` echo tops reaching **`17,917 ft a.s.l.`** (beam-capped by `PHWA`'s top `6.25 deg` tilt, providing a radar lower bound consistent with, though not an independent upper-altitude measurement of, NWS's `23,000 ft` report).
   - **Single-Event Cross-Volcano Case Study (Mount Etna, June 2, 2025, INGV `IV.ECPN..HHZ`):** A causal `3x`-baseline 1-5 Hz tremor ramp triggered at **`01:35 UTC`** (`23.40x` peak ratio vs `1.10x` on quiet control May 26, 2025; `0` control FP bins), preceding INGV's documented Strombolian onset (`01:52 UTC`) by **17 min**, lava fountaining (`08:05 UTC`) by **390 min (6.5 h)**, and the pyroclastic flow (`09:23 UTC`) by **468 min (7.8 h)**.

![Kilauea Episode 59 5-Modality Summary Card](figures/kilauea_ep59_multimodality_card_v4.png)

---

## 1. Primary Fact-Check of Episode 59 Claims

Checked verbatim against primary USGS HVO records archived in `raw_sources/usgs_hvo/`:
- **Precursory VAN (Dec 27, 8:39 PM HST = `T0 - 576 min`):** `DOI-USGS-HVO-2026-12-28T06:23:32+00:00` (Notice `2026/H594`)
- **Episode 59 Status Report (Dec 28, 10:38 AM HST):** `DOI-USGS-HVO-2026-12-28T18:46:03+00:00`
- **HVO Daily Update (Dec 29, 9:05 AM HST):** `DOI-USGS-HVO-2026-12-29T18:43:47+00:00`
- **USGS Kilauea Eruption Chronology Table:** `usgs.gov/volcanoes/kilauea/science/eruption-information` (Table 2, Episodes 1-59)

| Claim Audited | Primary USGS Dec 28 Status Report | Primary USGS Dec 29 Daily Update & Table 2 | Verdict |
| :--- | :--- | :--- | :--- |
| **6:15-8:15 AM HST (2h duration)** | 6:15 a.m. to 8:15 a.m. HST (2 hours, SW vent only) | 6:15 to 8:15 a.m. HST (2 hours) | **CONFIRMED** |
| **Shortest episode since Dec 2024** | Not explicitly stated in Dec 28 SR | Dec 29 DU: "shortest fountain duration of the ongoing eruptions"; confirmed by Table 2 | **CONFIRMED** |
| **1,580 m^3/s peak effusion** | 1,580 m^3/s (2,060 yd^3/s), preliminary record high | Dec 29 DU separately reports "nearly 2,000 yd^3/s (1,600 m^3/s)", record high | **CONFIRMED (PRELIMINARY)** |
| **23,000 ft plume** | ~23,000 ft (7,000 m) a.s.l. (NWS + webcams) | Dec 29 DU: 23,000 ft (7,000 m) a.s.l. (NEXRAD `PHWA` confirms >=17,917 ft beam-capped lower bound) | **CONFIRMED** |
| **6.2 million m^3 total lava** | 6.2 million m^3 (8.1 million yd^3) | Dec 29 DU: 6.2 million m^3 ("Tiltmeter data indicate"); avg rate revised 460 -> **550 m^3/s** | **CONFIRMED** |
| **650 ft / 200 m lava fountains** | ~650 ft (200 m) at 7:45 a.m. HST (preliminary) | Dec 29 DU **explicitly revised UP to 885 ft (270 m)** (+36%); Table 2 separately lists 250 m | **OUTDATED PRELIMINARY** |

---

## 2. Strictly Causal Pre-Eruption Results (`N = 40`: `EP40-EP59` + 20 Matched Quiet Controls)

All real-time streaming detectors have exact train/replay feature parity (`scripts/02_causal_analysis.py`), replay **both** episodes (`N=20`) and controls (`N=20`), end seismic/infrasound at `t <= T0 - 5 min`, and apply a **+15 min GOES-18 scan-end buffer** (covering worst-case +/-5 min scan alignment + 10 min scan duration).

### A. Leave-One-Pair-Out CV & Exact Online Replay (20 Folds, `N = 40`)

| Detector / Modality | AUROC | PR-AUC | Online Replay TP | Online Replay FP | Median Lead Time (IQR) | Episode 59 Lead |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Seismic Naive RSAM (1-5 Hz)** | 0.5250 | 0.5155 | 0/20 (0%) | 1/20 (5%)* | n/a | None |
| **Infrasound (`HV.AHUD` 0.5-10 Hz)** | 0.5025 | 0.5244 | 0/20 (0%) | 1/20 (5%)* | n/a | None |
| **Orbital Thermal (`GOES-18` FRP)** | 0.8900 | 0.9000 | 16/20 (80%) | 1/20 (5%)* | 105 min (105-105 min)** | **165 min (2.75 h)** |
| **Seismic Spectral (`HV.RIMD` HF/LF)** | 0.9875 | 0.9875 | 16/20 (80%) | 1/20 (5%)* | 590 min (86-705 min)*** | None (below 12h ctrl max) |
| **3-Sensor Real-Time Fusion (`Seis+Infra+GOES` Z)** | 0.9525 | 0.9495 | 11/20 (55%) | 1/20 (5%)* | 105 min (45-105 min) | **165 min (2.75 h)** |
| **Primary 2-Sensor Real-Time Fusion (`Seis HF/LF + GOES-18` Z)** | **1.0000** | **1.0000** | **20/20 (100%)** | **0/20 (0%)** | **205 min (105-679 min)** | **165 min (2.75 h)** |
| **2-Sensor Window-Level Fusion (Logistic L2)** | **1.0000** | **1.0000** | 20/20 (100%)† | 1/20 (5%)† | n/a | Window-only |
| **Geodesy (`UNR GPS` 3d Rate)** | 0.3250 | 0.4314 | 0/20 (0%)† | 1/20 (5%)† | n/a | Context only (`CTRL47` overlaps EP46) |
| **Geodesy (`UNR GPS` 10d, Deflation-Confounded)** | 0.8825 | 0.8281 | 2/20 (10%)† | 1/20 (5%)† | n/a | Confounded (18/20 ctrl) |

*\*Structural `1/20` FP under max-control LOPO thresholding: the single highest-scoring control always exceeds the max of the other 19 controls when held out.*  
*\*\*Right-censored: EP40-EP58 GOES-18 was sampled starting at `-120 min` (available at `-105 min` after +15m buffer); EP59 was sampled from `-180 min` (`2.93 GW` at `-180 min`, `8.87 GW` at `-20 min`, triggering at `-165 min`).*  
*\*\*\*Upper quartile (`705 min` = `11h45m`) sits near the 12-hour pre-window ceiling (after 30-min rolling warmup).*  
*†Window-level LOPO-CV TP/FP only (`online_replay_tp` is `null` in `summary_metrics.json`).*

### B. Strict Chronological Forward Split (`Train EP40-54 -> Test EP55-59`, `N = 10`)
- **Primary 2-Sensor Real-Time Fusion (`Seis HF/LF + GOES-18` Z):** **`AUROC = 1.0000`**, **`TP = 5/5 (100%)`** (95% Clopper-Pearson CI `[47.8%, 100%]`), **`FP = 0/5 (0%)`** (95% Clopper-Pearson CI `[0%, 52.2%]`).

### C. Operational Benchmark vs HVO Human Alert on Episode 59
- HVO issued its precursory WATCH/ORANGE VAN (`2026/H594`) at `8:39 PM HST` Dec 27 (**`576 min`** before 6:15 AM HST fountaining) based on webcam/tilt observations of precursory overflows starting at `5:34 PM / 8:14 PM HST`. Our automated `165 min` Episode 59 alert therefore **complements** (and does not precede) HVO's human alert, while providing automated multi-sensor coverage across all 20 benchmark episodes.

### D. Co-Eruptive Confirmation (`t in [T0, T0 + 2h]`) & NEXRAD `PHWA` Radar
- **Co-eruptive AUROC (`N = 40`):** Seismic 1-5 Hz RSAM = `0.9775`, GOES-18 FRP = `0.9213`, Infrasound Pa = `0.9000`.
- **Episode 59 (`PHWA` Doppler Radar):** Pre-onset max `51.0 dBZ` -> eruptive column peak **`68.5 dBZ`** with `20 dBZ` echo-top reaching **`17,917 ft a.s.l.`** (beam-capped at `6.25 deg` top tilt) vs `35.5 dBZ` max on quiet control Dec 21.

---

## 3. Single-Event Cross-Volcano Case Study: Mount Etna (June 2, 2025)

Using primary INGV FDSN broadband waveforms (`IV.ECPN..HHZ`) for June 2, 2025 vs quiet control May 26, 2025 (single-event case study using a 1-5 Hz amplitude-ratio detector, not a statistical transfer claim):
- Strictly causal 2-bin persistent `1-5 Hz` tremor ratio relative to the `[-12h, -10h]` early baseline surged to **`23.40x`** (vs **`1.10x`** max on May 26, 2025; `0` control FP bins).
- A `3.0x`-baseline threshold triggered at **`01:35 UTC`**, preceding INGV's documented Strombolian onset (`01:52 UTC`) by **17 min**, lava fountaining (`08:05 UTC`) by **390 min (6.5 h)**, and the pyroclastic flow (`09:23 UTC`) by **468 min (7.8 h)** (all computed directly from INGV bulletin UTC timestamps).

---

## 4. Limitations & Methodological Caveats

1. **Sample Size & Bounds:** `N = 20` Kilauea episodes (`EP40-EP59`) in an open-vent basaltic regime. LOPO-CV pools scores across folds; the date-ordered forward split (`EP55-59`) has `N = 5` episodes and `N = 5` controls (exact Clopper-Pearson 95% CIs: TP `[47.8%, 100%]`, FP `[0%, 52.2%]`).
2. **Matched-Window vs Continuous Deployment:** Matched mid-pause controls (`>= 72 h` from adjacent episodes) measure window-level specificity, not continuous 24/7 false-alarm rates per month.
3. **Sensor Constraints:** ObsPy `merge(fill_value='interpolate')` can bridge short telemetry dropouts; GOES-18 had no pre-onset FDCF detection on 4/20 episodes (cause undetermined without cloud-mask audit) and is right-censored at `-120 min` (`-105 min` post-buffer) on EP40-EP58; single-channel outdoor infrasound is wind-noisy without array beamforming; UNR final GPS carries ~2-week latency; NEXRAD `PHWA` top tilt (`6.25 deg`) beam-caps echo tops at ~17,900 ft a.s.l.
4. **AI Assistance Disclosure:** Automated data acquisition, signal processing, statistical validation, and figure rendering were assisted by AI coding agents under human scientific direction and verification against primary USGS, EarthScope, UNR, NOAA, and INGV records.

---

## 5. Reproducibility

```bash
python3 scripts/01_acquire_and_extract.py
python3 scripts/02_causal_analysis.py
python3 scripts/03_render_card.py
```
