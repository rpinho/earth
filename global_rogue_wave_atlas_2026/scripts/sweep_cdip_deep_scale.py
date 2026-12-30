#!/usr/bin/env python3
"""
Step 2C: Scaled Global CDIP Raw-Waveform Rogue Wave Atlas Sweeper.
Sweeps up to 150 ocean CDIP deployments across all 9 ocean basins using
non-overlapping 12-hour storm blocks (sliced into strictly non-overlapping
30-minute UTC clock-aligned windows, H_s >= 2.0 m, zero-upcrossing AI_up >= 2.20)
with strict 10-point physical QC and Tayfun-Fedele 1-wave excess kurtosis shift.
"""
import concurrent.futures
import datetime as dt
import json
import os
import subprocess
import time
import numpy as np

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(OUT_DIR, "data")
INV_PATH = os.path.join(DATA_DIR, "cdip_inventory.json")
G = 9.80665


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


def excess_kurtosis(x):
    xc = x - np.mean(x)
    v = np.mean(xc * xc)
    if v <= 1e-12:
        return np.nan
    return float(np.mean(xc ** 4) / (v * v) - 3.0)


def select_ocean_deployments(deployments, max_deployments=150):
    ocean = []
    for d in deployments:
        nl = d["name"].lower()
        if any(k in nl for k in ["mi buoy", "isle royale", "lake ", "erie", "superior", "huron", "ontario"]):
            continue
        ocean.append(d)

    # Prioritize 1 deployment per station across all basins, then add 2nd deployment for non-CA & deep stations
    by_stn = {}
    for d in ocean:
        by_stn.setdefault(d["station"], []).append(d)
    for stn in by_stn:
        by_stn[stn].sort(key=lambda x: x["deployment"], reverse=True)

    primary = [deps[0] for deps in by_stn.values()]
    secondary = [deps[1] for deps in by_stn.values() if len(deps) > 1]
    primary.sort(key=lambda x: (x["basin"] == "California", -x["depth_m"]))
    secondary.sort(key=lambda x: (x["basin"] == "California", -x["depth_m"]))
    panel = primary + secondary
    return panel[:max_deployments]


