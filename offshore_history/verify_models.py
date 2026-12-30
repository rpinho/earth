#!/usr/bin/env python3
"""Second implementation of the model fits, intervals and permutation nulls.

Needs pandas and scikit-learn. Shares no code with analyze.py and uses other
random draws, so intervals and p-values are compared within a tolerance:
0.0025 on Brier interval ends and 0.06 on p-values. Forecast scores must agree
to 0.00002, permutation null means to 0.0006 and the share of targets near a
shuffled discovery to 0.01. The four cohort and outcome
combinations are independent and run in four processes.
"""
import concurrent.futures
import json
import os
import pathlib
import warnings

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import haversine_distances
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
here = pathlib.Path(__file__).resolve().parent
R = json.loads((here / "results.json").read_text())
d = pd.read_csv(here / "data" / "wellbore_exploration_all.csv",
                encoding="utf-8-sig", low_memory=False)
for c in ("wlbEntryDate", "wlbCompletionDate"):
    d[c] = pd.to_datetime(d[c], format="%d.%m.%Y")
d = d[d.wlbCompletionDate.ge(d.wlbEntryDate)].reset_index(drop=True)
hit = d.wlbDiscoveryWellbore.eq("YES")
d["all_discoveries"] = hit.astype(int)
d["oil_bearing"] = (hit & d.wlbContent.fillna("").str.match(
    r"^OIL(/GAS)?(/CONDENSATE)?$")).astype(int)
km = 6371 * haversine_distances(np.radians(d[["wlbNsDecDeg", "wlbEwDecDeg"]]))
lag = np.subtract.outer(d.wlbEntryDate.values, d.wlbCompletionDate.values)
old = lag > np.timedelta64(365, "D")
near10 = (km <= 10) & old
d["dens"] = np.log1p(near10.sum(1))
d["near"] = (near10 & hit.values[None]).any(1).astype(int)
d["logkm"] = np.log1p(np.minimum(
    np.where(old & hit.values[None], km, np.inf).min(1), 500))
d["nor"] = d.wlbMainArea.eq("NORWEGIAN SEA").astype(int)
d["bar"] = d.wlbMainArea.eq("BARENTS SEA").astype(int)
d["ld"] = np.log(d.wlbWaterDepth.where(d.wlbWaterDepth > 0))
d["cy"] = d.wlbCompletionDate.dt.year
d["cell"] = (np.floor(d.wlbNsDecDeg / 0.5).astype(int).astype(str) + "_"
             + np.floor(d.wlbEwDecDeg).astype(int).astype(str))
wild = d[d.wlbPurposePlanned.eq("WILDCAT")
         & d.wlbDiskosWellboreType.str.strip().eq("initial")
         & d.cy.le(2025)]
sets = {"development_2013_2022":
        wild[wild.wlbEntryDate.dt.year.ge(2013) & wild.cy.le(2022)],
        "holdout_2023_2025": wild[wild.cy.ge(2023)]}
rng = np.random.default_rng(7)
worst = {"score": 0.0, "interval": 0.0, "null_mean": 0.0, "share": 0.0,
         "p": 0.0}


def note(kind, a, b, limit, what):
    worst[kind] = max(worst[kind], abs(a - b))
    if abs(a - b) > limit:
        raise SystemExit(f"MISMATCH {what}: {a} vs {b}")


def past(i, frozen):
    h = wild[old[i, wild.index]]
    return h[h.cy.le(2022)] if frozen else h


def boot(v, blocks):
    g = pd.DataFrame({"v": v, "b": blocks}).groupby("b").v.agg(["sum", "size"])
    j = rng.integers(len(g), size=(20000, len(g)))
    return np.quantile(g["sum"].values[j].sum(1) / g["size"].values[j].sum(1),
                       [.025, .975])


def check(block, e0, e1, T, what):
    note("score", e0.mean(), block["brier_baseline"], 2e-5, what)
    note("score", e1.mean(), block["brier_model"], 2e-5, what)
    for kind, b in (("year", T.cy), ("cell", T.cell)):
        for x, z in zip(boot(e0 - e1, b.values),
                        block["improvement"][f"ci95_{kind}_block"]):
            note("interval", x, z, 0.0025, f"{what} {kind}")


