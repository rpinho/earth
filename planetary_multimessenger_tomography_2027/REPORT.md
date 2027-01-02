# Planetary Multi-Messenger Solar-Ionosphere-Ground Tomography Across 4 Major Solar Cycle 25 Storms (2024-2025)

**Headline Result:** Stitching 100% keyless, calibrated archival time series from **5 independent global physical hardware networks** (NOAA GOES-16 XRS, e-CALLISTO solar radio spectrometers, NASA SPDF High-Resolution OMNI L1 spacecraft, NMDB global cosmic-ray neutron monitors, and INTERMAGNET vector magnetometers) across 4 major Solar Cycle 25 geomagnetic storms (March 2024 G4, May 2024 G5 Gannon Superstorm, October 2024 G4, and New Year 2025 G4) recovers a reproducible 4-stage planetary propagation chain:

1. **Speed-of-Light Photon Synchronization (Sun -> Earth):** Ground-based e-CALLISTO FITS radio spectrograms corroborate spaceborne GOES-16 X-ray flares (`X1.1` to `X3.9`) with burst detections up to **310.13 sigma** (`AUSTRIA-UNIGRAZ`, May 10) and **298.53 sigma** (`Australia-ASSA`, Oct 9) within `+/-11.7 min` of the soft X-ray peak.
2. **Heliospheric ICME Aerodynamic Drag (Sun -> L1):** Objective causal flare-to-shock transit times span **32.68 to 37.77 hours** (ballistic mean speeds `1100.3` to `1271.4 km/s`), consistently exceeding in-situ L1 peak solar wind speeds (`578.8` to `1025.9 km/s`) by **1.239x to 1.944x** (mean **1.439x**).
3. **Ring-Current Driving and Delayed Cosmic-Ray Shielding (L1 -> Magnetosphere -> Surface):** Across all 4 storms, the equatorial ring current (`SYM-H`, peaking at `-518.0 nT` in May 2024) lags L1 southward interplanetary electric field driving (`Ey_south`) by point estimates of **+40 to +150 min** (median **+100.0 min**; `r = 0.6445` to `0.8357` in the 3 sustained-sheath storms, exceeding the 500-trial `+/-36-bin` AR(1) null 99th percentile `r_99 = 0.4580`). In turn, the low-rigidity galactic cosmic-ray Forbush decrease (`NMDB` `SOPO`/`OULU`/`KERG`) shows **positive point-estimate lags** behind `SYM-H` in all 4 storms (**+20 to +310 min**, median **+165.0 min**, `r = 0.6507` to `0.8411`, exceeding both the `+/-36-bin` `r_99 = 0.4580` and `+/-72-bin` `r_99 = 0.4984` null thresholds, with `0/500` null pairs reaching `r >= 0.65`; note that 3 of 4 conservative 95% CIs span zero on single-storm noisy pulses). This directional consistency across 4 independent storms matches rapid sheath-driven ring-current injection followed by slower passage of the closed magnetic-cloud flux rope.
4. **Hemispheric Conjugate Synchrony and Auroral-Oval Geometry Confounder (12 INTERMAGNET Stations):** High-latitude northern and southern disturbance envelopes are synchronized at **0.0 min lag** across all 4 storms (`r = 0.3845` to `0.7964`). Enforcing a strict `>=75%` 36-hour post-shock coverage gate (which excludes Mawson `MAW` in January 2025 due to a year-boundary data gap at `19.0%` coverage) and exact common-minute timestamp matching confirms that high-latitude `N/S` RMS `|dH/dt|` ratios stay `> 1.0` in all 4 storms (`1.243x` to `1.573x` complete-station; `1.242x` to `1.572x` on strictly matched 4-station minutes), including Southern Hemisphere summer solstice (`1.499x` complete, `1.245x` on `410` shared Dec 31 minutes). Station-level IGRF centered dipole latitude (`MLAT`) auditing shows why: northern `ABK` (`68.36N`) sits at `+66.31 deg MLAT` directly inside the peak auroral electrojet oval, whereas southern `MAW` (`-67.60S`) sits at `-73.01 deg MLAT` and `SBA` (`-77.85S`) sits at `-79.12 deg MLAT` inside the polar cap.

---

## 1. Keyless Tier-A Physical Hardware Networks Queried

