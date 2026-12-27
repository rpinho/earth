#!/usr/bin/env python3
"""
High-Throughput 2024-2026 Deep-Water CDIP Unreported Rogue Wave Hunter.
Scans deep-water (depth >= 100 m) Pacific, Alaska, Hawaii, and Atlantic CDIP buoys
across 2024, 2025, and 2026 (archive + live Dec 2026 realtime deployments) via OPeNDAP.

Targets:
  1. Giant unreported rogue waves: H_max >= 16 m (especially >= 18 m) with AI >= 2.0
  2. Extreme Ucluelet-class abnormality outliers: AI >= 2.35 (especially >= 2.50-3.0+) with H_s >= 4.0 m

Strict forensic anti-glitch QC gates:
  - water_depth >= 100.0 m
  - waveFlagPrimary == 1, xyzFlagPrimary in {1, 2}
  - |z| < 20.45 m, no flatline freezes, smooth multi-sample crest/trough
  - |a_z| = |d2z/dt2| < 1.0g
  - Miche steepness H / lambda_0 < 0.142, H / depth < 0.50
  - Spectral low-frequency drift (< 0.04 Hz) < 3.0%
  - Local H_s within 20% of CDIP spectral waveHs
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
RAW_DIR = os.path.join(OUT_DIR, "raw_sources", "cdip_unreported_2024_2026")
os.makedirs(RAW_DIR, exist_ok=True)
G = 9.80665
T_2024_START = int(dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc).timestamp())


def fetch_text(url, timeout=45):
    return subprocess.check_output(
        ["curl", "-g", "-sSL", "--max-time", str(timeout), url],
        stderr=subprocess.DEVNULL,
    ).decode("utf-8", errors="ignore")


def parse_opendap_1d(ascii_text, var_name):
    sep = ascii_text.find("---------------------------------------------")
    body = ascii_text[sep:] if sep != -1 else ascii_text
    lines = body.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith(var_name + "["):
            if i + 1 < len(lines):
                vals = [float(x.strip()) for x in lines[i + 1].split(",") if x.strip()]
                return np.array(vals, dtype=np.float64)
        elif s.startswith(var_name + ","):
            parts = s.split(",", 1)
            if len(parts) == 2 and parts[1].strip():
                vals = [float(x.strip()) for x in parts[1].split(",") if x.strip()]
                return np.array(vals, dtype=np.float64)
    return None


def parse_opendap_str(ascii_text, var_name):
    sep = ascii_text.find("---------------------------------------------")
    body = ascii_text[sep:] if sep != -1 else ascii_text
    for line in body.splitlines():
        if line.strip().startswith(var_name + ","):
            return line.split(",", 1)[1].strip().strip('"')
    return ""


def discover_targets():
    """Discover all 2024-2026 deep-water deployments across high-energy CDIP stations."""
    stns = [
        "166p1", "139p1", "179p1", "029p1", "094p1", "168p1", "106p1", "188p1",
        "244p1", "147p1", "154p1", "203p1", "249p1", "254p1", "187p1", "225p1",
        "143p1", "209p1", "158p1", "233p1", "198p1", "191p1", "215p1", "163p1",
        "262p1", "266p1", "270p1", "271p1", "045p1", "071p1", "132p1", "165p1",
    ]
    targets = []

    def probe_station(s):
        found = []
        # 1. Realtime (covers late 2025 / 2026 including Dec 2026!)
        rt_b = f"https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/realtime/{s}_rt.nc"
        xy_b = f"https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/realtime/{s}_xy.nc"
        try:
            dds_w = fetch_text(rt_b + ".dds", timeout=12)
            dds_x = fetch_text(xy_b + ".dds", timeout=12)
            if "waveTime" in dds_w and "xyzZDisplacement" in dds_x:
                m_wt = re.search(r"waveTime\s*=\s*(\d+)", dds_w)
                m_xc = re.search(r"xyzCount\s*=\s*(\d+)", dds_x)
                if m_wt and m_xc:
                    n_wt = int(m_wt.group(1))
                    n_xc = int(m_xc.group(1))
                    meta = fetch_text(
                        f"{rt_b}.ascii?waveTime[{max(0,n_wt-1)}:1:{n_wt-1}],metaWaterDepth,metaStationName",
                        timeout=15,
                    )
                    d_arr = parse_opendap_1d(meta, "metaWaterDepth")
                    t_arr = parse_opendap_1d(meta, "waveTime")
                    name = parse_opendap_str(meta, "metaStationName")
                    depth = float(d_arr[0]) if d_arr is not None else -1.0
                    t_end = float(t_arr[0]) if t_arr is not None else 0.0
                    if depth >= 100.0 and t_end >= T_2024_START:
                        found.append((f"{s}_rt", rt_b, xy_b, n_wt, n_xc, depth, name, True))
        except Exception:
            pass

        # 2. Latest 3 archive deployments
        try:
            html = fetch_text(f"https://thredds.cdip.ucsd.edu/thredds/catalog/cdip/archive/{s}/catalog.html", timeout=12)
            deps = sorted(set(re.findall(rf"{s}_d\d+\.nc", html)))
            for dep in deps[-3:]:
                base = f"https://thredds.cdip.ucsd.edu/thredds/dodsC/cdip/archive/{s}/{dep}"
                try:
                    dds = fetch_text(base + ".dds", timeout=12)
                    if "waveTime" not in dds or "xyzZDisplacement" not in dds:
                        continue
                    m_wt = re.search(r"waveTime\s*=\s*(\d+)", dds)
                    m_xc = re.search(r"xyzCount\s*=\s*(\d+)", dds)
                    if not m_wt or not m_xc:
                        continue
                    n_wt = int(m_wt.group(1))
                    n_xc = int(m_xc.group(1))
                    meta = fetch_text(
                        f"{base}.ascii?waveTime[{max(0,n_wt-1)}:1:{n_wt-1}],metaWaterDepth,metaStationName",
                        timeout=15,
                    )
                    d_arr = parse_opendap_1d(meta, "metaWaterDepth")
                    t_arr = parse_opendap_1d(meta, "waveTime")
                    name = parse_opendap_str(meta, "metaStationName")
                    depth = float(d_arr[0]) if d_arr is not None else -1.0
                    t_end = float(t_arr[0]) if t_arr is not None else 0.0
                    if depth >= 100.0 and t_end >= T_2024_START:
                        found.append((dep.replace(".nc", ""), base, base, n_wt, n_xc, depth, name, False))
                except Exception:
                    continue
        except Exception:
            pass
        return found

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for res in ex.map(probe_station, stns):
            targets.extend(res)
    return targets


def scan_target(target, max_blocks=22):
    label, rt_b, xy_b, n_wt, n_xc, depth, stn_name, is_rt = target
    # For realtime, fetch last 6000 waveTime records (~125 days) or all if smaller
    w_start = max(0, n_wt - 8000) if is_rt else 0
    w_slice = f"[{w_start}:1:{n_wt - 1}]"
    try:
        wtxt = fetch_text(
            f"{rt_b}.ascii?waveTime{w_slice},waveHs{w_slice},waveFlagPrimary{w_slice},metaDeployLatitude,metaDeployLongitude",
            timeout=45,
        )
        xmeta = fetch_text(f"{xy_b}.ascii?xyzStartTime,xyzSampleRate,xyzFilterDelay", timeout=25)
    except Exception as e:
        return {"label": label, "error": str(e), "hours_scanned": 0.0, "waves_scanned": 0, "candidates": []}

    wt = parse_opendap_1d(wtxt, "waveTime")
    hs_arr = parse_opendap_1d(wtxt, "waveHs")
    wf = parse_opendap_1d(wtxt, "waveFlagPrimary")
    t0_arr = parse_opendap_1d(xmeta, "xyzStartTime")
    fs_arr = parse_opendap_1d(xmeta, "xyzSampleRate")
    delay_arr = parse_opendap_1d(xmeta, "xyzFilterDelay")
    lat_arr = parse_opendap_1d(wtxt, "metaDeployLatitude")
    lon_arr = parse_opendap_1d(wtxt, "metaDeployLongitude")

    if wt is None or hs_arr is None or wf is None or t0_arr is None or fs_arr is None:
        return {"label": label, "error": "parse_meta", "hours_scanned": 0.0, "waves_scanned": 0, "candidates": []}

    t0 = float(t0_arr[0])
    fs = float(fs_arr[0])
    delay = float(delay_arr[0]) if delay_arr is not None else 0.0
    lat = float(lat_arr[0]) if lat_arr is not None else np.nan
    lon = float(lon_arr[0]) if lon_arr is not None else np.nan

    t_min_xyz = max(T_2024_START, t0 - delay + 1800)
    t_max_xyz = t0 + n_xc / fs - delay - 1800
    good = (
        (wf == 1)
        & np.isfinite(hs_arr)
        & (hs_arr >= 4.0)
        & (hs_arr < 25.0)
        & (wt >= t_min_xyz)
        & (wt <= t_max_xyz)
    )
    idx_good = np.where(good)[0]
    if len(idx_good) == 0:
        return {"label": label, "station_name": stn_name, "hours_scanned": 0.0, "waves_scanned": 0, "candidates": []}

    # Pick up to max_blocks non-overlapping 4-hour blocks (top storm windows spaced >= 4.5 h)
    order = idx_good[np.argsort(hs_arr[idx_good])[::-1]]
    peaks = []
    for idx in order:
        if all(abs(wt[idx] - wt[p]) >= 4.5 * 3600 for p in peaks):
            peaks.append(int(idx))
        if len(peaks) >= max_blocks:
            break

    candidates = []
    hours_scanned = 0.0
    waves_scanned = 0

    for p_idx in peaks:
        t_pk = float(wt[p_idx])
        center_i = int(round((t_pk - t0 + delay) * fs))
        half_w = int(round(7200 * fs))  # +/- 2 hours = 4-hour block!
        i0 = max(0, center_i - half_w)
        i1 = min(n_xc - 1, center_i + half_w)
        if i1 - i0 < 2300:
            continue

        slice_url = f"{xy_b}.ascii?xyzZDisplacement[{i0}:1:{i1}],xyzFlagPrimary[{i0}:1:{i1}]"
        try:
            stxt = fetch_text(slice_url, timeout=60)
        except Exception:
            continue

        z = parse_opendap_1d(stxt, "xyzZDisplacement")
        fl = parse_opendap_1d(stxt, "xyzFlagPrimary")
        if z is None or fl is None or len(z) != len(fl) or len(z) < 2300:
            continue

        valid = ((fl == 1) | (fl == 2)) & np.isfinite(z) & (np.abs(z) < 20.45)
        if np.mean(valid) < 0.94:
            continue

        hours_scanned += len(z) / fs / 3600.0
        win = int(round(1800 * fs))   # 30-min sea-state window
        step = int(round(900 * fs))   # 15-min hop
        seen_c = []

        for s0 in range(0, max(1, len(z) - win + 1), step):
            s1 = min(len(z), s0 + win)
            seg_z = z[s0:s1]
            seg_v = valid[s0:s1]
            if np.mean(seg_v) < 0.96:
                continue
            mean_z = float(np.mean(seg_z[seg_v]))
            zc = seg_z - mean_z
            hs = float(4.0 * np.std(zc[seg_v]))
            if hs < 4.0:
                continue

            # Nearest CDIP reported waveHs to this 30-min window center
            t_seg = t0 + (i0 + (s0 + s1) * 0.5) / fs - delay
            near_j = int(np.argmin(np.abs(wt - t_seg)))
            if abs(wt[near_j] - t_seg) > 3600 or wf[near_j] != 1:
                continue
            hs_rep = float(hs_arr[near_j])
            if not np.isfinite(hs_rep) or hs_rep < 3.5:
                continue
            if abs(hs - hs_rep) / hs_rep > 0.20:
                continue

            zc_clean = np.where(seg_v, zc, 0.0)
            up = np.where((zc_clean[:-1] <= 0.0) & (zc_clean[1:] > 0.0))[0]
            dn = np.where((zc_clean[:-1] >= 0.0) & (zc_clean[1:] < 0.0))[0]
            waves_scanned += max(0, len(up) - 1)

            for mode, crossings in [("zero_upcrossing", up), ("zero_downcrossing", dn)]:
                for k in range(len(crossings) - 1):
                    c0 = int(crossings[k])
                    c1 = int(crossings[k + 1])
                    if c1 - c0 < 4:
                        continue
                    wz = zc[c0:c1 + 1]
                    crest = float(np.max(wz))
                    trough = float(np.min(wz))
                    h = crest - trough
                    ai = h / hs
                    cr = crest / hs

                    # Trigger: giant rogue OR extreme Ucluelet-class AI outlier
                    if not ((h >= 16.0 and ai >= 2.0) or (ai >= 2.35 and hs >= 4.0) or (cr >= 1.40 and hs >= 4.0)):
                        continue
                    if (h / depth) >= 0.50:
                        continue

                    lc = s0 + c0 + int(np.argmax(wz))
                    lt = s0 + c0 + int(np.argmin(wz))
                    lo = max(0, min(lc, lt) - 16)
                    hi = min(len(z), max(lc, lt) + 17)
                    if not np.all(valid[lo:hi]):
                        continue

                    local_z = z[lo:hi]
                    local_dz = np.diff(local_z)
                    if np.any(np.convolve((np.abs(local_dz) < 1e-6).astype(int), np.ones(4, dtype=int), mode="valid") >= 4):
                        continue

                    acc = np.diff(local_z, n=2) * (fs ** 2)
                    max_acc_g = float(np.max(np.abs(acc)) / G) if len(acc) > 0 else 99.0
                    if max_acc_g >= 1.0:
                        continue

                    if lc < 3 or lc > len(z) - 4:
                        continue
                    c_val = z[lc] - mean_z
                    prev1, next1 = z[lc - 1] - mean_z, z[lc + 1] - mean_z
                    prev2, next2 = z[lc - 2] - mean_z, z[lc + 2] - mean_z
                    if (c_val - prev1) > 0.75 * c_val and (c_val - next1) > 0.75 * c_val:
                        continue
                    if not (c_val > prev1 > prev2 or c_val > next1 > next2):
                        continue

                    T = (c1 - c0) / fs
                    if T < 4.5 or T > 22.0:
                        continue
                    lam0 = G * (T ** 2) / (2.0 * np.pi)
                    steepness = h / lam0
                    if steepness >= 0.142:
                        continue

                    # Spectral low-frequency drift check (< 0.04 Hz < 3.0%!) on +/- 90s window
                    slo = max(0, lc - int(90 * fs))
                    shi = min(len(z), lc + int(90 * fs))
                    zw = z[slo:shi] - np.mean(z[slo:shi])
                    fft_p = np.abs(np.fft.rfft(zw)) ** 2
                    freqs = np.fft.rfftfreq(len(zw), d=1.0 / fs)
                    low_f_frac = float(np.sum(fft_p[freqs < 0.04]) / max(1e-9, np.sum(fft_p)))
                    if low_f_frac >= 0.03:
                        continue

                    g_idx = i0 + lc
                    if any(abs(g_idx - p) < int(30 * fs) for p in seen_c):
                        continue
                    seen_c.append(g_idx)

                    ts_unix = t0 + g_idx / fs - delay
                    ts_utc = dt.datetime.fromtimestamp(ts_unix, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

                    receipt_path = os.path.join(RAW_DIR, f"{label}_{ts_utc.replace(':','')}_H{h:.1f}m_AI{ai:.2f}.json")
                    with open(receipt_path, "w") as rf:
                        json.dump({
                            "source_url": slice_url,
                            "label": label,
                            "station_name": stn_name,
                            "lat": lat, "lon": lon, "depth_m": depth,
                            "timestamp_utc": ts_utc,
                            "mode": mode,
                            "H_max_m": round(h, 3), "H_s_m": round(hs, 3), "H_s_cdip_m": round(hs_rep, 3),
                            "AI": round(ai, 3), "crest_m": round(crest, 3), "trough_m": round(trough, 3),
                            "crest_ratio": round(cr, 3), "period_s": round(T, 2),
                            "steepness_H_over_L0": round(steepness, 4),
                            "max_vert_accel_g": round(max_acc_g, 3),
                            "low_freq_lt_004hz_frac": round(low_f_frac, 4),
                            "fs_hz": fs, "t0_unix": t0, "filter_delay_s": delay,
                            "slice_start_index": i0 + slo,
                            "crest_index_in_slice": lc - slo,
                            "z_m": [round(float(v), 4) for v in z[slo:shi]],
                            "flags": [int(v) for v in fl[slo:shi]],
                        }, rf)

                    candidates.append({
                        "label": label,
                        "station_name": stn_name,
                        "lat": round(lat, 4),
                        "lon": round(lon, 4),
                        "water_depth_m": round(depth, 1),
                        "timestamp_utc": ts_utc,
                        "mode": mode,
                        "H_max_m": round(h, 3),
                        "H_s_m": round(hs, 3),
                        "H_s_cdip_m": round(hs_rep, 3),
                        "AI": round(ai, 3),
                        "crest_m": round(crest, 3),
                        "trough_m": round(trough, 3),
                        "crest_ratio": round(cr, 3),
                        "period_s": round(T, 2),
                        "steepness_H_over_L0": round(steepness, 4),
                        "H_over_depth": round(h / depth, 4),
                        "max_vert_accel_g": round(max_acc_g, 3),
                        "low_freq_lt_004hz_frac": round(low_f_frac, 4),
                        "raw_receipt": receipt_path,
                    })

    return {
        "label": label,
        "station_name": stn_name,
        "depth_m": depth,
        "hours_scanned": round(hours_scanned, 2),
        "waves_scanned": waves_scanned,
        "candidates": candidates,
    }


def main():
    t_start = time.time()
    print("Discovering 2024-2026 deep-water (depth >= 100 m) CDIP targets...")
    targets = discover_targets()
    print(f"Found {len(targets)} qualifying 2024-2026 deep-water deployments:")
    for t in targets:
        print(f"  {t[0]:12s} | depth={t[5]:6.1f}m | {'RT' if t[7] else 'ARCH'} | {t[6]}")

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(scan_target, t, 22) for t in targets]
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            results.append(r)
            if r.get("candidates"):
                top_ai = max(r["candidates"], key=lambda x: x["AI"])
                top_h = max(r["candidates"], key=lambda x: x["H_max_m"])
                print(
                    f"  [HIT] {r['label']:12s} ({r.get('hours_scanned',0):5.1f}h, {r.get('waves_scanned',0):5d}w): "
                    f"{len(r['candidates']):2d} hits | maxAI={top_ai['AI']:.2f} (H={top_ai['H_max_m']:.2f}m, Hs={top_ai['H_s_m']:.2f}m) | "
                    f"maxH={top_h['H_max_m']:.2f}m (AI={top_h['AI']:.2f})"
                )

    all_cands = []
    tot_h = sum(r.get("hours_scanned", 0.0) for r in results)
    tot_w = sum(r.get("waves_scanned", 0) for r in results)
    for r in results:
        all_cands.extend(r.get("candidates", []))

    # Deduplicate same station + within 60s
    dedup = []
    for c in sorted(all_cands, key=lambda x: (x["AI"], x["H_max_m"]), reverse=True):
        t_c = dt.datetime.strptime(c["timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ").timestamp()
        if any(
            c["label"] == d["label"]
            and abs(t_c - dt.datetime.strptime(d["timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ").timestamp()) < 60
            for d in dedup
        ):
            continue
        dedup.append(c)

    by_ai = sorted(dedup, key=lambda x: (x["AI"], x["H_max_m"]), reverse=True)
    by_h = sorted(dedup, key=lambda x: (x["H_max_m"], x["AI"]), reverse=True)

    out_path = os.path.join(OUT_DIR, "cdip_unreported_2024_2026.json")
    with open(out_path, "w") as f:
        json.dump({
            "elapsed_s": round(time.time() - t_start, 1),
            "targets_scanned": len(results),
            "total_hours_scanned": round(tot_h, 1),
            "total_waves_scanned": tot_w,
            "total_hits": len(dedup),
            "top_by_AI": by_ai[:40],
            "top_by_Hmax": by_h[:40],
        }, f, indent=2)

    print(f"\nDONE in {time.time()-t_start:.1f}s | {len(results)} deployments | {tot_h:.1f} storm-hours | {tot_w:,} individual waves | {len(dedup)} hits")
    print("\n=== TOP 15 BY ABNORMALITY INDEX (AI = H_max / H_s, 2024-2026) ===")
    for c in by_ai[:15]:
        print(
            f"{c['label']:12s} ({c['station_name'][:22]:22s}, {c['water_depth_m']:5.0f}m) | {c['timestamp_utc']} | "
            f"AI={c['AI']:.2f} | H={c['H_max_m']:5.2f}m | Hs={c['H_s_m']:4.2f}m | cr={c['crest_m']:+5.2f}/tr={c['trough_m']:+5.2f} | "
            f"T={c['period_s']:4.1f}s | S={c['steepness_H_over_L0']:.3f} | a={c['max_vert_accel_g']:.2f}g | lf={c['low_freq_lt_004hz_frac']*100:.1f}%"
        )
    print("\n=== TOP 15 BY H_max (2024-2026) ===")
    for c in by_h[:15]:
        print(
            f"{c['label']:12s} ({c['station_name'][:22]:22s}, {c['water_depth_m']:5.0f}m) | {c['timestamp_utc']} | "
            f"H={c['H_max_m']:5.2f}m | Hs={c['H_s_m']:4.2f}m | AI={c['AI']:.2f} | cr={c['crest_m']:+5.2f}/tr={c['trough_m']:+5.2f} | "
            f"T={c['period_s']:4.1f}s | S={c['steepness_H_over_L0']:.3f} | a={c['max_vert_accel_g']:.2f}g | lf={c['low_freq_lt_004hz_frac']*100:.1f}%"
        )


if __name__ == "__main__":
    main()
