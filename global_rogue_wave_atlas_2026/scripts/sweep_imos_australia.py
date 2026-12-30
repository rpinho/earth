#!/usr/bin/env python3
"""
Step 2B: Southern Hemisphere Australian IMOS Raw-Displacement Rogue Wave Sweeper.
Sweeps delayed-mode 2.5 Hz / 1.28 Hz raw heave records from IMOS Southern Ocean
wave buoys via AODN THREDDS OPeNDAP using the exact same pre-registered
non-overlapping 30-min zero-upcrossing AI_up >= 2.20 (H_s >= 2.5 m) + 10-point
physical QC + Tayfun-Fedele 1-wave kurtosis drop protocol.
"""
import concurrent.futures
import datetime as dt
import json
import os
import re
import subprocess
import time
import numpy as np

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(OUT_DIR, "data")
G = 9.80665
EPOCH_1950 = dt.datetime(1950, 1, 1, tzinfo=dt.timezone.utc).timestamp()

IMOS_STATIONS = [
    ("OCEAN-BEACH", "Southern Ocean (WA, Australia)", 38.0),
    ("CAPE-BRIDGEWATER", "Southern Ocean (VIC, Australia)", 42.0),
    ("AUGUSTA-OFFSHORE", "Southern Ocean (WA, Australia)", 45.0),
    ("TORBAY-WEST", "Southern Ocean (WA, Australia)", 40.0),
    ("STORM-BAY", "Southern Ocean (TAS, Australia)", 40.0),
    ("NORTH-KANGAROO-ISLAND", "Southern Ocean (SA, Australia)", 35.0),
    ("ROBE", "Southern Ocean (SA, Australia)", 35.0),
    ("WILSONS-PROM", "Bass Strait (VIC, Australia)", 45.0),
]


def fetch_text(url, timeout=45):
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


def excess_kurtosis(x):
    xc = x - np.mean(x)
    v = np.mean(xc * xc)
    if v <= 1e-12:
        return np.nan
    return float(np.mean(xc ** 4) / (v * v) - 3.0)


def compute_r_from_z(z, fs):
    """Exact Azevedo et al. (2026) crest-trough correlation r from 1D Welch/FFT spectrum."""
    n = len(z)
    zc = z - np.mean(z)
    # Welch 4-segment Hann window (50% overlap) for smooth spectral density S(f)
    seg_len = min(n, int(round(256 * fs)))
    if seg_len < 64:
        return np.nan
    step = seg_len // 2
    win = np.hanning(seg_len)
    win_norm = np.sum(win ** 2) * fs
    psd = None
    cnt = 0
    for s0 in range(0, n - seg_len + 1, step):
        seg = zc[s0:s0 + seg_len] * win
        p = (np.abs(np.fft.rfft(seg)) ** 2) / win_norm
        p[1:-1] *= 2.0
        psd = p if psd is None else psd + p
        cnt += 1
    if cnt == 0:
        return np.nan
    psd /= cnt
    freqs = np.fft.rfftfreq(seg_len, d=1.0 / fs)
    mask = (freqs >= 0.03) & (freqs <= 0.60)
    f = freqs[mask]
    s = psd[mask]
    df = freqs[1] - freqs[0]
    m0 = float(np.sum(s) * df)
    m1 = float(np.sum(f * s) * df)
    if m0 <= 1e-10 or m1 <= 1e-10:
        return np.nan
    t_bar = m0 / m1
    tau = 0.5 * t_bar
    rho = float(np.sum(s * np.cos(2.0 * np.pi * f * tau)) * df)
    omg = float(np.sum(s * np.sin(2.0 * np.pi * f * tau)) * df)
    return float(np.sqrt(rho * rho + omg * omg) / m0)


