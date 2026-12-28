#!/usr/bin/env python3
"""Check results.json against a second implementation, and test analyze.py for data leakage.

Part 1 reads the raw files in data/ with its own code (nothing imported from analyze.py or fetch_data.py) and
rebuilds the yields, weather features, MAEs, differences, influence results and sensitivity results.
Part 2 checks the main intervals against the exact bootstrap distribution, and the single-feature p values
against new shuffles with another seed. The p values of the ridge model and of the best of five are not rebuilt.
Part 3 runs the forecast code of analyze.py on spoiled data. For each walk-forward year, the yield of that year and
all data of later years are replaced. The April to May weather of the forecast year stays, because it is a model input.

Run it after analyze.py. It exits with an error if any check fails.
"""
import gzip
import itertools
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
RES = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
YEARS = list(range(2016, 2026))
REGIONS = ["N Norrland", "S Norrland", "Svealand", "Götaland"]
SINGLE = {"frost_days": 0, "may_min_temp": 1, "spring_gdd": 2, "spring_precip": 3}
COLUMNS = {**{m: [c] for m, c in SINGLE.items()}, "ridge_all": [0, 1, 2, 3], "autumn_placebo": [4]}
TARGETS = {"density_berries_per_m2": 0, "production_1000_tonnes": 1}
SCHEMES = ("walk_forward", "loyo")
PENALTIES = [1000.0, 100.0, 10.0, 1.0, 0.1]  # strongest first, so that ties keep the stronger one
N_SHUFFLES = 4000
DONE = Counter()


def check(ok, group, what):
    if not ok:
        raise SystemExit(f"FAILED {group}: {what}")
    DONE[group] += 1


def close(a, b, group, what, tol=1e-9):
    check(abs(a - b) <= tol * max(1.0, abs(b)), group, f"{what}: rebuilt {a}, results.json {b}")


# Part 1: rebuild from the raw files

def read_yields():
    schema = json.loads((ROOT / "data/slu_schema.json").read_text(encoding="utf-8"))
    label = {v["code"]: dict(zip(v["values"], v["valueTexts"])) for v in schema["variables"]}
    out = {}
    for row in json.loads((ROOT / "data/slu_bilberry_lingonberry.json").read_text(encoding="utf-8-sig"))["data"]:
        year, region, species = (label[c][k] for c, k in zip(("År", "Landsdel", "Art"), row["key"]))
        if species == "Blåbär":
            out[int(year), region] = [float(v) for v in row["values"]]
    return out


def read_station(name):
    """{(year, month): [daily values]} from one gzipped SMHI file, enforcing strict May 31 UTC cutoff."""
    out = {}
    with gzip.open(ROOT / "data" / name, "rt", encoding="utf-8-sig") as f:
        for line in f:
            cell = line.split(";")
            if len(cell) > 4 and cell[2][:4].isdigit() and cell[2][4:5] == "-" and int(cell[2][:4]) in YEARS:
                y, m = int(cell[2][:4]), int(cell[2][5:7])
                if m == 5 and cell[1][:10] >= f"{y}-06-01":
                    continue
                out.setdefault((y, m), []).append(float(cell[3]))
    return out


def weather_table(files, stations):
    """(year, region, feature); the last feature is the October to November mean temperature."""
    parts = {}
    for name, info in files.items():
        if name not in stations:
            continue
        for y in YEARS:
            april, may = stations[name][y, 4], stations[name][y, 5]
            if info["parameter"] == "19":
                new = {0: sum(v < 0 for v in may), 1: min(may)}
            elif info["parameter"] == "2":
                late = stations[name][y, 10] + stations[name][y, 11]
                new = {2: sum(v - 5 for v in april + may if v > 5), 4: sum(late) / len(late)}
            else:
                new = {3: sum(april + may)}
            for f, v in new.items():
                parts.setdefault((y, info["region"], f), []).append(v)
    return np.array([[[sum(parts[y, r, f]) / len(parts[y, r, f]) for f in range(5)] for r in REGIONS] for y in YEARS])


def forecast(y, w, train, test, penalty):
    """Least squares, with the ridge penalty written as extra rows of data."""
    med = np.array([np.median(y[train, r]) for r in range(4)])
    centre = w[train].mean(axis=0)
    dev = w[train] - centre
    spread = np.sqrt(np.mean(np.square(dev), axis=(0, 1)))
    spread[spread == 0] = 1
    k = w.shape[2]
    rows = np.vstack([(dev / spread).reshape(-1, k), math.sqrt(penalty) * np.eye(k)])
    goal = np.concatenate([(y[train] / med - 1).ravel(), np.zeros(k)])
    slope = np.linalg.lstsq(rows, goal, rcond=None)[0]
    return np.clip(med + med * ((w[test] - centre) / spread @ slope), 0, None)


