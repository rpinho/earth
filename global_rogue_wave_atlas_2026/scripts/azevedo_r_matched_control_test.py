#!/usr/bin/env python3
"""
Step 3 (v2, Referee-Hardened): Azevedo et al. (2026) Inverted-Peak `r` Precursor Test
& Tayfun-Fedele 1-Wave Kurtosis Shift Analysis vs Matched Non-Rogue Storm Controls
and Linear Gaussian JONSWAP Simulation Null.

Fixes incorporated from independent cross-lab referee audit:
  1. Uses Azevedo et al. (2026) exact stated criterion (pm 36h: min(r) <= 0.50 &
     max(r) - min(r) >= 0.10, which yielded 61/81 = 75% in their paper) as Primary,
     alongside strictly pre-event [-36h, 0h] (t_rel_h <= 0.0, zero post-event leakage)
     and narrower windows [-24h, 0h], [-12h, 0h], [-6h, 0h].
  2. Fixes CDIP waveTime start-of-block alignment in verify_non_rogue_control so the
     checked 30-min raw heave window overlaps 100% with the matched spectral block.
  3. Adds a linear Gaussian JONSWAP Monte Carlo null for the 1-wave kurtosis drop
     to separate genuine non-Gaussianity from single-wave selection arithmetic.
  4. Reports paired Wilcoxon and station-clustered bootstrap p-values + BH-FDR.
"""
import concurrent.futures
import datetime as dt
import json
import os
import re
import subprocess
import time
import numpy as np
from scipy import stats

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(OUT_DIR, "data")
SWEEP_PATH = os.path.join(DATA_DIR, "cdip_global_sweep_deep.json")


def fetch_text(url, timeout=60):
    return subprocess.check_output(
        ["curl", "-g", "-sSL", "--max-time", str(timeout), url],
        stderr=subprocess.DEVNULL,
    ).decode("utf-8", errors="ignore")


def parse_1d(txt, var):
    sep = txt.find("---------------------------------------------")
    body = txt[sep:] if sep != -1 else txt
    lines = body.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith(var + "[") and i + 1 < len(lines):
            vals = [float(x.strip()) for x in lines[i + 1].split(",") if x.strip()]
            return np.array(vals, dtype=np.float64)
        elif s.startswith(var + ","):
            parts = s.split(",", 1)
            if len(parts) == 2 and parts[1].strip():
                vals = [float(x.strip()) for x in parts[1].split(",") if x.strip()]
                return np.array(vals, dtype=np.float64)
    return None


def parse_2d(txt, var):
    sep = txt.find("---------------------------------------------")
    body = txt[sep:] if sep != -1 else txt
    lines = body.splitlines()
    rows = []
    in_var = False
    for line in lines:
        s = line.strip()
        if not s:
            if in_var and rows:
                break
            continue
        if (s.startswith(var + "[") or s.startswith(f"{var}.{var}[")) and "][" in s:
            in_var = True
            continue
        if in_var:
            if s.startswith("["):
                parts = s.split(",", 1)
                if len(parts) == 2:
                    vals = [float(x.strip()) for x in parts[1].split(",") if x.strip()]
                    rows.append(vals)
            else:
                break
    return np.array(rows, dtype=np.float64) if rows else None


def excess_kurtosis(x):
    xc = x - np.mean(x)
    v = np.mean(xc * xc)
    if v <= 1e-12:
        return np.nan
    return float(np.mean(xc ** 4) / (v * v) - 3.0)


def compute_azevedo_r_series(energy_2d, freqs, bw):
    """Exact Azevedo et al. (2026) Eq. 1-2 crest-trough correlation r(t)."""
    e = np.where(np.isfinite(energy_2d) & (energy_2d >= 0.0), energy_2d, 0.0)
    m0 = np.sum(e * bw[None, :], axis=1)
    m1 = np.sum(e * freqs[None, :] * bw[None, :], axis=1)
    valid = (m0 > 1e-8) & (m1 > 1e-8)
    r = np.full(len(m0), np.nan, dtype=np.float64)
    t_bar = np.zeros_like(m0)
    t_bar[valid] = m0[valid] / m1[valid]
    tau = 0.5 * t_bar[valid]
    phase = 2.0 * np.pi * tau[:, None] * freqs[None, :]
    rho = np.sum(e[valid] * np.cos(phase) * bw[None, :], axis=1)
    omg = np.sum(e[valid] * np.sin(phase) * bw[None, :], axis=1)
    r[valid] = np.sqrt(rho * rho + omg * omg) / m0[valid]
    return r


