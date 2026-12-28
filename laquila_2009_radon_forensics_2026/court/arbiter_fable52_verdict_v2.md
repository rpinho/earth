**Scope:** read-only, nothing was re-run. I read `REPORT.md`, the three JSON files, all four analysis scripts, `make_figure.py` and the rendered figure. I did not read the fetch scripts.

| # | Item | Status | Basis |
|---|---|---|---|
| 1 | Section 2.1 table and Rule 3 false-alarm list match JSON | PASS | All six window rows match, including Pre-Commission (61 (48), 54.51/day, 2.37 km (1.35), 10.1 km (0.90), `b = 0.731`) and First 3.5d (101 (67), 28.89/day, IQRs 1.23 and 0.90, `b = 0.761`). All seven `b`-sensitivity rows match. The four false alarms match (Spoleto 79, Falerone 79 / 0.885, Castel Ritaldi 43, Norcia 208 / 1.188). The code cutoff is `2009-03-31T16:30:00Z`. |
| 2 | Target declustering caveat (Red 6) | PASS, by disclosure | Limitation 2 says 14-day first-event declustering can retain prolonged aftershocks and does not separate mainshocks from secondary shocks. `make_target_vec` is unchanged, which the disclosure option permitted. |
| 3 | 7-station inclusion rule | PASS, as stated | Section 1.2 gives the rule: at least 1,500 radon days and weather files retrieved before the API rate limit, with `CDCA` and `BADI` named as excluded. The rule is not in code (`STATIONS` is still a hard-coded list), and I could not verify it from the files read. |
| 4 | FRME fixed-`k` conditional test | PASS | `calendar_circular_shift_test` collects shifts with `k == n_eq_obs`. JSON gives `p_circ_fixed_k_1sided = 0.03604` with 110 shifts, and the report quotes 0.0360 and 110. The 6-station BH `q = 0.216` is not in code or JSON; I recomputed it from the six JSON p-values and it is correct. |
| 5 | Conclusions 2 and 3 softened | PASS | Conclusion 2 now says "difficult to reconcile with" and adds the `M_c`/`ML` sensitivity. Conclusion 3 is scoped to "this catalog-based rule family tuned in-sample" and says the results "support" OEF; "unattainable" and "only defensible" are gone. The Conclusion 3 heading is still broader than its body. |
| 6 | Paths, em dashes, private names | PASS | All four analysis scripts and `make_figure.py` use `ROOT = pathlib.Path(__file__).resolve().parent.parent`. `REPORT.md` has no workspace path. No em dashes and no private names beyond the author byline in anything I read. |

**Caveats (none blocking):**
- **Stale 18:00 UTC:** `make_figure.py` still sets `T_MAR31` to 18:00 UTC, and the `analyze_laquila_2009.py` docstring still says 18:00Z. The plotted line is 1.5 hours off, which is not visible at the figure's scale.
- **"Soil Radon" in the figure:** the figure subtitle still says "INGV IRON Soil Radon Network", while the report describes indoor, borehole and shelter stations.
- **Target-day range:** "3-14 target days" in the 100 km tests should be 4-14 per the JSON; the 3 is PTRL's Dobrovolsky count.
- **Unreported sensitivity:** the `M_c = 2.5` run is in the JSON but not the report. Rule 3 there gives 1 episode, 0 hits and 0% recall.
- **Meeting time:** 18:30 CEST equals 16:30 UTC, but the report cites no source for the 18:30 start.
- **Unsupported phrase:** "a sharp burst of `M >= 3.0` shocks" in Conclusion 2 has no matching number in the JSON.
- **Rate-limit exclusion:** two eligible stations were dropped because of an API rate limit. That is not outcome-dependent, but it could be fixed by retrying the download.

ARBITER VERDICT: ACCEPT_WITH_CAVEATS