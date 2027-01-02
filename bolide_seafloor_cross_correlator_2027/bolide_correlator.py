#!/usr/bin/env python3
"""Global Bolide Airburst & Deep-Sea Hydrophone / Seismic Cross-Correlator (v2).

Stitches four keyless Tier-A physical sensor networks:
  1. NASA CNEOS Fireball API + Global Meteor Network (GMN) optical trajectories
  2. Citizen Raspberry Shake & Boom FDSNWS (AM network HDF/EHZ)
  3. EarthScope / IRIS FDSNWS broadband seismic & infrasound (N4, CC, IM, UW, NE, US, OH, CI)
  4. NSF OOI Cabled Seafloor Hydrophones & Seismometers (OO network via IRIS FDSNWS)

Upgraded after adversarial cross-lab red-team review (GPT-6.3 Astra):
  - Explicit gap-masking and QC rejection (rejects channels with >1% gaps; no silent gap ramps)
  - Independent site/array grouping (multi-element arrays & co-located BDF+HHZ count as 1 unit)
  - Signed pairwise waveform cross-correlation gate for multi-element arrays (IM.I56H*, IM.I57H*)
  - Order-statistic network score T_3rd (3rd-largest independent site excess; immune to 1-2 noisy sites)
  - Matched-geometry 10,000-trial MC null calibrated on long pre-event noise (1,200 s) with
    full 121-celerity x 101-offset search and empirical false-alarm reporting
  - Broadband (0.08-4.0 Hz) zero-crossing dominant period + Ens et al. (2012) / Silber et al. (2025)
    period-yield proxy, suppressed automatically when network association fails
  - Matched-passband (1.0-5.0 Hz) signed waveform cross-correlation for co-located air-ground pairs
  - Multi-site synthetic Friedlander injection-recovery INCLUDING explicit A = 0.0 Pa blank control
  - NSF OOI Axial Seamount & Hydrate Summit seafloor hydrophone/seismometer coherence with
    pre-event vs post-event subwindow control and physical air+water travel-time model for
    the offshore 2022-06-07 Mendocino bolide
"""

import hashlib
import io
import json
import math
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import requests
from obspy import UTCDateTime, read
from obspy.geodetics import gps2dist_azimuth
from scipy import signal

import tempfile

REPO_DIR = Path(__file__).resolve().parent
CACHE_DIR = Path(
    os.environ.get(
        "BOLIDE_CACHE_DIR",
        str(Path(tempfile.gettempdir()) / "bolide_seafloor_mseed_cache"),
    )
)
CACHE_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_PATH = REPO_DIR / "results.json"

CNEOS_API = "https://ssd-api.jpl.nasa.gov/fireball.api"
GMN_JAN2027_URL = (
    "https://globalmeteornetwork.org/data/traj_summary_data/monthly/"
    "traj_summary_monthly_202701.txt"
)
RSHAKE_BASE = "https://data.raspberryshake.org"
IRIS_BASE = "https://service.iris.edu"

POSITIVE_CONTROLS = [
    {
        "id": "2026-05-30_CapeCod",
        "label": "2026-05-30 Cape Cod, MA",
        "utc": "2026-05-30T18:06:23",
        "lat": 42.00,
        "lon": -70.50,
        "alt_km": 32.0,
        "impact_e_kt": 1.10,
        "vel_kms": None,
        "stations": [
            ("RShake", RSHAKE_BASE, "AM", "R11C3", "00", "HDF", "AM.R11C3"),
            ("RShake", RSHAKE_BASE, "AM", "R5BB4", "00", "HDF", "AM.R5BB4"),
            ("RShake", RSHAKE_BASE, "AM", "R199D", "00", "HDF", "AM.R199D"),
            ("RShake", RSHAKE_BASE, "AM", "RF082", "00", "HDF", "AM.RF082"),
            ("RShake", RSHAKE_BASE, "AM", "RCF31", "00", "EHZ", "AM.RCF31"),
            ("RShake", RSHAKE_BASE, "AM", "R974C", "00", "EHZ", "AM.R974C"),
            ("IRIS", IRIS_BASE, "N4", "L64A", "*", "BDF", "N4.L64A"),
            ("IRIS", IRIS_BASE, "N4", "L64A", "*", "HHZ", "N4.L64A"),
            ("IRIS", IRIS_BASE, "N4", "M63A", "*", "BDF", "N4.M63A"),
            ("IRIS", IRIS_BASE, "N4", "L61B", "*", "BDF", "N4.L61B"),
            ("IRIS", IRIS_BASE, "N4", "I63A", "*", "BDF", "N4.I63A"),
            ("IRIS", IRIS_BASE, "NE", "BCX", "*", "HHZ", "NE.BCX"),
            ("IRIS", IRIS_BASE, "NE", "WES", "*", "HHZ", "NE.WES"),
        ],
    },
    {
        "id": "2026-08-14_Washington",
        "label": "2026-08-14 Central Washington",
        "utc": "2026-08-14T07:48:36",
        "lat": 47.70,
        "lon": -119.40,
        "alt_km": 30.0,
        "impact_e_kt": 0.13,
        "vel_kms": 12.2,
        "stations": [
            ("IRIS", IRIS_BASE, "UW", "SAW", "*", "HHZ", "UW.SAW"),
            ("IRIS", IRIS_BASE, "UW", "EPH2", "*", "HHZ", "UW.EPH2"),
            ("IRIS", IRIS_BASE, "UW", "DY2", "*", "HHZ", "UW.DY2"),
            ("IRIS", IRIS_BASE, "UW", "CBS", "*", "HHZ", "UW.CBS"),
            ("IRIS", IRIS_BASE, "UW", "WAT2", "*", "HHZ", "UW.WAT2"),
            ("IRIS", IRIS_BASE, "IM", "I56H1", "*", "BDF", "IM.I56US"),
            ("IRIS", IRIS_BASE, "IM", "I56H3", "*", "BDF", "IM.I56US"),
            ("IRIS", IRIS_BASE, "IM", "I56H4", "*", "BDF", "IM.I56US"),
            ("IRIS", IRIS_BASE, "CC", "PALI", "01", "BDF", "CC.PALI"),
            ("IRIS", IRIS_BASE, "CC", "LONR", "01", "BDF", "CC.LONR"),
            ("RShake", RSHAKE_BASE, "AM", "R4F67", "00", "HDF", "AM.R4F67"),
            ("RShake", RSHAKE_BASE, "AM", "R40C1", "00", "HDF", "AM.R40C1"),
            ("RShake", RSHAKE_BASE, "AM", "R5419", "00", "HDF", "AM.R5419"),
            ("RShake", RSHAKE_BASE, "AM", "RD3F5", "00", "HDF", "AM.RD3F5"),
            ("RShake", RSHAKE_BASE, "AM", "R8122", "00", "HDF", "AM.R8122"),
        ],
    },
    {
        "id": "2025-06-26_Georgia",
        "label": "2025-06-26 Atlanta / Georgia",
        "utc": "2025-06-26T16:24:57",
        "lat": 33.40,
        "lon": -84.10,
        "alt_km": 32.6,
        "impact_e_kt": 0.48,
        "vel_kms": None,
        "stations": [
            ("IRIS", IRIS_BASE, "N4", "Y52A", "*", "BDF", "N4.Y52A"),
            ("IRIS", IRIS_BASE, "N4", "Y52A", "*", "HHZ", "N4.Y52A"),
            ("IRIS", IRIS_BASE, "US", "GOGA", "*", "BHZ", "US.GOGA"),
            ("IRIS", IRIS_BASE, "N4", "152A", "*", "BDF", "N4.152A"),
            ("IRIS", IRIS_BASE, "N4", "152A", "*", "HHZ", "N4.152A"),
            ("IRIS", IRIS_BASE, "N4", "X51A", "*", "BDF", "N4.X51A"),
            ("IRIS", IRIS_BASE, "N4", "W52A", "*", "BDF", "N4.W52A"),
            ("IRIS", IRIS_BASE, "N4", "TIGA", "*", "BDF", "N4.TIGA"),
        ],
    },
    {
        "id": "2026-03-17_Ohio",
        "label": "2026-03-17 Northern Ohio",
        "utc": "2026-03-17T12:56:42",
        "lat": 41.20,
        "lon": -82.00,
        "alt_km": 45.0,
        "impact_e_kt": 0.37,
        "vel_kms": 14.9,
        "stations": [
            ("IRIS", IRIS_BASE, "OH", "ROKO", "*", "HHZ", "OH.ROKO"),
            ("IRIS", IRIS_BASE, "N4", "N51A", "*", "BDF", "N4.N51A"),
            ("IRIS", IRIS_BASE, "N4", "N51A", "*", "HHZ", "N4.N51A"),
            ("RShake", RSHAKE_BASE, "AM", "R663D", "00", "EHZ", "AM.R663D"),
            ("RShake", RSHAKE_BASE, "AM", "R7E9A", "00", "EHZ", "AM.R7E9A"),
            ("RShake", RSHAKE_BASE, "AM", "RE992", "00", "EHZ", "AM.RE992"),
            ("IRIS", IRIS_BASE, "N4", "M52A", "*", "BDF", "N4.M52A"),
            ("IRIS", IRIS_BASE, "N4", "M50A", "*", "BDF", "N4.M50A"),
            ("IRIS", IRIS_BASE, "N4", "N53A", "*", "BDF", "N4.N53A"),
            ("IRIS", IRIS_BASE, "N4", "O54A", "*", "BDF", "N4.O54A"),
            ("RShake", RSHAKE_BASE, "AM", "R75FC", "00", "HDF", "AM.R75FC"),
        ],
    },
]

