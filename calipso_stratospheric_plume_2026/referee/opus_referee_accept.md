Both items are resolved.

1. **Line 60:** the note opens with clean `*Note on L3 Apr-Aug 2022 Coverage Dropout:*` italics. The line has one italic pair and six balanced bold pairs, with no stray asterisks.
2. **Finding 2:** `scripts/06_generate_report.py:90-92` takes all three maxima from the Jan 16-19 intercepts in `l2_hunga_tonga_audit.json`. The JSON values 2.2683, 0.02638 and 29.62 match the printed 2.268, 0.0264 and 29.62 km.
3. **Wording:** the executive summary says "Summary tables and core metrics". The docstring says "summary tables and **key** metrics", so it isn't verbatim, but the scope is the same and accurate (non-blocking).
4. **Reproducibility:** an in-memory run of the generator matches `REPORT.md` on disk exactly. The typed-in coverage ranges on line 60 (0.809-0.826 and 33.2-42.6%) also match the L3 JSON.

VERDICT: ACCEPT
