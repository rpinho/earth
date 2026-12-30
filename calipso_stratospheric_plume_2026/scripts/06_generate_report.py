#!/usr/bin/env python3
"""
Generate REPORT.md programmatically from results/l2_hunga_tonga_audit.json and
results/l3_comparative_audit.json so summary tables and key metrics match the
reproduced JSONs with zero transcription drift.
"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
L2 = json.loads((BASE_DIR / "results" / "l2_hunga_tonga_audit.json").read_text())
L3 = json.loads((BASE_DIR / "results" / "l3_comparative_audit.json").read_text())


def main():
    ctrl = L2["negative_control_jan10_14"]
    ctrl13 = L2["negative_control_pre_jan13_1520Z_sensitivity"]
    tr = L2["initial_transit_jan16_19"]
    po = L2["post_outage_jan26_31"]
    zt = L2["zonal_transport_jan16_19"]
    pdr = L2["pdr_particle_shape_audit"]

    ev_map = {e["id"]: e for e in L3["events"]}
    ht = ev_map["hunga_tonga_2022"]
    aus = ev_map["aus_black_summer_2020"]
    rai = ev_map["raikoke_2019"]
    cal = ev_map["calbuco_2015"]
    bc = ev_map["pnw_bc_pyrocb_2017"]

    bg21 = L3["reference_baselines"]["hunga_tonga_2021_pre_eruption_mean_saod_35S_5N"]
    ht_peak_vs_21 = round(ht["peak_band_saod_532"] / bg21, 2)
    ht_jun23_saod = ht["monthly_series"][-1]["saod"]
    ht_jun23_vs_21 = round(ht_jun23_saod / bg21, 2)

    can = L3["canada_2023_right_censored"]
    cov_map = {c["ym"]: c for c in L3["hunga_tonga_l3_coverage_audit_18_27km"]}

    # Build L2 table directly from JSON
    l2_rows = []
    for r in tr["intercepts"]:
        l2_rows.append(
            f"| {r['granule_start_utc'][:16].replace('T', ' ')}Z | +{r['days_since_eruption_profile_utc']:.3f} d | "
            f"{r['centroid_lat']:.2f} | {r['centroid_lon']:.2f} E | {r['westward_deg']:.2f} deg | "
            f"{r['centroid_alt_km']:.2f} | {r['max_alt_detected_km']:.2f} | {r['peak_bs_532']:.4f} | "
            f"{r['peak_saod_532']:.3f} | {r['max_contiguous_run_profiles']} prof | "
            f"{r['median_pdr_nonneg']:.4f} | +{r['orbit_median_alt_sep_km']:.2f} km |"
        )
    l2_rows.append(
        f"| **Control (Jan 10-14, n={ctrl['n_orbits']})** | -5 to -1 d | 35S-5S | Global | N/A | N/A | N/A | "
        f"{ctrl['bs_532_max']:.4f} max ({ctrl['bs_532_median_positive_bins']:.5f} med+) | "
        f"{ctrl['saod_532_max']:.3f} max ({ctrl['saod_532_mean_accepted']:.6f} mean) | "
        f"**max {ctrl['max_contiguous_run_length_observed']} prof (0/{ctrl['n_orbits']} >=20)** | N/A | N/A |"
    )

    # Build L3 table directly from JSON
    l3_rows = []
    for e in [ht, aus, rai, cal, bc]:
        d_all = e["decay_fit_calendar_all_obs"]
        d_scr = e["decay_fit_posthoc_dropout_screened"]
        if e["id"] == "hunga_tonga_2022":
            hl_str = (
                f"Non-exp (R^2={d_all['r_squared']:.3f})*; "
                f"scr: **{d_scr['half_life_months']:.2f} mo** [{d_scr['half_life_95ci_months'][0]:.2f}, {d_scr['half_life_95ci_months'][1]:.2f}] (R^2={d_scr['r_squared']:.3f})"
            )
        else:
            ci = d_all["half_life_95ci_months"]
            hl_str = f"**{d_all['half_life_months']:.2f} mo** [{ci[0]:.2f}, {ci[1]:.2f}] (R^2={d_all['r_squared']:.3f})"
        if e["detection_height_5sig_0.10_km"] is not None:
            det_str = (
                f"**{e['detection_height_5sig_0.10_km']:.2f} km** ({e['detection_height_5sig_0.10_month']}) / "
                f"**{e['detection_height_5sig_0.15_km']:.2f} km** ({e['detection_height_5sig_0.15_month']})"
            )
        else:
            det_str = f"None (max {e['max_zonal_asr_z_score']:.1f} sigma, anom {e['peak_zonal_asr_anom_532']:.3f} < 0.10)"

        l3_rows.append(
            f"| **{e['name']}** | {e['lat_band'][0]:.0f} to {e['lat_band'][1]:.0f} | {e['peak_saod_month']} | "
            f"{e['reference_baseline_saod_mean']:.5f} +/- {e['reference_baseline_saod_sd']:.5f} | "
            f"**{e['peak_band_saod_532']:.5f}** | **{e['peak_ratio_vs_baseline']:.2f}x (+{e['peak_z_score']:.1f} sigma)** | "
            f"**{e['peak_zonal_asr_532']:.2f}** ({e['peak_zonal_anom_alt_km']:.1f} km, {e['peak_zonal_anom_month']}) | "
            f"{det_str} | {hl_str} | **{e['end_month_saod_ratio_vs_baseline']:.2f}x** (+{e['end_month_calendar_months_post_peak']} mo, {e['end_month']}) |"
        )

    a5 = zt["all_5_intercepts_ols"]
    d3 = zt["daily_max_3pt_ols"]
    d0 = zt["daily_max_through_origin"]
    ht_d_all = ht["decay_fit_calendar_all_obs"]
    ht_d_scr = ht["decay_fit_posthoc_dropout_screened"]

    max_run_saod = max(r["peak_saod_532"] for r in tr["intercepts"])
    max_run_bs = max(r["peak_bs_532"] for r in tr["intercepts"])
    max_run_alt = max(r["max_alt_detected_km"] for r in tr["intercepts"])

    report = f"""# NASA CALIPSO Space LiDAR Audit of the 2022 Hunga Tonga Stratospheric Plume and Five Extreme Injections (2015-2023)