All 5 networks require zero API keys, zero accounts, and zero institutional credentials. Every dataset is fetched deterministically by [`src/fetch_data.py`](src/fetch_data.py).

| # | Hardware Network | Physical Observable & Cadence | Spatial Coverage | Public Endpoint |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **NOAA GOES-16 XRS L2** | Solar soft X-ray irradiance `xrsb_flux` (0.1-0.8 nm, W/m^2), 1-min | Geosynchronous orbit (75.2W) | `https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/goes16/l2/data/xrsf-l2-avg1m_science/` |
| **2** | **e-CALLISTO Solar Radio Network** | Ground solar radio dynamic spectra (20-870 MHz, raw FITS), 0.25-s | Global sunlit spectrometers (9-12 stations/event) | `https://soleil.i4ds.ch/solarradio/data/2002-20yy_Callisto/` |
| **3** | **NASA SPDF High-Res OMNI** | Bow-shock-nose shifted L1 `B_mag`, `Bz_gsm`, `V_sw`, `P_dyn`, `SYM-H`, 1-min | L1 Lagrange point (`Wind`/`ACE`/`DSCOVR`) | `https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/monthly_1min/` |
| **4** | **NMDB Neutron Monitor Database** | Efficiency-corrected cosmic-ray count rate (counts/s), 10-min | 6 global stations (`SOPO`, `OULU`, `KERG`, `NEWK`, `JUNG`, `MXCO`; 0.10-8.28 GV) | `https://www.nmdb.eu/nest/draw_graph.php` |
| **5** | **INTERMAGNET HAPI 3.1** | Calibrated vector geomagnetic field `X, Y, Z, F` (`H = sqrt(X^2+Y^2)`), 1-min | 12 contributing global observatories (of 13 requested; `DRV` returned HTTP 400) | `https://imag-data.bgs.ac.uk/GIN_V1/hapi/data` |

---

## 2. Four-Storm Multi-Messenger Propagation Table

| Storm (Season) | Parent Flare (GOES-16) | e-CALLISTO Radio Burst (`dt` vs GOES) | L1 Shock Arrival (OMNI) | Transit / `v_bar` vs `V_1AU` (Drag) | Peak `SYM-H` (nT) | `Ey -> SYM-H` Lag (`r`) | `SYM-H -> FD` Lag (`r`) | `High-N <-> High-S` Lag (`r`) |
| :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **March 2024 G4 Storm** (Vernal Equinox) | `X1.1` (`2024-03-23T01:33:00Z`) | `ALASKA-ANCHORAGE` **11.65 sigma** (`+11.68m` vs `X1.1`) | `2024-03-24T15:11:00Z` | 37.63h / 1104.2 vs 870.8 km/s (**1.268x**) | `-174.0` | `+40m` (`r=0.3684`) | `+210m` (`r=0.7691`) | `0.0m` (`r=0.7964`) |
| **May 2024 G5 Gannon Superstorm** (NH Summer Approach) | `X2.2` (`2024-05-09T09:13:00Z`) | `AUSTRIA-UNIGRAZ` **310.13 sigma** (`-8.63m` vs `X3.9`) | `2024-05-10T17:54:00Z` | 32.68h / 1271.4 vs 1025.9 km/s (**1.239x**) | `-518.0` | `+90m` (`r=0.7414`) | `+120m` (`r=0.6507`) | `0.0m` (`r=0.7074`) |
| **October 2024 G4 Severe Storm** (Autumnal Equinox) | `X1.8` (`2024-10-09T01:56:00Z`) | `Australia-ASSA` **298.53 sigma** (`-10.45m` vs `X1.8`) | `2024-10-10T15:42:00Z` | 37.77h / 1100.3 vs 842.9 km/s (**1.305x**) | `-390.0` | `+110m` (`r=0.8357`) | `+310m` (`r=0.8411`) | `0.0m` (`r=0.6221`) |
| **New Year 2025 G4 Storm** (SH Summer Solstice) | `X1.6` (`2024-12-30T04:14:00Z`) | `AUSTRIA-UNIGRAZ` **12.40 sigma** (`+10.82m` vs `X1.1`) | `2024-12-31T17:10:00Z` | 36.93h / 1125.1 vs 578.8 km/s (**1.944x**) | `-239.0` | `+150m` (`r=0.6445`) | `+20m` (`r=0.7685`) | `0.0m` (`r=0.3845`) |

