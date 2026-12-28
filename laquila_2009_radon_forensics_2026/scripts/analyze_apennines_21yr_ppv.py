#!/usr/bin/env python3
"""Track 2B: 21-Year Central Apennines Retrospective Signature & Base-Rate Audit (2005-2026).
Fixes all adversarial court findings:
  - Filters strictly to EventType == 'earthquake' (excludes quarry blasts / explosions)
  - Removes future-dependent (t_hit - 3600s) checkpoint completely; uses strictly fixed daily
    checkpoints [t0, t0+1d, ..., t0+7d] evaluated prior to any target mainshock
  - Uses exact fixed pre-trigger baseline [t0 - 90d, t0) (no shrinking window)
  - Stores independent qualifying diagnostics per rule (Rule 1, Rule 2, Rule 3)
  - Computes recall in consistent units (distinct independent targets hit / total independent targets)
  - Reports leave-L'Aquila-out (out-of-sample) PPV, pre-M4-only swarm sensitivity, and 730-day
    aftershock exclusion sensitivity.
"""
import json
import pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
df_raw = pd.read_csv(ROOT / "data/ingv_apennines_2005_2026.txt", sep="|")
df = df_raw[df_raw["EventType"] == "earthquake"].copy()
df["Time"] = pd.to_datetime(df["Time"], format="mixed", utc=True)
df["mag_r"] = df["Magnitude"].round(1)
df = df.sort_values("Time").reset_index(drop=True)

EPOCH = pd.Timestamp("1970-01-01T00:00:00Z")
DAY_S = 86400.0

def maxc_mc(mags):
    x = np.round(np.asarray(mags, dtype=float), 1)
    vals, cnts = np.unique(x, return_counts=True)
    return float(vals[np.argmax(cnts)])

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

def b_discrete(mags, mc, dm=0.1):
    x = mags[mags >= round(mc, 1) - 1e-9]
    n = len(x)
    if n < 10:
        return None
    m_bar = float(np.mean(x))
    denom = m_bar - mc + dm
    if denom <= dm:
        return None
    p = dm / denom
    return float(-np.log10(1.0 - p) / dm)

cal_05_08 = df[df["Time"] < pd.Timestamp("2009-01-01T00:00:00Z")]
mc_05_08 = round(maxc_mc(cal_05_08["mag_r"]) + 0.2, 1)
era_mc = {}
for y0, y1 in [(2005, 2009), (2009, 2013), (2013, 2017), (2017, 2022), (2022, 2027)]:
    sub = df[(df["Time"] >= f"{y0}-01-01T00:00:00Z") & (df["Time"] < f"{y1}-01-01T00:00:00Z")]
    era_mc[f"{y0}-{y1-1}"] = {"n": int(len(sub)), "maxc_plus_02": round(maxc_mc(sub["mag_r"]) + 0.2, 1)}

big = df[df["Magnitude"] >= 5.5].copy()

