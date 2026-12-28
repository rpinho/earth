# Round 2 Red Team Re-Audit

**Disposition: Substantial corrections verified, but one material methodological blocker remains.**

I performed read-only checks against the revised report, analysis scripts, all four Wave 2 JSONs, underlying datasets, figure metadata, and rendered PNG.

| # | Round 1 blocking issue | Round 2 finding |
|---|---|---|
| 1 | Ocean rejection denominator | **FAIL.** Native depth and geometry now precede provenance filtering, but undisclosed spatial suppression changes the denominator. |
| 2 | Ocean completeness | **PARTIAL.** Top-12 cap removed and both previously omitted candidates reconciled. Another exclusion remains. |
| 3 | Ocean provenance | **PASS.** Independently reproduced all four downgrades and the sole 23.57 m PR survivor. C1 comparability is properly qualified. |
| 4 | Air correctness | **PASS.** Reproduced 1,862,599 turbulence reports, 10.698/1k, corrected rankings, threshold sensitivity and Banning's 76.04/1k. |
| 5 | Air interpretation | **PARTIAL.** Report correctly qualifies causation and reporting bias. Air JSON still claims bias removal, and script output retains “TRAFFIC-NORMALIZED.” |
| 6 | BOSS correctness | **PASS.** Raw catalog confirms 636/1,106 (57.5%), 30/1,106 (2.7%) and ID 6142's corrected properties. |
| 7 | Gaia geometry | **PASS.** All four annuli are contained. Reproduced Coalsack 98.61% and Barnard 72 93.23%, including its 5.5′ diameter. |
| 8 | Publication artifacts | **PARTIAL.** PNG reproduces byte-for-byte and matches metadata, but Panel 2 inherits the unresolved ocean denominator. |

## Remaining blocker

`scripts/analyze_ocean_wave2.py:213-214` silently skips candidates within 35 native pixels (280 m) of previously recorded floors, before exact-floor deduplication. This contradicts `REPORT.md:64`.

I replayed all 44 tiles twice, changing only that exclusion.

| Ocean accounting | Published code | Exact-floor dedup only |
|---|---:|---:|
| Coarse candidates | 955 | 955 |
| Eligible native candidates | 502 | 532 |
| Rejected | 501 | 531 |
| Rejection percentage | 99.8% | 99.8% |
| Survivors | 1 | 1 |

The shortcut skips **118 candidates**, including 30 additional eligible floor locations. Some belong to the same connected basin, so exact-floor uniqueness alone also cannot establish distinct depression counts.

The authors must disclose and justify the spatial suppression or implement defensible basin-level deduplication, then reconcile the report, JSON and figure.

## Non-blocking checks

- Land measurements, coverage, 29-lead selection, 49 uncapped leads and window sensitivity reproduced. Saved FGS values correctly contain nulls, although the land scripts would regenerate zeros.
- Local Void percentiles and dimensional qualifications are corrected.
- Figure verified at **335,667 bytes**, with a reproduced JPEG comparison ratio of **0.338**.
- **Em dashes: 0**, including escaped representations across all 12 audited text files.

The principal scientific conclusions survive. The outstanding ocean accounting discrepancy prevents unconditional publication clearance.

**VERDICT: REJECT**