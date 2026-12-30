"""Primary vs independent crosscheck: tiers, n_fac and ratios must agree on every (plume, R)."""
import os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
kw = dict(keep_default_na=False, na_values=[""])
a = pd.concat([pd.read_csv(os.path.join(ROOT, f"results/held/match_R{r:g}.csv"), **kw) for r in (1, 2, 3)])
b = pd.read_csv(os.path.join(ROOT, "crosscheck/tiers_independent.csv"), **kw)
m = a.merge(b, on=["plume_id", "R_km"], suffixes=("", "_x"))
assert len(m) == len(a) == len(b), (len(m), len(a), len(b))
assert (m.tier == m.tier_x).all() and (m.n_fac == m.n_fac_x).all()
r = m[m.ratio_lo.notna()]
assert ((r.ratio_lo - r.ratio_lo_x).abs() <= 1e-9 * r.ratio_lo.abs().clip(1)).all()
print(f"crosscheck OK: {len(m)} (plume, R) rows identical")
