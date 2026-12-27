> **Canonical home:** This marine study now lives canonically at **[`rpinho/ocean/rogue_waves_2026`](https://github.com/rpinho/ocean/tree/main/rogue_waves_2026)**. This frozen copy remains in `rpinho/earth` so existing commit and DOI links stay unbroken.

# Six Deep-Water Extreme & Rogue-Wave Candidates in Scripps CDIP 1.28 Hz Buoy Telemetry (2022-2026)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25698947.svg)](https://doi.org/10.5281/zenodo.25698947)

![Ocean Station Papa 24.13 m Rogue-Wave Candidate Blueprint](assets/rogue_wave_blueprint_papa_24m_v3_pal256.png)

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) | **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) | **License:** CC-BY-4.0  
**Date:** December 27, 2026  
**Data Source:** Scripps Institution of Oceanography Coastal Data Information Program (CDIP) THREDDS OPeNDAP (`thredds.cdip.ucsd.edu`, raw 1.28 Hz 3-axis Datawell Waverider displacements)

---

## Summary

We audited raw 1.28 Hz vertical and horizontal buoy displacement records from Scripps CDIP deep-water stations (`depth >= 191 m`, `depth / L0 >= 0.69`) across two non-overlapping scopes:

1. **Scope A (2022 Archive Discovery):** A targeted storm audit of Ocean Station Papa (`166p1_d08`, 4,255 m water depth) identified a **24.13 m (79.2 ft)** individual wave on **2022-10-18 at 17:59:47 UTC**, consisting of a `+13.41 m` crest wall followed 5.47 s later by a `-10.72 m` deep trailing trough ("hole in the sea"), preceded 7.81 s earlier by a `-6.52 m` trough (`H_down = 19.93 m`, `T = 12.50 s` discrete / `12.29 s` interpolated, steepness `H/L0 = 0.099`, `|a_z| = 0.44g`). CDIP `waveTimeBounds` metadata note that this wave occurred inside the **200-second inter-block gap** (`17:56:40-18:00:00 UTC`) between CDIP's 1,600-second (26.67 min) spectral windows and ends before `18:00:00 UTC` (preceding `17:30-17:56:40 UTC` `waveHs = 10.79 m`, `AI = 2.24`; adjacent non-containing `18:00-18:26:40 UTC` sea-state comparison `waveHs = 12.52 m`, `AI = 1.93 < 2.0`). Across all three continuous 30-minute time-domain `H_s = 4*std(z)` windows, the point-estimate abnormality index exceeds 2.0 under zero-upcrossing: **AI = 2.18** (aligned 17:30-18:00 UTC block, `H_s = 11.09 m`), **AI = 2.24** (preceding 30-min window `[t_crest - 1800 s, t_crest]`, `H_s = 10.77 m`), and **AI = 2.05 +/- 0.11** (wave-centered 30-min window, `H_s = 11.78 +/- 0.64 m`). Because Scope A is a targeted archive search, it is not used for occurrence-rate claims.
2. **Scope B (2024-2026 Targeted Storm-Block Sweep, Non-Exhaustive):** An automated OPeNDAP sweep of **53 qualifying 2024-2026 deep-water CDIP deployments** (including `166p1_d10`, counted only in Scope B), capped at the top `max_blocks = 22` non-overlapping 4-hour storm blocks **per deployment** (`waveHs >= 4.0 m`, spaced `>= 4.5 h`). This scanned **513 nominal 4-hour blocks** (`2,052.0` nominal storm-hours; `7,695` full 30-min windows at 15-min hop; mean coverage factor `7,695 * 0.5 / 2,052 = 1.875`), yielding `1,282,324` overlapping wave-in-window zero-upcrossing evaluations (**`~684,000` approximate unique zero-upcrossing waves**, Scope B only, excluding Papa 2022). Using the compound extreme-tail filter `(H_max >= 16.0 m AND AI >= 2.0) OR (AI >= 2.35 AND H_s >= 4.0 m) OR (crest/H_s >= 1.40 AND H_s >= 4.0 m)` (which plausibly accounts for the initial yield of 7 candidates rather than ~35 Forristall-expected up-crossing `AI >= 2.0` waves), 5 curated examples passed all post-audit screens, including a **16.19 m (53.1 ft)** Christmas Eve 2026 wave (`2026-12-24 12:04:12 UTC`, provisional realtime telemetry at Umpqua Offshore, OR, `191 m` depth) with a classic `-7.34 m` preceding "hole in the sea" directly ahead of its `+8.85 m` crest wall (`AI_blk = 2.11`, `AI_pre = 2.28`, `AI_cen = 2.16 +/- 0.09`, exact 1,600 s CDIP `waveHs = 7.97 m`, `AI = 2.03`).