def evaluate_r_precursor(t_rel_h, r_series):
    """
    Evaluate Azevedo et al. (2026) stated +-36h criterion AND strictly pre-event
    [-36h, 0h] inverted-peak precursor criteria (zero post-event leakage: t_rel_h <= 0.0).
    """
    valid = np.isfinite(r_series)
    # Strictly pre-event (spectral block start <= event time t=0)
    pre36 = valid & (t_rel_h >= -36.5) & (t_rel_h <= 0.0)
    pm36 = valid & (t_rel_h >= -36.5) & (t_rel_h <= 36.5)
    if np.sum(pre36) < 40 or np.sum(pm36) < 60:
        return None

    t_p = t_rel_h[pre36]
    r_p = r_series[pre36]
    r_pm = r_series[pm36]
    # Closest pre-event / contemporaneous spectral block to t=0
    idx_t0 = int(np.argmin(np.abs(t_p)))
    r_t0 = float(r_p[idx_t0])

    # 1. Azevedo et al. (2026) exact stated criterion over +-36h: min(r) <= 0.50 AND max(r) - min(r) >= 0.10
    hit_azevedo_pm36 = bool((np.min(r_pm) <= 0.50) and ((np.max(r_pm) - np.min(r_pm)) >= 0.10))

    # 2. Strictly pre-event [-36h, 0h] dip <= 0.50 followed by rebound >= 0.10
    dips_pre = np.where(r_p <= 0.50)[0]
    hit_azevedo_pre36_rebound = False
    if len(dips_pre) > 0 and dips_pre[0] < len(r_p) - 1:
        after_max = float(np.max(r_p[dips_pre[0] + 1:]))
        min_up_to = float(np.min(r_p[:dips_pre[0] + 1]))
        hit_azevedo_pre36_rebound = bool((after_max - min_up_to) >= 0.10)

    def check_narrative_invpeak(t_arr, r_arr, win_h, dip_thr=0.50, reb_thr=0.60, require_at_t0=False):
        m = (t_arr >= -win_h - 0.5) & (t_arr <= 0.0)
        rw = r_arr[m]
        if len(rw) < 6:
            return False, np.nan, np.nan
        r_min = float(np.min(rw))
        dips = np.where(rw < dip_thr)[0]
        hit = False
        if len(dips) > 0 and dips[0] < len(rw) - 1:
            after = rw[dips[0] + 1:]
            if require_at_t0:
                hit = bool(rw[-1] > reb_thr)
            else:
                hit = bool(np.max(after) > reb_thr)
        run_min = np.minimum.accumulate(rw)
        max_rebound = float(np.max(rw - run_min))
        return hit, r_min, max_rebound

    hit36_narr, rmin36, reb36 = check_narrative_invpeak(t_p, r_p, 36.0, 0.50, 0.60, False)
    hit36_t0, _, _ = check_narrative_invpeak(t_p, r_p, 36.0, 0.50, 0.60, True)
    hit24, _, _ = check_narrative_invpeak(t_p, r_p, 24.0, 0.50, 0.60, False)
    hit12, _, _ = check_narrative_invpeak(t_p, r_p, 12.0, 0.50, 0.60, False)
    hit6, _, _ = check_narrative_invpeak(t_p, r_p, 6.0, 0.50, 0.60, False)

    # Uniform 1-hour grid [-36..+36] for composite curve
    grid_h = np.arange(-36, 37, 1, dtype=np.float64)
    r_grid = np.full(len(grid_h), np.nan)
    for gi, gh in enumerate(grid_h):
        near = np.where(valid & (np.abs(t_rel_h - gh) <= 0.6))[0]
        if len(near) > 0:
            r_grid[gi] = float(np.mean(r_series[near]))

    return {
        "n_blocks_pre36": int(np.sum(pre36)),
        "r_at_t0": round(r_t0, 4),
        "r_mean_36h": round(float(np.mean(r_p)), 4),
        "r_min_36h": round(rmin36, 4),
        "r_rebound_36h": round(reb36, 4),
        "r_t0_minus_min36": round(r_t0 - rmin36, 4),
        "hit_azevedo_pm36": hit_azevedo_pm36,
        "hit_azevedo_pre36_rebound": hit_azevedo_pre36_rebound,
        "hit_invpeak_36h": hit36_narr,
        "hit_invpeak_36h_at_t0": hit36_t0,
        "hit_invpeak_24h": hit24,
        "hit_invpeak_12h": hit12,
        "hit_invpeak_6h": hit6,
        "r_grid_73h": [round(float(x), 4) if np.isfinite(x) else None for x in r_grid],
    }


