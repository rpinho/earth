# Response to referee R1 (verdict FAIL; 1 FATAL, 6 MAJOR, 12 MINOR)
- F1 headline: rewritten. Hits are split into B (31: 5 same-year, 26 stale) and A (8, all sites absent from the list; 0 facilities reporting zero), and the 6 vs 33 same-year/stale split is in the headline.
- M1 sector counts: now 24 Subpart W, 1 coal (FF), 10 combustion/process, from src/posthoc_r1.py (results/posthoc_r1.json).
- M2 chance expectation: frozen value kept; your displacement-scale table is added (script run as given, results/r1_n1_displacement_scale.txt); misattribution stated as unmeasured.
- M3 N2 sentence: removed; replaced with your sector-stratified result, labelled post-hoc.
- M4 control gate: explicit post-hoc amendment A5; "no real-data positive control" stated in REPORT.
- M5 P2 overclaim: rewritten ("tests arithmetic and the joint sum, not false positives"); the isolated-facility misses are quantified.
- M6 NA plumes: counts by category reported (107/255 within 2 km of a report-year facility, 42% vs 17%); selection effect stated.
- m1 53 not 61: fixed. m2: softened. m3: contradiction resolved (the 10 are split into the 5 RY2015 O&G sites and 5 others). m4: pytest added for P2/N1/N3 behaviour, a real hole test, and the A4 filter (24 tests). m5: robustness flags reported. m6: Menoud et al. added to PRIOR_ART (abstract: plumes "detected and quantified" via MARS). m7: caveats stated. m8: provenance note added; steps now committed one at a time. m9: A4 explicit filter (real outputs byte-identical; nulls move <0.5%). m10: caveats added. m11: noted in A6. m12: STATUS updated.
- PRIOR_ART: GWP tag made consistent; the Thorpe "1 km" remark marked UNVERIFIED; the basin "representative point" softened in A4.