**Key Methodological Disclosures:**
- **Crossing-definition dependence (4 of 6 events):** **Four of the six** events exceed `AI > 2.0` under only one crossing definition: `Papa 2022` passes **only under zero-upcrossing** (`2.18` up vs `1.80` down), while `166p1_d10`, `029p1_rt`, and `139p1_rt` pass **only under zero-downcrossing** (`1.94`, `1.77`, `1.83` up vs `2.13`, `2.07`, `2.11` down). Only `106p1_d27` and `071p1_d25` exceed `2.0` under both. Candidate selection used `H_max = max(H_up, H_down)`, while the sweep trial denominator counts zero-upcrossing waves only.
- **Point-estimate uncertainty (on `AI_cen`):** Propagating block-bootstrap `H_s` SE into `AI_cen` puts **5 of 6 events within 2 SE of 2.0** (only Waimea `106p1_d27` at `2.37 +/- 0.14`, 2.6 SE, clears 2 sigma on `AI_cen`; using the same SE with `AI_blk`, `071p1_d25` sits ~3.0 SE above 2.0). This SE reflects `H_s` sampling variance only (not individual `H` measurement error), and selecting high-AI events introduces upward bias. All six events are therefore classified strictly as **point-estimate rogue-wave candidates**.
- **Statistical context:** Across ~684,000 Scope B waves, a standard Forristall distribution predicts ~35 up-crossing waves above `2.0 H_s` and ~0.6 above `2.35 H_s`; this catalog is **not evidence of anomalous rogue-wave occurrence rates**.
- **Novelty scope:** As of December 27, 2026, targeted searches of Google Scholar, arXiv, *Ocean Science*, *PNAS*, NOAA press releases, and marine news found no prior individual-event report analyzing these six waveforms. (All six postdate FOWD 2021; the 3-day-old Dec 24, 2026 Umpqua wave is provisional realtime telemetry where absence of prior reporting is expected.)

---

## Verified Primary Catalog (6 Deep-Water Candidates, Sorted by Descending `H_max`)

![Six Verified Deep-Water Rogue-Wave Candidates (2022-2026)](assets/rogue_wave_catalog_2022_2026_v1_pal256.png)

