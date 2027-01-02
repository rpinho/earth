# Global Bolide Airburst & Deep-Sea Hydrophone / Seismic Cross-Correlator

Reproducible multi-network geophysical pipeline stitching four keyless Tier-A physical sensor networks:
- **NASA CNEOS Fireball API** and **Global Meteor Network (GMN)** optical trajectories
- **Raspberry Shake and Boom** citizen microbarographs and geophones (`AM` FDSNWS)
- **EarthScope / IRIS** broadband seismic, volcano infrasound, and CTBTO arrays (`UW`, `N4`, `CC`, `IM`, `NE`, `US`, `OH`, `CI`)
- **NSF OOI Cabled Seafloor Hydrophones and Seismometers** (`OO.AXBA1` at Axial Seamount Base `-2,607.2 m`, `OO.HYS14` at Hydrate Summit `-775.0 m`)

![Multi-Network Bolide and Seafloor Cross-Correlator](bolide_seafloor_cross_correlator_v1.png)

## Headline Results

- **4/4 CNEOS positive-control bolides recovered (`p_MC = 0.00010`, `0/10,000` null exceedances):**
  - `2026-05-30` Cape Cod, MA (`1.10 kt`): 12 independent site groups, `c_3D = 0.290 km/s`, `T_3rd = 5.241` (`null p99.9 = 2.963`), citizen RShake peak `34.1 Pa` (`SNR = 1,515`), co-located `N4.L64A` air-ground `|r| = 0.700` at `lag = +0.08 s`.
  - `2026-08-14` Central Washington (`0.13 kt`): 12 independent site groups, `c_3D = 0.313 km/s`, `T_3rd = 5.472` (`null p99.9 = 1.295`), CTBTO `IM.I56US` signed array correlation `r_med = 0.851` with `0.05 s` triangle closure, plus 5 citizen RShake `HDF` recoveries (`SNR = 137 to 335`).
  - `2025-06-26` Atlanta / Georgia (`0.48 kt`): 6 independent site groups, `c_3D = 0.309 km/s`, `T_3rd = 4.504` (`null p99.9 = 2.793`), co-located `N4.Y52A` air-ground `|r| = 0.754` at `lag = +0.08 s`.
  - `2026-03-17` Northern Ohio (`0.37 kt`): 10 independent site groups, `c_3D = 0.316 km/s`, `T_3rd = 3.670` (`null p99.9 = 2.262`).
- **Uncataloged GMN fireball cleanly rejected (`confirmed = False`, `p_MC = 0.2804`):** `2027-01-01` Mojave GMN meteor (`mag = -5.59`, `HtEnd = 69.4 km`, `3.24 g`) shows incoherent `IM.I57US` array correlation (`r_med = 0.244`) and gap-rejected `AM.R9203` (193 gaps, 644 s).
- **4-site synthetic Friedlander injection-recovery:** `0.0%` false recoveries on `0.00 Pa` blank controls; `45%` at `0.10 Pa`, `79%` at `0.20 Pa` (`RMSE = 0.071 s`), and `94%` at `1.00 Pa` (`RMSE = 0.071 s`).
- **NSF OOI Seafloor Hydrophones (`OO.AXBA1`, `OO.HYS14`):** Persistent `0.2-1.0 Hz` `HDH-HHZ` coherence (`0.536 to 0.564` at `-2,607.2 m`, verified pre-event vs. post-event) confirms ambient seafloor microseismic Rayleigh waves; offshore `2022-06-07` Mendocino bolide (`0.099 kt`, `597.3 km`) shows null coupling (`SNR = 4.06`) in the physical air+water arrival window.

## Reproduce

```bash
python3 bolide_correlator.py
python3 make_figure.py
```

Full methodology, exact tables, and the independent GPT-6.3 Astra red-team audit resolutions are documented in [REPORT.md](REPORT.md) and [results.json](results.json).