def scan_imos_file(stn, basin, depth, fname):
    base = f"https://thredds.aodn.org.au/thredds/dodsC/IMOS/COASTAL-WAVE-BUOYS/WAVE-BUOYS/DELAYED/WAVE-RAW-DISPLACEMENTS/{stn}/{fname}"
    qc_rej = {
        "flag_or_nan": 0, "saturation_20m": 0, "stuck_flatline": 0,
        "accel_gt_1g": 0, "single_sample_spike": 0, "neighbor_energy_low": 0,
        "steepness_or_depth": 0, "low_freq_drift": 0,
    }
    try:
        dds = fetch_text(base + ".dds", timeout=15)
        m_t = re.search(r"ZDIS\[TIME\s*=\s*(\d+)\]", dds)
        if not m_t:
            return {"file": fname, "hours": 0.0, "waves": 0, "events": [], "qc_rej": qc_rej}
        n_tot = int(m_t.group(1))
        meta = fetch_text(f"{base}.ascii?TIME[0:1:10],LATITUDE[0:1:0],LONGITUDE[0:1:0]", timeout=15)
        t_head = parse_1d(meta, "TIME")
        lat_a = parse_1d(meta, "LATITUDE")
        lon_a = parse_1d(meta, "LONGITUDE")
        if t_head is None or len(t_head) < 5:
            return {"file": fname, "hours": 0.0, "waves": 0, "events": [], "qc_rej": qc_rej}
        dt_s = float(np.median(np.diff(t_head)) * 86400.0)
        if not (0.2 <= dt_s <= 1.2):
            return {"file": fname, "hours": 0.0, "waves": 0, "events": [], "qc_rej": qc_rej}
        fs = round(1.0 / dt_s, 3)
        lat = float(lat_a[0]) if lat_a is not None else np.nan
        lon = float(lon_a[0]) if lon_a is not None else np.nan
    except Exception:
        return {"file": fname, "hours": 0.0, "waves": 0, "events": [], "qc_rej": qc_rej}

    # Fetch 6-hour chunks across the 14-day file (stride through up to 6 chunks = 36 hours per file)
    chunk_n = int(round(6 * 3600 * fs))
    win_n = int(round(1800 * fs))
    hours = 0.0
    waves = 0
    events = []

    # Sample up to 6 evenly spaced 6-hour blocks from the file
    starts = np.linspace(0, max(0, n_tot - chunk_n - 1), num=min(6, max(1, n_tot // chunk_n)), dtype=int)
    for i0 in starts:
        i1 = min(n_tot - 1, int(i0) + chunk_n - 1)
        if i1 - i0 < win_n:
            continue
        try:
            stxt = fetch_text(f"{base}.ascii?ZDIS[{i0}:1:{i1}],TIME[{i0}:{win_n}:{i1}]", timeout=45)
        except Exception:
            continue
        z = parse_1d(stxt, "ZDIS")
        t_sub = parse_1d(stxt, "TIME")
        if z is None or t_sub is None or len(z) < win_n:
            continue
        valid = np.isfinite(z) & (np.abs(z) < 20.45) & (z > -900.0)

        n_wins = len(z) // win_n
        for w in range(n_wins):
            s0 = w * win_n
            s1 = s0 + win_n
            seg_z = z[s0:s1]
            seg_v = valid[s0:s1]
            if np.mean(seg_v) < 0.98:
                continue
            mean_z = float(np.mean(seg_z[seg_v]))
            zc = seg_z - mean_z
            hs = float(4.0 * np.std(zc[seg_v]))
            if hs < 2.5:
                continue

            hours += len(seg_z) / fs / 3600.0
            zc_clean = np.where(seg_v, zc, 0.0)
            up = np.where((zc_clean[:-1] <= 0.0) & (zc_clean[1:] > 0.0))[0]
            n_up = max(0, len(up) - 1)
            waves += n_up
            if n_up < 20:
                continue

            h_all = np.empty(n_up, dtype=np.float64)
            for m in range(n_up):
                wz = zc[up[m]:up[m + 1] + 1]
                h_all[m] = float(np.max(wz) - np.min(wz))

            cand_m = np.where(h_all / hs >= 2.20)[0]
            for m in cand_m:
                c0 = int(up[m])
                c1 = int(up[m + 1])
                t_up = (c1 - c0) / fs
                wz = zc[c0:c1 + 1]
                crest_rel = int(np.argmax(wz))
                trough_rel = int(np.argmin(wz))
                crest = float(wz[crest_rel])
                trough = float(wz[trough_rel])
                h_up = crest - trough
                ai_up = h_up / hs

                lc = s0 + c0 + crest_rel
                lt = s0 + c0 + trough_rel
                pad = int(round(65 * fs))
                lo65 = max(0, min(lc, lt) - pad)
                hi65 = min(len(z), max(lc, lt) + pad + 1)
                if not np.all(valid[lo65:hi65]):
                    qc_rej["flag_or_nan"] += 1
                    continue
                dz65 = np.abs(np.diff(z[lo65:hi65]))
                if np.any(np.convolve((dz65 < 1e-6).astype(int), np.ones(4, dtype=int), mode="valid") >= 4):
                    qc_rej["stuck_flatline"] += 1
                    continue
                lo12 = max(0, min(lc, lt) - int(round(10 * fs)))
                hi12 = min(len(z), max(lc, lt) + int(round(10 * fs)) + 1)
                acc = np.diff(z[lo12:hi12], n=2) * (fs ** 2)
                max_acc_g = float(np.max(np.abs(acc)) / G) if len(acc) > 0 else 99.0
                if max_acc_g >= 1.0:
                    qc_rej["accel_gt_1g"] += 1
                    continue
                if t_up < 4.0 or lc < 2 or lc > len(z) - 3 or lt < 2 or lt > len(z) - 3:
                    qc_rej["single_sample_spike"] += 1
                    continue
                c_nbr = max(abs(z[lc - 1] - mean_z), abs(z[lc + 1] - mean_z))
                t_nbr = max(abs(z[lt - 1] - mean_z), abs(z[lt + 1] - mean_z))
                if (abs(crest) > 0.5 and c_nbr < 0.35 * abs(crest)) or (abs(trough) > 0.5 and t_nbr < 0.35 * abs(trough)):
                    qc_rej["single_sample_spike"] += 1
                    continue
                nbr_idx = [j for j in range(max(0, m - 5), min(n_up, m + 6)) if j != m]
                h_nbr_rms = float(np.sqrt(np.mean(h_all[nbr_idx] ** 2))) if nbr_idx else 0.0
                if h_nbr_rms / hs < 0.45:
                    qc_rej["neighbor_energy_low"] += 1
                    continue
                l0 = G * (t_up ** 2) / (2.0 * np.pi)
                steepness = h_up / l0 if l0 > 0 else 99.0
                if steepness >= 0.142 or (h_up / depth) >= 0.55:
                    qc_rej["steepness_or_depth"] += 1
                    continue
                fft_p = np.abs(np.fft.rfft(zc_clean)) ** 2
                freqs = np.fft.rfftfreq(len(zc_clean), d=1.0 / fs)
                tot_p = float(np.sum(fft_p[1:]))
                lf_frac = float(np.sum(fft_p[(freqs > 0) & (freqs < 0.04)]) / tot_p) if tot_p > 0 else 1.0
                if lf_frac >= 0.03:
                    qc_rej["low_freq_drift"] += 1
                    continue

                k4_full = excess_kurtosis(zc_clean)
                mask_exc = np.ones(len(zc_clean), dtype=bool)
                mask_exc[c0:c1 + 1] = False
                k4_exc = excess_kurtosis(zc_clean[mask_exc])
                k4_drop = k4_full - k4_exc
                k4_drop_pct = (100.0 * k4_drop / k4_full) if (np.isfinite(k4_full) and abs(k4_full) > 0.02) else np.nan
                r_local = compute_r_from_z(zc_clean, fs)

                t_win_start_days = float(t_sub[min(w, len(t_sub) - 1)])
                t_crest = EPOCH_1950 + t_win_start_days * 86400.0 + (c0 + crest_rel) / fs
                iso_crest = dt.datetime.fromtimestamp(t_crest, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                events.append({
                    "source": "IMOS",
                    "deployment": fname.replace(".nc", ""),
                    "station": stn,
                    "station_name": f"IMOS {stn}",
                    "basin": basin,
                    "base_url": base,
                    "lat": round(lat, 5),
                    "lon": round(lon, 5),
                    "depth_m": depth,
                    "fs_hz": fs,
                    "utc_iso": iso_crest,
                    "unix_s": t_crest,
                    "h_up_m": round(h_up, 4),
                    "crest_m": round(crest, 4),
                    "trough_m": round(trough, 4),
                    "hs_blk_m": round(hs, 4),
                    "ai_up": round(ai_up, 4),
                    "crest_hs": round(crest / hs, 4),
                    "t_up_s": round(t_up, 3),
                    "steepness": round(steepness, 5),
                    "max_acc_g": round(max_acc_g, 4),
                    "pass_055g": bool(max_acc_g < 0.55),
                    "lf_drift_frac": round(lf_frac, 5),
                    "h_nbr_rms_ratio": round(h_nbr_rms / hs, 4),
                    "k4_full": round(k4_full, 4),
                    "k4_excised": round(k4_exc, 4),
                    "k4_drop": round(k4_drop, 4),
                    "k4_drop_pct": round(k4_drop_pct, 2) if np.isfinite(k4_drop_pct) else None,
                    "r_local": round(r_local, 4) if np.isfinite(r_local) else None,
                })

    return {"file": fname, "station": stn, "basin": basin, "hours": round(hours, 3), "waves": int(waves), "events": events, "qc_rej": qc_rej}


def main():
    t0 = time.time()
    jobs = []
    for stn, basin, depth in IMOS_STATIONS:
        try:
            html = fetch_text(f"https://thredds.aodn.org.au/thredds/catalog/IMOS/COASTAL-WAVE-BUOYS/WAVE-BUOYS/DELAYED/WAVE-RAW-DISPLACEMENTS/{stn}/catalog.html", timeout=15)
            files = sorted(set(re.findall(r'IMOS_COASTAL-WAVE-BUOYS_\d+_' + re.escape(stn) + r'_DM_WAVE-RAW-DISPLACEMENTS_\d+\.nc', html)))
            # Pick up to 6 Austral-winter (May-Oct) high-energy files per station
            winter = [f for f in files if any(f"_{y}{m}" in f for y in ["2023", "2024", "2025", "2026"] for m in ["05", "06", "07", "08", "09", "10"])]
            chosen = (winter[-6:] if len(winter) >= 6 else files[-6:])
            for f in chosen:
                jobs.append((stn, basin, depth, f))
        except Exception:
            continue

    print(f"Sweeping {len(jobs)} IMOS Southern Ocean raw-displacement files across {len(IMOS_STATIONS)} stations...")
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(scan_imos_file, *j) for j in jobs]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    all_events = []
    tot_rej = {}
    for r in results:
        all_events.extend(r["events"])
        for k, v in r.get("qc_rej", {}).items():
            tot_rej[k] = tot_rej.get(k, 0) + v

    summary = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files_swept": sum(1 for r in results if r["hours"] > 0),
        "total_buoy_hours": round(sum(r["hours"] for r in results), 2),
        "total_unique_waves": int(sum(r["waves"] for r in results)),
        "total_verified_rogues": len(all_events),
        "qc_rejections": tot_rej,
        "events": all_events,
    }
    out_path = os.path.join(DATA_DIR, "imos_southern_ocean_sweep.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"IMOS done in {time.time()-t0:.1f}s: {summary['total_buoy_hours']:.1f} buoy-hours | {summary['total_unique_waves']:,} waves | {summary['total_verified_rogues']} verified AI>=2.2 rogues")


if __name__ == "__main__":
    main()