| Timestamp (UTC) | Station (Status) | Depth (m) | Trough Order | Crest / Prec / Foll (m) | H_max (m / ft) | H_up / H_dn (m) | AI_up / AI_dn (blk) | AI_blk | AI_cen +/- SE | AI_pre | CDIP 1,600 s waveHs (AI) | T_disc / T_int (s) | Steepness (disc / int) | \|a_z\| (g) | R_orb (RMS) / Phase | SHA-256 Prefix (8) |
|---|---|---:|---|---|---:|---|---|---|---:|---:|---:|---|---|---|---:|---|---|
| **2022-10-18 17:59:47Z** | Ocean Station Papa `166p1_d08` (Archive) | 4,255 | Following (crest -> hole) | +13.41 / -6.52 / -10.72 | **24.13 m (79.2 ft)** | 24.13 / 19.93 | 2.18 / 1.80 | **2.18** | 2.05 +/- 0.11 | 2.24 | 200s gap: 10.79 (2.24) / 12.52 (1.93) | 12.50 / 12.29 | 0.0989 / 0.1024 | 0.44g | 1.24 / 101.9 deg | `d895089e` |
| **2024-09-30 20:30:08Z** | Ocean Station Papa `166p1_d10` (Archive)* | 4,255 | **Preceding (hole -> crest)** | +10.06 / -7.92 / -6.29 | **17.98 m (59.0 ft)** | 16.35 / 17.98 | 1.94 / 2.13 | **2.13** | 2.13 +/- 0.12 | 2.01 | 8.10 m (2.22) | 11.72 / 11.69 | 0.0839 / 0.0843 | 0.48g | 1.24 / 92.7 deg | `33c42928` |
| **2026-11-14 09:38:35Z** | Point Reyes, CA `029p1_rt` (Prov. RT) | 600 | **Preceding (hole -> crest)** | +9.30 / -7.33 / -4.96 | **16.63 m (54.6 ft)** | 14.26 / 16.63 | 1.77 / 2.07 | **2.07** | 2.06 +/- 0.11 | 2.01 | 8.22 m (2.02) | 16.41 / 16.71 | 0.0396 / 0.0381 | 0.24g | 1.23 / 98.4 deg | `b1a6ca6b` |
| **2026-12-24 12:04:12Z** | Umpqua Offshore, OR `139p1_rt` (Prov. RT) | 191 | **Preceding (hole -> crest)** | +8.85 / -7.34 / -5.14 | **16.19 m (53.1 ft)** | 13.99 / 16.19 | 1.83 / 2.11 | **2.11** | 2.16 +/- 0.09 | 2.28 | 7.97 m (2.03) | 13.28 / 13.06 | 0.0588 / 0.0608 | 0.38g | 1.20 / 104.4 deg | `b87e268e` |
| **2026-01-16 11:28:08Z** | Waimea Bay, HI `106p1_d27` (Archive) | 200 | Following (crest -> hole) | +5.48 / -4.10 / -5.67 | **11.15 m (36.6 ft)** | 11.15 / 9.58 | 2.38 / 2.05 | **2.38** | 2.37 +/- 0.14 | 2.48 | 200s gap: 4.39 (2.54) / 4.41 (2.53) | 13.28 / 13.64 | 0.0405 / 0.0384 | 0.25g | 1.23 / 77.0 deg | `3e946853` |
| **2026-05-17 17:00:26Z** | Harvest, CA `071p1_d25` (Archive) | 550 | **Preceding (hole -> crest)** | +5.46 / -5.56 / -3.96 | **11.02 m (36.2 ft)** | 9.42 / 11.02 | 2.02 / 2.36 | **2.36** | 2.23 +/- 0.12 | 2.24 | 4.79 m (2.30) | 10.94 / 10.94 | 0.0590 / 0.0590 | 0.31g | 1.19 / 100.3 deg | `b514ccc4` |