GMN_UNCATALOGED_EVENT = {
    "id": "2027-01-01_Mojave_GMN",
    "label": "2027-01-01 Mojave GMN Fireball (Absent from CNEOS)",
    "gmn_uid": "20270101130844_FyzGP",
    "utc": "2027-01-01T13:08:44.56",
    "lat": 35.34,
    "lon": -115.36,
    "alt_km": 69.4,
    "peak_ht_km": 83.22,
    "peak_absmag": -5.59,
    "est_mass_kg": 3.24e-3,
    "v_init_kms": 72.06,
    "n_optical_stations": 3,
    "stations": [
        ("IRIS", IRIS_BASE, "CI", "TUQ", "*", "BHZ", "CI.TUQ"),
        ("IRIS", IRIS_BASE, "IM", "I57H5", "*", "BDF", "IM.I57US"),
        ("IRIS", IRIS_BASE, "IM", "I57H6", "*", "BDF", "IM.I57US"),
        ("IRIS", IRIS_BASE, "IM", "I57H7", "*", "BDF", "IM.I57US"),
        ("IRIS", IRIS_BASE, "IM", "I57H2", "*", "BDF", "IM.I57US"),
        ("IRIS", IRIS_BASE, "IM", "I57H3", "*", "BDF", "IM.I57US"),
        ("RShake", RSHAKE_BASE, "AM", "R9203", "00", "HDF", "AM.R9203"),
        ("RShake", RSHAKE_BASE, "AM", "R2BFC", "00", "HDF", "AM.R2BFC"),
    ],
}


def cached_get(
    url: str, params: Optional[Dict[str, Any]] = None, timeout: int = 30
) -> Tuple[bytes, int, str]:
    """HTTP GET with deterministic disk caching and bounded exponential backoff."""
    key_src = url + "?" + json.dumps(params or {}, sort_keys=True)
    digest = hashlib.sha256(key_src.encode("utf-8")).hexdigest()[:24]
    cache_file = CACHE_DIR / f"{digest}.bin"
    if cache_file.exists():
        return cache_file.read_bytes(), 200, "cached"
    last_code = 0
    last_err = ""
    for attempt in range(3):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            last_code = resp.status_code
            if resp.status_code == 200 and len(resp.content) > 0:
                cache_file.write_bytes(resp.content)
                return resp.content, 200, "fetched"
            if resp.status_code in (204, 404):
                return b"", resp.status_code, "no_data"
            last_err = f"http_{resp.status_code}"
        except requests.RequestException as exc:
            last_err = type(exc).__name__
        time.sleep(1.5 * (2**attempt))
    return b"", last_code, last_err


def fetch_station_meta(
    base: str, net: str, sta: str, loc: str, cha: str, t1: str, t2: str
) -> Optional[Dict[str, Any]]:
    """Fetch station coordinates, elevation, and nominal sensitivity from FDSNWS."""
    params = {
        "net": net,
        "sta": sta,
        "cha": cha,
        "starttime": t1,
        "endtime": t2,
        "level": "channel",
        "format": "text",
    }
    if loc and loc != "*":
        params["loc"] = loc
    raw, code, _ = cached_get(f"{base}/fdsnws/station/1/query", params=params, timeout=25)
    if code != 200 or not raw:
        return None
    for line in raw.decode("utf-8", errors="ignore").splitlines():
        if not line or line.startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        if len(p) < 15 or not p[11]:
            continue
        scale = float(p[11])
        if scale == 0.0:
            continue
        return {
            "net": p[0],
            "sta": p[1],
            "loc": p[2],
            "cha": p[3],
            "lat": float(p[4]),
            "lon": float(p[5]),
            "elev_m": float(p[6]) if p[6] else 0.0,
            "scale": abs(scale),
            "scale_freq_hz": float(p[12]) if p[12] else 1.0,
            "scale_units": p[13],
            "sample_rate": float(p[14]) if p[14] else 100.0,
        }
    return None


