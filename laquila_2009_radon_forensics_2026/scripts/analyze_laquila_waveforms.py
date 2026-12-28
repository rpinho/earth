#!/usr/bin/env python3
"""Track 2A (Waveform Forensics): Origin-aligned 100 Hz MN.AQU HHZ waveform similarity
for local (<= 15 km) M >= 2.2 L'Aquila foreshocks (Jan 1 - Apr 6, 2009).
Fixes all adversarial court findings:
  - Parses exact SEED record start timestamps (year, doy, h, m, s, 0.1ms) and trims every trace
    precisely to [t_origin - 1.0s, t_origin + 8.0s] (900 samples at 100 Hz)
  - Computes strictly WITHIN-PERIOD nearest-neighbor similarity (zero cross-period leakage!)
  - Uses event-level permutation (5,000 draws) for within-period NN difference p-value
"""
import datetime as dt
import json
import pathlib
import struct
import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt

ROOT = pathlib.Path(__file__).resolve().parent.parent
WF_DIR = ROOT / "data/waveforms_aqu"

def decode_mseed_steim1_with_time(raw_bytes):
    """Pure-Python Steim-1 decoder returning (start_timestamp_utc, sample_rate_hz, samples)."""
    samples = []
    t_start = None
    sr_hz = 100.0
    pos = 0
    n_bytes = len(raw_bytes)
    while pos + 48 <= n_bytes:
        hdr = raw_bytes[pos:pos+48]
        yr, doy, hh, mm, ss, frac = struct.unpack(">HHBBBxH", hdr[20:30])
        nsamp = struct.unpack(">H", hdr[30:32])[0]
        srf, srm = struct.unpack(">hh", hdr[32:36])
        if srf > 0 and srm > 0: sr_hz = float(srf * srm)
        elif srf > 0 and srm < 0: sr_hz = float(srf / (-srm))
        if t_start is None:
            t_start = dt.datetime(yr, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(
                days=doy - 1, hours=hh, minutes=mm, seconds=ss, microseconds=frac * 100
            )
        data_off = struct.unpack(">H", hdr[44:46])[0]
        blkt_off = struct.unpack(">H", hdr[46:48])[0]
        reclen, enc = 4096, 10
        if blkt_off >= 48 and blkt_off + 8 <= 256 and pos + blkt_off + 8 <= n_bytes:
            if struct.unpack(">H", raw_bytes[pos+blkt_off:pos+blkt_off+2])[0] == 1000:
                enc = raw_bytes[pos+blkt_off+4]
                reclen = 1 << raw_bytes[pos+blkt_off+6]
        rec = raw_bytes[pos:pos+reclen]
        pos += reclen
        if enc != 10 or nsamp == 0 or data_off >= len(rec):
            continue
        rec_samps = []
        x0 = last_val = 0
        foff = data_off
        while foff + 64 <= len(rec) and len(rec_samps) < nsamp:
            frame = rec[foff:foff+64]
            foff += 64
            ctrl = struct.unpack(">I", frame[0:4])[0]
            for w in range(1, 16):
                nib = (ctrl >> (30 - 2 * w)) & 0x3
                word = frame[w*4:(w+1)*4]
                if foff - 64 == data_off and w in (1, 2):
                    if w == 1: x0 = struct.unpack(">i", word)[0]
                    continue
                if nib == 0: continue
                elif nib == 1: diffs = struct.unpack(">4b", word)
                elif nib == 2: diffs = struct.unpack(">2h", word)
                elif nib == 3: diffs = struct.unpack(">i", word)
                for d in diffs:
                    last_val = x0 if not rec_samps else last_val + d
                    rec_samps.append(last_val)
                    if len(rec_samps) >= nsamp: break
                if len(rec_samps) >= nsamp: break
        samples.extend(rec_samps[:nsamp])
    return t_start, sr_hz, np.asarray(samples, dtype=float)

df = pd.read_csv(ROOT / "data/ingv_laquila_2008_2009.txt", sep="|")
df = df[df["EventType"] == "earthquake"].copy()
df["Time"] = pd.to_datetime(df["Time"], format="mixed", utc=True)
t_main = pd.Timestamp("2009-04-06T01:32:40.400000Z")
t_jan = pd.Timestamp("2009-01-01T00:00:00Z")
t_mar30 = pd.Timestamp("2009-03-30T13:38:38.960000Z")

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

df["dist_ms"] = haversine_km(df["Latitude"].values, df["Longitude"].values, 42.342, 13.380)
fore = df[(df["Time"] >= t_jan) & (df["Time"] < t_main) & (df["dist_ms"] <= 15.0) & (df["Magnitude"] >= 2.2)].sort_values("Time").reset_index(drop=True)

b_filt, a_filt = butter(4, [2.0 / 50.0, 10.0 / 50.0], btype="band")
waveforms, meta_rows = [], []

for _, r in fore.iterrows():
    eid = int(r["#EventID"])
    dest = WF_DIR / f"aqu_{eid}.mseed"
    if not dest.exists() or dest.stat().st_size < 512:
        continue
    t_s, sr, sig = decode_mseed_steim1_with_time(dest.read_bytes())
    if t_s is None or len(sig) < 900:
        continue
    # Trim strictly to [t_origin - 1.0s, t_origin + 8.0s] (900 samples)
    t_orig = r["Time"].to_pydatetime()
    offset_s = (t_orig - dt.timedelta(seconds=1.0) - t_s).total_seconds()
    i0 = int(round(offset_s * sr))
    i1 = i0 + 900
    if i0 < 0 or i1 > len(sig):
        continue
    seg9 = sig[i0:i1] - np.mean(sig[i0:i1])
    sig_f = filtfilt(b_filt, a_filt, seg9)
    # 5-second window centered on peak arrival ([-1.5s, +3.5s]) within the origin-aligned 9s trace
    pk = int(np.argmax(np.abs(sig_f)))
    lo = max(0, min(pk - 150, 900 - 500))
    seg = sig_f[lo:lo+500]
    norm = np.linalg.norm(seg)
    if norm == 0:
        continue
    waveforms.append(seg / norm)
    meta_rows.append({
        "event_id": eid, "time": r["Time"].isoformat(), "mag": float(r["Magnitude"]),
        "depth_km": float(r["Depth/Km"]), "dist_ms_km": round(float(r["dist_ms"]), 2),
        "post_mar30": bool(r["Time"] >= t_mar30),
    })

N = len(waveforms)
W = np.array(waveforms)
cc_mat = np.zeros((N, N))
for i in range(N):
    cc_mat[i, i] = 1.0
    for j in range(i + 1, N):
        corr = np.correlate(W[i], W[j], mode="full")
        c = float(np.max(np.abs(corr[399:600])))
        cc_mat[i, j] = cc_mat[j, i] = c

post_mask = np.array([m["post_mar30"] for m in meta_rows])
early_idx = np.where(~post_mask)[0]
late_idx = np.where(post_mask)[0]

def within_stats(idxs):
    sub_cc = cc_mat[np.ix_(idxs, idxs)]
    tri = sub_cc[np.triu_indices(len(idxs), k=1)]
    nn = np.max(sub_cc - np.eye(len(idxs)), axis=1)
    return {
        "n_events": int(len(idxs)), "n_pairs": int(len(tri)),
        "median_cc": round(float(np.median(tri)), 4),
        "n_pairs_cc_ge_080": int(np.sum(tri >= 0.80)),
        "frac_cc_ge_080": round(float(np.mean(tri >= 0.80)), 4),
        "max_cc": round(float(np.max(tri)), 4),
        "within_nn_cc_median": round(float(np.median(nn)), 4),
    }

es = within_stats(early_idx)
ls = within_stats(late_idx)

# Event-level permutation test (5,000 draws) on difference in within-period median NN CC
obs_diff = ls["within_nn_cc_median"] - es["within_nn_cc_median"]
rng = np.random.default_rng(42)
n_e = len(early_idx)
ge = 0
for _ in range(5000):
    perm = rng.permutation(N)
    p_e, p_l = perm[:n_e], perm[n_e:]
    nn_e = np.max(cc_mat[np.ix_(p_e, p_e)] - np.eye(len(p_e)), axis=1)
    nn_l = np.max(cc_mat[np.ix_(p_l, p_l)] - np.eye(len(p_l)), axis=1)
    if (np.median(nn_l) - np.median(nn_e)) >= obs_diff - 1e-12:
        ge += 1
p_nn_perm = round((ge + 1) / 5001, 5)

out = {
    "station": "MN.AQU", "channel": "HHZ", "sample_rate_hz": 100,
    "bandpass_hz": [2.0, 10.0], "window_origin_aligned_s": [-1.0, 8.0],
    "n_candidates_requested": int(len(fore)), "n_waveforms_decoded_aligned": N,
    "early_jan1_mar30": es, "late_mar30_apr6": ls,
    "within_nn_diff_late_minus_early": round(obs_diff, 4),
    "within_nn_event_perm_p_1sided": p_nn_perm,
    "events": meta_rows,
}
print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=2))
(ROOT / "results/laquila_aqu_waveforms.json").write_text(json.dumps(out, indent=2))