def run_linear_gaussian_kurtosis_null(n_windows=600, fs=1.28, seed=2026):
    """
    Linear Gaussian JONSWAP simulation null (gamma=3.3, Tp=10s, 30-min windows at 1.28 Hz).
    Computes exact 1-wave kurtosis drop when conditioning on AI_up >= 2.20 vs max(AI_up) < 1.85.
    """
    rng = np.random.default_rng(seed)
    n_pts = int(round(1800 * fs))
    freqs = np.fft.rfftfreq(n_pts, d=1.0 / fs)
    fp = 0.10  # Tp = 10 s
    sigma = np.where(freqs <= fp, 0.07, 0.09)
    with np.errstate(divide="ignore", invalid="ignore"):
        r_exp = np.exp(-0.5 * ((freqs - fp) / (sigma * fp)) ** 2)
        s_f = np.where(freqs > 0.03, (freqs ** -5) * np.exp(-1.25 * (fp / freqs) ** 4) * (3.3 ** r_exp), 0.0)
    amp = np.sqrt(np.maximum(0.0, s_f))

    rog_full, rog_exc, rog_drop = [], [], []
    ctrl_full, ctrl_exc, ctrl_drop = [], [], []

    # Simulate until we have >= 80 linear Gaussian AI_up >= 2.20 windows and >= 200 max_AI < 1.85 windows
    for _ in range(18000):
        phases = rng.uniform(0, 2 * np.pi, size=len(freqs))
        spec = amp * np.exp(1j * phases)
        spec[0] = 0.0
        z = np.fft.irfft(spec, n=n_pts)
        z -= np.mean(z)
        hs = 4.0 * np.std(z)
        up = np.where((z[:-1] <= 0.0) & (z[1:] > 0.0))[0]
        n_up = len(up) - 1
        if n_up < 50:
            continue
        h_all = np.array([float(np.max(z[up[m]:up[m + 1] + 1]) - np.min(z[up[m]:up[m + 1] + 1])) for m in range(n_up)])
        max_m = int(np.argmax(h_all))
        max_ai = h_all[max_m] / hs
        if max_ai >= 2.20 and len(rog_drop) < 120:
            k4_f = excess_kurtosis(z)
            mask = np.ones(n_pts, dtype=bool)
            mask[up[max_m]:up[max_m + 1] + 1] = False
            k4_e = excess_kurtosis(z[mask])
            rog_full.append(k4_f)
            rog_exc.append(k4_e)
            rog_drop.append(k4_f - k4_e)
        elif max_ai < 1.85 and len(ctrl_drop) < 300:
            k4_f = excess_kurtosis(z)
            mask = np.ones(n_pts, dtype=bool)
            mask[up[max_m]:up[max_m + 1] + 1] = False
            k4_e = excess_kurtosis(z[mask])
            ctrl_full.append(k4_f)
            ctrl_exc.append(k4_e)
            ctrl_drop.append(k4_f - k4_e)
        if len(rog_drop) >= 120 and len(ctrl_drop) >= 300:
            break

    return {
        "n_sim_rogue_ai22": len(rog_drop),
        "n_sim_ctrl_lt185": len(ctrl_drop),
        "sim_rogue_k4_full_median": round(float(np.median(rog_full)), 4),
        "sim_rogue_k4_excised_median": round(float(np.median(rog_exc)), 4),
        "sim_rogue_k4_drop_median": round(float(np.median(rog_drop)), 4),
        "sim_rogue_frac_positive_drop": round(float(np.mean(np.array(rog_drop) > 0)), 4),
        "sim_ctrl_k4_full_median": round(float(np.median(ctrl_full)), 4),
        "sim_ctrl_k4_excised_median": round(float(np.median(ctrl_exc)), 4),
        "sim_ctrl_k4_drop_median": round(float(np.median(ctrl_drop)), 4),
    }