C = ["nor", "bar", "ld", "dens"]


def run(job):
    period, y = job
    T = sets[period]
    O = R[period]["outcomes"][y]
    for frozen in ([False, True] if "holdout" in period else [False]):
        F = {k: [] for k in ("base", "group", "l0", "l1", "l2")}
        for i, t in T.iterrows():
            h = past(i, frozen)
            F["base"].append(h[y].mean())
            F["group"].append(h.loc[h.near == t.near, y].mean())
            x = T.loc[[i]].copy()
            if x.ld.isna().any():
                x["ld"] = h.loc[h.wlbMainArea == t.wlbMainArea, "ld"].median()
            for k, f in (("l0", C), ("l1", C + ["near"]),
                         ("l2", C + ["logkm"])):
                m = make_pipeline(StandardScaler(), LogisticRegression(
                    C=1.0, tol=1e-9, max_iter=1000)).fit(h[f], h[y])
                F[k].append(m.predict_proba(x[f])[0, 1])
        E = {k: (np.array(v) - T[y].values) ** 2 for k, v in F.items()}
        m = O["model_controls_frozen_at_2022" if frozen
              else "model_controls"]
        check(O["primary_rates_frozen_at_2022" if frozen else "primary"],
              E["base"], E["group"], T, f"{period} {y} primary")
        check(m["logit_controls_vs_unconditional"],
              E["base"], E["l0"], T, f"{period} {y} l0")
        check(m["logit_controls_plus_near_vs_logit_controls"],
              E["l0"], E["l1"], T, f"{period} {y} l1")
        check(m["logit_controls_plus_log_distance_vs_logit_controls"],
              E["l0"], E["l2"], T, f"{period} {y} l2")
    # Within-sea permutations, label shuffles by sorting random keys: once with
    # every wellbore as a source, once with initial wildcats only.
    usable = d.wlbCompletionDate < T.wlbEntryDate.max() - pd.Timedelta(days=365)
    rows = wild.index.get_indexer(T.index)
    H = old[np.ix_(T.index, wild.index)]
    Y = wild[y].values
    for key, use in (
            ("within_sea", np.flatnonzero(usable)),
            ("within_sea_initial_wildcats_only",
             np.flatnonzero(usable & d.index.isin(wild.index)))):
        W = near10[np.ix_(wild.index, use)]
        L, sea = hit.values[use], d.wlbMainArea.values[use]

        def gain(lab):
            n = (W & lab[None]).any(1)
            f = np.array([Y[h & (n == n[r])].mean() for h, r in zip(H, rows)])
            b = H @ Y / H.sum(1)
            return (((b - Y[rows]) ** 2 - (f - Y[rows]) ** 2).mean(),
                    n[rows].mean())

        (obs, share), null = gain(L), []
        for _ in range(1000):
            s = np.zeros(len(L), bool)
            for a in np.unique(sea):
                j = np.flatnonzero(sea == a)
                s[j[np.argsort(rng.random(len(j)))[:L[j].sum()]]] = True
            null.append(gain(s))
        null, nshare = np.array(null).T
        p = (1 + np.sum(null >= obs)) / 1001
        ref = O["permutation_null"][key]
        what = f"{period} {y} {key}"
        note("score", obs, ref["observed_improvement"], 2e-5, what)
        note("score", share, ref["observed_share_of_targets_near"], 2e-5, what)
        note("null_mean", null.mean(), ref["null_mean"], 6e-4, what)
        note("share", nshare.mean(), ref["null_mean_share_of_targets_near"],
             0.01, what)
        note("p", p, ref["p_one_sided"], 0.06, what)
    return worst


if __name__ == "__main__":
    jobs = [(p, y) for p in sets for y in ("all_discoveries", "oil_bearing")]
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        parts = list(pool.map(run, jobs))
    gaps = {k: round(float(max(w[k] for w in parts)), 6) for k in worst}
    print("all model fits, intervals and permutation nulls agree; "
          "largest gaps:", gaps)