*Notes:* Positive lag means the downstream observable lags the upstream driver. `l1_shock_utc` is the bow-shock-nose OMNI composite shock-score peak (for March 24, 2024, the composite score peaks at `15:11Z` giving `37.63 h` transit, while the initial OMNI pressure jump at `14:38Z` / ground SSC `14:37Z` gives `37.08 h` transit and preserves the exact `+40m` `Ey -> SYM-H` lag). Quiet baselines use the 18-hour pre-shock window `[shock - 20h, shock - 2h]` (minimum baseline `SYM-H`: Mar `-92.0 nT`, May `-10.0 nT`, Oct `-40.0 nT`, Jan `-10.0 nT`), avoiding earlier unrelated disturbances such as the Oct 8 `-155 nT` excursion. In March 2024 G4, the brief northward-turning sheath weakens the linear `Ey -> SYM-H` correlation (`r = 0.3684`, below `r_99 = 0.4580`), so that pair is reported transparently as statistically weak. All 4 `SYM-H -> FD` correlations (`r = 0.6507` to `0.8411`) exceed the `+/-72-bin` AR(1) null `r_99 = 0.4984`, and 3 of 4 `Ey -> SYM-H` correlations (`r = 0.6445` to `0.8357`) exceed the `+/-36-bin` null `r_99 = 0.4580`.

---

## 3. Cosmic-Ray Forbush Decrease Rigidity Scaling (6 NMDB Stations)

Peak 30-minute rolling-median Forbush decrease amplitudes (`%` drop below the 18-hour pre-shock baseline) follow an overall declining power-law trend with vertical geomagnetic cutoff rigidity `Rc` across all 4 storms (`R^2 = 0.8006` to `0.9260` for `Rc >= 0.81 GV`), with minor adjacent-station near-ties within statistical noise (e.g., `OULU` vs `KERG` in May 2024):