def process_deployment_group(dep_url, events_in_dep):
    try:
        dds = fetch_text(dep_url + ".dds", timeout=15)
        m_wt = re.search(r"waveTime\s*=\s*(\d+)", dds)
        m_wf = re.search(r"waveFrequency\s*=\s*(\d+)", dds)
        m_xc = re.search(r"xyzCount\s*=\s*(\d+)", dds)
        if not (m_wt and m_wf and m_xc):
            return []
        n_wt, n_wf, n_xc = int(m_wt.group(1)), int(m_wf.group(1)), int(m_xc.group(1))
        wtxt = fetch_text(
            f"{dep_url}.ascii?waveTime[0:1:{n_wt-1}],waveHs[0:1:{n_wt-1}],waveFlagPrimary[0:1:{n_wt-1}],waveFrequency[0:1:{n_wf-1}],waveBandwidth[0:1:{n_wf-1}]",
            timeout=50,
        )
        xmeta = fetch_text(f"{dep_url}.ascii?xyzStartTime,xyzSampleRate,xyzFilterDelay", timeout=20)
    except Exception:
        return []

    wt = parse_1d(wtxt, "waveTime")
    hs_arr = parse_1d(wtxt, "waveHs")
    wf = parse_1d(wtxt, "waveFlagPrimary")
    freqs = parse_1d(wtxt, "waveFrequency")
    bw = parse_1d(wtxt, "waveBandwidth")
    t0_a = parse_1d(xmeta, "xyzStartTime")
    fs_a = parse_1d(xmeta, "xyzSampleRate")
    del_a = parse_1d(xmeta, "xyzFilterDelay")
    if any(x is None for x in [wt, hs_arr, wf, freqs, bw, t0_a, fs_a]):
        return []

    t0 = float(t0_a[0])
    fs = float(fs_a[0])
    delay = float(del_a[0]) if del_a is not None else 0.0
    win_n = int(round(1800 * fs))
    rogue_times = [e["unix_s"] for e in events_in_dep]
    used_ctrl_times = []

    def fetch_r_window(t_center):
        j_lo = int(np.searchsorted(wt, t_center - 37 * 3600))
        j_hi = min(n_wt - 1, int(np.searchsorted(wt, t_center + 37 * 3600)))
        if j_hi - j_lo < 60:
            return None
        try:
            etxt = fetch_text(
                f"{dep_url}.ascii?waveEnergyDensity[{j_lo}:1:{j_hi}][0:1:{n_wf-1}]",
                timeout=60,
            )
        except Exception:
            return None
        e2d = parse_2d(etxt, "waveEnergyDensity")
        if e2d is None or e2d.shape[0] != (j_hi - j_lo + 1) or e2d.shape[1] != n_wf:
            return None
        wt_sub = wt[j_lo:j_hi + 1]
        wf_sub = wf[j_lo:j_hi + 1]
        r_ser = compute_azevedo_r_series(e2d, freqs, bw)
        r_ser = np.where(wf_sub == 1, r_ser, np.nan)
        t_rel_h = (wt_sub - t_center) / 3600.0
        return evaluate_r_precursor(t_rel_h, r_ser)

    def verify_non_rogue_control(t_ctrl, hs_target):
        """
        Verify 30-min raw 1.28 Hz heave aligned directly to CDIP waveTime (block start!)
        has max(AI_up) < 1.85 and compute its 1-wave kurtosis shift.
        """
        t_w0 = float(t_ctrl)  # CDIP waveTime is the start of the 1,600-s spectral block
        i0 = int(round((t_w0 - t0 + delay) * fs))
        i1 = i0 + win_n - 1
        if i0 < 0 or i1 >= n_xc:
            return None
        try:
            stxt = fetch_text(
                f"{dep_url}.ascii?xyzZDisplacement[{i0}:1:{i1}],xyzFlagPrimary[{i0}:1:{i1}]",
                timeout=35,
            )
        except Exception:
            return None
        z = parse_1d(stxt, "xyzZDisplacement")
        fl = parse_1d(stxt, "xyzFlagPrimary")
        if z is None or fl is None or len(z) < int(0.95 * win_n):
            return None
        valid = ((fl == 1) | (fl == 2)) & np.isfinite(z) & (np.abs(z) < 20.45)
        if np.mean(valid) < 0.98:
            return None
        zc = z - np.mean(z[valid])
        hs_blk = float(4.0 * np.std(zc[valid]))
        if abs(hs_blk - hs_target) / hs_target > 0.20:
            return None
        zc_clean = np.where(valid, zc, 0.0)
        up = np.where((zc_clean[:-1] <= 0.0) & (zc_clean[1:] > 0.0))[0]
        n_up = max(0, len(up) - 1)
        if n_up < 20:
            return None
        h_all = np.array([float(np.max(zc[up[m]:up[m + 1] + 1]) - np.min(zc[up[m]:up[m + 1] + 1])) for m in range(n_up)])
        max_m = int(np.argmax(h_all))
        max_ai = float(h_all[max_m] / hs_blk)
        if max_ai >= 1.85:
            return None
        k4_full = excess_kurtosis(zc_clean)
        mask_exc = np.ones(len(zc_clean), dtype=bool)
        mask_exc[up[max_m]:up[max_m + 1] + 1] = False
        k4_exc = excess_kurtosis(zc_clean[mask_exc])
        return {
            "hs_blk_m": round(hs_blk, 4),
            "max_ai_up": round(max_ai, 4),
            "k4_full": round(k4_full, 4),
            "k4_excised": round(k4_exc, 4),
            "k4_drop": round(k4_full - k4_exc, 4),
        }

    out = []
    for e in events_in_dep:
        r_rogue = fetch_r_window(e["unix_s"])
        if r_rogue is None:
            continue
        hs_ref = e["hs_cdip_m"]
        cand_mask = (
            (wf == 1)
            & np.isfinite(hs_arr)
            & (np.abs(hs_arr - hs_ref) / hs_ref <= 0.15)
            & (wt >= wt[0] + 37 * 3600)
            & (wt <= wt[-1] - 37 * 3600)
        )
        cand_idx = np.where(cand_mask)[0]
        cand_idx = cand_idx[np.argsort(np.abs(hs_arr[cand_idx] - hs_ref))]

        controls = []
        for ci in cand_idx:
            tc = float(wt[ci])
            if any(abs(tc - rt) < 72 * 3600 for rt in rogue_times):
                continue
            if any(abs(tc - uc) < 72 * 3600 for uc in used_ctrl_times):
                continue
            c_heave = verify_non_rogue_control(tc, hs_ref)
            if c_heave is None:
                continue
            r_ctrl = fetch_r_window(tc)
            if r_ctrl is None:
                continue
            used_ctrl_times.append(tc)
            controls.append({
                "utc_iso": dt.datetime.fromtimestamp(tc, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "unix_s": tc,
                "hs_cdip_m": round(float(hs_arr[ci]), 4),
                **c_heave,
                "r_metrics": r_ctrl,
            })
            if len(controls) >= 2:
                break

        if len(controls) >= 1:
            out.append({
                "event": e,
                "r_rogue": r_rogue,
                "controls": controls,
            })
    return out


def wilson_ci(k, n, z=1.959964):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def station_cluster_bootstrap_diff(pairs, fn_rogue, fn_ctrl, n_boot=5000, seed=42):
    rng = np.random.default_rng(seed)
    by_stn = {}
    for p in pairs:
        stn = p["event"]["station"]
        rv = fn_rogue(p)
        cv = float(np.mean([fn_ctrl(c) for c in p["controls"]]))
        by_stn.setdefault(stn, []).append((rv, cv))
    stns = list(by_stn.keys())
    n_stns = len(stns)
    diffs = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        chosen = rng.integers(0, n_stns, size=n_stns)
        r_vals, c_vals = [], []
        for idx in chosen:
            for rv, cv in by_stn[stns[idx]]:
                r_vals.append(rv)
                c_vals.append(cv)
        diffs[b] = np.mean(r_vals) - np.mean(c_vals)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    p_boot = 2.0 * min(float(np.mean(diffs <= 0.0)), float(np.mean(diffs >= 0.0)))
    return round(float(lo), 4), round(float(hi), 4), round(min(1.0, p_boot), 4)


def bh_fdr(pvals):
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=np.float64)
    prev = 1.0
    for rank_rev, idx in enumerate(order[::-1]):
        rank = m - rank_rev
        val = min(prev, pvals[idx] * m / rank)
        adj[idx] = val
        prev = val
    return [round(float(x), 4) for x in adj]


