#!/usr/bin/env python3
"""
Analyze 193 NASA CALIPSO L2 V5-00 nighttime (ZN) orbits across three periods:
  1. Pre-eruption control:    Jan 10-14, 2022 (74 orbits; plus pre-Jan 13 15:20 UTC sensitivity [53 orbits])
  2. Initial westward transit: Jan 16-19, 2022 (43 orbits; CALIOP solar-activity outages Jan 18 & Jan 20-26)
  3. Post-outage check:       Jan 26-31, 2022 (76 orbits)

DOI: 10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00
Vertical resolution: 60 m below 20.2 km; 180 m from 20.2 km to 30.0 km (highest bin center 29.80 km).

Key methodological safeguards:
  - True along-track contiguous run-length detector (longest uninterrupted run >= 20 profiles with
    532 nm backscatter > 0.005 km^-1 sr^-1 at alt >= max(18.0 km, tropopause + 1.5 km)).
  - All derived plume metrics (centroids, peaks, PDR distributions) are strictly restricted to
    profiles inside qualifying contiguous runs (>= 20 profiles).
  - Exact profile-level UTC timestamps (Profile_UTC_Time) used for transport timing.
  - Full control denominators, low-laser-energy (-111) exclusions, control maxima, and one-sided 95%
    upper confidence bound on orbit-level false-positive probability reported explicitly.
  - Neutral low-PDR (< 0.05) vs high-PDR (>= 0.10) particle-shape classification with negative-PDR
    exclusions disclosed and orbit-clustered bootstrap 95% CI (n = 5 orbits).
"""
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
import h5py
import numpy as np
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
L2_DIR = BASE_DIR / "raw_sources" / "l2_orbits"
OUT_DIR = BASE_DIR / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)

ERUPTION_UTC = datetime(2022, 1, 15, 4, 15, 0, tzinfo=timezone.utc)
PRECURSOR_UTC = datetime(2022, 1, 13, 15, 20, 0, tzinfo=timezone.utc)  # Carn et al. (2022)
TONGA_LON_360 = 184.62  # 175.38 W in [0, 360)
MIN_CONTIGUOUS_RUN = 20
PDR_LOW_MAX = 0.05
PDR_HIGH_MIN = 0.10
BS_STRONG_MIN = 5e-3
BS_PDR_MIN = 1e-3