*\*Boundary note: Boundary-straddling waves are assigned to the 30-min UTC block containing the peak crest timestamp. For `166p1_d10` (`2024-09-30 20:30:08Z`, down-crossing `T = 11.72 s`), the wave began near `20:29:59Z` and straddles `20:30:00Z`; the preceding `20:00-20:30Z` block gives `H_s = 8.82 m` (`AI = 2.04`), exceeding `2.0` on both sides. No event reaches `crest / H_s >= 1.25` under the UTC block (max is Papa 2022 at `1.21`; Papa's preceding-window crest ratio is `1.245`). Surface-following buoys can attenuate sharp nonlinear crests compared to fixed laser altimeters such as Draupner (1995).*

---

## Quality Control, Boundary Audit, Descriptive Diagnostics & Referee Attrition

1. **`xyzFilterDelay` & `+/- 65 s` Audit:** Every file used here carries `xyzFilterDelay = 133.3 s`, which was subtracted (`t_utc = xyzStartTime + idx / 1.28 - 133.3 s`). Raw `+/- 65 s` audits of `x, y, z` and `xyzFlagPrimary` around all six events show zero NaNs, zero suspect/fail flags, and zero repeated `(x,y,z)` triples, with peak single-step (`dt = 0.78125 s`) displacements `max(|dx|, |dy|, |dz|)` of `(6.66, 3.83, 5.77) m` (`166p1_d08`), `(4.72, 2.85, 5.16) m` (`166p1_d10`), `(1.11, 3.59, 3.11) m` (`029p1_rt`), `(4.75, 2.51, 4.01) m` (`139p1_rt`), `(2.04, 1.73, 2.02) m` (`106p1_d27`), and `(1.98, 2.51, 2.63) m` (`071p1_d25`). We find no evidence of data splices, gaps, repeated samples, or filter transients near any event.
2. **Deep-water regime & QARTOD:** `depth >= 191 m`, `depth / L0 >= 0.69` (`> 0.5`). `waveFlagPrimary == 1` ("Good"); `xyzFlagPrimary == 2` ("Not Evaluated", standard for CDIP raw `xyz` streams, with zero `3`/`4` flags).
3. **Post-hoc selection & partial rescreening disclosure:** The aligned 30-min UTC-block rule and empirical `0.55g` finite-difference acceleration screen were adopted after independent referee review (not pre-registered), and only the 7 initial Scope B candidates were rescreened under the final rule (not all 513 blocks). Note that `071p1_d25` clears the `>= 2.35` branch only on `AI_blk = 2.36` (`2.23` centered, `2.24` preceding, `2.30` spectral).
4. **Empirical finite-difference acceleration screen (`|a_z| < 0.55g`):** Second central difference at `1.28 Hz` over `+/- 12` samples around the crest stays in `0.24g-0.48g`. Because finite-difference acceleration at `1.28 Hz` underestimates high-frequency acceleration by ~40% at `0.5 Hz`, this is an **empirical screen on finite-difference acceleration that may pass events whose true acceleration exceeds `0.55g`**.
5. **Descriptive 3-axis wave-band RMS ratio (`[0.04, 0.50] Hz`, 30 min):** Defined as the amplitude (RMS) ratio `R_orb = sqrt(var(x) + var(y)) / std(z)` (linear deep-water theory = `1.0`). Tabulated rounded ratios `1.19-1.24` correspond to `42-54%` horizontal variance excess (unrounded `43-55%`), also seen in two non-rogue storm control windows (`1.286` at Papa -2 h; `1.159` at Umpqua -2 h); the cause is left unexplained here. Analytic-signal cross-spectra over `+/- 45 s` yield `77.0-104.4 deg`, which is consistent with propagating surface gravity waves (noting `+/- 45 s` spans neighboring waves).
6. **Low-frequency drift & Miche steepness:** FFT power `< 0.04 Hz` is `0.22%-0.92%` (`< 3.0%`); steepness `H / L0 <= 0.099` (`0.102` interpolated, `< 0.142`).
7. **Provisional realtime commitment:** `029p1_rt` and `139p1_rt` raw 1.28 Hz JSON excerpts were retrieved on **2026-12-27**, are archived in `data/raw_receipts/` with full 64-character SHA-256 digests in `data/SHA256SUMS.txt` (prefixes `b1a6ca6b`, `b87e268e`), and will be rechecked once finalized CDIP archive deployments are published.

### Candidates Excluded During Independent Referee Audit (2 Events)
- **2025-01-06 19:49:12Z (`166p1_d10`, `16.76 m`):** Entered the initial 7 via the first branch (`H_max >= 16.0 m AND AI >= 2.0`) on its overlapping 15-min-hop sweep window (`H_s = 8.00 m`, `AI = 2.095`); excluded under the final aligned UTC-block rule (`H_s,blk = 8.85 m`, `AI_blk = 1.89 < 2.0`; also `AI_cen = 1.89`, `AI_pre = 1.86`).
- **2025-03-27 16:10:04Z (`094p1_d20`, `12.34 m`):** Entered the initial 7 via the third branch (`crest/H_s >= 1.40`) on its overlapping 15-min-hop sweep window (`H_s = 5.30 m`, `crest = +7.70 m`, `crest/H_s = 1.453`, `AI = 2.33`); excluded because it fails both branches of the final UTC-block rule (`H_max = 12.34 m < 16.0 m`; `AI_blk = 2.17 < 2.35`, with the crest branch dropped), and also independently fails the `0.55g` empirical acceleration screen (`|a_z| = 0.70g`).

---

## Repository Contents
- `data/reanalysis_referee_v3.json`: Complete verified metrics, multi-window `H_s` / `AI`, bootstrap SEs, exact `waveTimeBounds` spectral matches, wave-band orbital diagnostics, and SHA-256 checksums.
- `data/raw_receipts/`: Archived raw 1.28 Hz CDIP JSON waveform slices for all 6 primary events (retrieved 2026-12-27).
- `scripts/sweep_unreported_2024_2026.py`: Automated CDIP THREDDS OPeNDAP deep-water storm-block sweeper.
- `scripts/render_blueprint_cards.py`: Reproducible renderer for both `1600x900` lossless `pal256` blueprint PNGs.
- `assets/`: Publication-grade lossless `pal256` PNG visuals (`ratio < 0.22` vs `sips Q85 JPG`).

## Verification & AI Disclosure

This is an unrefereed open-science study directed by Ricardo Pinho and executed with AI research agents. Its internal consistency and framing passed a six-round independent cross-model blind AI referee audit (`claude-opus-5-6`, `VERDICT: ACCEPT` on Revision v6). It is not a peer-reviewed journal article, and the AI audit did not independently re-download raw CDIP telemetry.
