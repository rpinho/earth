# Global Bolide Airburst and Deep-Sea Hydrophone / Seismic Cross-Correlator

**One-sentence method:** Combine four keyless Tier-A physical sensor networks (NASA CNEOS / GMN optical bolide catalogs, citizen Raspberry Shake and Boom microbarographs, EarthScope / IRIS broadband seismic and CTBTO infrasound arrays, and NSF OOI cabled seafloor hydrophones) using a gap-gated, site-grouped 3rd-largest order-statistic vespagram (`T_3rd`), signed array waveform cross-correlation, and 10,000-trial off-event Monte Carlo null calibration.

**Primary KPI:** 4/4 recent North American CNEOS bolides recovered across independent professional and citizen networks at `p_MC = 0.00010` (`0/10,000` exceedances; 95% binomial upper bound `p < 3.0e-4`), 0/100 false recoveries on blank (`0.00 Pa`) 4-site injections, and clean rejection (`confirmed = False`, `p_MC = 0.2804`) of a high-altitude uncataloged GMN fireball that previously spoofed a naive single-array stack.

---

## 1. Real Tier-A Sensor Networks Stitched

1. **NASA CNEOS Fireball API** (`https://ssd-api.jpl.nasa.gov/fireball.api`): 197 geolocated global bolides (2021 to 2026); top 4 recent North American continental/coastal events selected as positive controls.
2. **Global Meteor Network (GMN)** (`https://globalmeteornetwork.org/data/traj_summary_data/monthly/traj_summary_monthly_202701.txt`): Bright uncataloged optical fireball `20270101130844_FyzGP` (2027-01-01 13:08:44.56 UTC, Mojave Desert, Peak AbsMag `-5.59`, `HtEnd = 69.4 km`, estimated mass `3.24e-3 kg`, 3 optical cameras, absent from CNEOS).
3. **Citizen Raspberry Shake and Boom FDSNWS** (`https://data.raspberryshake.org/fdsnws/dataselect/1/`): 100 Hz `AM` network citizen microbarographs (`HDF`) and geophones (`EHZ`).
4. **EarthScope / IRIS FDSNWS** (`https://service.iris.edu/fdsnws/dataselect/1/`): Broadband seismic (`UW`, `N4`, `NE`, `US`, `OH`, `CI`), volcano infrasound (`CC`), CTBTO International Monitoring System infrasound arrays (`IM.I56US`, `IM.I57US`), and **NSF OOI Cabled Seafloor Hydrophones and Seismometers** (`OO.AXBA1` at `-2,607.2 m` Axial Seamount Base; `OO.HYS14` at `-775.0 m` Hydrate Summit).

---

## 2. Positive Controls and Uncataloged GMN Search

All channels pass strict gap QC (`<= 1%` missing samples; `CC.PALI.BDF` with a 205.1 s gap and `AM.R9203.HDF` with 193 gaps totaling 644.0 s are rejected before filtering). Multi-element arrays (`IM.I56US`, `IM.I57US`) and co-located `BDF+HHZ` sites count as **one independent site group each**, and network significance uses the **3rd-largest independent site score (`T_3rd`)** so 1 to 2 loud local stations cannot trigger a detection.

| Event | CNEOS Yield (kt) | Alt (km) | QC Pass (Rej) | Indep. Groups | Best `c_3D` (km/s) | `T_3rd` Score | 10k MC `p99.9` | `p_MC` (10k) | Array `r_med` | Broadband `P_zc` (s) | Ens/Silber Proxy (kt) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **2026-05-30 Cape Cod, MA** | 1.10 | 32.0 | 13 (0) | 12 | 0.290 | **5.241** | 2.963 | `0.00010` | n/a | 3.050 | 0.199 | **CONFIRMED** |
| **2026-08-14 Central WA** | 0.13 | 30.0 | 14 (1) | 12 | 0.313 | **5.472** | 1.295 | `0.00010` | **0.851** | 1.377 | 0.015 | **CONFIRMED** |
| **2025-06-26 Atlanta, GA** | 0.48 | 32.6 | 8 (0) | 6 | 0.309 | **4.504** | 2.793 | `0.00010` | n/a | 2.840 | 0.157 | **CONFIRMED** |
| **2026-03-17 Northern OH** | 0.37 | 45.0 | 11 (0) | 10 | 0.316 | **3.670** | 2.262 | `0.00010` | n/a | 4.745 | 0.847 | **CONFIRMED** |
| **2027-01-01 Mojave GMN** | None (GMN) | 69.4 | 7 (1) | 3 | 0.349 | **0.629** | 0.951 | `0.28037` | **0.244** | Suppressed | Suppressed | **NULL (REJECTED)** |

