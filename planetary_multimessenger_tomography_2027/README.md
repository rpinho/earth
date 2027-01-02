# Planetary Multi-Messenger Solar-Ionosphere-Ground Tomography (2024-2025)

Reproducible open-science study stitching **5 keyless Tier-A physical hardware networks** (NOAA GOES-16 XRS, e-CALLISTO solar radio spectrometers, NASA SPDF High-Resolution OMNI L1 spacecraft, NMDB cosmic-ray neutron monitors, and INTERMAGNET global magnetometers) across 4 major Solar Cycle 25 geomagnetic storms (March 2024 G4, May 2024 G5 Gannon Superstorm, October 2024 G4, and New Year 2025 G4).

![Planetary Multi-Messenger Tomography](figures/planetary_multimessenger_tomography_v1.png)

## Key Findings

- **End-to-End 5-Network Propagation Chain:** Ground e-CALLISTO solar radio bursts (up to **310.13 sigma** on May 10 and **298.53 sigma** on Oct 9) synchronize with spaceborne GOES-16 X-ray flares (`X1.1`-`X3.9`), followed by **32.68-37.77 h** ICME transits showing universal inner-heliosphere aerodynamic drag (`v_bar / V_1AU = 1.239x-1.944x`, mean `1.439x`).
- **Ring-Current Lag & Cosmic-Ray Forbush Delay:** Equatorial ring-current depression (`SYM-H`, peaking at `-518.0 nT` in May 2024) lags L1 southward electric field driving (`Ey_south`) by a median point estimate of **+100.0 min** (`r = 0.6445-0.8357` in the 3 sustained-sheath storms). Galactic cosmic-ray Forbush decreases (`NMDB` `SOPO`/`OULU`/`KERG`) show positive point-estimate lags behind `SYM-H` in all 4 storms (**+20 to +310 min**, median **+165.0 min**, `r = 0.6507-0.8411`, `0/500` null pairs `>= 0.65`) and follow an overall declining rigidity power law across the 5 geomagnetic-cutoff stations (`Rc >= 0.81 GV`, `R^2 = 0.8006-0.9260`, with atmospheric-cutoff `SOPO` 0.10 GV reported separately).
- **Conjugate Synchrony & Dipole-Offset Hazard Confounder:** High-latitude northern and southern magnetometers show **0.0 min** conjugate lag across all 4 storms (`r = 0.3845-0.7964`). Even after enforcing a `>=75%` coverage gate (excluding `MAW` in Jan 2025 at `19.0%` coverage) and exact common-minute matching, geographic `N/S` RMS `|dH/dt|` ratios stay `> 1.0` across all 4 seasons (`1.243x-1.573x` complete-station; `1.242x-1.572x` on matched 4-station minutes), traced via IGRF dipole `MLAT` to auroral-oval geometry (`ABK` `+66.31 deg` inside oval vs. `MAW` `-73.01 deg` and `SBA` `-79.12 deg`).
- **Injection-Recovery Validated:** 200-trial AR(1) (`phi = 0.90`) synthetic injection-recovery confirms near-zero lag bias (`-1.50 min`), `45.20 min` RMSE, conservative `98.5%` empirical 95% CI coverage, and `0/500` null false positives at `r >= 0.65` (`p99 r = 0.4580`).

## Repository Layout

- `src/fetch_data.py` - Keyless archival downloader for all 5 physical hardware networks
- `src/analyze_tomography.py` - Shock detection, cross-correlation lags, symmetric AR(1) bootstrap, rigidity scaling, dipole MLAT audit, and 200-trial injection-recovery
- `src/plot_tomography.py` - Renders `2400x1800` `pal256` Warm Editorial figure directly from JSON
- `src/build_reports.py` - Generates `REPORT.md` and `README.md` programmatically from `data/tomography_results.json`
- `data/tomography_results.json` - Complete machine-readable results
- `REPORT.md` - Full technical report and tables
- `audit/` - Independent cross-lab red-team audit (`codex exec -m gpt-6.3-astra`)