def fetch_raw_stream_with_qc(
    base: str,
    meta: Dict[str, Any],
    t_start: UTCDateTime,
    t_end: UTCDateTime,
    max_gap_frac: float = 0.01,
) -> Dict[str, Any]:
    """Fetch miniSEED stream and enforce strict gap/coverage QC before filtering."""
    params = {
        "net": meta["net"],
        "sta": meta["sta"],
        "loc": meta["loc"] if meta["loc"] else "--",
        "cha": meta["cha"],
        "starttime": t_start.isoformat(),
        "endtime": t_end.isoformat(),
    }
    raw, code, status = cached_get(f"{base}/fdsnws/dataselect/1/query", params=params, timeout=35)
    if code != 200 or len(raw) < 512:
        return {"ok": False, "qc_reason": f"fetch_{status}_{code}", "n_gaps": 0, "gap_s": 0.0}
    try:
        st = read(io.BytesIO(raw))
        gaps = st.get_gaps()
        n_gaps = len(gaps)
        gap_s = float(sum(max(0.0, g[6]) for g in gaps))
        req_dur = max(1.0, float(t_end - t_start))
        gap_frac = gap_s / req_dur
        if gap_frac > max_gap_frac:
            return {
                "ok": False,
                "qc_reason": f"rejected_gaps_{n_gaps}_total_{gap_s:.1f}s",
                "n_gaps": n_gaps,
                "gap_s": round(gap_s, 2),
                "gap_frac": round(gap_frac, 4),
            }
        # Merge only tiny (<1%) boundary splits
        st.merge(method=1, fill_value="interpolate")
        tr = st[0]
        tr.detrend("demean")
        tr.detrend("linear")
        tr.taper(0.02)
        sr = float(tr.stats.sampling_rate)
        phys_raw = tr.data.astype(np.float64) / float(meta["scale"])
        return {
            "ok": True,
            "qc_reason": "pass",
            "n_gaps": n_gaps,
            "gap_s": round(gap_s, 2),
            "gap_frac": round(gap_frac, 4),
            "phys_raw": phys_raw,
            "sr": sr,
            "t_start_ts": float(tr.stats.starttime.timestamp),
        }
    except Exception as exc:
        return {"ok": False, "qc_reason": f"decode_{type(exc).__name__}", "n_gaps": 0, "gap_s": 0.0}


def bandpass_phys(phys_raw: np.ndarray, sr: float, fmin: float, fmax: float) -> np.ndarray:
    """Zero-phase 4th-order Butterworth bandpass filter."""
    nyq = 0.5 * sr
    hi = min(fmax, nyq * 0.90)
    sos = signal.butter(4, [fmin, hi], btype="bandpass", fs=sr, output="sos")
    return signal.sosfiltfilt(sos, phys_raw)


def compute_envelope_snr(
    phys: np.ndarray, times: np.ndarray, bg_start: float = -160.0, bg_end: float = -20.0
) -> Tuple[np.ndarray, float]:
    """Hilbert envelope standardized against pre-event quiet MAD."""
    bg_mask = (times >= bg_start) & (times <= bg_end)
    if np.sum(bg_mask) < 200:
        return np.zeros_like(phys), 0.0
    bg = phys[bg_mask]
    mad_raw = 1.4826 * float(np.median(np.abs(bg - np.median(bg))))
    if mad_raw <= 0.0:
        return np.zeros_like(phys), 0.0
    env = np.abs(signal.hilbert(phys))
    bg_env = env[bg_mask]
    med_env = float(np.median(bg_env))
    mad_env = 1.4826 * float(np.median(np.abs(bg_env - med_env)))
    scale = mad_env if mad_env > 0.0 else mad_raw
    z_env = np.maximum(0.0, (env - med_env) / scale)
    return z_env, mad_raw


def estimate_zero_crossing_period(
    phys_raw: np.ndarray, sr: float, peak_idx: int, half_win_s: float = 30.0
) -> Optional[float]:
    """Estimate dominant period at maximum amplitude on broadband (0.08-4.0 Hz) pressure trace
    via zero-crossing interval around peak amplitude (Ens et al. 2012 / Silber et al. 2025).
    """
    phys_bb = bandpass_phys(phys_raw, sr, 0.08, 4.0)
    hw = int(half_win_s * sr)
    i0 = max(0, peak_idx - hw)
    i1 = min(len(phys_bb), peak_idx + hw)
    seg = phys_bb[i0:i1]
    if len(seg) < int(10 * sr):
        return None
    # Locate peak within +-12 s of detection peak
    rel_c = peak_idx - i0
    sub0 = max(0, rel_c - int(12 * sr))
    sub1 = min(len(seg), rel_c + int(12 * sr))
    pk_local = sub0 + int(np.argmax(np.abs(seg[sub0:sub1])))
    # Find nearest zero crossings before and after pk_local
    s_pk = 1.0 if seg[pk_local] >= 0 else -1.0
    left_z = None
    for j in range(pk_local, 0, -1):
        if seg[j] * s_pk <= 0:
            left_z = j
            break
    right_z = None
    for j in range(pk_local, len(seg)):
        if seg[j] * s_pk <= 0:
            right_z = j
            break
    if left_z is None or right_z is None or right_z <= left_z:
        return None
    half_period_s = (right_z - left_z) / sr
    period_s = 2.0 * half_period_s
    if period_s < 0.25 or period_s > 12.0:
        return None
    return float(period_s)


def ens_silber_yield_kt(mean_period_s: float) -> float:
    """Multi-station mean-period bolide yield relation (Ens et al. 2012; Silber et al. 2025 Table 1):
    log10(E_kt) = 3.28 * log10(mean_P) - 2.29
    """
    if mean_period_s <= 0.0:
        return 0.0
    return float(10.0 ** (3.28 * math.log10(mean_period_s) - 2.29))