### Key Physical Highlights

- **Citizen vs. Professional Cross-Verification (2026-05-30 Cape Cod, 1.10 kt):** Citizen Raspberry Shake microbarographs `AM.R11C3.HDF` (`34.1 Pa`, `SNR = 1,515`) and `AM.R5BB4.HDF` (`31.4 Pa`, `SNR = 1,070`) at 65 to 72 km match EarthScope `N4.L64A.BDF` (`5.94 Pa`, `SNR = 476`) and `N4.M63A/L61B/I63A` out to 228 km.
- **CTBTO Array Wavefront Closure (2026-08-14 Central Washington, 0.13 kt):** Across three elements of `IM.I56US` (`I56H1/H3/H4`, 180 to 182 km), signed pairwise waveform cross-correlations are `0.888`, `0.851`, and `0.767` (median `0.851`), with pairwise lags `-3.90 s`, `+2.20 s`, and `+6.15 s` giving a **50 ms triangle closure residual** (`|-3.90 + 6.15 - 2.20| = 0.05 s`). Simultaneously, five citizen Raspberry Shake `HDF` stations at 193 to 210 km recover the airburst at `SNR = 137 to 335` (`c_h = 0.294 to 0.309 km/s`), while `UW.SAW.HHZ` (`d = 0.25 km`) records an early arrival at `t = 79.68 s` (`c_3D = 0.368 km/s` after 700 m elevation correction, consistent with either a lower terminal fragmentation height ~25 km or CNEOS 0.1 deg horizontal position uncertainty).
- **Matched-Passband (`1.0-5.0 Hz`) Co-Located Air-to-Ground Coupling:** Re-filtering both `BDF` and `HHZ` in the identical `1.0-5.0 Hz` band confirms tight acoustic-to-seismic coupling at `N4.L64A` (`|r| = 0.700`, `lag = +0.08 s`), `N4.Y52A` (`|r| = 0.754`, `lag = +0.08 s`), `N4.152A` (`|r| = 0.422`, `lag = +0.10 s`), and `N4.N51A` (`|r| = 0.401`, `lag = -0.06 s`).
- **Uncataloged GMN Mojave Null (2027-01-01):** At `HtEnd = 69.4 km` and `3.24e-3 kg` (`~2.0e-6 kt` kinetic energy), the meteor produces no coherent regional infrasound (`T_3rd = 0.629`, `p_MC = 0.2804`, `IM.I57US` median pairwise correlation `0.244 < 0.50`, quietest site noise MAD `0.00593 Pa`).

---

## 3. Synthetic Injection-Recovery Calibration (4-Site Network)

We inject Friedlander N-wave pulses (`p(t) = (1 - t/tau) exp(-t/tau)`, `tau in [0.35, 0.85] s`) calibrated to exact in-band (`0.5-5.0 Hz`) peak overpressure into 27 real pre-event quiet Raspberry Shake `HDF` and EarthScope `BDF` noise traces across 4-site networks (100 trials per amplitude; association rule: `>= 3/4` sites exceed `SNR >= 8.0` within `+-3.0 s` mutual coherence):

| In-Band Peak Overpressure (Pa) | Valid Trials | Recovered | Recovery Rate | Timing RMSE (s) |
| :---: | :---: | :---: | :---: | :---: |
| **0.00 (Blank Control)** | 100 | 0 | **0.0%** | n/a |
| 0.01 | 100 | 0 | 0.0% | n/a |
| 0.02 | 100 | 1 | 1.0% | 0.080 |
| 0.05 | 100 | 18 | 18.0% | 0.228 |
| 0.10 | 100 | 45 | 45.0% | 0.288 |
| 0.20 | 100 | 79 | 79.0% | 0.071 |
| 0.50 | 100 | 85 | 85.0% | 0.394 |
| **1.00** | 100 | 94 | **94.0%** | **0.071** |