def scan_deployment(dep, max_blocks=14):
    label = dep["deployment"]
    base = dep["base_url"]
    n_wt = dep["n_wt"]
    n_xc = dep["n_xc"]
    depth = dep["depth_m"]

    qc_rej = {
        "flag_or_nan": 0,
        "saturation_20m": 0,
        "stuck_flatline": 0,
        "accel_gt_1g": 0,
        "single_sample_spike": 0,
        "neighbor_energy_low": 0,
        "steepness_or_depth": 0,
        "low_freq_drift": 0,
        "hs_mismatch_20pct": 0,
    }

    w_slice = f"[0:1:{n_wt - 1}]"
    try:
        wtxt = fetch_text(
            f"{base}.ascii?waveTime{w_slice},waveHs{w_slice},waveFlagPrimary{w_slice}",
            timeout=45,
        )
        xmeta = fetch_text(f"{base}.ascii?xyzStartTime,xyzSampleRate,xyzFilterDelay", timeout=20)
    except Exception as e:
        return {"deployment": label, "basin": dep["basin"], "error": str(e), "hours": 0.0, "waves": 0, "blocks": 0, "events": [], "qc_rej": qc_rej}

    wt = parse_1d(wtxt, "waveTime")
    hs_arr = parse_1d(wtxt, "waveHs")
    wf = parse_1d(wtxt, "waveFlagPrimary")
    t0_a = parse_1d(xmeta, "xyzStartTime")
    fs_a = parse_1d(xmeta, "xyzSampleRate")
    del_a = parse_1d(xmeta, "xyzFilterDelay")

    if wt is None or hs_arr is None or wf is None or t0_a is None or fs_a is None:
        return {"deployment": label, "basin": dep["basin"], "error": "meta_parse", "hours": 0.0, "waves": 0, "blocks": 0, "events": [], "qc_rej": qc_rej}

    t0 = float(t0_a[0])
    fs = float(fs_a[0])
    delay = float(del_a[0]) if del_a is not None else 0.0
    if not (0.5 <= fs <= 5.0):
        return {"deployment": label, "basin": dep["basin"], "error": f"bad_fs_{fs}", "hours": 0.0, "waves": 0, "blocks": 0, "events": [], "qc_rej": qc_rej}

    # Require >= 36h of spectral history before t_min_xyz so Azevedo [-36h, 0h] is available!
    t_spec_min = float(wt[0]) + 36 * 3600
    t_spec_max = float(wt[-1]) - 6 * 3600
    t_min_xyz = max(t0 - delay + 3600, t_spec_min)
    t_max_xyz = min(t0 + n_xc / fs - delay - 3600, t_spec_max)
    if t_max_xyz <= t_min_xyz:
        return {"deployment": label, "basin": dep["basin"], "hours": 0.0, "waves": 0, "blocks": 0, "events": [], "qc_rej": qc_rej}

    good = (
        (wf == 1)
        & np.isfinite(hs_arr)
        & (hs_arr >= 2.0)
        & (hs_arr < 25.0)
        & (wt >= t_min_xyz)
        & (wt <= t_max_xyz)
    )
    idx_good = np.where(good)[0]
    if len(idx_good) == 0:
        return {"deployment": label, "basin": dep["basin"], "hours": 0.0, "waves": 0, "blocks": 0, "events": [], "qc_rej": qc_rej}

    # Select up to max_blocks non-overlapping 12-hour storm blocks (spaced >= 12.5 h)
    order = idx_good[np.argsort(hs_arr[idx_good])[::-1]]
    peaks = []
    for idx in order:
        if all(abs(wt[idx] - wt[p]) >= 12.5 * 3600 for p in peaks):
            peaks.append(int(idx))
        if len(peaks) >= max_blocks:
            break

    hours = 0.0
    waves = 0
    blocks_ok = 0
    events = []
    seen_utc_blocks = set()
    win_n = int(round(1800 * fs))

    for p_idx in peaks:
        t_pk = float(wt[p_idx])
        t_center_aligned = round(t_pk / 1800.0) * 1800.0
        t_start_blk = t_center_aligned - 21600.0  # -6 hours
        t_end_blk = t_center_aligned + 21600.0    # +6 hours = 12-hour contiguous block!
        i0 = max(0, int(round((t_start_blk - t0 + delay) * fs)))
        i1 = min(n_xc - 1, int(round((t_end_blk - t0 + delay) * fs)))
        if i1 - i0 < win_n:
            continue

        try:
            stxt = fetch_text(
                f"{base}.ascii?xyzZDisplacement[{i0}:1:{i1}],xyzFlagPrimary[{i0}:1:{i1}]",
                timeout=65,
            )
        except Exception:
            continue

        z = parse_1d(stxt, "xyzZDisplacement")
        fl = parse_1d(stxt, "xyzFlagPrimary")
        if z is None or fl is None or len(z) != len(fl) or len(z) < win_n:
            continue

        valid = ((fl == 1) | (fl == 2)) & np.isfinite(z) & (np.abs(z) < 20.45)

        # Strictly non-overlapping 30-min UTC clock-aligned windows (24 per 12-hr block)
        for k_win in range(24):
            t_w0 = t_start_blk + k_win * 1800.0
            if t_w0 in seen_utc_blocks:
                continue
            s0 = int(round((t_w0 - t0 + delay) * fs)) - i0
            s1 = s0 + win_n
            if s0 < 0 or s1 > len(z):
                continue

            seg_z = z[s0:s1]
            seg_v = valid[s0:s1]
            if np.mean(seg_v) < 0.98:
                continue

            mean_z = float(np.mean(seg_z[seg_v]))
            zc = seg_z - mean_z
            hs = float(4.0 * np.std(zc[seg_v]))
            if hs < 2.0:
                continue

            t_mid = t_w0 + 900.0
            near_j = int(np.argmin(np.abs(wt - t_mid)))
            if abs(wt[near_j] - t_mid) > 1800 or wf[near_j] != 1:
                continue
            hs_rep = float(hs_arr[near_j])
            if not np.isfinite(hs_rep) or hs_rep < 1.6:
                continue

            seen_utc_blocks.add(t_w0)
            hours += len(seg_z) / fs / 3600.0
            blocks_ok += 1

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

                if abs(hs - hs_rep) / hs_rep > 0.20:
                    qc_rej["hs_mismatch_20pct"] += 1
                    continue

                lc = s0 + c0 + crest_rel
                lt = s0 + c0 + trough_rel
                pad = int(round(65 * fs))
                lo65 = max(0, min(lc, lt) - pad)
                hi65 = min(len(z), max(lc, lt) + pad + 1)

                if not np.all(valid[lo65:hi65]):
                    if np.any(np.abs(z[lo65:hi65]) >= 20.45):
                        qc_rej["saturation_20m"] += 1
                    else:
                        qc_rej["flag_or_nan"] += 1
                    continue

                local_z65 = z[lo65:hi65]
                dz65 = np.abs(np.diff(local_z65))
                if np.any(np.convolve((dz65 < 1e-6).astype(int), np.ones(4, dtype=int), mode="valid") >= 4):
                    qc_rej["stuck_flatline"] += 1
                    continue

                lo12 = max(0, min(lc, lt) - 12)
                hi12 = min(len(z), max(lc, lt) + 13)
                acc = np.diff(z[lo12:hi12], n=2) * (fs ** 2)
                max_acc_g = float(np.max(np.abs(acc)) / G) if len(acc) > 0 else 99.0
                if max_acc_g >= 1.0:
                    qc_rej["accel_gt_1g"] += 1
                    continue

                if (c1 - c0) < int(round(4.0 * fs)) or lc < 2 or lc > len(z) - 3 or lt < 2 or lt > len(z) - 3:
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

                # Tayfun-Fedele 1-wave excess kurtosis shift
                k4_full = excess_kurtosis(zc_clean)
                mask_exc = np.ones(len(zc_clean), dtype=bool)
                mask_exc[c0:c1 + 1] = False
                k4_exc = excess_kurtosis(zc_clean[mask_exc])
                k4_drop = k4_full - k4_exc
                k4_drop_pct = (100.0 * k4_drop / k4_full) if (np.isfinite(k4_full) and abs(k4_full) > 0.02) else np.nan

                cs0 = max(0, lc - win_n // 2)
                cs1 = min(len(z), lc + win_n // 2)
                hs_cen = float(4.0 * np.std(z[cs0:cs1] - np.mean(z[cs0:cs1]))) if (cs1 - cs0) >= int(0.9 * win_n) else np.nan
                ai_cen = float(h_up / hs_cen) if (np.isfinite(hs_cen) and hs_cen > 0) else np.nan

                t_crest = t0 + (i0 + lc) / fs - delay
                iso_crest = dt.datetime.fromtimestamp(t_crest, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                events.append({
                    "source": "CDIP",
                    "deployment": label,
                    "station": dep["station"],
                    "station_name": dep["name"],
                    "basin": dep["basin"],
                    "base_url": base,
                    "lat": dep["lat"],
                    "lon": dep["lon"],
                    "depth_m": depth,
                    "fs_hz": fs,
                    "utc_iso": iso_crest,
                    "unix_s": t_crest,
                    "block_start_unix_s": t_w0,
                    "h_up_m": round(h_up, 4),
                    "crest_m": round(crest, 4),
                    "trough_m": round(trough, 4),
                    "hs_blk_m": round(hs, 4),
                    "hs_cen_m": round(hs_cen, 4) if np.isfinite(hs_cen) else None,
                    "hs_cdip_m": round(hs_rep, 4),
                    "ai_up": round(ai_up, 4),
                    "ai_cen": round(ai_cen, 4) if np.isfinite(ai_cen) else None,
                    "ai_cdip": round(h_up / hs_rep, 4),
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
                    "crest_idx_global": int(i0 + lc),
                })

    return {
        "deployment": label,
        "station": dep["station"],
        "basin": dep["basin"],
        "hours": round(hours, 3),
        "waves": int(waves),
        "blocks": int(blocks_ok),
        "events": events,
        "qc_rej": qc_rej,
    }


def main():
    t_start = time.time()
    inv = json.load(open(INV_PATH))
    panel = select_ocean_deployments(inv["deployments"], max_deployments=150)
    print(f"Sweeping {len(panel)} ocean CDIP deployments (12-hr non-overlapping blocks, AI_up >= 2.20, Hs >= 2.0 m)...", flush=True)

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(scan_deployment, d, 14) for d in panel]
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            r = fut.result()
            results.append(r)
            if i % 20 == 0 or i == len(panel):
                tot_h = sum(x["hours"] for x in results)
                tot_w = sum(x["waves"] for x in results)
                tot_e = sum(len(x["events"]) for x in results)
                print(f"  [{i}/{len(panel)}] {tot_h:.1f} buoy-hours | {tot_w:,} unique waves | {tot_e} verified AI>=2.2 rogues ({time.time()-t_start:.1f}s)", flush=True)

    all_events = []
    tot_rej = {}
    by_basin = {}
    for r in results:
        all_events.extend(r["events"])
        b = r.get("basin", "Unknown")
        bb = by_basin.setdefault(b, {"deployments": 0, "hours": 0.0, "waves": 0, "rogues": 0})
        if r["hours"] > 0:
            bb["deployments"] += 1
        bb["hours"] = round(bb["hours"] + r["hours"], 2)
        bb["waves"] += r["waves"]
        bb["rogues"] += len(r["events"])
        for k, v in r.get("qc_rej", {}).items():
            tot_rej[k] = tot_rej.get(k, 0) + v

    all_events.sort(key=lambda e: (-e["ai_up"], -e["h_up_m"]))
    summary = {
        "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "protocol": {
            "window": "non-overlapping 30-min UTC clock-aligned",
            "criterion": "zero-upcrossing AI_up = H_up / H_s >= 2.20 with H_s >= 2.0 m",
            "max_12h_blocks_per_deployment": 14,
            "qc_gates": 10,
        },
        "deployments_probed": len(panel),
        "deployments_swept": sum(1 for r in results if r["hours"] > 0),
        "total_buoy_hours": round(sum(r["hours"] for r in results), 2),
        "total_unique_waves": int(sum(r["waves"] for r in results)),
        "total_verified_rogues": len(all_events),
        "qc_rejections": tot_rej,
        "by_basin": by_basin,
        "events": all_events,
    }
    out_path = os.path.join(DATA_DIR, "cdip_global_sweep_deep.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)

    print("\n=== SCALED CDIP GLOBAL SWEEP COMPLETE ===", flush=True)
    print(f"Deployments swept: {summary['deployments_swept']} / {summary['deployments_probed']}")
    print(f"Total unique buoy-hours: {summary['total_buoy_hours']:.2f}")
    print(f"Total unique zero-upcrossing waves: {summary['total_unique_waves']:,}")
    print(f"Total verified AI_up >= 2.20 rogues: {summary['total_verified_rogues']}")
    print(f"QC rejections: {tot_rej}")
    for b, st in sorted(by_basin.items(), key=lambda x: -x[1]["hours"]):
        print(f"  {b:24s}: {st['deployments']:2d} deps | {st['hours']:8.1f} h | {st['waves']:10,d} waves | {st['rogues']:3d} rogues")


if __name__ == "__main__":
    main()