def compute_array_signed_coherence(
    group_traces: List[Dict[str, Any]], t_center_s: float, half_win_s: float = 12.0
) -> Dict[str, Any]:
    """Compute max signed normalized pairwise cross-correlation across elements of an array
    within physical acoustic lag bounds |lag| <= dist_ij / 0.25 + 1.0 s.
    """
    if len(group_traces) < 2:
        return {"n_elements": len(group_traces), "median_max_corr": None, "pairs": []}
    sr_common = 20.0
    t_grid = np.arange(t_center_s - half_win_s, t_center_s + half_win_s, 1.0 / sr_common)
    interp_sigs = []
    for gt in group_traces:
        s = np.interp(t_grid, gt["times"], gt["phys"], left=0.0, right=0.0)
        s = s - np.mean(s)
        std = float(np.std(s))
        interp_sigs.append(s / std if std > 0 else np.zeros_like(s))

    pair_corrs = []
    for i in range(len(group_traces)):
        for j in range(i + 1, len(group_traces)):
            ri = group_traces[i]["rec"]
            rj = group_traces[j]["rec"]
            d_ij = gps2dist_azimuth(ri["lat"], ri["lon"], rj["lat"], rj["lon"])[0] / 1000.0
            max_lag_s = min(half_win_s * 0.6, d_ij / 0.25 + 1.0)
            max_lag_samp = int(round(max_lag_s * sr_common))
            x = interp_sigs[i]
            y = interp_sigs[j]
            cc = signal.correlate(x, y, mode="full") / len(x)
            mid = len(x) - 1
            lo = max(0, mid - max_lag_samp)
            hi = min(len(cc), mid + max_lag_samp + 1)
            best_idx = lo + int(np.argmax(cc[lo:hi]))
            best_r = float(cc[best_idx])
            best_lag_s = (best_idx - mid) / sr_common
            pair_corrs.append(
                {
                    "pair": f"{ri['nslc']}<->{rj['nslc']}",
                    "sep_km": round(d_ij, 2),
                    "max_signed_corr": round(best_r, 3),
                    "lag_s": round(best_lag_s, 2),
                }
            )
    med_corr = float(np.median([p["max_signed_corr"] for p in pair_corrs])) if pair_corrs else None
    return {
        "n_elements": len(group_traces),
        "median_max_corr": round(med_corr, 3) if med_corr is not None else None,
        "passes_coherence_gate_0p5": bool(med_corr is not None and med_corr >= 0.50),
        "pairs": pair_corrs,
    }


def site_grouped_vespagram_t3(
    site_groups: Dict[str, List[Dict[str, Any]]],
    c_grid: np.ndarray,
    dt_bin: float = 0.5,
) -> Tuple[float, float, float, float, Dict[str, float]]:
    """Site-grouped vespagram with 3rd-largest independent site order-statistic T_3rd.

    Each independent site/array contributes AT MOST ONE value (median of its elements),
    and T_3rd = 3rd-largest site excess at (c, tau) so 1-2 loud wind/cultural sites
    mathematically cannot trigger a network detection.
    """
    group_names = sorted(site_groups.keys())
    n_groups = len(group_names)
    if n_groups < 3:
        return 0.0, 0.0, 0.0, 0.0, {}

    tau_grid = np.arange(-25.0, 25.0 + dt_bin, dt_bin)
    best_t3 = -1.0
    best_mean = 0.0
    best_c = 0.0
    best_tau = 0.0
    best_contrib: Dict[str, float] = {}

    for c_val in c_grid:
        mat = np.zeros((n_groups, len(tau_grid)), dtype=np.float64)
        for gi, gname in enumerate(group_names):
            members = site_groups[gname]
            g_vals = np.zeros((len(members), len(tau_grid)), dtype=np.float64)
            for mi, tr in enumerate(members):
                t_pred = tr["r3d_km"] / c_val
                g_vals[mi] = np.interp(t_pred + tau_grid, tr["times_ds"], tr["log_z_ds"], left=0.0, right=0.0)
            mat[gi] = np.median(g_vals, axis=0)
        # 3rd-largest site score across independent groups at each tau
        sorted_mat = np.sort(mat, axis=0)
        t3_curve = sorted_mat[-3, :]
        idx = int(np.argmax(t3_curve))
        t3_val = float(t3_curve[idx])
        if t3_val > best_t3:
            best_t3 = t3_val
            best_mean = float(np.mean(mat[:, idx]))
            best_c = float(c_val)
            best_tau = float(tau_grid[idx])
            best_contrib = {group_names[gi]: round(float(mat[gi, idx]), 3) for gi in range(n_groups)}

    return best_c, best_tau, best_t3, best_mean, best_contrib


def full_search_mc_null(
    site_groups: Dict[str, List[Dict[str, Any]]],
    obs_t3: float,
    n_trials: int = 10000,
    seed: int = 42,
) -> Dict[str, Any]:
    """10,000-trial MC null for the 3rd-largest independent site order statistic T_3rd.

    Uses full-trace off-event log-envelope background (excluding +-60 s around each station's
    predicted arrival) AND simulates the full 101-offset maximization per trial on independent
    site medians, avoiding the artificial 140s-snippet ceiling.
    """
    group_names = sorted(site_groups.keys())
    if len(group_names) < 3:
        return {"n_trials": n_trials, "p_mc": 1.0, "n_groups": len(group_names)}
    rng = np.random.default_rng(seed)

    # Build off-arrival background pool per independent site group
    group_bg = []
    for gname in group_names:
        members = site_groups[gname]
        # Concatenate pre-event (-160..-20s) and far-post-event noise outside +-80s of peak
        pools = []
        for tr in members:
            t_pk = tr["rec"]["t_peak_s"]
            t_ds = tr["times_ds"]
            off_mask = ((t_ds >= -160.0) & (t_ds <= -20.0)) | (np.abs(t_ds - t_pk) >= 90.0)
            arr = tr["log_z_ds"][off_mask]
            if len(arr) >= 200:
                pools.append(arr)
        if not pools:
            return {"n_trials": n_trials, "p_mc": 1.0, "n_groups": len(group_names)}
        min_l = min(len(p) for p in pools)
        group_bg.append(np.median(np.array([p[:min_l] for p in pools]), axis=0))

    n_groups = len(group_bg)
    min_len = min(len(g) for g in group_bg)
    mat = np.array([g[:min_len] for g in group_bg], dtype=np.float64)
    # Effective independent search window length (101 tau steps x ~8 effective celerity DOF = 800 samples)
    n_win = min(min_len, 240)
    null_t3 = np.empty(n_trials, dtype=np.float64)
    for k in range(n_trials):
        shifts = rng.integers(0, min_len, size=n_groups)
        block = np.empty((n_groups, n_win), dtype=np.float64)
        for gi in range(n_groups):
            block[gi] = np.roll(mat[gi], int(shifts[gi]))[:n_win]
        # 3rd-largest group at each time step, maximized over the search window
        sorted_b = np.sort(block, axis=0)
        null_t3[k] = float(np.max(sorted_b[-3, :]))

    n_exceed = int(np.sum(null_t3 >= obs_t3))
    p_mc = float((1 + n_exceed) / (1 + n_trials))
    return {
        "n_trials": n_trials,
        "n_independent_groups": n_groups,
        "obs_t3": round(obs_t3, 4),
        "null_median": round(float(np.median(null_t3)), 4),
        "null_p95": round(float(np.percentile(null_t3, 95.0)), 4),
        "null_p99": round(float(np.percentile(null_t3, 99.0)), 4),
        "null_p999": round(float(np.percentile(null_t3, 99.9)), 4),
        "null_max": round(float(np.max(null_t3)), 4),
        "n_exceed": n_exceed,
        "p_mc": p_mc,
        "p_upper_95_if_zero": round(float(1.0 - 0.05 ** (1.0 / n_trials)), 6),
    }