def run_ppv(mc_cut, target_mag=5.9, horizon_days=30, radius_km=25.0,
            aftershock_excl_days=365, aftershock_excl_km=50.0, pre_m4_swarm_only=False):
    sub = df[df["mag_r"] >= round(mc_cut, 1) - 1e-9].copy().reset_index(drop=True)
    times_s = (sub["Time"] - EPOCH).dt.total_seconds().values
    lats = sub["Latitude"].values
    lons = sub["Longitude"].values
    mags = sub["mag_r"].values
    raw_mags = sub["Magnitude"].values
    locs = sub["EventLocationName"].values

    t_start = (pd.Timestamp("2005-04-01T00:00:00Z") - EPOCH).total_seconds()
    t_end = (pd.Timestamp("2026-11-01T00:00:00Z") - EPOCH).total_seconds()

    m55 = df[df["Magnitude"] >= 5.5]
    m55_t = (m55["Time"] - EPOCH).dt.total_seconds().values
    m55_lat = m55["Latitude"].values
    m55_lon = m55["Longitude"].values

    # Build independent target mainshocks first so hit attribution & recall share exact units
    m_tgt = df[df["Magnitude"] >= target_mag].copy()
    mt_t_all = (m_tgt["Time"] - EPOCH).dt.total_seconds().values
    mt_lat_all = m_tgt["Latitude"].values
    mt_lon_all = m_tgt["Longitude"].values
    mt_mag_all = m_tgt["Magnitude"].values
    mt_name_all = m_tgt["EventLocationName"].values
    mt_id_all = m_tgt["#EventID"].values

    indep_targets = []
    for i in range(len(mt_t_all)):
        if mt_t_all[i] < t_start or mt_t_all[i] > t_end:
            continue
        prior = (m55_t >= mt_t_all[i] - aftershock_excl_days * DAY_S) & (m55_t < mt_t_all[i])
        if np.any(prior):
            if np.any(haversine_km(mt_lat_all[i], mt_lon_all[i], m55_lat[prior], m55_lon[prior]) <= aftershock_excl_km):
                continue
        indep_targets.append({
            "event_id": int(mt_id_all[i]),
            "time": pd.Timestamp(mt_t_all[i], unit="s", tz="UTC").isoformat(),
            "t_s": float(mt_t_all[i]),
            "mag": float(mt_mag_all[i]), "name": str(mt_name_all[i]),
            "lat": float(mt_lat_all[i]), "lon": float(mt_lon_all[i]),
        })

    m4_idx = np.where((times_s >= t_start) & (times_s <= t_end) & (mags >= 4.0 - 1e-9) & (raw_mags < target_mag))[0]
    anchors = []
    for idx in m4_idx:
        t0 = times_s[idx]
        lat0, lon0 = lats[idx], lons[idx]
        prior_m55 = (m55_t >= t0 - aftershock_excl_days * DAY_S) & (m55_t < t0)
        if np.any(prior_m55):
            if np.any(haversine_km(lat0, lon0, m55_lat[prior_m55], m55_lon[prior_m55]) <= aftershock_excl_km):
                continue
        anchors.append((idx, t0, lat0, lon0, float(raw_mags[idx]), str(locs[idx])))

    rule_hits_raw = {
        "rule1_any_m4_non_aftershock": [],
        "rule2_m4_plus_90d_swarm": [],
        "rule3_laquila_full_signature": [],
    }
    swarm_min = 30 if mc_cut <= 1.55 else (15 if mc_cut <= 2.05 else 8)

    for idx, t0, lat0, lon0, mag0, loc0 in anchors:
        # Strictly fixed causal daily checkpoints [t0, t0+1d, ..., t0+7d] (ZERO future-dependent checkpoints!)
        checkpoints = [t0 + d * DAY_S for d in range(8)]
        diag_r1 = diag_r2 = diag_r3 = None

        for tc in checkpoints:
            # Stop evaluating checkpoints if an independent target mainshock has already occurred at <= tc
            already_happened = any(
                (tg["t_s"] > t0) and (tg["t_s"] <= tc) and (haversine_km(lat0, lon0, tg["lat"], tg["lon"]) <= 35.0)
                for tg in indep_targets
            )
            if already_happened:
                break

            # Fixed pre-trigger baseline [t0 - 90d, t0) and post-trigger window [t0, tc]
            i_lo = np.searchsorted(times_s, t0 - 90 * DAY_S, side="left")
            i_hi = np.searchsorted(times_s, tc, side="right")
            sl_lat = lats[i_lo:i_hi]
            sl_lon = lons[i_lo:i_hi]
            sl_t = times_s[i_lo:i_hi]
            sl_m = mags[i_lo:i_hi]
            d_km = haversine_km(lat0, lon0, sl_lat, sl_lon)
            loc_m = d_km <= radius_km

            m_loc = sl_m[loc_m]
            t_loc = sl_t[loc_m]
            d_loc = d_km[loc_m]

            pre_m = (t_loc >= t0 - 90 * DAY_S) & (t_loc < t0)
            post_m = (t_loc >= t0) & (t_loc <= tc)
            n_pre90 = int(np.sum(pre_m))
            n_post = int(np.sum(post_m))
            n_90d_total = n_pre90 + n_post
            n_swarm_eval = n_pre90 if pre_m4_swarm_only else n_90d_total

            med_d_post = float(np.median(d_loc[post_m])) if n_post >= 3 else 99.0
            b_pre = b_discrete(m_loc[pre_m], mc_cut)
            b_post = b_discrete(m_loc[post_m], mc_cut)

            # Check earliest independent target hit strictly in (tc, tc + horizon_days] within 35 km
            hit_tg = None
            for tg in indep_targets:
                if tc < tg["t_s"] <= tc + horizon_days * DAY_S:
                    dk_t = float(haversine_km(lat0, lon0, tg["lat"], tg["lon"]))
                    if dk_t <= 35.0:
                        hit_tg = (tg, dk_t)
                        break

            diag = {
                "time": pd.Timestamp(t0, unit="s", tz="UTC").isoformat(),
                "checkpoint": pd.Timestamp(tc, unit="s", tz="UTC").isoformat(),
                "location": loc0,
                "lat": round(float(lat0), 3), "lon": round(float(lon0), 3),
                "mag": mag0, "n_pre90": n_pre90, "n_90d_total": n_90d_total, "n_post": n_post,
                "med_dist_post_km": round(med_d_post, 2),
                "b_pre": round(b_pre, 3) if b_pre else None,
                "b_post": round(b_post, 3) if b_post else None,
                "hit": hit_tg is not None,
                "hit_target_id": hit_tg[0]["event_id"] if hit_tg else None,
                "hit_info": f"{hit_tg[0]['name']} (M{hit_tg[0]['mag']}, {hit_tg[1]:.1f} km)" if hit_tg else None,
                "t_s": float(tc),
            }
            if diag_r1 is None:
                diag_r1 = diag
            if diag_r2 is None and n_swarm_eval >= swarm_min:
                diag_r2 = diag
            if diag_r3 is None and (n_swarm_eval >= swarm_min and med_d_post <= 5.0 and
                                    b_pre is not None and b_post is not None and b_post < b_pre and b_post < 0.90):
                diag_r3 = diag
                break

        if diag_r1 is not None:
            rule_hits_raw["rule1_any_m4_non_aftershock"].append(diag_r1)
        if diag_r2 is not None:
            rule_hits_raw["rule2_m4_plus_90d_swarm"].append(diag_r2)
        if diag_r3 is not None:
            rule_hits_raw["rule3_laquila_full_signature"].append(diag_r3)

    def merge_episodes(recs):
        eps = []
        for r in recs:
            merged = False
            for ep in eps:
                dt_d = abs(r["t_s"] - ep["last_t_s"]) / DAY_S
                dk = haversine_km(r["lat"], r["lon"], ep["lat"], ep["lon"])
                if dt_d <= 30.0 and dk <= 35.0:
                    ep["last_t_s"] = max(ep["last_t_s"], r["t_s"])
                    ep["n_triggers"] += 1
                    ep["max_mag"] = max(ep["max_mag"], r["mag"])
                    if r["hit"]:
                        ep["hit"] = True
                        ep["hit_target_id"] = r["hit_target_id"]
                        ep["hit_info"] = r["hit_info"]
                    merged = True
                    break
            if not merged:
                ep = dict(r)
                ep["last_t_s"] = r["t_s"]
                ep["n_triggers"] = 1
                ep["max_mag"] = r["mag"]
                eps.append(ep)
        for ep in eps:
            ep.pop("t_s", None)
            ep.pop("last_t_s", None)
        return eps

    out = {
        "mc": mc_cut, "swarm_min": swarm_min, "target_mag": target_mag,
        "horizon_days": horizon_days, "aftershock_excl_days": aftershock_excl_days,
        "pre_m4_swarm_only": pre_m4_swarm_only,
        "independent_target_mainshocks": [{k: v for k, v in t.items() if k != "t_s"} for t in indep_targets],
        "rules": {},
    }
    for rn, recs in rule_hits_raw.items():
        eps = merge_episodes(recs)
        hits = sum(1 for e in eps if e["hit"])
        fa = sum(1 for e in eps if not e["hit"])
        tot = len(eps)
        hit_target_ids = {e["hit_target_id"] for e in eps if e["hit_target_id"] is not None}
        # Leave-L'Aquila-out (excluding EventID 1895389)
        eps_no_laq = [e for e in eps if e.get("hit_target_id") != 1895389]
        hits_no_laq = sum(1 for e in eps_no_laq if e["hit"])
        out["rules"][rn] = {
            "total_episodes": tot, "hits": hits, "false_alarms": fa,
            "ppv": round(hits / tot, 4) if tot else 0.0,
            "far": round(fa / tot, 4) if tot else 0.0,
            "distinct_targets_hit": len(hit_target_ids),
            "recall_indep_targets": round(len(hit_target_ids) / len(indep_targets), 4) if indep_targets else 0.0,
            "leave_laquila_out_hits": hits_no_laq,
            "leave_laquila_out_episodes": len(eps_no_laq),
            "episodes": eps,
        }
    return out