---

## 4. NSF OOI Cabled Seafloor Hydrophones and Seismometers

We retrieved 200 Hz seafloor hydrophone (`HDH`) and co-located broadband seismometer (`HHZ`) waveforms from Axial Seamount Base (`OO.AXBA1`, `-2,607.2 m` metadata elevation) and Hydrate Summit (`OO.HYS14`, `-775.0 m`) across two 30-minute windows:

| Window | Station | Elev (m) | `1-10 Hz` Noise MAD (Pa) | `1-10 Hz` Max SNR | Air+Water Window SNR | `HDH-HHZ` Coh `0.2-1.0 Hz` (Full / Pre-200s / Post-200s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `2026-08-14` Ambient (WA inland) | `OO.AXBA1` | `-2,607.2` | `0.00758` | `15.82` | n/a (inland) | `0.536` / `0.612` / `0.536` |
| `2026-08-14` Ambient (WA inland) | `OO.HYS14` | `-775.0` | `0.01364` | `16.16` | n/a (inland) | `0.270` / `0.326` / `0.265` |
| `2022-06-07` Offshore Mendocino (`0.099 kt`, 597.3 km) | `OO.AXBA1` | `-2,607.2` | `0.01111` | `9.93` | **`4.06` (Null)** | `0.564` / `0.544` / `0.592` |

- **Ambient Microseism Proof:** Equal-duration pre-event (`200 s`) vs. post-event (`200 s`) subwindow checks prove that the `0.536 to 0.564` `HDH-HHZ` coherence at `0.2-1.0 Hz` is steady ambient seafloor Rayleigh-wave coupling, not a bolide transient.
- **Offshore Bolide Non-Detection:** For the `2022-06-07` offshore Mendocino bolide (`41.1 km` burst altitude, `597.3 km` range), the physical air-leg plus water-leg window (`41.1/0.30 + 597.3/1.48 = 540.6 s`) shows `SNR = 4.06` against `0.01111 Pa` noise MAD (no deep-sea acoustic detection).

---

## 5. Independent Cross-Lab Red-Team Audit (GPT-6.3 Astra) and Resolutions

An independent adversarial audit by `codex exec -m gpt-6.3-astra` (`model_reasoning_effort="high"`) caught six concrete flaws in v1, all fixed in v2:
1. **Artificial MC Null Ceiling:** v1 circularly rolled only 140 s pre-event snippets, mathematically guaranteeing `0/10,000` exceedances even on Mojave noise. Fixed in v2 via site-grouped `T_3rd` order statistics and off-event full-trace background shifts (`Mojave p_MC` rose from `0.00010` to `0.28037`).
2. **Array Vote-Stuffing and Wind False Positives:** v1 gave 5 co-located `IM.I57US` elements 5/8 votes. Fixed via independent site grouping plus signed pairwise waveform cross-correlation (`IM.I56US r_med = 0.851` PASS vs. `IM.I57US r_med = 0.244` FAIL).
3. **Silent Gap Interpolation:** v1 interpolated across 193 gaps (644 s) on `AM.R9203` and 205 s on `CC.PALI`. Fixed via explicit `st.get_gaps()` QC rejection (`max_gap_frac = 0.01`).
4. **Filter-Clipped Yield Periods:** v1 measured periods after a `0.5-5.0 Hz` filter, underestimating CNEOS yields by 16 to 120x. Fixed via broadband (`0.08-4.0 Hz`) zero-crossing periods and Silber et al. (2025) / Ens et al. (2012) multi-station scaling (regional-distance proxy now within 2.3 to 5.5x on Cape Cod, Georgia, and Ohio, while noting short-range line-source caveats and suppressing yields on failed associations).
5. **Injection-Recovery Blank Control:** v1 ran single-station recovery without a `0.00 Pa` blank. Fixed via 4-site network injection-recovery with explicit `0.00 Pa` blank (`0/100` false recoveries).
6. **OOI Mendocino Retrieval and Coherence Control:** Added bounded exponential backoff (recovering `2022-06-07` `OO.AXBA1` cleanly), metadata elevations, `dB re 1 Pa^2/Hz` units, pre/post coherence controls, and physical air+water travel time for the offshore event.