def model_forecast(y, w, train, test):
    if w.shape[2] == 1:
        return forecast(y, w, train, test, 0.0)
    loss = []
    for p in PENALTIES:
        loss.append(sum(np.abs(forecast(y, w, [i for i in train if i != v], v, p) - y[v]).sum() for v in train))
    return forecast(y, w, train, test, PENALTIES[int(np.argmin(loss))])


def splits(use, scheme):
    if scheme == "walk_forward":
        return [(use[:n], use[n]) for n in range(4, len(use))]
    return [([i for i in use if i != t], t) for t in use]


def yearly_errors(y, w, use, scheme):
    """{model: (year, region) absolute errors}"""
    parts = splits(use, scheme)
    out = {"trailing_median": [np.abs(np.median(y[a], axis=0) - y[t]) for a, t in parts],
           "trailing_mean": [np.abs(np.mean(y[a], axis=0) - y[t]) for a, t in parts],
           "persistence": [np.abs(y[t - 1] - y[t]) if t else np.full(4, np.nan) for _, t in parts]}
    for m, cols in COLUMNS.items():
        out[m] = [np.abs(model_forecast(y, w[..., cols], a, t) - y[t]) for a, t in parts]
    return {m: np.array(e) for m, e in out.items()}


def rebuild():
    files = {n: i for n, i in RES["data"]["files"].items() if "station_id" in i}
    stations = {n: read_station(n) for n in files}
    weather = weather_table(files, stations)
    anchors = weather_table(files, {n: s for n, s in stations.items() if files[n]["anchor"]})
    table = read_yields()
    everything, late = list(range(10)), [i for i, v in enumerate(YEARS) if v >= 2018]
    for i, v in enumerate(YEARS):
        for j, r in enumerate(REGIONS):
            for a, b in zip(weather[i, j], RES["weather"][str(v)][r].values()):
                check(abs(a - b) <= 0.00051, "weather features", (v, r))
    yields, errors = {}, {}
    for t, c in TARGETS.items():
        for (v, r), values in table.items():
            check(values[c] == RES["observed"][t][str(v)][r], "yields", (t, v, r))
        y = yields[t] = np.array([[table[v, r][c] for r in REGIONS] for v in YEARS])
        sens = RES["sensitivity"][t]
        jobs = [("loyo_2018_to_2025", weather, late, "loyo")] + [("anchor_stations_" + s, anchors, everything, s) for s in SCHEMES]
        for name, w, use, s in jobs:
            err = yearly_errors(y, w, use, s)
            for m, row in sens[name].items():
                gap = np.nanmean(err[m] - err["trailing_median"])
                close(gap, row["mae_diff"], "sensitivity differences", (t, name, m))
        for s in SCHEMES:
            res = RES["results"][t][s]
            err = errors[t, s] = yearly_errors(y, weather, everything, s)
            scored = [YEARS[b] for _, b in splits(everything, s)]
            for m, row in res["models"].items():
                close(np.nanmean(err[m]), row["mae"], "main MAEs", (t, s, m))
                if m != "trailing_median":
                    gap = np.nanmean(err[m] - err["trailing_median"])
                    close(gap, row["vs_trailing_median"]["mae_diff"], "main differences", (t, s, m))
            for m, row in res["influence_drop_scored_year"].items():
                for v, value in row.items():
                    keep = [n for n, u in enumerate(scored) if u != int(v)]
                    close((err[m] - err["trailing_median"])[keep].mean(), value, "one scored year left out", (t, s, m, v))
            for v, block in RES["influence_remove_year_and_refit"][t][s].items():
                use = [i for i in everything if YEARS[i] != int(v)]
                part = yearly_errors(y, weather, use, s)
                same = [scored.index(YEARS[b]) for _, b in splits(use, s)]
                for m, row in block.items():
                    check(row["n_years"] == len(same), "one year removed and refitted", (t, s, v, m))
                    close((part[m] - part["trailing_median"]).mean(), row["mae_diff"], "one year removed and refitted", (t, s, v, m))
                    close((err[m] - err["trailing_median"])[same].mean(), row["mae_diff_full_data_same_years"],
                          "one year removed and refitted", (t, s, v, m, "same years"))
    return yields, weather, errors


# Part 2: intervals and p values

