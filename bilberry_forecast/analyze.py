#!/usr/bin/env python3
"""Can spring weather beat the trailing regional median for Swedish wild bilberry yield?

Reads data/ (see fetch_data.py), writes results.json. Needs Python 3.10+ and numpy.
All medians, centring, scaling, slopes and penalties are estimated inside each training fold.
Array axes: P = weather versions (1 real, or many permuted), Y = years, R = regions, F = features.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

import fetch_data as fd

SEED = 20261227
N_BOOT, N_PERM, MIN_TRAIN = 2000, 1000, 4
LAMBDAS = np.array([0.1, 1.0, 10.0, 100.0, 1000.0])
REG = fd.REGIONS[:4]
FEATURES = ["may_frost_days", "may_min_temp_c", "apr_may_gdd5", "apr_may_precip_mm"]
MODELS = {"frost_days": [0], "may_min_temp": [1], "spring_gdd": [2], "spring_precip": [3], "ridge_all": [0, 1, 2, 3]}
AUTUMN = "autumn_placebo"
BASELINES = ["trailing_median", "trailing_mean", "persistence"]
TARGETS = {"density_berries_per_m2": 0, "production_1000_tonnes": 1}


def load_yield():
    t = json.loads(fd.load("slu_bilberry_lingonberry.json"))
    codes = {v["code"]: dict(zip(v["values"], v["valueTexts"])) for v in json.loads(fd.load("slu_schema.json"))["variables"]}
    years = sorted(int(v) for v in codes["År"].values())
    out = np.full((len(years), 5, 2), np.nan)
    for row in t["data"]:
        y, r, a = (codes[c][k] for c, k in zip(("År", "Landsdel", "Art"), row["key"]))
        if a == "Blåbär":
            out[years.index(int(y)), fd.REGIONS.index(r)] = [float(v) for v in row["values"]]
    assert np.isfinite(out).all()
    return years, out


def load_weather(manifest, years, anchors_only=False):
    """Regional features (Y, R, 4) and the autumn placebo (Y, R, 1): plain mean over stations."""
    acc = {}
    for fn, m in manifest["files"].items():
        if "station_id" not in m or (anchors_only and not m["anchor"]):
            continue
        rows = fd.analysis_rows(fd.load(fn))
        for y in years:  # strict May 31 UTC cutoff drops May 31 rows whose window ends June 1 (p2, p5 -> 30 days in May)
            for mo, n in fd.MONTH_DAYS.items():
                got = sum(k.startswith(f"{y}-{mo:02d}-") for k in rows)
                expected = 30 if (mo == 5 and m["parameter"] in ("2", "5")) else n
                assert got == expected, f"{fn}: {y}-{mo:02d} has {got} of {expected} days"
        r = REG.index(m["region"])
        for i, y in enumerate(years):
            def days(*months):
                return np.array([float(v) for k, v in rows.items() if int(k[:4]) == y and int(k[5:7]) in months])
            if m["parameter"] == "19":
                may = days(5)
                vals = {0: (may < 0).sum(), 1: may.min()}
            elif m["parameter"] == "2":
                vals = {2: np.maximum(days(4, 5) - 5, 0).sum(), 4: days(10, 11).mean()}
            else:
                vals = {3: days(4, 5).sum()}
            for f, v in vals.items():
                acc.setdefault((i, r, f), []).append(float(v))
    X = np.array([[[np.mean(acc[i, r, f]) for f in range(5)] for r in range(4)] for i in range(len(years))])
    return X[..., :4], X[..., 4:]


def fit_predict(y, X, tr, te, lambdas):
    """y (Y,R), X (P,Y,R,F) -> predictions (P,L,R) for year index te, trained on year indices tr only."""
    P, F = X.shape[0], X.shape[3]
    med = np.median(y[tr], axis=0)
    rel = ((y[tr] - med) / med).ravel()
    mu = X[:, tr].mean(axis=1)
    dev = X[:, tr] - mu[:, None]
    sd = np.sqrt((dev ** 2).mean(axis=(1, 2)))
    sd = np.where(sd > 0, sd, 1.0)
    Z = (dev / sd[:, None, None]).reshape(P, -1, F)
    zt = (X[:, te] - mu) / sd[:, None]
    G = Z.transpose(0, 2, 1) @ Z
    c = np.einsum("pnf,n->pf", Z, rel)
    A = G[:, None] + np.asarray(lambdas)[None, :, None, None] * np.eye(F)
    b = np.linalg.solve(A, np.broadcast_to(c[:, None, :, None], A.shape[:3] + (1,)))[..., 0]
    return np.maximum(0.0, med * (1 + np.einsum("prf,plf->plr", zt, b)))


def predict(y, X, tr, te):
    """One feature: least squares. Several: ridge with the penalty chosen by inner leave-one-year-out."""
    if X.shape[3] == 1:
        return fit_predict(y, X, tr, te, [0.0])[:, 0], None
    err = sum(np.abs(fit_predict(y, X, [k for k in tr if k != v], v, LAMBDAS) - y[v]).sum(axis=2) for v in tr)
    best = len(LAMBDAS) - 1 - np.argmin(err[:, ::-1], axis=1)  # ties go to the stronger penalty
    return fit_predict(y, X, tr, te, LAMBDAS)[np.arange(len(best)), best], LAMBDAS[best]


def folds(idx, scheme):
    if scheme == "walk_forward":
        return [(idx[:k], idx[k]) for k in range(MIN_TRAIN, len(idx))]
    return [([k for k in idx if k != t], t) for t in idx]


def run_model(y, X, fs):
    out = [predict(y, X, tr, te) for tr, te in fs]
    return np.stack([o[0] for o in out], axis=1), [None if o[1] is None else o[1].tolist() for o in out]


def baseline(name, y, fs):
    if name == "trailing_median":
        return np.array([np.median(y[tr], axis=0) for tr, _ in fs])
    if name == "trailing_mean":
        return np.array([y[tr].mean(axis=0) for tr, _ in fs])
    return np.array([y[te - 1] if te > 0 else np.full(4, np.nan) for _, te in fs])


def boot_ci(d):
    """d (years, regions): paired error differences. Whole years are resampled."""
    d = d[np.isfinite(d).all(axis=1)]
    pick = np.random.default_rng(SEED).integers(0, len(d), (N_BOOT, len(d)))
    return [float(v) for v in np.percentile(d.mean(axis=1)[pick].mean(axis=1), [2.5, 97.5])]


def compare(e, ref):
    d = e - ref
    ok = np.isfinite(d).all(axis=1)
    lo, hi = boot_ci(d)
    return {"mae_diff": float(d[ok].mean()), "ci95": [lo, hi], "n_years": int(ok.sum()), "n_region_years": int(ok.sum() * 4),
            "years_better": int((d[ok].mean(axis=1) < 0).sum()), "beats_bar": bool(hi < 0)}


def permuted(X, idx, shared):
    """(N_PERM,Y,R,F) with weather years shuffled, all features of a year kept together."""
    rng = np.random.default_rng(SEED + 1 + shared)
    out = np.repeat(X[None], N_PERM, axis=0)
    for p in range(N_PERM):
        common = rng.permutation(idx)
        for r in range(4):
            out[p, idx, r] = X[common if shared else rng.permutation(idx), r]
    return out


def evaluate(y, X, A, idx, years, scheme, full):
    fs = folds(idx, scheme)
    truth = np.array([y[te] for _, te in fs])
    scale = np.array([np.median(y[tr], axis=0) for tr, _ in fs])
    yrs = [years[te] for _, te in fs]
    preds, lam = {b: baseline(b, y, fs) for b in BASELINES}, None
    for m, cols in list(MODELS.items()) + [(AUTUMN, None)]:
        p, l = run_model(y, (A if cols is None else X[..., cols])[None], fs)
        preds[m] = p[0]
        lam = [v[0] for v in l] if m == "ridge_all" else lam
    err = {k: np.abs(p - truth) for k, p in preds.items()}
    ref = err["trailing_median"]
    res = {"scored_years": yrs, "n_region_years": truth.size, "models": {}}
    for k, e in err.items():
        ok = np.isfinite(e).all(axis=1)
        row = {"mae": float(e[ok].mean()), "n_region_years": int(ok.sum() * 4),
               "relative_mae": float((e / scale)[ok].mean()),
               "mae_by_region": dict(zip(REG, e[ok].mean(axis=0).tolist()))}
        if k != "trailing_median":
            row["vs_trailing_median"] = compare(e, ref)
        res["models"][k] = row
    if not full:
        return res
    res["ridge_lambda_by_scored_year"] = dict(zip(map(str, yrs), lam))
    res["predictions"] = {k: {str(t): dict(zip(REG, [None if np.isnan(v) else float(v) for v in p[i]]))
                              for i, t in enumerate(yrs)} for k, p in preds.items()}
    res["influence_drop_scored_year"] = {
        m: {str(t): float(np.delete(err[m] - ref, i, axis=0).mean()) for i, t in enumerate(yrs)} for m in list(MODELS) + [AUTUMN]}
    res["placebo_permuted_weather"] = {}
    for name, shared in (("separate_by_region", 0), ("shared_across_regions", 1)):
        Xp, block, null = permuted(X, idx, shared), {}, []
        for m, cols in MODELS.items():
            nd = np.abs(run_model(y, Xp[..., cols], fs)[0] - truth).mean(axis=(1, 2)) - ref.mean()
            null.append(nd)
            obs = res["models"][m]["vs_trailing_median"]["mae_diff"]
            block[m] = {"observed_mae_diff": obs, "null_mean": float(nd.mean()), "null_p05": float(np.percentile(nd, 5)),
                        "p_one_sided": float((1 + (nd <= obs).sum()) / (N_PERM + 1))}
        best = min(block, key=lambda m: block[m]["observed_mae_diff"])
        fam = np.min(null, axis=0)
        block["best_of_five"] = {"model": best, "p_familywise": float(
            (1 + (fam <= block[best]["observed_mae_diff"]).sum()) / (N_PERM + 1))}
        res["placebo_permuted_weather"][name] = block
    return res


def remove_year(y, X, A, idx, years, scheme, k, full):
    """Refit without year k, next to the full-data result averaged over the same scored years."""
    r = evaluate(y, X, A, [i for i in idx if i != k], years, scheme, False)
    rows = [str(v) for v in r["scored_years"]]
    truth = np.array([y[years.index(int(v))] for v in rows])

    def full_mae(m):
        return np.abs(np.array([[full["predictions"][m][v][g] for g in REG] for v in rows]) - truth).mean()

    out = {}
    for m, v in r["models"].items():
        if m in ("trailing_median", "persistence"):  # removing a year breaks persistence's previous-year link
            continue
        d = v["vs_trailing_median"]
        out[m] = {"mae_diff": d["mae_diff"], "ci95": d["ci95"], "beats_bar": d["beats_bar"], "n_years": d["n_years"],
                  "mae_diff_full_data_same_years": float(full_mae(m) - full_mae("trailing_median"))}
    return out


def main():
    man = fd.verify()
    years, Y = load_yield()
    X, A = load_weather(man, years)
    Xa, Aa = load_weather(man, years, anchors_only=True)
    idx = list(range(len(years)))
    gap = Y[:, :4, 1].sum(axis=1) - Y[:, 4, 1]
    out = {
        "question": "Does spring weather known by May 31 predict regional wild bilberry yield better than the trailing regional median?",
        "protocol_sha256": hashlib.sha256((fd.ROOT / "PROTOCOL.md").read_bytes()).hexdigest(),
        "settings": {"seed": SEED, "bootstrap": N_BOOT, "permutations": N_PERM, "min_train_years": MIN_TRAIN,
                     "ridge_lambdas": LAMBDAS.tolist(), "features": FEATURES, "numpy": np.__version__},
        "data": man,
        "notes": ["Units are berries per m2 and 1000 tonnes. Negative mae_diff means better than the bar.",
                  "In loyo results, trailing_median and trailing_mean are the median and mean of all other years, later years included.",
                  "Persistence has no 2016 forecast, so its LOYO scores use 2017 to 2025.",
                  "protocol_sha256 is the SHA-256 checksum of PROTOCOL.md.",
                  "The confidence intervals in influence_remove_year_and_refit were added post hoc, after the first scoring run.",
                  "Walk-forward needs 4 training years, so removing any year up to 2020 also means 2020 is not scored. "
                  "In influence_remove_year_and_refit, mae_diff_full_data_same_years is the model fitted on all data and "
                  "averaged over the same scored years (n_years), so compare mae_diff with that."],
        "checks": {"regions_minus_national_1000_tonnes": dict(zip(map(str, years), gap.tolist()))},
        "observed": {t: {str(y): dict(zip(fd.REGIONS, Y[i, :, c].tolist())) for i, y in enumerate(years)} for t, c in TARGETS.items()},
        "weather": {str(y): {r: dict(zip(FEATURES + ["oct_nov_mean_temp_c"], [round(float(v), 3) for v in [*X[i, j], *A[i, j]]]))
                             for j, r in enumerate(REG)} for i, y in enumerate(years)},
        "results": {}, "sensitivity": {}, "influence_remove_year_and_refit": {}}
    late = [i for i in idx if years[i] >= 2018]

    def diffs(r):
        return {m: {"mae": v["mae"], **v["vs_trailing_median"]} for m, v in r["models"].items() if m != "trailing_median"}

    for t, c in TARGETS.items():
        y = Y[:, :4, c]
        out["results"][t], out["influence_remove_year_and_refit"][t] = {}, {}
        out["sensitivity"][t] = {"loyo_2018_to_2025": diffs(evaluate(y, X, A, late, years, "loyo", False))}
        for s in ("walk_forward", "loyo"):
            out["results"][t][s] = evaluate(y, X, A, idx, years, s, True)
            out["sensitivity"][t]["anchor_stations_" + s] = diffs(evaluate(y, Xa, Aa, idx, years, s, False))
            out["influence_remove_year_and_refit"][t][s] = {
                str(years[k]): remove_year(y, X, A, idx, years, s, k, out["results"][t][s]) for k in idx}
    wins = [f"{t}/{s}/{m}" for t in TARGETS for s in ("walk_forward", "loyo") for m in MODELS
            if out["results"][t][s]["models"][m]["vs_trailing_median"]["beats_bar"]]
    out["verdict"] = {"weather_models_with_ci_below_zero": wins,
                      "walk_forward_success": any("walk_forward" in w for w in wins),
                      "label": "NULL" if not any("walk_forward" in w for w in wins) else "CANDIDATE"}
    (fd.ROOT / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for t in TARGETS:
        for s in ("walk_forward", "loyo"):
            r = out["results"][t][s]
            print(f"\n{t} {s} n={r['n_region_years']}")
            for m, v in r["models"].items():
                d = v.get("vs_trailing_median")
                pp = [r["placebo_permuted_weather"][k].get(m, {}).get("p_one_sided") for k in r["placebo_permuted_weather"]]
                print(f"  {m:16s} MAE {v['mae']:7.3f} rel {v['relative_mae']:.3f}" + (f"  diff {d['mae_diff']:+7.3f} [{d['ci95'][0]:+.3f}, {d['ci95'][1]:+.3f}] yrs {d['years_better']}/{d['n_years']} p {pp}" if d else ""))
            print("  best of five:", {k: v["best_of_five"] for k, v in r["placebo_permuted_weather"].items()})
    print("\nverdict:", out["verdict"])


if __name__ == "__main__":
    main()