def main():
    t_start = time.time()
    sweep = json.load(open(SWEEP_PATH))
    events = sweep["events"]
    print(f"Loaded {len(events)} verified CDIP AI_up >= 2.20 rogue waves. Running v2 referee-hardened test...", flush=True)

    by_dep = {}
    for e in events:
        by_dep.setdefault(e["base_url"], []).append(e)

    pairs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(process_deployment_group, url, evs) for url, evs in by_dep.items()]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            res = fut.result()
            pairs.extend(res)
            if i % 10 == 0 or i == len(by_dep):
                print(f"  [{i}/{len(by_dep)} deployments] {len(pairs)} matched pairs ({time.time()-t_start:.1f}s)", flush=True)

    n_rog = len(pairs)
    all_ctrls = [c for p in pairs for c in p["controls"]]
    n_ctrl = len(all_ctrls)
    n_stns = len(set(p["event"]["station"] for p in pairs))
    print(f"\nMatched dataset (v2): N_rogue = {n_rog} events across {n_stns} buoys, N_controls = {n_ctrl} 30-min verified non-rogue windows.")

    binary_keys = [
        ("hit_azevedo_pm36", "Azevedo Stated Criterion (+-36h: min(r) <= 0.50 & range >= 0.10)"),
        ("hit_azevedo_pre36_rebound", "Pre-event [-36h, 0h]: dip <= 0.50 then rebound >= 0.10"),
        ("hit_invpeak_36h", "Narrative [-36h, 0h]: dip < 0.50 then rebound > 0.60"),
        ("hit_invpeak_36h_at_t0", "Narrative Strict [-36h, 0h]: dip < 0.50 & r(t0) > 0.60"),
        ("hit_invpeak_24h", "Narrative [-24h, 0h]: dip < 0.50 then rebound > 0.60"),
        ("hit_invpeak_12h", "Narrative [-12h, 0h]: dip < 0.50 then rebound > 0.60"),
        ("hit_invpeak_6h", "Narrative [-6h, 0h]: dip < 0.50 then rebound > 0.60"),
    ]
    bin_results = []
    pvals_all = []
    for key, desc in binary_keys:
        kr = sum(1 for p in pairs if p["r_rogue"][key])
        kc = sum(1 for c in all_ctrls if c["r_metrics"][key])
        pr = kr / n_rog if n_rog else 0.0
        pc = kc / n_ctrl if n_ctrl else 0.0
        odds, p_fish = stats.fisher_exact([[kr, n_rog - kr], [kc, n_ctrl - kc]])
        diffs_p = [float(p["r_rogue"][key]) - float(np.mean([float(c["r_metrics"][key]) for c in p["controls"]])) for p in pairs]
        try:
            _, p_wilc = stats.wilcoxon(diffs_p)
        except Exception:
            p_wilc = 1.0
        ci_lo, ci_hi, p_boot = station_cluster_bootstrap_diff(
            pairs, lambda p: float(p["r_rogue"][key]), lambda c: float(c["r_metrics"][key])
        )
        pvals_all.append(float(p_boot))
        bin_results.append({
            "metric": key,
            "description": desc,
            "rogue_hits": kr,
            "rogue_n": n_rog,
            "rogue_rate": round(pr, 4),
            "rogue_wilson95": wilson_ci(kr, n_rog),
            "ctrl_hits": kc,
            "ctrl_n": n_ctrl,
            "ctrl_rate": round(pc, 4),
            "ctrl_wilson95": wilson_ci(kc, n_ctrl),
            "diff_rate": round(pr - pc, 4),
            "cluster_boot95_diff": [ci_lo, ci_hi],
            "odds_ratio": round(float(odds), 3) if np.isfinite(odds) else None,
            "p_fisher": round(float(p_fish), 4),
            "p_paired_wilcoxon": round(float(p_wilc), 4),
            "p_cluster_boot": p_boot,
        })

    cont_keys = [
        ("r_at_t0", "Instantaneous r(t0) at event time"),
        ("r_min_36h", "Minimum r in [-36h, 0h]"),
        ("r_rebound_36h", "Max rebound delta-r in [-36h, 0h]"),
        ("r_t0_minus_min36", "r(t0) - min(r in [-36h, 0h])"),
        ("r_mean_36h", "Mean r in [-36h, 0h]"),
    ]
    cont_results = []
    for key, desc in cont_keys:
        rv = np.array([p["r_rogue"][key] for p in pairs], dtype=np.float64)
        cv = np.array([c["r_metrics"][key] for c in all_ctrls], dtype=np.float64)
        cv_paired = np.array([np.mean([c["r_metrics"][key] for c in p["controls"]]) for p in pairs], dtype=np.float64)
        u_stat, p_mwu = stats.mannwhitneyu(rv, cv, alternative="two-sided")
        auroc = float(u_stat / (len(rv) * len(cv)))
        try:
            _, p_wilc = stats.wilcoxon(rv - cv_paired)
        except Exception:
            p_wilc = 1.0
        ci_lo, ci_hi, p_boot = station_cluster_bootstrap_diff(
            pairs, lambda p: float(p["r_rogue"][key]), lambda c: float(c["r_metrics"][key])
        )
        pvals_all.append(float(p_boot))
        cont_results.append({
            "metric": key,
            "description": desc,
            "rogue_mean": round(float(np.mean(rv)), 4),
            "rogue_median": round(float(np.median(rv)), 4),
            "ctrl_mean": round(float(np.mean(cv)), 4),
            "ctrl_median": round(float(np.median(cv)), 4),
            "diff_mean": round(float(np.mean(rv) - np.mean(cv)), 4),
            "cluster_boot95_diff": [ci_lo, ci_hi],
            "auroc": round(auroc, 4),
            "p_mwu": round(float(p_mwu), 4),
            "p_paired_wilcoxon": round(float(p_wilc), 4),
            "p_cluster_boot": p_boot,
        })

    # BH-FDR on station-clustered bootstrap p-values across all 12 tests
    fdr_all = bh_fdr(pvals_all)
    for i, r in enumerate(bin_results):
        r["q_bh_fdr_cluster"] = fdr_all[i]
    for i, r in enumerate(cont_results):
        r["q_bh_fdr_cluster"] = fdr_all[len(bin_results) + i]

    # Tayfun-Fedele 1-wave kurtosis drop + Linear Gaussian JONSWAP null
    print("Running linear Gaussian JONSWAP Monte Carlo null for 1-wave kurtosis drop...", flush=True)
    lin_null = run_linear_gaussian_kurtosis_null()

    rk_full = np.array([p["event"]["k4_full"] for p in pairs], dtype=np.float64)
    rk_exc = np.array([p["event"]["k4_excised"] for p in pairs], dtype=np.float64)
    rk_drop = np.array([p["event"]["k4_drop"] for p in pairs], dtype=np.float64)
    ck_full = np.array([c["k4_full"] for c in all_ctrls], dtype=np.float64)
    ck_exc = np.array([c["k4_excised"] for c in all_ctrls], dtype=np.float64)
    ck_drop = np.array([c["k4_drop"] for c in all_ctrls], dtype=np.float64)
    pos_mask = rk_full > 0.05
    pct_drops_pos = 100.0 * rk_drop[pos_mask] / rk_full[pos_mask]

    kurtosis_summary = {
        "n_rogue": int(len(rk_full)),
        "n_ctrl": int(len(ck_full)),
        "rogue_k4_full_median": round(float(np.median(rk_full)), 4),
        "rogue_k4_full_mean": round(float(np.mean(rk_full)), 4),
        "rogue_k4_excised_median": round(float(np.median(rk_exc)), 4),
        "rogue_k4_excised_mean": round(float(np.mean(rk_exc)), 4),
        "rogue_k4_drop_median": round(float(np.median(rk_drop)), 4),
        "rogue_k4_drop_mean": round(float(np.mean(rk_drop)), 4),
        "rogue_k4_drop_iqr": [round(float(np.percentile(rk_drop, 25)), 4), round(float(np.percentile(rk_drop, 75)), 4)],
        "rogue_pct_drop_median_pos_k4": round(float(np.median(pct_drops_pos)), 2) if len(pct_drops_pos) else None,
        "rogue_frac_positive_drop": round(float(np.mean(rk_drop > 0)), 4),
        "ctrl_k4_full_median": round(float(np.median(ck_full)), 4),
        "ctrl_k4_excised_median": round(float(np.median(ck_exc)), 4),
        "ctrl_k4_drop_median": round(float(np.median(ck_drop)), 4),
        "ctrl_k4_drop_mean": round(float(np.mean(ck_drop)), 4),
        "linear_gaussian_null": lin_null,
    }

    rog_mat = np.array([[np.nan if x is None else x for x in p["r_rogue"]["r_grid_73h"]] for p in pairs], dtype=np.float64)
    ctrl_mat = np.array([[np.nan if x is None else x for x in c["r_metrics"]["r_grid_73h"]] for c in all_ctrls], dtype=np.float64)
    composite_72h = {
        "lag_h": list(range(-36, 37)),
        "rogue_median": [round(float(np.nanmedian(rog_mat[:, i])), 4) for i in range(73)],
        "rogue_q25": [round(float(np.nanpercentile(rog_mat[:, i], 25)), 4) for i in range(73)],
        "rogue_q75": [round(float(np.nanpercentile(rog_mat[:, i], 75)), 4) for i in range(73)],
        "ctrl_median": [round(float(np.nanmedian(ctrl_mat[:, i])), 4) for i in range(73)],
        "ctrl_q25": [round(float(np.nanpercentile(ctrl_mat[:, i], 25)), 4) for i in range(73)],
        "ctrl_q75": [round(float(np.nanpercentile(ctrl_mat[:, i], 75)), 4) for i in range(73)],
    }

    report = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": "v2_referee_hardened",
        "n_rogue_matched": n_rog,
        "n_controls": n_ctrl,
        "n_distinct_stations": n_stns,
        "azevedo_binary_tests": bin_results,
        "azevedo_continuous_tests": cont_results,
        "tayfun_fedele_kurtosis": kurtosis_summary,
        "composite_r_72h": composite_72h,
        "matched_pairs": pairs,
    }
    out_path = os.path.join(DATA_DIR, "azevedo_r_matched_control_results.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)

    print("\n=== V2 AZEVEDO (2026) PRECURSOR TEST (EXACT + STRICT PRE-EVENT) ===")
    for b in bin_results:
        print(f"  {b['metric']:26s}: Rogue {b['rogue_hits']}/{b['rogue_n']} ({b['rogue_rate']*100:.1f}%) vs Ctrl {b['ctrl_hits']}/{b['ctrl_n']} ({b['ctrl_rate']*100:.1f}%) | diff={b['diff_rate']*100:+.1f} pp (cluster95 {b['cluster_boot95_diff']}) | p_boot={b['p_cluster_boot']} | q_FDR={b['q_bh_fdr_cluster']}")
    print("\n=== V2 CONTINUOUS r METRICS ===")
    for c in cont_results:
        print(f"  {c['metric']:26s}: Rogue med={c['rogue_median']:.3f} vs Ctrl med={c['ctrl_median']:.3f} | diff_mean={c['diff_mean']:+.4f} (cluster95 {c['cluster_boot95_diff']}) | AUROC={c['auroc']:.3f} | p_wilc={c['p_paired_wilcoxon']} | q_FDR={c['q_bh_fdr_cluster']}")
    print("\n=== V2 KURTOSIS + LINEAR GAUSSIAN NULL ===")
    print(json.dumps(kurtosis_summary, indent=2))


if __name__ == "__main__":
    main()
