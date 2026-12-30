#!/usr/bin/env python3
"""Does distance to earlier discoveries improve forecasts for Norwegian wildcats?

Reads data/wellbore_exploration_all.csv and writes results.json.
Needs Python 3.9+ and NumPy.

Sign convention: "improvement" is Brier(baseline) - Brier(model).
Positive means the model has the lower (better) Brier score.

--dev-only computes the 2013-2022 results and never touches later outcomes.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import zlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
CSV_PATH = HERE / "data" / "wellbore_exploration_all.csv"

# ---- Frozen settings -------------------------------------------------------
PRIMARY_KM = 10.0
THRESHOLDS_KM = [5.0, 10.0, 12.0, 20.0, 40.0]
PRIMARY_LAG = 365
LAGS = [180, 365, 730]
DEV_YEARS = (2013, 2022)
HOLDOUT_YEARS = (2023, 2025)
N_BOOT = 2000
N_PERM = 1000
SEED = 20261227
EARTH_KM = 6371.0
OIL_CONTENT = {"OIL", "OIL/GAS", "OIL/GAS/CONDENSATE"}
DRY_CONTENT = {"DRY", "SHOWS", "OIL SHOWS", "GAS SHOWS", "OIL/GAS SHOWS"}
SEAS = ["NORTH SEA", "NORWEGIAN SEA", "BARENTS SEA"]
RIDGE = 1.0            # L2 penalty on standardized slopes, intercept free
DIST_CAP_KM = 500.0    # cap for the continuous log distance term
OUTCOMES = ["all_discoveries", "oil_bearing"]


def rng_for(name):
    return np.random.default_rng([SEED, zlib.crc32(name.encode())])


def r6(x):
    if x is None:
        return None
    x = float(x)
    return round(x, 6) if np.isfinite(x) else None


# ---- Data ------------------------------------------------------------------
def parse_day(s):
    s = s.strip()
    return dt.datetime.strptime(s, "%d.%m.%Y").toordinal() if s else None


def load():
    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        try:
            lat, lon = float(r["wlbNsDecDeg"]), float(r["wlbEwDecDeg"])
        except ValueError:
            lat = lon = float("nan")
        content = r["wlbContent"].strip()
        disc = r["wlbDiscoveryWellbore"].strip() == "YES"
        out.append(dict(
            id=int(r["wlbNpdidWellbore"]), name=r["wlbWellboreName"].strip(),
            planned=r["wlbPurposePlanned"].strip(),
            kind=r["wlbDiskosWellboreType"].strip(),
            content=content, status=r["wlbStatus"].strip(),
            sea=r["wlbMainArea"].strip(),
            depth=float(r["wlbWaterDepth"] or "nan"),
            entry=parse_day(r["wlbEntryDate"]),
            done=parse_day(r["wlbCompletionDate"]),
            lat=lat, lon=lon, disc=disc,
            oil=disc and content in OIL_CONTENT,
            dry=(not disc) and content in DRY_CONTENT))
    return out


def ok_coord(r):
    return (np.isfinite(r["lat"]) and np.isfinite(r["lon"])
            and 55 <= r["lat"] <= 82 and -5 <= r["lon"] <= 40)


def ok_dates(r):
    return (r["entry"] is not None and r["done"] is not None
            and r["done"] >= r["entry"])


def year(o):
    return dt.date.fromordinal(o).year


def is_initial_wildcat(r):
    return r["planned"] == "WILDCAT" and r["kind"] == "initial"


def composition(rs):
    """Which kinds of wellbore make up a set of distance sources."""
    wildcat = [r for r in rs if r["planned"] == "WILDCAT"]
    initial = sum(is_initial_wildcat(r) for r in rs)
    appraisal = sum(r["planned"] == "APPRAISAL" for r in rs)
    return {"total": len(rs), "initial_wildcats": initial,
            "wildcat_sidetracks_and_reentries": len(wildcat) - initial,
            "appraisal_wellbores": appraisal,
            "other_purpose": len(rs) - len(wildcat) - appraisal}


def build(rows, dev_only):
    """Return source wells, planned initial wildcats, and the filter counts."""
    flow = [["rows in the SODIR table", len(rows)]]

    def step(label, rs, test):
        rs = [r for r in rs if test(r)]
        flow.append([label, len(rs)])
        return rs

    p = step("planned purpose is WILDCAT", rows,
             lambda r: r["planned"] == "WILDCAT")
    p = step("initial wellbore (no sidetracks or re-entries)", p,
             lambda r: r["kind"] == "initial")
    p = step("valid coordinates", p, ok_coord)
    p = step("entry date present", p, lambda r: r["entry"] is not None)
    p = step("completion date present and not before entry", p, ok_dates)
    y = [year(r["done"]) for r in p]
    dev_n = sum(year(r["entry"]) >= DEV_YEARS[0] and yy <= DEV_YEARS[1]
                for r, yy in zip(p, y))
    split = {
        "history_only_entered_before_2013_completed_by_2022":
            sum(yy <= DEV_YEARS[1] for yy in y) - dev_n,
        "development_entered_2013_or_later_completed_by_2022": dev_n,
        "holdout_completed_2023_to_2025":
            sum(HOLDOUT_YEARS[0] <= yy <= HOLDOUT_YEARS[1] for yy in y),
        "completed_after_2025_not_used":
            sum(yy > HOLDOUT_YEARS[1] for yy in y)}
    src = [r for r in rows if ok_coord(r) and ok_dates(r)]
    source = {
        "all_exploration_wellbores_with_valid_dates_and_coordinates": len(src),
        "of_which_completed_by_2022":
            sum(year(r["done"]) <= DEV_YEARS[1] for r in src),
        "of_which_completed_by_2022_and_discovery":
            sum(year(r["done"]) <= DEV_YEARS[1] and r["disc"] for r in src),
        "earliest_completion": dt.date.fromordinal(
            min(r["done"] for r in src)).isoformat()}
    last = DEV_YEARS[1] if dev_only else HOLDOUT_YEARS[1]
    src = sorted((r for r in src if year(r["done"]) <= last),
                 key=lambda r: (r["done"], r["id"]))
    source["composition_by_type_completed_by_%d" % last] = {
        "discovery": composition([r for r in src if r["disc"]]),
        "non_discovery": composition([r for r in src if not r["disc"]]),
        "dry_or_shows": composition([r for r in src if r["dry"]]),
        "dry_or_shows_initial_wildcats": composition(
            [r for r in src if r["dry"] and is_initial_wildcat(r)]),
        "any_result": composition(src)}
    p = sorted((r for r in p if year(r["done"]) <= last),
               key=lambda r: (r["done"], r["id"]))
    return src, p, {"filter_steps": flow, "split": split, "sources": source}


def haversine(lat1, lon1, lat2, lon2):
    a, b, c, d = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    h = (np.sin((a[:, None] - c[None]) / 2) ** 2
         + np.cos(a)[:, None] * np.cos(c)[None]
         * np.sin((b[:, None] - d[None]) / 2) ** 2)
    return 2 * EARTH_KM * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def col(rs, k):
    return np.array([r[k] for r in rs])


class Panel:
    """Planned initial wildcats plus lag-safe distances to every source well."""

    def __init__(self, src, wild):
        self.src, self.w = src, wild
        self.D = haversine(col(wild, "lat"), col(wild, "lon"),
                           col(src, "lat"), col(src, "lon"))
        self.gap = col(wild, "entry")[:, None] - col(src, "done")[None]
        self.hgap = col(wild, "entry")[:, None] - col(wild, "done")[None]
        self.y = {"all_discoveries": col(wild, "disc").astype(float),
                  "oil_bearing": col(wild, "oil").astype(float)}
        self.done_year = np.array([year(r["done"]) for r in wild])
        self.entry_year = np.array([year(r["entry"]) for r in wild])
        self.sea = np.array([SEAS.index(r["sea"]) for r in wild])
        # SODIR shows 0 m for wells whose depth is not filled in yet.
        z = col(wild, "depth")
        self.log_depth = np.log(np.where(z > 0, z, np.nan))
        self.dev = np.flatnonzero((self.entry_year >= DEV_YEARS[0])
                                  & (self.done_year <= DEV_YEARS[1]))
        self.hold = np.flatnonzero((self.done_year >= HOLDOUT_YEARS[0])
                                   & (self.done_year <= HOLDOUT_YEARS[1]))
        cells = [(int(np.floor(2 * r["lat"])), int(np.floor(r["lon"])))
                 for r in wild]
        names = {c: i for i, c in enumerate(sorted(set(cells)))}
        self.cell = np.array([names[c] for c in cells])

    def nearest(self, flag, lag=PRIMARY_LAG):
        """Distance to the nearest flagged source completed > lag days before."""
        d = np.where((self.gap > lag) & flag[None], self.D, np.inf)
        return d.min(axis=1)

    def train(self, idx, lag=PRIMARY_LAG, frozen=False):
        """Targets x wildcats mask of outcomes usable for each forecast."""
        m = self.hgap[idx] > lag
        if frozen:
            m = m & (self.done_year <= DEV_YEARS[1])[None]
        return m


# ---- Forecasts and scores --------------------------------------------------
def rate(mask, y):
    n = mask.sum(axis=1)
    assert (n > 0).all()
    return mask @ y / n


def grouped_rate(mask, y, group, idx):
    """Past rate among wells in the same group; overall past rate if empty."""
    same = mask & (group[None] == group[idx][:, None])
    n = same.sum(axis=1)
    return np.where(n > 0, same @ y / np.maximum(n, 1), rate(mask, y))


def auc_matrix(score, y):
    s1, s0 = score[y == 1], score[y == 0]
    return ((s1[:, None] > s0[None]).astype(float)
            + 0.5 * (s1[:, None] == s0[None]))


def auc(score, y):
    return auc_matrix(score, y).mean()


def boot_weights(blocks, name):
    """N_BOOT x n matrix: how often each well is drawn, whole blocks at once.

    The name depends only on the cohort and block type, so every comparison in
    a cohort uses the same draws and the same comparison always has one CI.
    """
    u, inv = np.unique(blocks, return_inverse=True)
    k = len(u)
    draws = rng_for(name).integers(k, size=(N_BOOT, k))
    mult = np.zeros((N_BOOT, k))
    np.add.at(mult, (np.repeat(np.arange(N_BOOT), k), draws.ravel()), 1)
    return mult[:, inv]


def ci(v):
    v = v[np.isfinite(v)]
    return [r6(q) for q in np.quantile(v, [0.025, 0.975])]


def mean_ci(P, idx, v, tag):
    """Point estimate of a per-well mean with both block bootstrap CIs."""
    out = {"estimate": r6(v.mean())}
    for kind, blocks in (("year", P.done_year[idx]), ("cell", P.cell[idx])):
        W = boot_weights(blocks, f"{tag}-{kind}")
        out[f"ci95_{kind}_block"] = ci(W @ v / W.sum(axis=1))
    return out


def compare(P, idx, y, base, model, tag):
    e0, e1 = (base - y[idx]) ** 2, (model - y[idx]) ** 2
    d = mean_ci(P, idx, e0 - e1, tag)
    return {"brier_baseline": r6(e0.mean()), "brier_model": r6(e1.mean()),
            "improvement": d,
            "relative_improvement_pct": r6(100 * (1 - e1.mean() / e0.mean()))}


def headline(P, idx, name, km, tag, lag=PRIMARY_LAG, thr=PRIMARY_KM,
             frozen=False):
    y = P.y[name]
    near = km <= thr
    M = P.train(idx, lag, frozen)
    base, model = rate(M, y), grouped_rate(M, y, near, idx)
    out = compare(P, idx, y, base, model, tag)
    yt, nt = y[idx], near[idx]
    a, b = yt[nt], yt[~nt]
    out["near"] = {"hits": int(a.sum()), "wells": len(a), "rate": r6(a.mean())}
    out["far"] = {"hits": int(b.sum()), "wells": len(b), "rate": r6(b.mean())}
    hr = {"estimate": r6(a.mean() - b.mean())}
    score = -km[idx]
    A = auc_matrix(score, yt)
    ad = {"estimate": r6(A.mean())}
    p1, p0 = yt == 1, yt == 0
    for kind, blocks in (("year", P.done_year[idx]), ("cell", P.cell[idx])):
        W = boot_weights(blocks, f"{tag}-{kind}")
        with np.errstate(invalid="ignore", divide="ignore"):
            hr[f"ci95_{kind}_block"] = ci(
                W[:, nt] @ yt[nt] / W[:, nt].sum(1)
                - W[:, ~nt] @ yt[~nt] / W[:, ~nt].sum(1))
            ad[f"ci95_{kind}_block"] = ci(
                ((W[:, p1] @ A) * W[:, p0]).sum(1)
                / (W[:, p1].sum(1) * W[:, p0].sum(1)))
    out["hit_rate_difference"] = hr
    out["auc_distance_nearer_first"] = ad
    out["auc_forecast_baseline"] = r6(auc(base, yt))
    out["auc_forecast_model"] = r6(auc(model, yt))
    out["auc_forecast_difference"] = r6(auc(model, yt) - auc(base, yt))
    return out


def calibration(P, idx, y, km, frozen=False):
    """Mean forecast against observed rate, and what that gap costs.

    For any forecast f, Brier = mean(f - y)^2 + var(f - y). The first part is
    the mean-shift component. The baseline part minus the rule part is exactly
    what the baseline would gain from one constant added to all its forecasts
    so that their mean equals the mean of the rule.
    """
    near = km <= PRIMARY_KM
    M = P.train(idx, frozen=frozen)
    t, n = y[idx], near[idx]
    out = {"observed_rate": r6(t.mean())}
    brier, shift = [], []
    for name, f in (("baseline", rate(M, y)),
                    ("distance_rule", grouped_rate(M, y, near, idx))):
        gap = f.mean() - t.mean()
        brier.append(((f - t) ** 2).mean())
        shift.append(gap ** 2)
        out[name] = {"mean_forecast": r6(f.mean()),
                     "forecast_minus_observed": r6(gap),
                     "mean_forecast_near": r6(f[n].mean()),
                     "mean_forecast_far": r6(f[~n].mean()),
                     "brier": r6(brier[-1]),
                     "brier_mean_shift_component": r6(shift[-1]),
                     "brier_remainder": r6(brier[-1] - shift[-1])}
    gain, part = brier[0] - brier[1], shift[0] - shift[1]
    out["improvement"] = {
        "total": r6(gain), "from_mean_shift": r6(part),
        "from_remainder": r6(gain - part),
        "mean_shift_pct_of_total": r6(100 * part / gain)}
    out["near_share"] = {
        "targets": r6(n.mean()),
        "past_wells_mean": r6(rate(M, near.astype(float)).mean())}
    out["always_50_percent"] = {
        "brier": 0.25, "improvement_of_distance_rule": r6(0.25 - brier[1])}
    return out


def by_year(P, idx, y, km):
    M = P.train(idx)
    near = km <= PRIMARY_KM
    e = ((rate(M, y) - y[idx]) ** 2
         - (grouped_rate(M, y, near, idx) - y[idx]) ** 2)
    out = {}
    for yy in np.unique(P.done_year[idx]):
        s = P.done_year[idx] == yy
        n = near[idx][s]
        t = y[idx][s]
        out[str(yy)] = {"wells": int(s.sum()), "improvement": r6(e[s].mean()),
                        "near_hits": int(t[n].sum()), "near_wells": int(n.sum()),
                        "far_hits": int(t[~n].sum()),
                        "far_wells": int((~n).sum())}
    return out


def three_year_enumeration(P, idx, y, km):
    """All 27 ordered draws of three holdout years, as the year bootstrap is
    very coarse with three blocks."""
    M = P.train(idx)
    e = ((rate(M, y) - y[idx]) ** 2
         - (grouped_rate(M, y, km <= PRIMARY_KM, idx) - y[idx]) ** 2)
    ys = np.unique(P.done_year[idx])
    s = np.array([e[P.done_year[idx] == v].sum() for v in ys])
    n = np.array([(P.done_year[idx] == v).sum() for v in ys])
    g = np.array(np.meshgrid(*[range(len(ys))] * len(ys))).reshape(len(ys), -1)
    v = s[g].sum(0) / n[g].sum(0)
    return {"draws": int(v.size), "min": r6(v.min()), "max": r6(v.max()),
            "share_of_draws_at_or_below_zero": r6((v <= 0).mean())}


# ---- Placebo and permutation controls --------------------------------------
def placebo(P, idx, y, km, flags, tag):
    M = P.train(idx)
    base = rate(M, y)
    disc = grouped_rate(M, y, km <= PRIMARY_KM, idx)
    out = {}
    for name, flag in flags.items():
        pk = P.nearest(flag)
        near = pk <= PRIMARY_KM
        f = grouped_rate(M, y, near, idx)
        c = compare(P, idx, y, base, f, tag)
        t, n = y[idx], near[idx]
        c["near"] = {"hits": int(t[n].sum()), "wells": int(n.sum()),
                     "rate": r6(t[n].mean()) if n.any() else None}
        c["far"] = {"hits": int(t[~n].sum()), "wells": int((~n).sum()),
                    "rate": r6(t[~n].mean()) if (~n).any() else None}
        c["auc_distance_nearer_first"] = r6(auc(-pk[idx], t))
        c["discovery_distance_minus_placebo_improvement"] = mean_ci(
            P, idx, (f - t) ** 2 - (disc - t) ** 2,
            tag)
        out[name] = c
    return out


def permutation(P, idx, y, label, strata, eligible, tag):
    """Shuffle discovery labels among source wells within strata.

    Only the labels that define proximity are shuffled. The outcomes used to
    learn rates and to score forecasts stay as recorded.
    """
    rng = rng_for(tag)
    lab = np.zeros((len(label), N_PERM), dtype=np.float32)
    for s in np.unique(strata[eligible]):
        j = np.flatnonzero(eligible & (strata == s))
        for b in range(N_PERM):
            lab[j, b] = rng.permutation(label[j])
    W = ((P.D <= PRIMARY_KM) & (P.gap > PRIMARY_LAG)
         & eligible[None]).astype(np.float32)
    M = P.train(idx).astype(np.float64)
    base = M @ y / M.sum(1)
    e0 = (base - y[idx]) ** 2

    def improvement(L):
        near = (W @ L > 0).astype(np.float64)
        n1, h1 = M @ near, M @ (near * y[:, None])
        n0, h0 = M.sum(1)[:, None] - n1, (M @ y)[:, None] - h1
        t = near[idx] > 0
        n, h = np.where(t, n1, n0), np.where(t, h1, h0)
        f = np.where(n > 0, h / np.maximum(n, 1), base[:, None])
        return (e0[:, None] - (f - y[idx][:, None]) ** 2).mean(0), t.mean(0)

    obs, share = improvement((label & eligible).astype(np.float32)[:, None])
    null, nshare = improvement(lab)
    return {"observed_improvement": r6(obs[0]),
            "observed_share_of_targets_near": r6(share[0]),
            "null_mean": r6(null.mean()),
            "null_mean_as_pct_of_observed": r6(100 * null.mean() / obs[0]),
            "null_sd": r6(null.std(ddof=1)),
            "null_quantiles_2.5_50_97.5":
                [r6(q) for q in np.quantile(null, [.025, .5, .975])],
            "null_mean_share_of_targets_near": r6(nshare.mean()),
            "permutations": N_PERM,
            "permutations_at_least_observed": int((null >= obs[0]).sum()),
            "p_one_sided": r6((1 + (null >= obs[0]).sum()) / (1 + N_PERM))}


# ---- Sea area and logistic controls ----------------------------------------
def fit_logit(X, y):
    """Ridge logistic regression by Newton steps. X includes no intercept."""
    mu, sd = X.mean(0), X.std(0)
    sd = np.where(sd > 0, sd, 1)
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    pen = np.diag([0.0] + [RIDGE] * X.shape[1])
    b = np.zeros(Z.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-Z @ b))
        g = Z.T @ (y - p) - pen @ b
        step = np.linalg.solve((Z * (p * (1 - p))[:, None]).T @ Z + pen, g)
        b = b + step
        if np.abs(step).max() < 1e-9:
            return b, mu, sd
    raise RuntimeError("logistic fit did not converge")


def logit_forecast(X, y, M, idx):
    out = np.empty(len(idx))
    for k, i in enumerate(idx):
        T = X[M[k]]
        assert np.isfinite(T).all()
        b, mu, sd = fit_logit(T, y[M[k]])
        x = X[i].copy()
        if np.isnan(x[2]):   # missing depth: past median in the same sea
            x[2] = np.median(T[(T[:, :2] == x[:2]).all(axis=1), 2])
        out[k] = 1 / (1 + np.exp(-(b[0] + ((x - mu) / sd) @ b[1:])))
    assert np.isfinite(out).all()
    return out


def model_controls(P, idx, y, km, tag, frozen=False):
    M = P.train(idx, frozen=frozen)
    near = km <= PRIMARY_KM
    base = rate(M, y)
    dist = grouped_rate(M, y, near, idx)
    sea = grouped_rate(M, y, P.sea, idx)
    both = grouped_rate(M, y, 2 * P.sea + near, idx)
    dens = np.log1p(((P.D <= PRIMARY_KM) & (P.gap > PRIMARY_LAG)).sum(1))
    C = np.column_stack([P.sea == 1, P.sea == 2, P.log_depth, dens]
                        ).astype(float)
    logd = np.log1p(np.minimum(km, DIST_CAP_KM))
    L0 = logit_forecast(C, y, M, idx)
    L1 = logit_forecast(np.column_stack([C, near]), y, M, idx)
    L2 = logit_forecast(np.column_stack([C, logd]), y, M, idx)

    def c(a, b):
        return compare(P, idx, y, a, b, tag)

    out = {
        "sea_rate_vs_unconditional": c(base, sea),
        "distance_rate_vs_sea_rate": c(sea, dist),
        "sea_by_distance_rate_vs_sea_rate": c(sea, both),
        "logit_controls_vs_unconditional": c(base, L0),
        "logit_controls_plus_near_vs_logit_controls": c(L0, L1),
        "logit_controls_plus_log_distance_vs_logit_controls":
            c(L0, L2),
        "auc": {"logit_controls": r6(auc(L0, y[idx])),
                "logit_controls_plus_near": r6(auc(L1, y[idx])),
                "logit_controls_plus_log_distance": r6(auc(L2, y[idx]))}}
    return out


def final_coefficients(P, y, km):
    """Descriptive fit on all wildcats completed by 2022."""
    tr = P.done_year <= DEV_YEARS[1]
    dens = np.log1p(((P.D <= PRIMARY_KM) & (P.gap > PRIMARY_LAG)).sum(1))
    X = np.column_stack([P.sea == 1, P.sea == 2, P.log_depth, dens,
                         km <= PRIMARY_KM]).astype(float)
    b, mu, sd = fit_logit(X[tr], y[tr])
    names = ["norwegian_sea", "barents_sea", "log_water_depth",
             "log1p_prior_wellbores_10km", "near_prior_discovery_10km"]
    return {"wells": int(tr.sum()),
            "log_odds_per_unit": {n: r6(v) for n, v in zip(names, b[1:] / sd)}}


# ---- Main ------------------------------------------------------------------
def cohort(P, idx, period):
    src = P.src
    disc = col(src, "disc").astype(bool)
    dry = col(src, "dry").astype(bool)
    initial_wild = np.array([is_initial_wildcat(r) for r in src])
    # Placebo without appraisal wells, sidetracks or re-entries.
    dry_wildcats = dry & initial_wild
    sea = np.array([SEAS.index(r["sea"]) for r in src])
    decade = np.array([year(r["done"]) // 10 for r in src])
    # Sources no target in this cohort could use stay out of the shuffle.
    usable = col(src, "done") < col(P.w, "entry")[idx].max() - PRIMARY_LAG
    km = P.nearest(disc)
    out = {"wells": len(idx),
           "cells": int(len(np.unique(P.cell[idx]))),
           "completion_years": int(len(np.unique(P.done_year[idx]))),
           "wells_by_sea": {s: int((P.sea[idx] == k).sum())
                            for k, s in enumerate(SEAS)},
           "median_km_to_prior_discovery": r6(np.median(km[idx])),
           "missing_water_depth": [P.w[i]["name"] for i in idx
                                   if np.isnan(P.log_depth[i])],
           "outcomes": {}}
    content = np.array([r["content"] for r in P.w])
    status = np.array([r["status"] for r in P.w])
    for name in OUTCOMES:
        y, t = P.y[name], f"{period}-{name}"
        o = {"hits": int(y[idx].sum()), "rate": r6(y[idx].mean()),
             "primary": headline(P, idx, name, km, period),
             "calibration": calibration(P, idx, y, km),
             "by_completion_year": by_year(P, idx, y, km)}
        if period == "holdout":
            o["primary_rates_frozen_at_2022"] = headline(
                P, idx, name, km, period, frozen=True)
            o["calibration_rates_frozen_at_2022"] = calibration(
                P, idx, y, km, frozen=True)
            o["three_year_enumeration"] = three_year_enumeration(
                P, idx, y, km)
        o["threshold_sensitivity"] = {
            f"{h:g}_km": headline(P, idx, name, km, period, thr=h)
            for h in THRESHOLDS_KM}
        o["lag_sensitivity"] = {
            f"{g}_days": headline(P, idx, name, P.nearest(disc, g),
                                  period, lag=g) for g in LAGS}
        o["placebo_distance"] = placebo(P, idx, y, km, {
            "nearest_non_discovery_wellbore": ~disc,
            "nearest_dry_or_shows_wellbore": dry,
            "nearest_dry_or_shows_initial_wildcat": dry_wildcats,
            "nearest_wellbore_of_any_result": np.ones(len(src), bool)}, period)
        o["permutation_null"] = {
            "within_sea": permutation(P, idx, y, disc, sea, usable,
                                      t + "-perm-sea"),
            "within_sea_and_decade": permutation(
                P, idx, y, disc, 1000 * sea + decade, usable,
                t + "-perm-seadecade"),
            "within_sea_initial_wildcats_only": permutation(
                P, idx, y, disc, sea, usable & initial_wild,
                t + "-perm-wild")}
        o["model_controls"] = model_controls(P, idx, y, km, period)
        if period == "holdout":
            o["model_controls_frozen_at_2022"] = model_controls(
                P, idx, y, km, period, frozen=True)
        o["by_sea"] = {}
        for k, s in enumerate(SEAS):
            j = idx[P.sea[idx] == k]
            n = km[j] <= PRIMARY_KM
            o["by_sea"][s] = {"near_hits": int(y[j][n].sum()),
                              "near_wells": int(n.sum()),
                              "far_hits": int(y[j][~n].sum()),
                              "far_wells": int((~n).sum())}
        keep = idx[~np.isin(content[idx], ["", "NOT APPLICABLE",
                                           "NOT AVAILABLE"])
                   & (status[idx] != "JUNKED")]
        o["excluding_junked_or_unknown_content"] = headline(
            P, keep, name, km, period)
        o["excluding_junked_or_unknown_content"]["wells"] = len(keep)
        out["outcomes"][name] = o
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dev-only", action="store_true")
    ap.add_argument("--out", default=str(HERE / "results.json"))
    args = ap.parse_args()
    src, wild, counts = build(load(), args.dev_only)
    P = Panel(src, wild)
    res = {
        "data_sha256": hashlib.sha256(CSV_PATH.read_bytes()).hexdigest(),
        "settings": {
            "primary_threshold_km": PRIMARY_KM, "primary_lag_days": PRIMARY_LAG,
            "bootstrap_resamples": N_BOOT, "permutations": N_PERM,
            "seed": SEED, "ridge": RIDGE, "numpy": np.__version__,
            "improvement": "Brier(baseline) - Brier(model), positive is better"},
        "population": counts,
        "development_2013_2022": cohort(P, P.dev, "dev")}
    disc = col(src, "disc").astype(bool)
    res["descriptive_logit_completed_by_2022"] = {
        n: final_coefficients(P, P.y[n], P.nearest(disc)) for n in OUTCOMES}
    if not args.dev_only:
        res["holdout_2023_2025"] = cohort(P, P.hold, "holdout")
        res["bar"] = {
            f"{period}_{n}": {
                "improvement_positive":
                    c["improvement"]["estimate"] > 0,
                "year_block_ci_excludes_zero":
                    c["improvement"]["ci95_year_block"][0] > 0,
                "cell_block_ci_excludes_zero":
                    c["improvement"]["ci95_cell_block"][0] > 0}
            for period in ("development_2013_2022", "holdout_2023_2025")
            for n in OUTCOMES
            for c in [res[period]["outcomes"][n]["primary"]]}
    pathlib.Path(args.out).write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
