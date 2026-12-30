#!/usr/bin/env python3
"""Second implementation of the point estimates in results.json.

Shares no code with analyze.py: plain Python loops, 3D chord distances and
datetime arithmetic, standard library only. Exits with an error on any mismatch.
Logistic fits, intervals and permutation nulls are checked in verify_models.py.
"""
import csv
import datetime as dt
import json
import math
import pathlib

here = pathlib.Path(__file__).resolve().parent
R = json.loads((here / "results.json").read_text())
day = lambda s: dt.datetime.strptime(s, "%d.%m.%Y") if s.strip() else None
wells = []
with open(here / "data" / "wellbore_exploration_all.csv",
          encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        a, b = day(r["wlbEntryDate"]), day(r["wlbCompletionDate"])
        if not a or not b or b < a:
            continue
        p, q = (math.radians(float(r[k])) for k in ("wlbNsDecDeg", "wlbEwDecDeg"))
        hit = r["wlbDiscoveryWellbore"] == "YES"
        c = r["wlbContent"].strip()
        wells.append(dict(
            a=a, b=b, hit=hit, oil=hit and c.startswith("OIL") and "SHOWS" not in c,
            dry=not hit and (c == "DRY" or "SHOWS" in c), sea=r["wlbMainArea"],
            wild=r["wlbPurposePlanned"] == "WILDCAT"
            and r["wlbDiskosWellboreType"].strip() == "initial",
            v=(math.cos(p) * math.cos(q), math.cos(p) * math.sin(q), math.sin(p))))
wild = [w for w in wells if w["wild"] and w["b"].year <= 2025]
KINDS = {"disc": lambda s: s["hit"], "non": lambda s: not s["hit"],
         "dry": lambda s: s["dry"],
         "dry_wild": lambda s: s["dry"] and s["wild"], "any": lambda s: True}
for w in wild:
    w["km"] = {}
    for lag in (180, 365, 730):
        best = dict.fromkeys(KINDS, math.inf)
        for s in wells:
            if (w["a"] - s["b"]).days > lag:
                km = 2 * 6371 * math.asin(min(1, math.dist(w["v"], s["v"]) / 2))
                for k, test in KINDS.items():
                    if test(s) and km < best[k]:
                        best[k] = km
        for k in KINDS:
            w["km"][k, lag] = best[k]

checks = fallbacks = 0


def same(got, want, what):
    global checks
    checks += 1
    if abs(got - want) > 2e-6:
        raise SystemExit(f"MISMATCH {what}: {got} vs {want}")


def score(targets, out, group, lag=365, frozen=False):
    """Mean Brier of the overall and the grouped past rate."""
    global fallbacks
    e0 = e1 = 0.0
    for w in targets:
        past = [h for h in wild if (w["a"] - h["b"]).days > lag
                and not (frozen and h["b"].year > 2022)]
        mine = [h for h in past if group(h) == group(w)]
        if not mine:
            fallbacks += 1
            mine = past
        f0 = sum(h[out] for h in past) / len(past)
        f1 = sum(h[out] for h in mine) / len(mine)
        e0 += (f0 - w[out]) ** 2
        e1 += (f1 - w[out]) ** 2
    return e0 / len(targets), e1 / len(targets)


def check(block, targets, out, kind, thr, lag, what, frozen=False):
    near = lambda h: h["km"][kind, lag] <= thr
    e0, e1 = score(targets, out, near, lag, frozen)
    same(e0, block["brier_baseline"], what)
    same(e1, block["brier_model"], what)
    same(e0 - e1, block["improvement"]["estimate"], what)
    for side, want in (("near", True), ("far", False)):
        g = [w for w in targets if near(w) == want]
        same(len(g), block[side]["wells"], what)
        same(sum(w[out] for w in g), block[side]["hits"], what)
    d = lambda w: w["km"][kind, lag]
    pos = [d(w) for w in targets if w[out]]
    neg = [d(w) for w in targets if not w[out]]
    auc = sum((p < n) + 0.5 * (p == n) for p in pos for n in neg)
    want = block["auc_distance_nearer_first"]
    same(auc / len(pos) / len(neg),
         want["estimate"] if isinstance(want, dict) else want, what)


def check_calibration(block, targets, out, what, frozen=False):
    """Mean forecasts and the mean-shift split of the Brier improvement."""
    near = lambda h: h["km"]["disc", 365] <= 10
    f0, f1, shares = [], [], []
    for w in targets:
        past = [h for h in wild if (w["a"] - h["b"]).days > 365
                and not (frozen and h["b"].year > 2022)]
        mine = [h[out] for h in past if near(h) == near(w)]
        f0.append(sum(h[out] for h in past) / len(past))
        f1.append(sum(mine) / len(mine))
        shares.append(sum(map(near, past)) / len(past))
    n = len(targets)
    obs = sum(w[out] for w in targets) / n
    same(obs, block["observed_rate"], what)
    shift, left = [], []
    for key, f in (("baseline", f0), ("distance_rule", f1)):
        b, m = block[key], sum(f) / n
        err = [a - w[out] for a, w in zip(f, targets)]
        shift.append((m - obs) ** 2)
        left.append(sum((e - (m - obs)) ** 2 for e in err) / n)
        same(m, b["mean_forecast"], what)
        same(m - obs, b["forecast_minus_observed"], what)
        same(shift[-1], b["brier_mean_shift_component"], what)
        same(left[-1], b["brier_remainder"], what)
        for side, want in (("near", True), ("far", False)):
            g = [a for a, w in zip(f, targets) if near(w) == want]
            same(sum(g) / len(g), b["mean_forecast_" + side], what)
    # Adding one constant to the baseline must earn exactly the shift part.
    c = sum(f1) / n - sum(f0) / n
    gain = sum((a - w[out]) ** 2 - (a + c - w[out]) ** 2
               for a, w in zip(f0, targets)) / n
    same(gain, block["improvement"]["from_mean_shift"], what)
    same(left[0] - left[1], block["improvement"]["from_remainder"], what)
    total = shift[0] - shift[1] + left[0] - left[1]
    same(total, block["improvement"]["total"], what)
    same(gain / total,
         block["improvement"]["mean_shift_pct_of_total"] / 100, what)
    same(sum(map(near, targets)) / n, block["near_share"]["targets"], what)
    same(sum(shares) / n, block["near_share"]["past_wells_mean"], what)
    same(0.25 - shift[1] - left[1],
         block["always_50_percent"]["improvement_of_distance_rule"], what)


cohorts = {
    "development_2013_2022":
        [w for w in wild if w["a"].year >= 2013 and w["b"].year <= 2022],
    "holdout_2023_2025": [w for w in wild if 2023 <= w["b"].year <= 2025]}
for period, T in cohorts.items():
    same(len(T), R[period]["wells"], "cohort size")
    for name, out in (("all_discoveries", "hit"), ("oil_bearing", "oil")):
        O = R[period]["outcomes"][name]
        same(sum(w[out] for w in T), O["hits"], "hits")
        check(O["primary"], T, out, "disc", 10, 365, f"{period} {name}")
        check_calibration(O["calibration"], T, out, f"{period} {name} calib")
        for k, b in O["threshold_sensitivity"].items():
            check(b, T, out, "disc", float(k.split("_")[0]), 365, k)
        for k, b in O["lag_sensitivity"].items():
            check(b, T, out, "disc", 10, int(k.split("_")[0]), k)
        for k, kind in (("nearest_non_discovery_wellbore", "non"),
                        ("nearest_dry_or_shows_wellbore", "dry"),
                        ("nearest_dry_or_shows_initial_wildcat", "dry_wild"),
                        ("nearest_wellbore_of_any_result", "any")):
            check(O["placebo_distance"][k], T, out, kind, 10, 365, k)
        for frozen, key in ((False, "model_controls"),
                            (True, "model_controls_frozen_at_2022")):
            if key not in O:
                continue
            near = lambda w: w["km"]["disc", 365] <= 10
            sea = score(T, out, lambda w: w["sea"], frozen=frozen)
            both = score(T, out, lambda w: (w["sea"], near(w)), frozen=frozen)
            m = O[key]
            same(sea[0], m["sea_rate_vs_unconditional"]["brier_baseline"], key)
            same(sea[1], m["sea_rate_vs_unconditional"]["brier_model"], key)
            same(both[1], m["sea_by_distance_rate_vs_sea_rate"]["brier_model"], key)
        if "primary_rates_frozen_at_2022" in O:
            check(O["primary_rates_frozen_at_2022"], T, out, "disc", 10, 365,
                  "frozen", frozen=True)
            check_calibration(O["calibration_rates_frozen_at_2022"], T, out,
                              f"{name} frozen calib", frozen=True)
print(f"{checks} point estimates match; empty-group fallback used "
      f"{fallbacks} times")