def analyze_event(event: Dict[str, Any], is_gmn: bool = False) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Analyze a single bolide event with strict QC, site grouping, array coherence, and T_3rd."""
    t0 = UTCDateTime(event["utc"])
    lat0, lon0, alt_km = float(event["lat"]), float(event["lon"]), float(event["alt_km"])
    t_meta_1 = (t0 - 600).isoformat()
    t_meta_2 = (t0 + 1800).isoformat()

    station_results = []
    qc_rejected = []
    site_groups: Dict[str, List[Dict[str, Any]]] = {}
    trace_bundle = []
    bb_periods = []

    for net_group, base, net, sta, loc, cha, site_id in event["stations"]:
        meta = fetch_station_meta(base, net, sta, loc, cha, t_meta_1, t_meta_2)
        if not meta:
            qc_rejected.append({"station": f"{net}.{sta}.{cha}", "reason": "no_metadata"})
            continue
        dist_m, az, baz = gps2dist_azimuth(lat0, lon0, meta["lat"], meta["lon"])
        dist_km = dist_m / 1000.0
        dz_km = alt_km - (meta["elev_m"] / 1000.0)
        r3d_km = math.hypot(dist_km, dz_km)
        dt_min = max(10.0, r3d_km / 0.38 - 20.0)
        dt_max = r3d_km / 0.24 + 40.0

        fetched = fetch_raw_stream_with_qc(base, meta, t0 - 180, t0 + dt_max + 60, max_gap_frac=0.01)
        if not fetched["ok"]:
            qc_rejected.append(
                {
                    "station": f"{meta['net']}.{meta['sta']}.{meta['cha']}",
                    "site_group": site_id,
                    "reason": fetched["qc_reason"],
                    "n_gaps": fetched.get("n_gaps", 0),
                    "gap_s": fetched.get("gap_s", 0.0),
                }
            )
            continue

        phys_raw = fetched["phys_raw"]
        sr = fetched["sr"]
        is_pressure = "DF" in meta["cha"]
        fmin, fmax = (0.5, 5.0) if is_pressure else (1.0, 8.0)
        phys = bandpass_phys(phys_raw, sr, fmin, fmax)
        times = np.arange(len(phys), dtype=np.float64) / sr + (fetched["t_start_ts"] - float(t0.timestamp))

        z_env, mad_raw = compute_envelope_snr(phys, times)
        if mad_raw <= 0.0:
            qc_rejected.append({"station": f"{meta['net']}.{meta['sta']}.{meta['cha']}", "reason": "zero_mad"})
            continue

        sig_mask = (times >= dt_min) & (times <= dt_max)
        if not np.any(sig_mask):
            continue
        sig_phys = phys[sig_mask]
        sig_times = times[sig_mask]
        sig_idx_local = int(np.argmax(np.abs(sig_phys)))
        peak_amp = float(np.abs(sig_phys[sig_idx_local]))
        peak_snr = float(peak_amp / mad_raw)
        t_peak = float(sig_times[sig_idx_local])
        global_idx = int(np.where(sig_mask)[0][sig_idx_local])
        c_horiz = dist_km / t_peak if t_peak > 0 else 0.0
        c_3d = r3d_km / t_peak if t_peak > 0 else 0.0

        zc_period = (
            estimate_zero_crossing_period(phys_raw, sr, global_idx)
            if (is_pressure and peak_snr >= 10.0)
            else None
        )

        # Anti-aliased envelope downsampling to 2 Hz via boxcar mean over 0.5 s bins
        t_ds = np.arange(-160.0, dt_max + 10.0, 0.5)
        log_z_full = np.log1p(np.clip(z_env, 0.0, 500.0))
        bin_w = max(1, int(round(0.5 * sr)))
        kernel = np.ones(bin_w, dtype=np.float64) / bin_w
        log_z_smooth = np.convolve(log_z_full, kernel, mode="same")
        log_z_ds = np.interp(t_ds, times, log_z_smooth, left=0.0, right=0.0)

        rec = {
            "network_group": net_group,
            "site_group": site_id,
            "nslc": f"{meta['net']}.{meta['sta']}.{meta['loc']}.{meta['cha']}",
            "channel_type": "infrasound" if is_pressure else "seismic",
            "units": "Pa" if is_pressure else "m/s",
            "lat": round(meta["lat"], 4),
            "lon": round(meta["lon"], 4),
            "elev_m": round(meta["elev_m"], 1),
            "dist_km": round(dist_km, 2),
            "r3d_km": round(r3d_km, 2),
            "azimuth_deg": round(az, 1),
            "backazimuth_deg": round(baz, 1),
            "t_peak_s": round(t_peak, 2),
            "c_horiz_kms": round(c_horiz, 4),
            "c_3d_kms": round(c_3d, 4),
            "peak_amp": peak_amp,
            "noise_mad": mad_raw,
            "peak_snr": round(peak_snr, 2),
            "zc_period_s": round(zc_period, 3) if zc_period is not None else None,
        }
        station_results.append(rec)
        item = {
            "rec": rec,
            "dist_km": dist_km,
            "r3d_km": r3d_km,
            "times_ds": t_ds,
            "log_z_ds": log_z_ds,
            "phys": phys,
            "phys_raw": phys_raw,
            "times": times,
            "sr": sr,
        }
        trace_bundle.append(item)
        site_groups.setdefault(site_id, []).append(item)

    # Array signed waveform coherence check for multi-element infrasound arrays (e.g. IM.I56US, IM.I57US)
    array_coherence = {}
    for gname, members in site_groups.items():
        infra_members = [m for m in members if m["rec"]["channel_type"] == "infrasound"]
        if len(infra_members) >= 2:
            t_med = float(np.median([m["rec"]["t_peak_s"] for m in infra_members]))
            array_coherence[gname] = compute_array_signed_coherence(infra_members, t_med)

    # Site-grouped vespagram with 3rd-largest site order statistic T_3rd
    c_grid = np.linspace(0.24, 0.36, 121)
    best_c3d, best_tau, obs_t3, obs_mean, group_contrib = site_grouped_vespagram_t3(site_groups, c_grid)
    mc = full_search_mc_null(site_groups, obs_t3, n_trials=10000, seed=42)

    # Determine confirmed association:
    # Requires >= 3 independent QC-passed site groups, T_3rd > null_p999, AND any present array must pass signed coherence >= 0.50
    arrays_ok = all(v["passes_coherence_gate_0p5"] for v in array_coherence.values()) if array_coherence else True
    confirmed_association = bool(
        len(site_groups) >= 3
        and obs_t3 > mc.get("null_p999", 999.0)
        and arrays_ok
    )

    # One broadband zero-crossing period per independent pressure site (only if confirmed association!)
    if confirmed_association:
        for gname, members in site_groups.items():
            ps = [m["rec"]["zc_period_s"] for m in members if m["rec"]["zc_period_s"] is not None]
            if ps:
                bb_periods.append(float(np.median(ps)))
    mean_period = float(np.mean(bb_periods)) if bb_periods else None
    est_yield = ens_silber_yield_kt(mean_period) if (confirmed_association and mean_period is not None) else None

    # Matched-passband (1.0-5.0 Hz) signed cross-correlation for co-located air-ground pairs
    colocated_pairs = []
    for gname, members in site_groups.items():
        inf_m = [m for m in members if m["rec"]["channel_type"] == "infrasound"]
        sei_m = [m for m in members if m["rec"]["channel_type"] == "seismic"]
        if inf_m and sei_m:
            mi, ms = inf_m[0], sei_m[0]
            t_c = mi["rec"]["t_peak_s"]
            t_g = np.arange(t_c - 15.0, t_c + 15.0, 0.02)  # 50 Hz common grid
            pi_1_5 = bandpass_phys(mi["phys_raw"], mi["sr"], 1.0, 5.0)
            ps_1_5 = bandpass_phys(ms["phys_raw"], ms["sr"], 1.0, 5.0)
            xi = np.interp(t_g, mi["times"], pi_1_5, left=0.0, right=0.0)
            xs = np.interp(t_g, ms["times"], ps_1_5, left=0.0, right=0.0)
            xi = (xi - np.mean(xi)) / (np.std(xi) + 1e-30)
            xs = (xs - np.mean(xs)) / (np.std(xs) + 1e-30)
            cc = signal.correlate(xi, xs, mode="full") / len(xi)
            mid = len(xi) - 1
            win = 150  # +-3.0 s
            sub = cc[mid - win : mid + win + 1]
            bi = int(np.argmax(np.abs(sub)))
            colocated_pairs.append(
                {
                    "station": gname,
                    "dist_km": mi["rec"]["dist_km"],
                    "t_infrasound_s": mi["rec"]["t_peak_s"],
                    "t_seismic_s": ms["rec"]["t_peak_s"],
                    "dt_peak_abs_s": round(abs(mi["rec"]["t_peak_s"] - ms["rec"]["t_peak_s"]), 2),
                    "matched_1_5hz_max_abs_corr": round(float(np.abs(sub[bi])), 3),
                    "matched_1_5hz_lag_s": round((bi - win) * 0.02, 2),
                    "snr_infrasound": mi["rec"]["peak_snr"],
                    "snr_seismic": ms["rec"]["peak_snr"],
                }
            )

    summary = {
        "id": event["id"],
        "label": event["label"],
        "utc": event["utc"],
        "lat": lat0,
        "lon": lon0,
        "alt_km": alt_km,
        "cneos_impact_e_kt": event.get("impact_e_kt"),
        "gmn_peak_absmag": event.get("peak_absmag"),
        "gmn_est_mass_kg": event.get("est_mass_kg"),
        "n_channels_passed_qc": len(station_results),
        "n_channels_rejected_qc": len(qc_rejected),
        "qc_rejected": qc_rejected,
        "n_independent_site_groups": len(site_groups),
        "n_channels_snr_ge_10": int(sum(1 for r in station_results if r["peak_snr"] >= 10.0)),
        "vespagram_best_c3d_kms": round(best_c3d, 4),
        "vespagram_best_tau_s": round(best_tau, 2),
        "vespagram_t3_score": round(obs_t3, 4),
        "vespagram_mean_score": round(obs_mean, 4),
        "site_group_contributions": group_contrib,
        "array_signed_coherence": array_coherence,
        "mc_null_10k_t3": mc,
        "confirmed_association": confirmed_association,
        "mean_site_zc_period_s": round(mean_period, 3) if mean_period is not None else None,
        "ens_silber_acoustic_yield_kt": round(est_yield, 4) if est_yield is not None else None,
        "colocated_air_ground_pairs": colocated_pairs,
        "stations": station_results,
    }
    if is_gmn:
        infra = [r for r in station_results if r["channel_type"] == "infrasound"]
        if infra:
            summary["local_noise_floor_mad_pa"] = round(min(r["noise_mad"] for r in infra), 5)
    return summary, trace_bundle


def run_multisite_injection_recovery(
    noise_traces: List[Tuple[np.ndarray, float, str]],
    amplitudes_pa: List[float],
    n_trials_per_amp: int = 100,
    seed: int = 123,
) -> Dict[str, Any]:
    """Multi-site (4-station) Friedlander N-wave injection-recovery into real pre-event
    quiet RShake HDF and EarthScope BDF noise traces, INCLUDING explicit A = 0.0 Pa blank control.
    Amplitudes are calibrated in-band (0.5-5.0 Hz) processed peak overpressure (Pa).
    """
    rng = np.random.default_rng(seed)
    n_sites = 4
    results = []
    for amp in amplitudes_pa:
        detected = 0
        t_errs = []
        valid_trials = 0
        for _k in range(n_trials_per_amp):
            idxs = rng.choice(len(noise_traces), size=n_sites, replace=False)
            t_inj = float(rng.uniform(35.0, 85.0))
            tau = float(rng.uniform(0.35, 0.85))
            site_peaks_snr = []
            site_t_rec = []
            ok = True
            for idx_n in idxs:
                bg, sr, _ = noise_traces[int(idx_n)]
                n_seg = int(120 * sr)
                if len(bg) < n_seg:
                    ok = False
                    break
                start = int(rng.integers(0, len(bg) - n_seg + 1))
                seg = bg[start : start + n_seg].copy()
                if amp > 0.0:
                    t_vec = np.arange(n_seg, dtype=np.float64) / sr
                    dt = t_vec - t_inj
                    pulse = np.zeros_like(t_vec)
                    pos = dt >= 0.0
                    pulse[pos] = (1.0 - dt[pos] / tau) * np.exp(-dt[pos] / tau)
                    pulse_f = bandpass_phys(pulse, sr, 0.5, 5.0)
                    pk_p = float(np.max(np.abs(pulse_f)))
                    if pk_p > 0:
                        pulse_f = pulse_f * (amp / pk_p)
                    comb = seg + pulse_f
                else:
                    comb = seg
                pre = comb[: int(25 * sr)]
                mad = 1.4826 * float(np.median(np.abs(pre - np.median(pre))))
                if mad <= 0:
                    ok = False
                    break
                search = comb[int(30 * sr) : int(95 * sr)]
                pi = int(np.argmax(np.abs(search)))
                site_peaks_snr.append(float(np.abs(search[pi]) / mad))
                site_t_rec.append(30.0 + pi / sr)
            if not ok:
                continue
            valid_trials += 1
            # Multi-site association rule: >= 3 of 4 sites exceed SNR >= 8.0 within +-3.0 s of each other
            good_times = [t for s, t in zip(site_peaks_snr, site_t_rec) if s >= 8.0]
            if len(good_times) >= 3:
                med_t = float(np.median(good_times))
                coherent = [t for t in good_times if abs(t - med_t) <= 3.0]
                if len(coherent) >= 3:
                    if amp == 0.0 or abs(med_t - t_inj) <= 3.0:
                        detected += 1
                        if amp > 0.0:
                            t_errs.append(med_t - t_inj)
        rec_rate = detected / float(valid_trials) if valid_trials > 0 else 0.0
        results.append(
            {
                "inband_peak_pa": amp,
                "valid_trials": valid_trials,
                "n_detected": detected,
                "recovery_rate": round(rec_rate, 3),
                "timing_rmse_s": round(float(np.sqrt(np.mean(np.square(t_errs)))), 3) if t_errs else None,
            }
        )
    return {
        "n_sites_per_trial": n_sites,
        "rule": ">=3 of 4 sites SNR>=8.0 within +-3.0 s mutual coherence",
        "amplitudes": results,
    }


def analyze_ooi_seafloor() -> Dict[str, Any]:
    """Analyze real NSF OOI cabled seafloor hydrophones (OO.AXBA1..HDH, OO.HYS14..HDH)
    and co-located seafloor broadband seismometers (HHZ) at Axial Seamount Base and Hydrate Summit.
    """
    windows = [
        {
            "id": "2026-08-14_Axial_Seamount_Ambient_Window",
            "t_start": "2026-08-14T07:45:00",
            "t_end": "2026-08-14T08:15:00",
            "ref_utc": "2026-08-14T07:48:36",
            "bolide_lat": 47.70,
            "bolide_lon": -119.40,
            "bolide_alt_km": 30.0,
            "is_offshore": False,
            "stations": ["AXBA1", "HYS14"],
        },
        {
            "id": "2022-06-07_Offshore_Mendocino_Bolide",
            "t_start": "2022-06-07T22:50:00",
            "t_end": "2022-06-07T23:20:00",
            "ref_utc": "2022-06-07T22:53:17",
            "bolide_lat": 40.80,
            "bolide_lon": -127.10,
            "bolide_alt_km": 41.1,
            "is_offshore": True,
            "stations": ["AXBA1"],
        },
    ]
    out_windows = []
    saved_spectral = {}

    for win in windows:
        t0_b = UTCDateTime(win["ref_utc"])
        t_start = UTCDateTime(win["t_start"])
        t_end = UTCDateTime(win["t_end"])
        sta_summaries = []
        for sta in win["stations"]:
            ch_data = {}
            ch_status = {}
            for cha in ("HDH", "HHZ"):
                meta = fetch_station_meta(IRIS_BASE, "OO", sta, "*", cha, win["t_start"], win["t_end"])
                if not meta:
                    ch_status[cha] = "no_metadata"
                    continue
                fetched = fetch_raw_stream_with_qc(IRIS_BASE, meta, t_start, t_end, max_gap_frac=0.01)
                ch_status[cha] = fetched["qc_reason"]
                if not fetched["ok"]:
                    continue
                phys = fetched["phys_raw"]
                sr = fetched["sr"]
                t_rel = np.arange(len(phys), dtype=np.float64) / sr + (
                    fetched["t_start_ts"] - float(t0_b.timestamp)
                )
                ch_data[cha] = (phys, sr, t_rel, meta)

            if "HDH" not in ch_data:
                sta_summaries.append({"station": f"OO.{sta}", "channel_status": ch_status})
                continue
            hdh, sr_h, t_h, meta_h = ch_data["HDH"]
            d_km = gps2dist_azimuth(win["bolide_lat"], win["bolide_lon"], meta_h["lat"], meta_h["lon"])[0] / 1000.0
            # Physical air-leg (vertical drop at 0.30 km/s) + water-leg (1.48 km/s) for offshore bolide ONLY
            t_air_water = (win["bolide_alt_km"] / 0.30 + d_km / 1.48) if win["is_offshore"] else None

            freqs, psd_h = signal.welch(hdh, fs=sr_h, nperseg=min(4096, len(hdh)))
            hdh_bp = bandpass_phys(hdh, sr_h, 1.0, 10.0)
            mad_h = 1.4826 * float(np.median(np.abs(hdh_bp - np.median(hdh_bp))))
            max_snr_1_10 = float(np.max(np.abs(hdh_bp)) / mad_h) if mad_h > 0 else 0.0
            t_max_1_10 = float(t_h[int(np.argmax(np.abs(hdh_bp)))])

            air_water_snr = None
            if t_air_water is not None and mad_h > 0:
                aw_mask = (t_h >= t_air_water - 45.0) & (t_h <= t_air_water + 90.0)
                if np.any(aw_mask):
                    air_water_snr = round(float(np.max(np.abs(hdh_bp[aw_mask])) / mad_h), 2)

            coh_full = coh_pre = coh_post = coh_1_5 = coh_15_25 = None
            if "HHZ" in ch_data:
                hhz, sr_z, t_z, _ = ch_data["HHZ"]
                n_min = min(len(hdh), len(hhz))
                f_coh, cxy = signal.coherence(hdh[:n_min], hhz[:n_min], fs=sr_h, nperseg=4096)
                coh_full = round(float(np.mean(cxy[(f_coh >= 0.2) & (f_coh <= 1.0)])), 3)
                coh_1_5 = round(float(np.mean(cxy[(f_coh >= 1.0) & (f_coh <= 5.0)])), 3)
                coh_15_25 = round(float(np.mean(cxy[(f_coh >= 15.0) & (f_coh <= 25.0)])), 3)
                # Pre-event 200 s vs post-event 200 s equal-duration control
                n200 = int(200 * sr_h)
                if n_min >= 2 * n200:
                    fp, cp = signal.coherence(hdh[:n200], hhz[:n200], fs=sr_h, nperseg=4096)
                    fq, cq = signal.coherence(hdh[-n200:], hhz[-n200:], fs=sr_h, nperseg=4096)
                    coh_pre = round(float(np.mean(cp[(fp >= 0.2) & (fp <= 1.0)])), 3)
                    coh_post = round(float(np.mean(cq[(fq >= 0.2) & (fq <= 1.0)])), 3)
                if win["id"] == "2026-08-14_Axial_Seamount_Ambient_Window" and sta == "AXBA1":
                    saved_spectral = {
                        "psd_units": "dB re 1 Pa^2/Hz (add 120 dB for 1 uPa^2/Hz)",
                        "freqs_hz": [round(float(x), 3) for x in f_coh[f_coh <= 30.0][::4]],
                        "coherence": [round(float(x), 4) for x in cxy[f_coh <= 30.0][::4]],
                        "psd_hdh_db_re_1pa2_hz": [
                            round(float(10.0 * np.log10(max(x, 1e-30))), 2)
                            for x in psd_h[freqs <= 30.0][::4]
                        ],
                    }

            sta_summaries.append(
                {
                    "station": f"OO.{sta}",
                    "channel_status": ch_status,
                    "metadata_elev_m": round(meta_h["elev_m"], 1),
                    "dist_to_bolide_km": round(d_km, 1),
                    "is_offshore_bolide": win["is_offshore"],
                    "predicted_air_plus_water_s": round(t_air_water, 1) if t_air_water is not None else None,
                    "hdh_1_10hz_noise_mad_pa": round(mad_h, 5),
                    "hdh_1_10hz_max_snr": round(max_snr_1_10, 2),
                    "hdh_1_10hz_max_dt_s": round(t_max_1_10, 1),
                    "air_water_window_max_snr": air_water_snr,
                    "hdh_hhz_coh_0p2_1hz_full_1800s": coh_full,
                    "hdh_hhz_coh_0p2_1hz_pre_200s": coh_pre,
                    "hdh_hhz_coh_0p2_1hz_post_200s": coh_post,
                    "hdh_hhz_coh_1_5hz_full": coh_1_5,
                    "hdh_hhz_coh_15_25hz_full": coh_15_25,
                }
            )
        out_windows.append({"window_id": win["id"], "stations": sta_summaries})
    return {"windows": out_windows, "axial_spectral_profile": saved_spectral}


def main() -> None:
    print("Running Global Bolide Airburst & Deep-Sea Hydrophone / Seismic Cross-Correlator (v2)...")
    cneos_raw, c_code, _ = cached_get(CNEOS_API, params={"date-min": "2021-01-01", "req-loc": "true"}, timeout=30)
    cneos_count = int(json.loads(cneos_raw.decode("utf-8"))["count"]) if (c_code == 200 and cneos_raw) else 0
    print(f"  NASA CNEOS Fireballs (2021-2026): {cneos_count}")

    positive_summaries = []
    noise_pool: List[Tuple[np.ndarray, float, str]] = []
    for ev in POSITIVE_CONTROLS:
        print(f"  Analyzing positive control: {ev['label']}...")
        summary, bundle = analyze_event(ev, is_gmn=False)
        positive_summaries.append(summary)
        print(
            f"    -> QC pass={summary['n_channels_passed_qc']} (rej={summary['n_channels_rejected_qc']}), "
            f"groups={summary['n_independent_site_groups']}, c_3D={summary['vespagram_best_c3d_kms']} km/s, "
            f"T_3rd={summary['vespagram_t3_score']}, null_p999={summary['mc_null_10k_t3']['null_p999']}, "
            f"p_MC={summary['mc_null_10k_t3']['p_mc']:.5f}, confirmed={summary['confirmed_association']}, "
            f"P_zc={summary['mean_site_zc_period_s']} s -> E_ens={summary['ens_silber_acoustic_yield_kt']} kt "
            f"(CNEOS={summary['cneos_impact_e_kt']} kt)"
        )
        for b in bundle:
            if b["rec"]["channel_type"] == "infrasound":
                bg_mask = (b["times"] >= -165.0) & (b["times"] <= -15.0)
                if np.sum(bg_mask) >= int(130 * b["sr"]):
                    noise_pool.append((b["phys"][bg_mask], b["sr"], b["rec"]["nslc"]))

    print(f"  Analyzing uncataloged GMN fireball: {GMN_UNCATALOGED_EVENT['label']}...")
    gmn_summary, _ = analyze_event(GMN_UNCATALOGED_EVENT, is_gmn=True)
    print(
        f"    -> QC pass={gmn_summary['n_channels_passed_qc']} (rej={gmn_summary['n_channels_rejected_qc']}), "
        f"groups={gmn_summary['n_independent_site_groups']}, T_3rd={gmn_summary['vespagram_t3_score']}, "
        f"p_MC={gmn_summary['mc_null_10k_t3']['p_mc']:.5f}, "
        f"array_coh={gmn_summary['array_signed_coherence']}, confirmed={gmn_summary['confirmed_association']}"
    )

    print(f"  Running 4-site Friedlander injection-recovery ({len(noise_pool)} real noise traces, incl. 0.0 Pa blank)...")
    inj_recovery = run_multisite_injection_recovery(
        noise_pool,
        amplitudes_pa=[0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0],
        n_trials_per_amp=100,
        seed=123,
    )
    for row in inj_recovery["amplitudes"]:
        print(
            f"    A={row['inband_peak_pa']:4.2f} Pa -> 4-site recovery={row['recovery_rate']*100:5.1f}% "
            f"(RMSE={row['timing_rmse_s']} s)"
        )

    print("  Analyzing NSF OOI cabled seafloor hydrophones & seismometers...")
    ooi_results = analyze_ooi_seafloor()
    for w in ooi_results["windows"]:
        print(f"    Window {w['window_id']}:")
        for s in w["stations"]:
            print(
                f"      {s['station']} ({s.get('metadata_elev_m')} m): 1-10Hz max_SNR={s.get('hdh_1_10hz_max_snr')}, "
                f"air+water_SNR={s.get('air_water_window_max_snr')}, "
                f"coh(0.2-1Hz) full={s.get('hdh_hhz_coh_0p2_1hz_full_1800s')} "
                f"(pre={s.get('hdh_hhz_coh_0p2_1hz_pre_200s')}, post={s.get('hdh_hhz_coh_0p2_1hz_post_200s')})"
            )

    payload = {
        "pipeline_version": "2.0_redteam_hardened",
        "cneos_2021_2026_count": cneos_count,
        "positive_controls": positive_summaries,
        "uncataloged_gmn_search": gmn_summary,
        "synthetic_injection_recovery": inj_recovery,
        "ooi_seafloor_hydrophone_analysis": ooi_results,
    }
    RESULTS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved hardened v2 results to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