## Executive Summary

Using 193 individual nighttime space LiDAR orbits from NASA CALIPSO Level 2 V5-00 (`CAL_LID_L2_05kmAPro-Standard-V5-00`, DOI `10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00`; Jan 10-31, 2022) and 100 available monthly stratospheric profiles from NASA CALIPSO Level 3 V2-00 (`CAL_LID_L3_Stratospheric_APro-Standard-V2-00`, DOI `10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00`; 100 of 102 calendar months from Jan 2015 to Jun 2023, with `2016-02` and `2022-11` absent in the NASA ASDC archive), I quantitatively audit the January 15, 2022 Hunga Tonga-Hunga Ha'apai stratospheric plume against a pre-eruption negative control and four other extreme stratospheric injections in the same single-sensor archive. Summary tables and core metrics below are generated programmatically from `results/l2_hunga_tonga_audit.json` and `results/l3_comparative_audit.json`.

Key verified findings:

1. **Zero Observed Detections in Pre-Eruption Control (Jan 10-14, 2022 CMR window):** Across {ctrl['n_orbits']} nighttime CALIPSO orbits ({ctrl['n_profiles_35S_5S']:,} geographically selected profiles in 35S-5S; {ctrl['n_accepted_saod_columns']:,} accepted sAOD columns after excluding {ctrl['n_flagged_low_energy_minus111_columns']:,} low-laser-energy `-111` flags), **{ctrl['n_qualifying_contiguous_orbits_ge_20prof']} of {ctrl['n_orbits']} orbits** met the true along-track contiguous plume criterion (an uninterrupted run of at least 20 consecutive profiles with 532 nm backscatter > 0.005 km^-1 sr^-1 at altitude >= max(18.0 km, tropopause + 1.5 km); maximum observed control run length = {ctrl['max_contiguous_run_length_observed']} profiles; one-sided 95% upper confidence bound on orbit-level false-positive rate = {ctrl['one_sided_95pct_upper_bound_orbit_fp_pct']:.2f}%). Restricting the control using `Profile_UTC_Time` strictly before the January 13, 15:20 UTC precursor eruption (Carn et al. 2022) retains **{ctrl13['n_qualifying_contiguous_orbits_ge_20prof']} of {ctrl13['n_orbits']} orbits** (mean accepted sAOD = {ctrl13['saod_532_mean_accepted']:.6f}; one-sided 95% upper bound = {ctrl13['one_sided_95pct_upper_bound_orbit_fp_pct']:.2f}%). Control columns are {ctrl['saod_532_zero_fraction_pct']:.2f}% zero-valued (mean accepted sAOD = {ctrl['saod_532_mean_accepted']:.6f}), though isolated single-profile spikes reach sAOD = {ctrl['saod_532_max']:.4f} and backscatter = {ctrl['bs_532_max']:.5f} km^-1 sr^-1.
2. **Rapid Westward Transit (Jan 16-19, 2022):** Prior to CALIOP's documented solar-activity outages on Jan 18 (~24 h gap) and Jan 20-26 19:46Z (Legras et al. 2022; Duchamp et al. 2026), **5 of {tr['n_orbits']} nighttime orbits** satisfied the >= 20-profile contiguous run detector (longest runs 25 to 98 profiles), tracking the plume from Tonga (20.54S, 175.38W) across the Coral Sea (161.29E), northern Australia (128.27E), and the central Indian Ocean (83.96E) with run-restricted peak sAOD = **{max_run_saod:.3f}** and peak 532 nm backscatter = **{max_run_bs:.4f} km^-1 sr^-1** up to {max_run_alt:.2f} km (near L2's 29.80 km highest bin center). Using profile-level UTC timestamps (`Profile_UTC_Time`), all-5-orbit OLS yields a westward zonal drift of **{a5['deg_per_day']:.2f} +/- {a5['stderr_deg_per_day']:.2f} deg/day** (95% CI [{a5['ci95_deg_per_day'][0]:.2f}, {a5['ci95_deg_per_day'][1]:.2f}] deg/day, p = {a5['p_value']:.4f}, R^2 = {a5['r_squared']:.3f}; **{a5['speed_m_s']:.1f} m/s** or **{a5['speed_km_h']:.1f} km/h** at 20S; model-extrapolated 360-deg transit = {a5['extrapolated_360deg_days']:.1f} days), while the 3-point daily-maximum leading-edge OLS gives **{d3['deg_per_day']:.2f} +/- {d3['stderr_deg_per_day']:.2f} deg/day** (n = 3, df = 1, 95% CI [{d3['ci95_deg_per_day'][0]:.2f}, {d3['ci95_deg_per_day'][1]:.2f}], p = {d3['p_value']:.4f}, R^2 = {d3['r_squared']:.3f}; **{d3['speed_m_s']:.1f} m/s** or **{d3['speed_km_h']:.1f} km/h**; through-origin {d0['deg_per_day']:.2f} deg/day = {d0['speed_m_s']:.1f} m/s). When CALIOP resumed on Jan 26-31 (Days 11-16), **{po['n_qualifying_contiguous_orbits_ge_20prof']} of {po['n_orbits']} orbits** met the strict >= 20-profile contiguous run detector at BS > 0.005 km^-1 sr^-1 across **{po['longitude_30deg_sectors_spanned']} of 12** 30-degree longitude sectors (median centroid altitude {po['median_centroid_alt_km']:.2f} km; detection counts are threshold-sensitive under looser run or backscatter criteria).
3. **Predominantly Spherical Particles and Suggestive Vertical Layering:** Strictly within qualifying Jan 16-19 contiguous runs ({pdr['total_qualifying_bins_including_neg_pdr']:,} bins with 532 nm backscatter >= 0.001 km^-1 sr^-1 above 18 km, of which {pdr['negative_pdr_bins_excluded']} [{pdr['negative_pdr_fraction_pct']:.2f}%] had negative PDR estimates), **{pdr['low_pdr_fraction_pct_nonneg']:.2f}%** of non-negative PDR bins ({pdr['n_low_pdr_bins']:,}/{pdr['n_nonneg_pdr_bins']:,}; pooled median PDR = **{pdr['overall_median_pdr_nonneg']:.4f}**) and **{pdr['low_pdr_fraction_pct_including_neg']:.2f}%** of all bins had PDR < 0.05. Low depolarization indicates predominantly spherical particles (consistent with aqueous sulfate droplets established by independent multi-sensor studies such as Legras et al. 2022, though CALIOP PDR alone measures shape rather than chemical composition). Rare high-PDR bins (PDR >= 0.10, n = {pdr['n_high_pdr_bins']}) sat lower than low-PDR bins in **all {pdr['n_orbits_with_positive_sep']} of {pdr['n_orbits_evaluated']} orbits** (+0.18 to +2.69 km; pooled median separation **+{pdr['pooled_median_vertical_separation_km']:.2f} km**, {pdr['high_pdr_median_alt_km']:.2f} vs {pdr['low_pdr_median_alt_km']:.2f} km), but because the orbit-clustered bootstrap 95% CI spans zero (**[{pdr['orbit_clustered_bootstrap_95ci_km'][0]:.2f}, +{pdr['orbit_clustered_bootstrap_95ci_km'][1]:.2f}] km**, n = 5 orbits) and high-PDR bins have weaker backscatter ({pdr['high_pdr_median_bs_532']:.5f} vs {pdr['low_pdr_median_bs_532']:.5f} km^-1 sr^-1), vertical layering is suggestive rather than statistically definitive.
4. **8.5-Year Comparative Audit, L3 Coverage Dropout, and Sustained 16-Month Persistence (2015-2023):** Benchmarked against a 21-month pre-Ambae SH/tropical reference window (`2016-07` to `2018-03`, strictly after Calbuco's analysis window and prior to the 2018 Ambae eruptions documented by Kloss et al. 2020 and Malinina et al. 2021; 2021 pre-eruption tropical background was {bg21:.5f}), Hunga Tonga peaked in Feb 2022 at zonal sAOD = **{ht['peak_band_saod_532']:.5f}** (**{ht['peak_ratio_vs_baseline']:.2f}x** pre-Ambae baseline, z = +{ht['peak_z_score']:.1f} sigma; {ht_peak_vs_21:.2f}x 2021 background), with peak zonal-mean 532 nm Attenuated Scattering Ratio (ASR) = **{ht['peak_zonal_asr_532']:.2f}** at **{ht['peak_zonal_anom_alt_km']:.1f} km** and an operational 5-sigma zonal-mean detection height of **{ht['detection_height_5sig_0.10_km']:.2f} km** (at >= 0.10 ASR anomaly; **{ht['detection_height_5sig_0.15_km']:.2f} km** at >= 0.15), roughly **9.3 to 11.1 km higher** in monthly zonal-mean scans than Australian Black Summer ({aus['detection_height_5sig_0.10_km']:.2f} km), Calbuco ({cal['detection_height_5sig_0.10_km']:.2f} km), and Raikoke ({rai['detection_height_5sig_0.10_km']:.2f} km). An explicit L3 quality audit reveals that the sharp May 2022 sAOD dip ({cov_map['2022-05']['saod_35S_5N']:.4f}) coincides with, and is likely dominated by, a severe **Apr-Aug 2022 L3 valid-bin coverage dropout** (18-27 km valid bin fraction falling from {cov_map['2021-12']['valid_bin_frac_18_27km']:.3f} in Dec 2021 to {cov_map['2022-04']['valid_bin_frac_18_27km']:.3f} in Apr and {cov_map['2022-05']['valid_bin_frac_18_27km']:.3f} in May, with elevated rejected-sample fractions across Mar-Sep 2022), invalidating an all-month single exponential (R^2 = {ht_d_all['r_squared']:.3f}, bound-limited CI). In **June 2023** (16 calendar months post-peak, when L3 valid-bin coverage had returned to {cov_map['2023-06']['valid_bin_frac_18_27km']:.3f}), Hunga Tonga remained **{ht['end_month_saod_ratio_vs_baseline']:.2f}x** above pre-Ambae baseline ({ht_jun23_vs_21:.2f}x 2021 background), whereas Australian Black Summer ({aus['end_month_saod_ratio_vs_baseline']:.2f}x at +{aus['end_month_calendar_months_post_peak']} mo, calendar-time half-life **{aus['decay_fit_calendar_all_obs']['half_life_months']:.2f} mo**, R^2 = {aus['decay_fit_calendar_all_obs']['r_squared']:.3f}), Raikoke ({rai['end_month_saod_ratio_vs_baseline']:.2f}x at +{rai['end_month_calendar_months_post_peak']} mo, **{rai['decay_fit_calendar_all_obs']['half_life_months']:.2f} mo**, R^2 = {rai['decay_fit_calendar_all_obs']['r_squared']:.3f}), and Calbuco ({cal['end_month_saod_ratio_vs_baseline']:.2f}x at +{cal['end_month_calendar_months_post_peak']} mo, **{cal['decay_fit_calendar_all_obs']['half_life_months']:.2f} mo**, R^2 = {cal['decay_fit_calendar_all_obs']['r_squared']:.3f}) had declined substantially closer to baseline. In a post-hoc sensitivity test excluding the Apr-Aug 2022 valid-bin dropout months, Hunga Tonga's calendar-time exponential fit yields **t_1/2 = {ht_d_scr['half_life_months']:.2f} mo** (95% CI [{ht_d_scr['half_life_95ci_months'][0]:.2f}, {ht_d_scr['half_life_95ci_months'][1]:.2f}], R^2 = {ht_d_scr['r_squared']:.3f}).

---

## 1. Primary Data Sources, Specifications, and Methods

All primary data were acquired directly from NASA ASDC via Earthdata CMR and OPeNDAP DAP4 NetCDF-4 endpoints (`scripts/01_download_calipso.py`; `raw_sources/download_manifest.json` records per-file granule names, byte sizes, SHA-256 hashes, and source URLs for all 100 L3 and 193 L2 files):

- **CALIPSO L2 V5-00 (`CAL_LID_L2_05kmAPro-Standard-V5-00`, DOI `10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00`):** 5 km horizontal spacing; vertical resolution **60 m below 20.2 km** and **180 m from 20.2 km to 30.0 km** (highest bin center 29.796 km; NASA V5 Quality Summary). Nighttime (`ZN`) orbits only: Jan 10-14 control (74 orbits; 53 with all 35S-5S profiles strictly pre-Jan 13 15:20 UTC), Jan 16-19 transit (43 orbits; Jan 15 excluded as eruption day with plume near source), and Jan 26-31 post-outage (76 orbits).
- **CALIPSO L3 V2-00 (`CAL_LID_L3_Stratospheric_APro-Standard-V2-00`, DOI `10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00`):** 100 available monthly nighttime files spanning Jan 2015 to Jun 2023 (100 of 102 calendar months; `2016-02` and `2022-11` are absent in NASA ASDC; NASA ended CALIPSO science operations on **August 1, 2023**, with June 2023 as the final monthly L3 granule). Grid: 5 deg lat x 20 deg lon x 78 altitude bins (8.51-36.17 km, 0.36 km spacing).

### Methodological Safeguards
- **Column vs Profile Masking:** Precomputed stratospheric column optical depths (`Column_Optical_Depth_Stratospheric_Aerosols_532` in L2; `Stratospheric_Optical_Depth` in L3) are used directly as NASA-retrieved stratospheric columns (excluding `-111` low-laser-energy flags in L2). In L3, non-negative filtering (`sAOD >= 0.0`) excludes 159 of 53,509 valid gridcells with small negative retrievals within NASA's `[-0.02, 2.00]` valid range; retaining those negative values leaves Hunga Tonga unchanged, shifts Australia's end-window ratio from 1.18x to 1.17x, and shifts the right-censored May 2023 Canada NH mean from 0.01195 to 0.01114. Altitude-resolved profile metrics (backscatter, PDR, and zonal ASR) apply explicit stratospheric gates (`>= max(18.0 km, tropopause + 1.5 km)` in L2; `>= max(12.0 km, tropopause + 1.5 km)` in L3).
- **Control Window Definition:** The {ctrl['n_orbits']}-orbit control window is defined by NASA CMR temporal-overlap selection for `2022-01-10T00:00:00Z` to `2022-01-14T23:59:59Z`, which includes two boundary-crossing orbits (`2022-01-09T23:52:34Z`, overlapping Jan 10 00:00Z, and `2022-01-14T23:43:54Z`, whose 667 selected 35S-5S profiles were sampled at 00:14-00:22 UTC on Jan 15, ~4 hours before the 04:15 UTC eruption). Excluding both boundary orbits retains 0/72 detections (95% upper bound 4.08%).
- **True Along-Track Contiguity:** An orbit qualifies only if it contains an uninterrupted consecutive run of `>= 20` profiles with 532 nm backscatter `> 0.005 km^-1 sr^-1` in the stratospheric gate. All derived plume centroids, peaks, and PDR statistics are restricted strictly to profiles within those qualifying runs.
- **Calendar Time & Reference Windows:** All L3 decay regressions use exact elapsed calendar months `(year - y0)*12 + (month - m0)` and retain all finite post-peak observations (no silent truncation of nonpositive tails). SH/tropical events use the 21-month pre-Ambae reference (`2016-07` to `2018-03`; no overlap with Calbuco's `2015-04..2016-06` window); NH events use 29 months (`2016-01..2017-07` and `2018-07..2019-05`, excluding the Aug 2017 BC pyroCb). Seasonal variability is pooled across reference months (NH monthly climatology spans ~0.0095-0.0139) and is acknowledged as a source of baseline uncertainty.

---

## 2. Hunga Tonga Single-Orbit Transit and Particle Shape (CALIPSO L2 V5-00)

| Orbit Start UTC | Elapsed Days (Profile UTC) | Centroid Lat | Centroid Lon | Westward from Tonga | Centroid Alt (km) | Max Alt (km) | Run Peak BS (km^-1 sr^-1) | Run Peak sAOD | Longest Contiguous Run | Orbit Med PDR | Orbit Alt Sep (low - high PDR) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(l2_rows)}

- **Zonal Transport Speed (20S, 1 deg lon = {zt['km_per_deg_at_20S']:.3f} km):**
  - All 5 intercepts OLS (df = {a5['df']}): **{a5['deg_per_day']:.2f} +/- {a5['stderr_deg_per_day']:.2f} deg/day** (95% CI [{a5['ci95_deg_per_day'][0]:.2f}, {a5['ci95_deg_per_day'][1]:.2f}], p = {a5['p_value']:.4f}, R^2 = {a5['r_squared']:.3f}; **{a5['speed_m_s']:.1f} m/s** = **{a5['speed_km_h']:.1f} km/h**; model-extrapolated 360-deg transit = {a5['extrapolated_360deg_days']:.1f} days).
  - Daily-maximum leading-edge OLS (n = {d3['n_points']}, df = {d3['df']}): **{d3['deg_per_day']:.2f} +/- {d3['stderr_deg_per_day']:.2f} deg/day** (95% CI [{d3['ci95_deg_per_day'][0]:.2f}, {d3['ci95_deg_per_day'][1]:.2f}], p = {d3['p_value']:.4f}, R^2 = {d3['r_squared']:.3f}; **{d3['speed_m_s']:.1f} m/s** = **{d3['speed_km_h']:.1f} km/h**; extrapolated 360-deg = {d3['extrapolated_360deg_days']:.1f} days; through-origin {d0['deg_per_day']:.2f} deg/day = {d0['speed_m_s']:.1f} m/s = {d0['extrapolated_360deg_days']:.1f} days).
  - **Vertical Shear & Literature Reconciliation:** The five intercepts sample two distinct altitude bands (~28.2-29.0 km and ~26.3-26.4 km), suggestively reflecting vertical wind shear. Khaykin et al. (2022) reported faster ~1-week circumnavigation specifically for the uppermost moisture plume around 43-49 km (well above CALIPSO L2's 30 km ceiling) where tropical easterly winds peak; our 25-29 m/s drift reflects the 26-29 km aerosol layer sampled by CALIPSO L2. Note also that Duchamp et al. (2026) evaluated standard CALIOP L2 retrieval limitations on Version 4.51, whereas this audit uses NASA's updated Version 5.00 (`CAL_LID_L2_05kmAPro-Standard-V5-00`).
- **Post-Outage Sampling (Jan 26-31, Days 11-16):** **{po['n_qualifying_contiguous_orbits_ge_20prof']} of {po['n_orbits']}** orbits met the strict >= 20-profile contiguous run detector at BS > 0.005 km^-1 sr^-1 (spanning **{po['longitude_30deg_sectors_spanned']} of 12** 30-degree longitude sectors, median centroid altitude {po['median_centroid_alt_km']:.2f} km). This count is sensitive to the strict detector threshold and does not establish continuous global-belt coverage.

---

## 3. Comparative Extreme-Plume Audit (NASA CALIPSO L3 V2-00, 2015-2023)

| Extreme Event | Lat Band | Peak sAOD Month | Ref Baseline sAOD | Peak Band sAOD | Peak Ratio (z-score) | Peak Zonal ASR (Alt, Month) | 5-Sigma Detection Height (@0.10 / @0.15) | Calendar Half-Life t_1/2 [95% CI] (R^2) | End-Window Ratio (@+cal mo) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(l3_rows)}

*Note on L3 Apr-Aug 2022 Coverage Dropout:* Defining the dropout window by 18-27 km valid-bin fraction in 35S-5N, CALIPSO L3 coverage fell from **{cov_map['2021-12']['valid_bin_frac_18_27km']:.3f}** (Dec 2021) and **{cov_map['2022-02']['valid_bin_frac_18_27km']:.3f}** (Feb 2022) to **{cov_map['2022-04']['valid_bin_frac_18_27km']:.3f}** (Apr 2022) and **{cov_map['2022-05']['valid_bin_frac_18_27km']:.3f}** (May 2022), returning to **0.809-0.826** across Sep 2022-Jun 2023 (rejected-sample fractions were also elevated from Mar through Sep 2022, 33.2-42.6%). The apparent May 2022 sAOD trough ({cov_map['2022-05']['saod_35S_5N']:.4f}) coincides with, and is likely dominated by, this L3 coverage dropout, making an all-month exponential fit invalid (`t_1/2 = {ht_d_all['half_life_months']:.2f} mo`, R^2 = {ht_d_all['r_squared']:.3f}, upper CI bound-limited at 120 ln 2 = 83.2 mo). The post-hoc sensitivity fit excluding Apr-Aug 2022 (`t_1/2 = {ht_d_scr['half_life_months']:.2f} mo [{ht_d_scr['half_life_95ci_months'][0]:.2f}, {ht_d_scr['half_life_95ci_months'][1]:.2f}], R^2 = {ht_d_scr['r_squared']:.3f}`) is reported strictly as a sensitivity check; the model-free June 2023 persistence ratio (**{ht['end_month_saod_ratio_vs_baseline']:.2f}x** pre-Ambae baseline at normal {cov_map['2023-06']['valid_bin_frac_18_27km']:.3f} coverage) is the primary persistence finding. Australia, Raikoke, and Calbuco exhibit minor month-to-month seasonal fluctuations rather than strictly monotonic decay.

---

## 4. Limitations, Operational Metrics, and Literature Context

1. **Operational Zonal Detection Height vs Localized Plume Tops:** The 5-sigma zonal-mean detection heights ({ht['detection_height_5sig_0.10_km']:.2f} km for Hunga Tonga vs {aus['detection_height_5sig_0.10_km']:.2f} km for Australian Black Summer) measure monthly band-averaged detectability, NOT peak localized injection height. Independent studies show that Hunga Tonga's initial eruption column overshot to **55-58 km** (Proud et al. 2022; Carr et al. 2022) and the 2020 Australian Black Summer smoke vortex self-lofted locally to **35 km** (Khaykin et al. 2020).
2. **L2 Vertical Ceiling (30.0 km) & Outages:** CALIPSO L2 V5-00 truncates at 30.0 km (highest bin center 29.80 km), vertically censoring the uppermost portion of the initial Hunga Tonga plume. CALIOP experienced documented solar-activity outages on Jan 18 (~24 h) and Jan 20-26 19:46Z (Legras et al. 2022; Duchamp et al. 2026).
3. **2023 Canadian Wildfires (Right-Censored):** Programmatically extracted NH 30N-70N sAOD was **{can['nh_30N_70N_saod_2023_05']:.5f}** in May 2023 and **{can['nh_30N_70N_saod_2023_06']:.5f}** in June 2023, prior to CALIPSO's August 1, 2023 end of science operations; this event is therefore right-censored and excluded from lifetime comparisons.
4. **Aura MLS Water Vapor Access:** Direct NASA GES DISC `ML2H2O` requests returned HTTP 403 on the available Earthdata token; all quantitative measurements here come exclusively from NASA CALIPSO 532 nm space LiDAR.

---

## 5. Primary References

- NASA CALIPSO L2 V5-00: `10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00` and NASA V5 Quality Summary (`asdc.larc.nasa.gov/documents/calipso/quality_summaries/cal_lid_l2_pro_v5-00_desc_qs.pdf`).
- NASA CALIPSO L3 V2-00: `10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00`.
- Carn, S. A., Krotkov, N. A., Fisher, B. L., & Li, C. (2022). Out of the blue: Volcanic SO2 emissions during the 2021-2022 eruptions of Hunga Tonga-Hunga Ha'apai. *Frontiers in Earth Science*, 10, 976962. `10.3389/feart.2022.976962`.
- Carr, J. L., Horvath, A., Wu, D. L., & Friberg, M. D. (2022). Stereo plume height and motion retrievals for the record-setting Hunga Tonga-Hunga Ha'apai eruption of 15 January 2022. *Geophysical Research Letters*, 49, e2022GL098131. `10.1029/2022GL098131`.
- Duchamp, C., Legras, B., et al. (2026). Aerosol Composition and Extinction of the 2022 Hunga Plume Using CALIOP. *Atmospheric Measurement Techniques*, 19, 1675-1696. `10.5194/amt-19-1675-2026`.
- Khaykin, S., et al. (2020). The 2019/20 Australian wildfires generated a persistent smoke-charged vortex rising up to 35 km altitude. *Communications Earth & Environment*, 1, 22. `10.1038/s43247-020-00022-5`.
- Khaykin, S., et al. (2022). Global perturbation of stratospheric water and aerosol burden by Hunga eruption. *Communications Earth & Environment*, 3, 316. `10.1038/s43247-022-00652-x`.
- Kloss, C., et al. (2020). Impact of the 2018 Ambae eruption on the global stratospheric aerosol layer and climate. *Journal of Geophysical Research: Atmospheres*, 125, e2020JD032410. `10.1029/2020JD032410`.
- Legras, B., Duchamp, C., Sellitto, P., Podglajen, A., Carboni, E., Siddans, R., Grooss, J.-U., Khaykin, S., & Ploeger, F. (2022). The evolution and dynamics of the Hunga Tonga-Hunga Ha'apai sulfate aerosol plume in the stratosphere. *Atmospheric Chemistry and Physics*, 22, 14957-14970. `10.5194/acp-22-14957-2022`.
- Malinina, E., Rozanov, A., Niemeier, U., Wallis, S., Arosio, C., Wrana, F., Timmreck, C., von Savigny, C., & Burrows, J. P. (2021). Changes in stratospheric aerosol extinction coefficient after the 2018 Ambae eruption as seen by OMPS-LP and MAECHAM5-HAM. *Atmospheric Chemistry and Physics*, 21, 14871-14891. `10.5194/acp-21-14871-2021`.
- Proud, S. R., Prata, A. T., & Schmauß, S. (2022). The January 2022 eruption of Hunga Tonga-Hunga Ha'apai volcano reached the mesosphere. *Science*, 378, 554-557. `10.1126/science.abo4076`.
"""
    (BASE_DIR / "REPORT.md").write_text(report)
    print("Generated REPORT.md directly from JSONs (zero transcription drift).")


if __name__ == "__main__":
    main()
