# Bermuda Triangle Multi-Modality Real-Data Audit (v2)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25735566.svg)](https://doi.org/10.5281/zenodo.25735566)

Upgrades our Dec 12, 2026 shipping-only inconclusive study ([DOI: 10.5281/zenodo.25134699](https://doi.org/10.5281/zenodo.25134699)) by auditing **four independent, primary US government datasets** with zero synthetic shortcuts:

![Bermuda Triangle Multi-Modality Scorecard](figures/bermuda_triangle_v2_card_pal256.png)

## Headline Findings

1. **Over-Water Plane Accidents (`NTSB avall.mdb`, 2008-2026, 27,025 valid geocoded accidents):** **NOT SUPPORTED.** Strictly `> 5 km` offshore after removing 11 suspected ocean placeholder rows, the Bermuda Triangle logs `1.97` NTSB-recorded accidents per `100k km²` (`22` offshore, `5` fatal) vs. `4.75 / 100k km²` pooled across three US comparison regions (**59% lower**, `RR = 0.4148`, `95% CI [0.2458, 0.6734]`). Lower pooled density is driven by Gulf of Mexico (`6.49`) and California Coast (`6.29`), while Northeast Atlantic alone (`1.16`, `RR = 1.70`, `p = 0.31`) is statistically unresolved.
2. **"Compass Goes Crazy" / `0°` Agonic Line (`NOAA WMM2025 + IGRF-14`, 1900-2026):** **MYTH.** The `0°` agonic line crossed the Triangle's `25°N` western edge in `1957.27` and exited the entire polygon (west of Miami) in **`1964.73`**. In 2026 it sits at `91.987°W` in the Gulf of Mexico (**737.9 miles** from Miami). Triangle main-field declination (`-7.32°` to `-14.41°`) and spatial gradient (`0.400°/100 km`) match the surrounding North Atlantic geographic grid (`0.393°/100 km`).
3. **Uniquely Extreme Waves & Storms (`NOAA NDBC`, 2015-2024 UTC, 14 buoys, 1,002,840 hourly wave observations):** **NOT UNIQUE.** The two buoys strictly inside the Triangle (`41046, 41047`) log `13.57` hrs/10k with `H_s > 6 m` (all 6 Triangle-region buoys: `21.37`), vs. `56.82` hrs/10k at sampled US North Atlantic buoys (**4.2x higher** wave exceedance rate, **7.8x higher** `> 20 m/s` gust rate, **27.7x higher** 3-hour-bin pressure-drop rate).
4. **Gulf Stream Gateway Rapidly Moves Drifters (`NOAA AOML GDP`, DOI `10.25921/7ntx-z961`, 2019-2024, 324,736 fixes):** **REAL.** Along the Florida Current / Gulf Stream core bordering the Triangle's Miami-Bahamas western gateway (`25-30°N, 80.2-79.0°W`), drifters (`161` non-overlapping 72h windows, `70` drifters) have a **median 72h endpoint displacement of `95.8 miles`** (90th-pct **`244.2 miles`**), with **`70.8%`** ending beyond a **50-mile radius** (**`80.3%`** for full-window 15 m drogued drifters) vs. `18.2%` across the calm Sargasso Triangle polygon and `6.1%` (`5.1%` drogued) off California.

## Independent Cross-Lab Referee Sign-Off

- **Claude Opus 5.6:** `VERDICT: ACCEPT` ([reviews/referee_r5_claude.md](reviews/referee_r5_claude.md))
- **Codex GPT-6.3 Astra:** `VERDICT: ACCEPT` ([reviews/referee_r5_codex.md](reviews/referee_r5_codex.md))

## Files & Reproduction

- [REPORT.md](REPORT.md): Full methodology, tables, limitations, and exact numeric reconciliation.
- [results/bermuda_v2_audit.json](results/bermuda_v2_audit.json): Complete machine-readable audit output.
- [raw_sources/SHA256SUMS.txt](raw_sources/SHA256SUMS.txt): SHA-256 hashes for all 165 primary downloaded files.
- `src/download_data.py` -> `src/run_audit.py` -> `src/build_report.py` -> `src/render_cards.py`: Full end-to-end reproduction from public NTSB and NOAA endpoints.

License: CC-BY-4.0. Author: Ricardo Pinho, PhD (`ORCID: 0009-0006-2744-2599`).