| Storm | `SOPO` (0.10 GV, 2835m) | `OULU` (0.81 GV) | `KERG` (1.14 GV) | `NEWK` (2.40 GV) | `JUNG` (4.49 GV, 3570m) | `MXCO` (8.28 GV, 2274m) | `gamma_app` (`Rc >= 0.81 GV`) | `R^2` (`p`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **March 2024 G4 Storm** | **23.87%** | 14.82% | 13.47% | 14.27% | 11.84% | 11.18% | `0.113` | `0.8006` (`p=0.04034`) |
| **May 2024 G5 Gannon Superstorm** | **14.59%** | 11.29% | 11.64% | 10.51% | 9.36% | 8.13% | `0.148` | `0.9260` (`p=0.00873`) |
| **October 2024 G4 Severe Storm** | **11.73%** | 10.30% | 10.30% | 9.72% | 7.92% | 7.10% | `0.170` | `0.9164` (`p=0.01053`) |
| **New Year 2025 G4 Storm** | **5.36%** | 4.71% | 4.30% | 3.92% | 3.73% | 2.39% | `0.249` | `0.8229` (`p=0.03348`) |

**Physical Interpretation of `gamma_app = 0.113-0.249`:** Canonical sea-level primary Forbush rigidity spectra have steeper exponents (`gamma ~ 0.5-1.0`). The apparent raw count-rate slope here is flattened because the highest-cutoff stations (`JUNG` 3,570 m, `MXCO` 2,274 m) sit at mountain altitude where lower atmospheric overburden enhances secondary neutron yield, while polar `SOPO` (0.10 GV, 2,835 m) is atmospheric-cutoff limited (~1 GV) rather than geomagnetically limited.

---

## 4. Hemispheric Asymmetry & Auroral-Oval Geometry Audit (12 INTERMAGNET Stations)

All station `dH/dt` metrics are computed strictly over the exact **36-hour post-shock storm window** `[shock, shock + 36h]` (`2,160` expected 1-minute steps). Stations with `< 75%` coverage (specifically `MAW` at `19.0%` in January 2025 due to a 2024/2025 boundary gap) are excluded from the complete-station aggregate, and we also report the exact common-minute 4-station intersection:

| Storm | Season | Complete-Station `N/S` RMS `|dH/dt|` | 4-Station Common-Minute `N/S` (`n`) | Common `ABK / MAW` | Station RMS `|dH/dt|` (nT/min) |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **March 2024 G4 Storm** | Vernal Equinox | `1.432x` | `1.432x` (`n=2161m`) | `1.766x` | `ABK` 30.22, `MAW` 17.11, `HRN` 20.82, `SBA` 18.53 |
| **May 2024 G5 Gannon Superstorm** | NH Summer Approach | `1.243x` | `1.242x` (`n=2161m`) | `1.255x` | `ABK` 57.48, `MAW` 45.79, `HRN` 33.30, `SBA` 27.28 |
| **October 2024 G4 Severe Storm** | Autumnal Equinox | `1.573x` | `1.572x` (`n=2161m`) | `1.962x` | `ABK` 36.07, `MAW` 18.38, `HRN` 19.52, `SBA` 16.97 |
| **New Year 2025 G4 Storm** | SH Summer Solstice | `1.499x` | `1.245x` (`n=410m`) | `2.736x` | `ABK` 30.10, `MAW` 5.32 (cov 19%), `HRN` 10.12, `SBA` 13.42 |

**Why North > South Across All 4 Seasons:** Computing IGRF-13/14 centered dipole latitudes (`MLAT`, dipole pole `80.7N, 72.7W`) exposes the geometric confounder:
- `ABK` (68.36N, 18.82E) -> **`+66.31 deg MLAT`** (directly under the peak auroral electrojet oval)
- `MAW` (-67.60S, 62.88E) -> **`-73.01 deg MLAT`** (poleward edge of the oval)
- `HRN` (77.00N, 15.55E) -> **`+74.30 deg MLAT`**
- `SBA` (-77.85S, 166.78E) -> **`-79.12 deg MLAT`** (deep polar cap)

Thus, geographic latitude matching creates a persistent northern bias in ground `dH/dt` hazard statistics unless observatories are paired in geomagnetic (`MLAT`/`AACGM`) coordinates and verified for identical temporal coverage.

---

## 5. Synthetic Injection-Recovery & AR(1) Null Calibration

To validate our 10-minute cross-correlation lag estimator and symmetric bivariate AR(1) residual bootstrap against autocorrelated geophysical noise, we ran **200 Monte Carlo injection-recovery trials** (`40` trials at each true lag `{-180, -90, 0, +90, +180}` min, storm-shaped asymmetric pulses in colored AR(1) noise with `phi = 0.90`) plus **500 independent AR(1) null trials**:

- **Overall lag recovery bias:** **`-1.50 min`**
- **Overall lag RMSE:** **`45.20 min`**
- **Symmetric bivariate AR(1) bootstrap 95% CI empirical coverage:** **`98.5%`** (conservative coverage across all 5 true lags: `97.5%` to `100.0%`)
- **Null calibration (`N = 500` uncoupled AR(1) pairs):** `p95` max `r = 0.3582`, `p99` max `r = 0.4580`, and **`0/500`** null pairs reached `r >= 0.65` (upper 95% Clopper-Pearson bound `< 0.60%`).

---

## 6. Independent Cross-Lab Red-Team Audit Trail

An independent adversarial audit by `codex exec -m gpt-6.3-astra` (`audit/codex_redteam_audit.md`) caught two genuine P0 defects in v1 (a 10-hour early March 2024 shock pick and the January 2025 Mawson `MAW` year-boundary coverage gap) plus two P1 statistical/parity issues (uncalibrated 71.5% bootstrap coverage and hand-copied table mismatches). Every P0 and P1 finding was resolved in v2: objective shock-front scoring, strict `>=75%` coverage gating + common-minute matching, symmetric bivariate AR(1) residual bootstrap (`98.5%` empirical 95% CI coverage), 500-trial null calibration, and programmatic JSON-to-Markdown report generation (`src/build_reports.py`).

---

## 7. Reproducibility

```bash
uv run --with numpy --with scipy --with netCDF4 --with astropy --with pandas python3 src/fetch_data.py
uv run --with numpy --with scipy --with pandas python3 src/analyze_tomography.py
uv run --with matplotlib --with pandas --with numpy python3 src/plot_tomography.py
python3 src/build_reports.py
```