results = {
    "catalog_summary": {
        "raw_total_events": int(len(df_raw)),
        "earthquake_only_events": int(len(df)),
        "non_earthquakes_excluded": int(len(df_raw) - len(df)),
        "time_start": df["Time"].min().isoformat(),
        "time_end": df["Time"].max().isoformat(),
        "scan_window": ["2005-04-01T00:00:00Z", "2026-11-01T00:00:00Z"],
        "mc_2005_2008_maxc_plus_02": mc_05_08,
        "era_mc": era_mc,
    },
    "primary_mc15_target59": run_ppv(mc_cut=mc_05_08, target_mag=5.9),
    "sensitivity_mc18_target59": run_ppv(mc_cut=1.8, target_mag=5.9),
    "sensitivity_mc20_target59": run_ppv(mc_cut=2.0, target_mag=5.9),
    "sensitivity_mc25_target59": run_ppv(mc_cut=2.5, target_mag=5.9),
    "sensitivity_mc15_pre_m4_swarm_only": run_ppv(mc_cut=mc_05_08, target_mag=5.9, pre_m4_swarm_only=True),
    "sensitivity_mc15_excl_730d": run_ppv(mc_cut=mc_05_08, target_mag=5.9, aftershock_excl_days=730),
}

print(f"Earthquake-only events: {len(df)} (excluded {len(df_raw)-len(df)} non-earthquakes), mc_05_08={mc_05_08}")
for key in ["primary_mc15_target59", "sensitivity_mc18_target59", "sensitivity_mc20_target59", "sensitivity_mc15_pre_m4_swarm_only", "sensitivity_mc15_excl_730d"]:
    r = results[key]
    print(f"\n=== {key} ===")
    for rn, rv in r["rules"].items():
        print(f"  {rn}: eps={rv['total_episodes']}, hits={rv['hits']}, FA={rv['false_alarms']}, PPV={rv['ppv']*100:.1f}%, FAR={rv['far']*100:.1f}%, Recall={rv['recall_indep_targets']*100:.1f}%, LLO={rv['leave_laquila_out_hits']}/{rv['leave_laquila_out_episodes']}")

(ROOT / "results/apennines_21yr_ppv.json").write_text(json.dumps(results, indent=2))