def exact_bootstrap(values):
    """Every possible resample of whole years, with its probability."""
    n = len(values)
    picks = np.array(list(itertools.combinations_with_replacement(range(n), n)))
    counts = np.stack([(picks == i).sum(axis=1) for i in range(n)], axis=1)
    fact = np.array([math.factorial(i) for i in range(n + 1)], dtype=float)
    return counts @ values / n, fact[n] / fact[counts].prod(axis=1) / n ** n


def check_intervals(errors):
    """About 2.5% of the exact distribution must lie beyond each limit. 0.0125 is 3.6 standard errors of 2,000 draws."""
    for (t, s), err in errors.items():
        for m, row in RES["results"][t][s]["models"].items():
            if m == "trailing_median":
                continue
            d = (err[m] - err["trailing_median"]).mean(axis=1)
            mean, prob = exact_bootstrap(d[np.isfinite(d)])
            lo, hi = row["vs_trailing_median"]["ci95"]
            eps = 1e-9 * max(1.0, abs(lo), abs(hi))
            for below, upto in ((prob[mean < lo - eps].sum(), prob[mean <= lo + eps].sum()),
                                (prob[mean > hi + eps].sum(), prob[mean >= hi - eps].sum())):
                check(below <= 0.0375 and upto >= 0.0125, "main interval limits", (t, s, m, below, upto))


def check_p_values(yields, weather, errors):
    rng = np.random.default_rng(987654321)
    for shared, name in ((False, "separate_by_region"), (True, "shared_across_regions")):
        order = np.argsort(rng.random((N_SHUFFLES, 10, 1 if shared else 4)), axis=1)
        order = np.broadcast_to(order, (N_SHUFFLES, 10, 4))
        for (t, s), err in errors.items():
            y, bar = yields[t], err["trailing_median"].mean()
            for m, c in SINGLE.items():
                w = np.take_along_axis(np.broadcast_to(weather[None, ..., c], order.shape), order, axis=1)
                total = np.zeros(N_SHUFFLES)
                parts = splits(list(range(10)), s)
                for a, b in parts:
                    med = np.median(y[a], axis=0)
                    dev = w[:, a] - w[:, a].mean(axis=1, keepdims=True)
                    slope = (dev * (y[a] / med - 1)).sum(axis=(1, 2)) / (dev ** 2).sum(axis=(1, 2))
                    guess = med * (1 + slope[:, None] * (w[:, b] - w[:, a].mean(axis=1)))
                    total += np.abs(np.maximum(guess, 0) - y[b]).mean(axis=1)
                p = np.mean(total / len(parts) - bar <= err[m].mean() - bar + 1e-12)
                old = RES["results"][t][s]["placebo_permuted_weather"][name][m]["p_one_sided"]
                q = (p * N_SHUFFLES + old * 1000) / (N_SHUFFLES + 1000)
                room = 4 * math.sqrt(q * (1 - q) * (1 / N_SHUFFLES + 1 / 1000)) + 0.002
                check(abs(p - old) <= room, "single-feature p values", (t, s, name, m, p, old))


# Part 3: leakage test of the code in analyze.py

def check_leakage(yields, weather):
    import analyze
    rng = np.random.default_rng(1)
    fs = analyze.folds(list(range(10)), "walk_forward")
    for t, y in yields.items():
        for m, cols in analyze.MODELS.items():
            w = np.ascontiguousarray(weather[..., cols])  # same memory layout as the copies, so equality can be exact
            clean = analyze.run_model(y, w[None], fs)[0][0]
            for n, (_, te) in enumerate(fs):
                for fill in ("missing", "random"):
                    y2, w2 = y.copy(), w.copy()
                    y2[te:] = np.nan if fill == "missing" else rng.uniform(0, 1000, y2[te:].shape)
                    w2[te + 1:] = np.nan if fill == "missing" else rng.uniform(-500, 500, w2[te + 1:].shape)
                    spoiled = analyze.run_model(y2, w2[None], fs[n:n + 1])[0][0, 0]
                    check(np.array_equal(clean[n], spoiled), "leakage", (t, m, YEARS[te], fill))
                w3 = w.copy()
                w3[te] += rng.uniform(1, 50, w3[te].shape)  # the test must notice a change in a real input
                moved = analyze.run_model(y, w3[None], fs[n:n + 1])[0][0, 0]
                check(not np.array_equal(clean[n], moved), "leakage test reacts to a real input", (t, m, YEARS[te]))


if __name__ == "__main__":
    Y, W, E = rebuild()
    check_intervals(E)
    check_p_values(Y, W, E)
    check_leakage(Y, W)
    for group, n in DONE.items():
        print(f"ok  {n:4d}  {group}")
    print("all checks passed")