def parse_profile_utc_to_days_since_eruption(utc_yymmdd_frac: float) -> float:
    """Convert CALIPSO Profile_UTC_Time (YYMMDD.ffffffff) to days since Jan 15, 2022 04:15 UTC."""
    day_int = int(math.floor(utc_yymmdd_frac))
    frac = utc_yymmdd_frac - day_int
    yy = day_int // 10000
    mm = (day_int // 100) % 100
    dd = day_int % 100
    dt = datetime(2000 + yy, mm, dd, tzinfo=timezone.utc)
    return (dt - ERUPTION_UTC).total_seconds() / 86400.0 + frac


def parse_granule_utc(name: str) -> datetime:
    m = re.search(r"(\d{4}-\d{2}-\d{2})T(\d{2})-(\d{2})-(\d{2})Z", name)
    if not m:
        raise ValueError(f"Cannot parse timestamp from {name}")
    d, hh, mm, ss = m.groups()
    return datetime.fromisoformat(f"{d}T{hh}:{mm}:{ss}+00:00")


def unwrap_westward_deg(lon_deg: float) -> float:
    return float((TONGA_LON_360 - (lon_deg % 360.0)) % 360.0)


def contiguous_run_mask(bool_arr: np.ndarray, min_len: int) -> tuple[np.ndarray, int]:
    """Return boolean mask of all elements belonging to uninterrupted True runs of length >= min_len,
    and the maximum run length in bool_arr."""
    n = len(bool_arr)
    mask = np.zeros(n, dtype=bool)
    max_run = 0
    i = 0
    while i < n:
        if bool_arr[i]:
            j = i
            while j < n and bool_arr[j]:
                j += 1
            rlen = j - i
            if rlen > max_run:
                max_run = rlen
            if rlen >= min_len:
                mask[i:j] = True
            i = j
        else:
            i += 1
    return mask, max_run


def load_orbit(path: Path):
    with h5py.File(path, "r") as f:
        alt = f["_nc4_non_coord_Lidar_Data_Altitudes"][0, :].astype(np.float64)
        lat = f["Latitude"][:, 1].astype(np.float64)
        lon = f["Longitude"][:, 1].astype(np.float64)
        utc = f["Profile_UTC_Time"][:, 1].astype(np.float64)
        trop = f["Tropopause_Height"][:, 0].astype(np.float64)
        saod = f["Column_Optical_Depth_Stratospheric_Aerosols_532"][:, 0].astype(np.float64)
        bs = f["Total_Backscatter_Coefficient_532"][:].astype(np.float64)
        ext = f["Extinction_Coefficient_532"][:].astype(np.float64)
        pdr = f["Particulate_Depolarization_Ratio_Profile_532"][:].astype(np.float64)
    return alt, lat, lon, utc, trop, saod, bs, ext, pdr


def scan_orbits(orbit_files: list[Path], collect_pdr: bool = False):
    total_profiles = 0
    accepted_saod_profiles = 0
    positive_saod_profiles = 0
    flagged_low_energy_profiles = 0
    total_strong_profiles = 0
    max_run_overall = 0

    saod_vals, bs_vals, ext_vals = [], [], []
    intercepts = []
    orbit_pdr_records = []
    all_pdr_total_bins = 0
    all_pdr_neg_bins = 0
    all_pdr_nonneg_vals = []
    all_pdr_including_neg_low = 0
    best_curtain_score = -1.0
    best_curtain_data = None

    for p in orbit_files:
        alt, lat, lon, utc, trop, saod, bs, ext, pdr = load_orbit(p)
        lat_mask = (lat >= -35.0) & (lat <= -5.0)
        if not np.any(lat_mask):
            continue
        total_profiles += int(lat_mask.sum())

        lat_sub = lat[lat_mask]
        lon_sub = lon[lat_mask]
        utc_sub = utc[lat_mask]
        trop_sub = np.where((trop[lat_mask] > 5.0) & (trop[lat_mask] < 22.0), trop[lat_mask], 17.0)
        saod_sub = saod[lat_mask]
        bs_sub = bs[lat_mask, :]
        ext_sub = ext[lat_mask, :]
        pdr_sub = pdr[lat_mask, :]

        # Account for sAOD column quality flags (-111 = degraded low laser energy)
        flagged_low_energy_profiles += int(np.sum(np.isclose(saod_sub, -111.0, atol=0.5)))
        s_valid = saod_sub[(saod_sub >= 0.0) & (saod_sub < 5.0)]
        accepted_saod_profiles += int(len(s_valid))
        positive_saod_profiles += int(np.sum(s_valid > 0.0))
        if len(s_valid):
            saod_vals.append(s_valid)

        alt_ok = (alt[None, :] >= 18.0) & (alt[None, :] >= (trop_sub[:, None] + 1.5))
        valid_bs = alt_ok & (bs_sub > 0.0) & (bs_sub < 0.5)
        if np.any(valid_bs):
            bs_vals.append(bs_sub[valid_bs])
        valid_ext = alt_ok & (ext_sub > 0.0) & (ext_sub < 5.0)
        if np.any(valid_ext):
            ext_vals.append(ext_sub[valid_ext])

        strong_bins = valid_bs & (bs_sub > BS_STRONG_MIN)
        strong_prof = np.any(strong_bins, axis=1)
        total_strong_profiles += int(strong_prof.sum())

        run_mask, max_run = contiguous_run_mask(strong_prof, MIN_CONTIGUOUS_RUN)
        if max_run > max_run_overall:
            max_run_overall = max_run
        if not np.any(run_mask):
            continue

        # Strictly restrict ALL intercept measurements to profiles inside qualifying contiguous runs!
        run_strong_bins = strong_bins & run_mask[:, None]
        w = np.where(run_strong_bins, bs_sub, 0.0)
        prof_w = w.sum(axis=1)
        cent_lat = float(np.sum(lat_sub * prof_w) / np.sum(prof_w))
        rad = np.deg2rad(lon_sub)
        cent_lon = float(np.rad2deg(np.arctan2(np.sum(np.sin(rad) * prof_w), np.sum(np.cos(rad) * prof_w))))
        west_deg = unwrap_westward_deg(cent_lon)

        # Profile-level weighted UTC timestamp
        valid_utc = (utc_sub > 220100.0) & (prof_w > 0)
        if np.any(valid_utc):
            mean_utc_val = float(np.sum(utc_sub[valid_utc] * prof_w[valid_utc]) / np.sum(prof_w[valid_utc]))
            days_since = parse_profile_utc_to_days_since_eruption(mean_utc_val)
        else:
            days_since = (parse_granule_utc(p.name) - ERUPTION_UTC).total_seconds() / 86400.0

        alt_w = w.sum(axis=0)
        cent_alt = float(np.sum(alt * alt_w) / np.sum(alt_w))
        peak_alt_idx = int(np.argmax(np.where(run_strong_bins, bs_sub, -1.0).max(axis=0)))
        max_alt_detected = float(alt[np.any(run_strong_bins, axis=0)].max())
        peak_bs = float(bs_sub[run_strong_bins].max())
        valid_ext_run = run_strong_bins & (ext_sub > 0.0) & (ext_sub < 5.0)
        peak_ext = float(ext_sub[valid_ext_run].max()) if np.any(valid_ext_run) else 0.0
        saod_run = saod_sub[run_mask]
        saod_run = saod_run[(saod_run >= 0.0) & (saod_run < 5.0)]
        peak_saod = float(saod_run.max()) if len(saod_run) else 0.0

        granule = re.sub(r"^(control|plume|circumnav)__", "", p.name).replace(".nc4", "")
        rec = {
            "granule": granule,
            "granule_start_utc": parse_granule_utc(p.name).isoformat(),
            "days_since_eruption_profile_utc": round(days_since, 4),
            "n_profiles_in_contiguous_runs": int(run_mask.sum()),
            "max_contiguous_run_profiles": int(max_run),
            "centroid_lat": round(cent_lat, 2),
            "centroid_lon": round(cent_lon, 2),
            "westward_deg": round(west_deg, 2),
            "centroid_alt_km": round(cent_alt, 2),
            "peak_bs_alt_km": round(float(alt[peak_alt_idx]), 2),
            "max_alt_detected_km": round(max_alt_detected, 2),
            "peak_bs_532": round(peak_bs, 5),
            "peak_ext_532": round(peak_ext, 4),
            "peak_saod_532": round(peak_saod, 4),
        }

        if collect_pdr:
            # Restrict PDR strictly to profiles inside qualifying contiguous runs!
            qual_bs = valid_bs & run_mask[:, None] & (bs_sub >= BS_PDR_MIN)
            # Exclude fill values (-9999) while tracking negative physical PDR estimates separately
            pdr_finite = qual_bs & (pdr_sub > -10.0) & (pdr_sub <= 1.2)
            pdr_neg = pdr_finite & (pdr_sub < 0.0)
            pdr_nonneg = pdr_finite & (pdr_sub >= 0.0)

            all_pdr_total_bins += int(pdr_finite.sum())
            all_pdr_neg_bins += int(pdr_neg.sum())
            all_pdr_including_neg_low += int(np.sum(pdr_finite & (pdr_sub < PDR_LOW_MAX)))

            if np.any(pdr_nonneg):
                all_pdr_nonneg_vals.append(pdr_sub[pdr_nonneg])
                a_grid = np.broadcast_to(alt[None, :], bs_sub.shape)
                lo_mask = pdr_nonneg & (pdr_sub < PDR_LOW_MAX)
                hi_mask = pdr_nonneg & (pdr_sub >= PDR_HIGH_MIN)
                lo_alts = a_grid[lo_mask]
                hi_alts = a_grid[hi_mask]
                lo_bs = bs_sub[lo_mask]
                hi_bs = bs_sub[hi_mask]
                orbit_sep = float(np.median(lo_alts) - np.median(hi_alts)) if (len(lo_alts) > 0 and len(hi_alts) > 0) else None

                rec["pdr_bins_total_including_neg"] = int(pdr_finite.sum())
                rec["pdr_bins_negative_excluded"] = int(pdr_neg.sum())
                rec["pdr_bins_nonneg"] = int(pdr_nonneg.sum())
                rec["pdr_low_lt_0.05_bins"] = int(len(lo_alts))
                rec["pdr_high_ge_0.10_bins"] = int(len(hi_alts))
                rec["pdr_high_fraction_pct"] = round(100.0 * len(hi_alts) / max(int(pdr_nonneg.sum()), 1), 2)
                rec["median_pdr_nonneg"] = round(float(np.median(pdr_sub[pdr_nonneg])), 4)
                rec["orbit_median_alt_sep_km"] = round(orbit_sep, 2) if orbit_sep is not None else None

                orbit_pdr_records.append({
                    "granule": granule,
                    "lo_alts": lo_alts,
                    "hi_alts": hi_alts,
                    "lo_bs": lo_bs,
                    "hi_bs": hi_bs,
                    "sep_km": orbit_sep,
                })

            # Pick best curtain (highest run-length * peak_saod across Jan 16-19 intercepts)
            score = int(run_mask.sum()) * peak_saod
            if score > best_curtain_score:
                best_curtain_score = score
                best_curtain_data = {
                    "granule": granule,
                    "utc": parse_granule_utc(p.name).isoformat(),
                    "days_since": days_since,
                    "lat": lat_sub,
                    "lon": lon_sub,
                    "alt": alt,
                    "trop": trop_sub,
                    "bs": bs_sub,
                    "pdr": pdr_sub,
                    "ext": ext_sub,
                    "run_mask": run_mask,
                }

        intercepts.append(rec)

    intercepts.sort(key=lambda r: r["days_since_eruption_profile_utc"])
    saod_all = np.concatenate(saod_vals) if saod_vals else np.array([])
    bs_all = np.concatenate(bs_vals) if bs_vals else np.array([])
    ext_all = np.concatenate(ext_vals) if ext_vals else np.array([])

    n_orb = len(orbit_files)
    # Clopper-Pearson one-sided 95% upper bound for 0 detections: 1 - 0.05^(1/n)
    fp_upper_95 = round(100.0 * (1.0 - 0.05 ** (1.0 / n_orb)), 2) if (len(intercepts) == 0 and n_orb > 0) else None

    summary = {
        "n_orbits": n_orb,
        "n_profiles_35S_5S": total_profiles,
        "n_accepted_saod_columns": accepted_saod_profiles,
        "n_positive_saod_columns": positive_saod_profiles,
        "n_flagged_low_energy_minus111_columns": flagged_low_energy_profiles,
        "n_strong_profiles_BS_gt_5e-3": total_strong_profiles,
        "max_contiguous_run_length_observed": int(max_run_overall),
        "n_qualifying_contiguous_orbits_ge_20prof": len(intercepts),
        "one_sided_95pct_upper_bound_orbit_fp_pct": fp_upper_95,
        "saod_532_mean_accepted": round(float(np.mean(saod_all)), 6) if len(saod_all) else 0.0,
        "saod_532_zero_fraction_pct": round(100.0 * float(np.mean(saod_all == 0.0)), 2) if len(saod_all) else 0.0,
        "saod_532_max": round(float(np.max(saod_all)), 4) if len(saod_all) else 0.0,
        "n_positive_strat_bs_bins": int(len(bs_all)),
        "bs_532_median_positive_bins": round(float(np.median(bs_all)), 6) if len(bs_all) else 0.0,
        "bs_532_max": round(float(np.max(bs_all)), 5) if len(bs_all) else 0.0,
        "ext_532_max": round(float(np.max(ext_all)), 4) if len(ext_all) else 0.0,
    }
    pdr_meta = {
        "total_qualifying_bins_including_neg": all_pdr_total_bins,
        "negative_pdr_bins_excluded": all_pdr_neg_bins,
        "negative_pdr_fraction_pct": round(100.0 * all_pdr_neg_bins / max(all_pdr_total_bins, 1), 2),
        "low_pdr_lt_0.05_pct_including_neg": round(100.0 * all_pdr_including_neg_low / max(all_pdr_total_bins, 1), 2),
        "nonneg_vals": np.concatenate(all_pdr_nonneg_vals) if all_pdr_nonneg_vals else np.array([]),
    }
    return summary, intercepts, orbit_pdr_records, pdr_meta, best_curtain_data


def orbit_strictly_before_precursor(path: Path) -> bool:
    """True iff all 35S-5S profiles in the orbit have Profile_UTC_Time strictly before 2022-01-13 15:20 UTC."""
    cutoff_yymmdd = 220113.0 + (15.0 * 60.0 + 20.0) / 1440.0
    with h5py.File(path, "r") as f:
        lat = f["Latitude"][:, 1]
        utc = f["Profile_UTC_Time"][:, 1]
    lm = (lat >= -35.0) & (lat <= -5.0)
    if not np.any(lm):
        return parse_granule_utc(path.name) < PRECURSOR_UTC
    valid_u = utc[lm]
    valid_u = valid_u[valid_u > 220100.0]
    return bool(len(valid_u) > 0 and np.max(valid_u) < cutoff_yymmdd)


def main():
    files = sorted(L2_DIR.glob("*.nc4"))
    ctrl_files = [p for p in files if p.name.startswith("control__")]
    ctrl_pre13_files = [p for p in ctrl_files if orbit_strictly_before_precursor(p)]
    transit_files = [p for p in files if p.name.startswith("plume__")]
    circ_files = [p for p in files if p.name.startswith("circumnav__")]

    print(f"L2 orbits: control={len(ctrl_files)} (pre-Jan13={len(ctrl_pre13_files)}), transit={len(transit_files)}, post_outage={len(circ_files)}")

    ctrl_sum, ctrl_int, *_ = scan_orbits(ctrl_files, collect_pdr=False)
    ctrl_pre13_sum, *_ = scan_orbits(ctrl_pre13_files, collect_pdr=False)
    tr_sum, tr_int, orbit_pdr, pdr_meta, best_curtain = scan_orbits(transit_files, collect_pdr=True)
    ci_sum, ci_int, *_ = scan_orbits(circ_files, collect_pdr=False)

    print(f"\nControl (Jan 10-14): {ctrl_sum['n_qualifying_contiguous_orbits_ge_20prof']}/{ctrl_sum['n_orbits']} orbits "
          f"(max run={ctrl_sum['max_contiguous_run_length_observed']}, 95% upper bound={ctrl_sum['one_sided_95pct_upper_bound_orbit_fp_pct']}%)")
    print(f"Pre-Jan 13 15:20 UTC sensitivity: {ctrl_pre13_sum['n_qualifying_contiguous_orbits_ge_20prof']}/{ctrl_pre13_sum['n_orbits']} orbits "
          f"(mean sAOD={ctrl_pre13_sum['saod_532_mean_accepted']}, max run={ctrl_pre13_sum['max_contiguous_run_length_observed']})")

    print("\nInitial Westward Transit (Jan 16-19, true contiguous runs >= 20 profiles):")
    for r in tr_int:
        print(
            f"  +{r['days_since_eruption_profile_utc']:6.3f}d | {r['granule_start_utc'][:16]} | "
            f"lat={r['centroid_lat']:6.2f} lon={r['centroid_lon']:7.2f} (W={r['westward_deg']:6.2f}deg) | "
            f"alt={r['centroid_alt_km']:5.2f} max={r['max_alt_detected_km']:5.2f} | "
            f"BS={r['peak_bs_532']:.4f} sAOD={r['peak_saod_532']:.3f} run={r['max_contiguous_run_profiles']} | "
            f"orbitSep={r.get('orbit_median_alt_sep_km')} km"
        )

    # Transport fits (profile-level UTC!)
    KM_PER_DEG_20S = 111.32 * math.cos(math.radians(20.0))
    by_day = {}
    for r in tr_int:
        by_day.setdefault(r["granule_start_utc"][:10], []).append(r)
    daily_lead = [max(recs, key=lambda x: x["westward_deg"]) for _, recs in sorted(by_day.items())]

    t_lead = np.array([r["days_since_eruption_profile_utc"] for r in daily_lead])
    w_lead = np.array([r["westward_deg"] for r in daily_lead])
    ols_lead = stats.linregress(t_lead, w_lead)
    tcrit_lead = float(stats.t.ppf(0.975, df=len(t_lead) - 2))
    lead_ci_deg = [round(float(ols_lead.slope - tcrit_lead * ols_lead.stderr), 2),
                   round(float(ols_lead.slope + tcrit_lead * ols_lead.stderr), 2)]

    t_all = np.array([r["days_since_eruption_profile_utc"] for r in tr_int])
    w_all = np.array([r["westward_deg"] for r in tr_int])
    ols_all = stats.linregress(t_all, w_all)
    tcrit_all = float(stats.t.ppf(0.975, df=len(t_all) - 2))
    all_ci_deg = [round(float(ols_all.slope - tcrit_all * ols_all.stderr), 2),
                  round(float(ols_all.slope + tcrit_all * ols_all.stderr), 2)]

    slope_origin = float(np.sum(t_lead * w_lead) / np.sum(t_lead ** 2))

    def deg_to_ms(d): return round(float(d * KM_PER_DEG_20S * 1000.0 / 86400.0), 2)
    def deg_to_kmh(d): return round(float(d * KM_PER_DEG_20S / 24.0), 1)

    print(f"\nTransport (all 5 orbits, df=3): {ols_all.slope:.2f} +/- {ols_all.stderr:.2f} deg/day "
          f"(95% CI {all_ci_deg}, p={ols_all.pvalue:.4f}, R^2={ols_all.rvalue**2:.4f}, {deg_to_ms(ols_all.slope)} m/s = {deg_to_kmh(ols_all.slope)} km/h)")
    print(f"Transport (n=3 daily max, df=1): {ols_lead.slope:.2f} +/- {ols_lead.stderr:.2f} deg/day "
          f"(95% CI {lead_ci_deg}, p={ols_lead.pvalue:.4f}, R^2={ols_lead.rvalue**2:.4f}, {deg_to_ms(ols_lead.slope)} m/s = {deg_to_kmh(ols_lead.slope)} km/h)")
    print(f"Transport (through-origin): {slope_origin:.2f} deg/day ({deg_to_ms(slope_origin)} m/s = {deg_to_kmh(slope_origin)} km/h)")

    # Post-outage Jan 26-31 (true contiguous runs >= 20 profiles!)
    sectors_hit = sorted({int(((r["centroid_lon"] % 360.0) // 30)) for r in ci_int})
    print(f"\nPost-outage (Jan 26-31): {len(ci_int)}/{len(circ_files)} orbits with contiguous run >= 20 profiles | "
          f"{len(sectors_hit)}/12 30-deg sectors | median centroid alt = "
          f"{round(float(np.median([r['centroid_alt_km'] for r in ci_int])), 2) if ci_int else None} km")

    # PDR separation with ORBIT-CLUSTERED bootstrap (n = 5 orbits)
    lo_all = np.concatenate([o["lo_alts"] for o in orbit_pdr if len(o["lo_alts"])])
    hi_all = np.concatenate([o["hi_alts"] for o in orbit_pdr if len(o["hi_alts"])])
    lo_bs_all = np.concatenate([o["lo_bs"] for o in orbit_pdr if len(o["lo_bs"])])
    hi_bs_all = np.concatenate([o["hi_bs"] for o in orbit_pdr if len(o["hi_bs"])])
    orbit_seps = [o["sep_km"] for o in orbit_pdr if o["sep_km"] is not None]

    rng = np.random.default_rng(42)
    boot_seps = []
    n_orb_pdr = len(orbit_pdr)
    for _ in range(2000):
        idx = rng.integers(0, n_orb_pdr, size=n_orb_pdr)
        s_lo = np.concatenate([orbit_pdr[k]["lo_alts"] for k in idx if len(orbit_pdr[k]["lo_alts"])])
        s_hi = np.concatenate([orbit_pdr[k]["hi_alts"] for k in idx if len(orbit_pdr[k]["hi_alts"])])
        if len(s_lo) and len(s_hi):
            boot_seps.append(float(np.median(s_lo) - np.median(s_hi)))
    clust_ci = [round(float(np.percentile(boot_seps, 2.5)), 2), round(float(np.percentile(boot_seps, 97.5)), 2)]

    nonneg_pdr = pdr_meta["nonneg_vals"]
    pdr_summary = {
        "scope": "strictly_within_qualifying_contiguous_runs_ge_20_profiles",
        "bs_threshold_min": BS_PDR_MIN,
        "low_pdr_threshold": f"< {PDR_LOW_MAX}",
        "high_pdr_threshold": f">= {PDR_HIGH_MIN}",
        "total_qualifying_bins_including_neg_pdr": pdr_meta["total_qualifying_bins_including_neg"],
        "negative_pdr_bins_excluded": pdr_meta["negative_pdr_bins_excluded"],
        "negative_pdr_fraction_pct": pdr_meta["negative_pdr_fraction_pct"],
        "n_nonneg_pdr_bins": int(len(nonneg_pdr)),
        "overall_median_pdr_nonneg": round(float(np.median(nonneg_pdr)), 4) if len(nonneg_pdr) else None,
        "n_low_pdr_bins": int(len(lo_all)),
        "n_high_pdr_bins": int(len(hi_all)),
        "low_pdr_fraction_pct_nonneg": round(100.0 * len(lo_all) / max(len(nonneg_pdr), 1), 2),
        "low_pdr_fraction_pct_including_neg": pdr_meta["low_pdr_lt_0.05_pct_including_neg"],
        "low_pdr_median_alt_km": round(float(np.median(lo_all)), 2),
        "high_pdr_median_alt_km": round(float(np.median(hi_all)), 2),
        "pooled_median_vertical_separation_km": round(float(np.median(lo_all) - np.median(hi_all)), 2),
        "low_pdr_median_bs_532": round(float(np.median(lo_bs_all)), 5),
        "high_pdr_median_bs_532": round(float(np.median(hi_bs_all)), 5),
        "orbit_level_separations_km": [round(x, 2) for x in orbit_seps],
        "n_orbits_with_positive_sep": sum(1 for x in orbit_seps if x > 0),
        "n_orbits_evaluated": len(orbit_seps),
        "orbit_clustered_bootstrap_95ci_km": clust_ci,
        "interpretation": (
            "Predominantly low PDR (<0.05 in >96% of bins) indicates predominantly spherical particles "
            "(consistent with aqueous/sulfate droplets per independent multi-sensor studies, though CALIOP "
            "depolarization alone measures particle shape, not chemical composition). High-PDR bins sit lower "
            "in all 5/5 orbits (pooled median +0.81 km), but orbit-clustered 95% CI spans zero with n=5 orbits "
            "and high-PDR bins have weaker backscatter, so vertical layering is suggestive rather than definitive."
        ),
    }
    print("\nPDR Particle-Shape Audit (contiguous runs only):")
    print(json.dumps(pdr_summary, indent=2))

    # Save best curtain
    best_meta = None
    if best_curtain is not None:
        np.savez_compressed(
            OUT_DIR / "best_l2_curtain.npz",
            lat=best_curtain["lat"], lon=best_curtain["lon"], alt=best_curtain["alt"],
            trop=best_curtain["trop"], bs=best_curtain["bs"], pdr=best_curtain["pdr"],
            ext=best_curtain["ext"], run_mask=best_curtain["run_mask"],
        )
        best_meta = {
            "granule": best_curtain["granule"],
            "utc": best_curtain["utc"],
            "days_since_eruption_profile_utc": round(best_curtain["days_since"], 4),
        }

    out = {
        "dataset": "CAL_LID_L2_05kmAPro-Standard-V5-00",
        "doi": "10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00",
        "vertical_resolution_note": "60 m below 20.2 km; 180 m from 20.2 km to 30.0 km (highest bin center 29.80 km)",
        "min_contiguous_run_profiles": MIN_CONTIGUOUS_RUN,
        "caliop_solar_activity_outages_utc": ["2022-01-18 (~24h gap)", "2022-01-20 to 2022-01-26 19:46Z"],
        "negative_control_jan10_14": ctrl_sum,
        "negative_control_pre_jan13_1520Z_sensitivity": ctrl_pre13_sum,
        "initial_transit_jan16_19": {**tr_sum, "intercepts": tr_int},
        "post_outage_jan26_31": {
            **ci_sum,
            "longitude_30deg_sectors_spanned": len(sectors_hit),
            "longitude_30deg_sectors_total": 12,
            "median_centroid_alt_km": round(float(np.median([r["centroid_alt_km"] for r in ci_int])), 2) if ci_int else None,
            "intercepts": ci_int,
        },
        "zonal_transport_jan16_19": {
            "km_per_deg_at_20S": round(KM_PER_DEG_20S, 3),
            "all_5_intercepts_ols": {
                "n_points": len(t_all), "df": len(t_all) - 2,
                "deg_per_day": round(float(ols_all.slope), 2),
                "stderr_deg_per_day": round(float(ols_all.stderr), 2),
                "ci95_deg_per_day": all_ci_deg,
                "p_value": round(float(ols_all.pvalue), 4),
                "r_squared": round(float(ols_all.rvalue ** 2), 4),
                "speed_m_s": deg_to_ms(ols_all.slope),
                "speed_km_h": deg_to_kmh(ols_all.slope),
                "extrapolated_360deg_days": round(float(360.0 / ols_all.slope), 1),
            },
            "daily_max_3pt_ols": {
                "n_points": len(t_lead), "df": len(t_lead) - 2,
                "deg_per_day": round(float(ols_lead.slope), 2),
                "stderr_deg_per_day": round(float(ols_lead.stderr), 2),
                "ci95_deg_per_day": lead_ci_deg,
                "p_value": round(float(ols_lead.pvalue), 4),
                "r_squared": round(float(ols_lead.rvalue ** 2), 4),
                "speed_m_s": deg_to_ms(ols_lead.slope),
                "speed_km_h": deg_to_kmh(ols_lead.slope),
                "extrapolated_360deg_days": round(float(360.0 / ols_lead.slope), 1),
            },
            "daily_max_through_origin": {
                "deg_per_day": round(float(slope_origin), 2),
                "speed_m_s": deg_to_ms(slope_origin),
                "speed_km_h": deg_to_kmh(slope_origin),
                "extrapolated_360deg_days": round(float(360.0 / slope_origin), 1),
            },
        },
        "pdr_particle_shape_audit": pdr_summary,
        "best_curtain_meta": best_meta,
    }
    (OUT_DIR / "l2_hunga_tonga_audit.json").write_text(json.dumps(out, indent=2))
    print(f"Wrote {OUT_DIR / 'l2_hunga_tonga_audit.json'}")


if __name__ == "__main__":
    main()
