"""Referee R2: NAICS / last-year check for tier-A sites (codes only, no names)."""
import os, sys
import pandas as pd
ROOT = sys.argv[1]; sys.path.insert(0, os.path.join(ROOT, "src"))
import emitghg as E
kw = dict(keep_default_na=False, na_values=[""])
c = pd.read_csv(os.path.join(ROOT, "results/held/candidates_plumes_R2.csv"), **kw)
cols = None
for r in c[c.tier == "A"].itertuples():
    ids = [int(i) for i in r.group.split(";")]
    out = []
    for y in (2015, 2017, 2018, 2020, 2022):
        d = E._read_point_sheet(os.path.join(ROOT, f"data/raw/ghgrp/summary/ghgp_data_{y}.xlsx"))
        if cols is None:
            cols = [k for k in d.columns if "NAICS" in str(k) or "Industry" in str(k)]
            print("columns:", cols)
        s = d[d["Facility Id"].isin(ids)]
        for k in s.itertuples(index=False):
            row = dict(zip(d.columns, k))
            out.append((y, row.get(cols[0]), row.get("Methane (CH4) emissions ")))
    print(r.plume_id, "stale" if r.stale else "same-year", out)
