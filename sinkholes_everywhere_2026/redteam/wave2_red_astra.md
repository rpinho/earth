# Red Team adversarial audit, Wave 2

**VERDICT: REJECT**

Wave 2 contains substantial reproducible science, but the current report is not publication-ready. I found multiple numerical contradictions, an invalid ocean rejection denominator, two ocean candidates silently omitted by a search cap, and a significant Gaia aperture-boundary error.

I inspected all requested scripts, all four Wave 2 JSONs, the rendered master figure, the underlying raster and catalog files, the PIREP caches, and the published Wave 1 ocean results. I ran independent, read-only Python checks using the requested virtual environment. No project files were modified.

## 1. LAND

**Assessment: Measurements largely reproduce. Selection and GIS claims need qualification.**

| Claim | Independent finding |
|---|---|
| Millhopper full-tile D4 relief | **110.818 ft**, confirmed directly on the full native raster |
| Millhopper rim p50 / p90 | 114.012 / 116.738 ft, confirmed |
| Millhopper max / p95 slope | 57.858° / 47.276°, confirmed |
| Big Dismal | 18.7831 m, confirmed |
| Black Sink | **13.0918 m**, contradicting 13.11 m in REPORT.md:38 |
| GIS classifications | 3 + 10 + 3 + 13 = 29, confirmed |
| Artificial/suburban fraction | 10/29 = 34.48%, confirmed |
| Actual valid DEM coverage | **401.54 km²** across 501.20 km² of nominal raster footprint |

### Hidden selection and boundary effects

`scripts/analyze_land_wave2.py:326-381` applies a minimum four-pixel coarse component, considers only the first 20 coarse candidates, applies spatial exclusions, measures native relief inside a 440 m window, and stops after six accepted leads.

I reproduced all 29 saved measurements. Removing just the six-lead stopping condition produced **49 qualifying leads** within the existing top-20 searches.

The selected six are not necessarily the six deepest native-resolution depressions. Kentucky alone has an omitted 23.81 m candidate, deeper than five of the six reported candidates.

More importantly, the escape measurement is sensitive to the domain boundary.

| Location | Published local D4 | Independent 1 km window |
|---|---:|---:|
| Magnolia Sink | 8.99 m | 10.20 m |
| KY 37.122314 N | 20.03 m | 35.78 m |
| KY 37.110981 N | 21.07 m | 44.16 m |
| KY 37.117268 N | 26.11 m | 26.11 m |

The larger window may capture enclosing compound basins. These results establish that the claimed Kentucky depth maximum depends materially on the selected domain.

### GIS qualification

- `audit_land_gis_wave2.py:65-93` uses distances to feature centers. A park center within 2.5 km does not establish containment inside a protected polygon.
- OSM pond and residential proximity provide screening evidence. They cannot establish artificial origin.
- The FGS outage is honestly disclosed in REPORT.md. However, **all 29 JSON records retain `fgs_sir_matches_250m: 0`** alongside `HTTP_500_UNAVAILABLE`. These should be null, with Kentucky marked inapplicable.
- The initial nominal Big Dismal anchor resolves to a different 4.66 m depression, which still creates a 350 m blind-search exclusion before the final GIS correction.

The zero newly certified karst discoveries conclusion is appropriate.

## 2. OCEAN

**Assessment: Major methodological failure in a headline result.**

The file inventory checks out. I counted 57 original and 44 additional GeoTIFFs totaling **1,781,287,438 bytes**.

### The 309/312 rejection statistic is invalid

`scripts/analyze_ocean_wave2.py:263-270` increments the legacy rejection counter **before computing native D4 relief**. Consequently, candidates below 15 m enter the purported ≥15 m denominator.

I replayed all 44 tiles with diagnostic counters.

| Processing stage | Count |
|---|---:|
| Coarse connected components | 1,247 |
| Components passing minimum size | 955 |
| Silently truncated by top-12 cap | **620** |
| Candidates examined | 335 |
| Rejected immediately by floor provenance | 298 |
| Of those, actually below 15 m | **75** |
| Modern-floor candidates below 15 m | 23 |
| Native ≥15 m candidate evaluations | **237** |
| Provenance or seam rejections among those | 234 |
| Accepted | 3 |

The comparable rejection fraction is **234/237 = 98.7%**, before candidate deduplication, within the capped search. I found 234 distinct floor locations among the 237 evaluations.

The published 99.0% is arithmetically correct for 309/312, but its scientific denominator is wrong.

### Removing the cap changes the result

I reran the complete Wave 2 scan with only `cands[:12]` changed to `cands`.

**Five candidates passed the existing gate**, including these two omitted candidates.

| Tile | Coarse rank | Drop | Same contributor |
|---|---:|---:|---:|
| BF2HD2KC, Miami | 141 | 22.96 m / 75.3 ft | 88.0% |
| BF2JW2JC, West PR | 18 | 21.93 m / 71.9 ft | 100.0% |

Neither should immediately be promoted to a geological discovery. Both expose further weaknesses in the seam filter.

### The provenance gate does not eliminate seams

I inspected the native contributor arrays and repeated escape routing with foreign contributors treated as missing boundaries.

| Published survivor | Original D4 | Restricted-contributor D4 |
|---|---:|---:|
| BF2JW2JD | 23.57 m | 23.57 m |
| BF2JW2JC | 20.09 m | **13.35 m** |
| BF2GX2K5 | 17.43 m | **0.00 m** |

These are sensitivity bounds, not replacement bathymetric measurements.

The Dry Tortugas candidate is particularly problematic. Its floor directly borders **`H08017.interpolated`, dated 1954**, with an approximately 38 m adjacent elevation discontinuity. Its reported vertical uncertainty is 19.71 m, exceeding its 17.43 m relief.

The additional PR candidate passes with 100% same-contributor basin pixels while touching a 1909 interpolated survey at its boundary. The gate examines basin interiors while missing potentially decisive rim and escape-path seams.

### C1 is not directly comparable

The Wave 2 script hard-codes the published C1 summary at lines 343-353.

The underlying Wave 1 `astra_redteam_verdict.json` gives:

- Floor **−262.82 m**, rounding to −262.8 m.
- Background relief 68.1400 m, or **223.6 ft** at full precision.
- Escape-closure bounds 19.63–58.52 m.
- Marathon background relief 61.0300 m, or 200.2 ft.

My direct application of Wave 2 D4 routing to C1 yielded **55.44 m**, with only **25.1%** of the basin carrying the exact floor contributor ID. Most remaining pixels belong to another product from the same W00424 campaign.

C1 remains a substantial bathymetric depression. The assertion that it is the deepest *single-survey* depression across all 101 tiles is unsupported by the heterogeneous measurements and filters.

## 3. AIR

**Assessment: The principal ranking survives. Several published numbers and interpretations fail.**

I independently aggregated all 36 denominator caches and reprocessed the severe-report CSV. All three saved NPZ grids reproduced exactly.

| Quantity | REPORT.md | Recomputed |
|---|---:|---:|
| Global valid reports | 3,666,201 | 3,666,201 |
| Global turbulence reports | 2,056,943 | 2,056,943 |
| CONUS-box valid | 3,339,347 | 3,339,347 |
| CONUS-box turbulence | 1,878,864 | **1,862,599** |
| Deduplicated severe/extreme | 19,927 | 19,927 |
| Per 1,000 total reports | 5.967 | 5.967 |
| Per 1,000 turbulence reports | 10.606 | **10.698** |
| Half-open severe grid | 19,925 | 19,925 |

### Ranking and rounding corrections

- **ZLA #1 by rate, 17.38/1,000**, confirmed. Wilson interval 16.62–18.18.
- **ZDV #1 by count and #7 by rate, 7.85/1,000**, confirmed.
- ZAB raw rank is **#7**, not #8.
- ZOA raw rank is **#18**, not #13.
- Banning Pass is **336/4,419 × 1,000 = 76.035302**, correctly rounded to **76.04/1,000**. The published 76.03 is a double-rounding error.
- Its Wilson interval 68.58–84.22 and 12.7× comparison reproduce.

The claim at REPORT.md:96 that the top-five ordering survives a 2,000-report threshold is false.

| Rank | ≥1,000 reports | ≥2,000 reports |
|---|---|---|
| 1 | Banning Pass | Banning Pass |
| 2 | Mojave | Santa Ynez |
| 3 | Santa Ynez | Sierra/Reno |
| 4 | Sierra/Reno | Cajon Pass |
| 5 | Appalachian | 35.5 N, 115.5 W |

### Remaining bias and silent filtering

The numerator is deduplicated while the denominator counts raw reports. Before exact deduplication, Banning has 381 qualifying rows, yielding 86.22/1,000. The published statistic is therefore a hybrid measure.

The leading cell remains first under the stricter no-lower-intensity test, at 46.84/1,000. That is useful robustness evidence.

However:

- The rectangular CONUS box includes foreign and offshore reports.
- 39,963 total reports and 659 severe reports lack an ARTCC assignment.
- Both excluded boundary records are at exactly 50° N, 66° W, at the same timestamp. One explicitly says `COR COPY`. The deduplicator retains both because their flight levels differ.
- Only **1 of 336** Banning-cell reports matches the project's explicit mountain-wave/rotor regex. This does not disprove mountain-wave involvement, but it cannot support the report's claim of proving causation.
- The altitude percentages use 18,359 valid altitudes, excluding 1,568 missing or invalid values.

Replace “traffic-normalized” with **“normalized by PIREP volume”** throughout. The Denver solicitation explanation also needs evidence or explicit hypothesis language.

## 4. SPACE

**Assessment: Reproducible catalog reductions, substantial reporting errors, and a real aperture-geometry bug.**

### Gaia DR3

The four reported core counts, fixed-center contrasts, and original refined contrasts reproduce from the TSVs.

However, `analyze_space_wave2.py:107-127` moves the aperture center while continuing to divide the control counts by the full theoretical annulus area.

| Cloud | Control coverage after refinement | Published drop | Area-adjusted estimate |
|---|---:|---:|---:|
| Barnard 68 | 100% | 99.45% | 99.45% |
| Coalsack G2 | 98.30% | 98.58% | 98.60% |
| Barnard 335 | 100% | 97.72% | 97.72% |
| Barnard 72 | **80.59%** | 91.52% | **93.17%** |

For Barnard 72, approximately 19.4% of the control annulus lies outside the downloaded cone. Correcting its geometric area changes estimated background density from 142.66 to 177.01 stars/arcmin² and the binned half-density diameter from 4.5′ to 5.5′.

A larger Gaia query is preferable because the missing region may have different stellar density.

The minimum-count search also has tied optima for Barnard 72 and Coalsack G2. The script silently selects the first grid position.

### SDSS and BOSS

The conversion factor, SDSS interior sample, diameter percentiles, BOSS sample sizes, both BOSS medians, and maximum clean-sample diameter reproduce.

Several other values at REPORT.md:124 directly contradict the raw catalog.

| BOSS quantity | Published | Raw TSV |
|---|---:|---:|
| Interior δmin ≤ −0.80 | 58.6% | **636/1,106 = 57.5%** |
| Interior δmin ≤ −0.90 | 12.8% | **30/1,106 = 2.7%** |
| CMASS South 6142 redshift | 0.525 | **0.471** |
| Effective radius | 89.26 h⁻¹ Mpc | **90.625 h⁻¹ Mpc** |
| Equivalent diameter | 864.4 Mly | **877.6 Mly** |
| Minimum contrast | −0.953 | −0.953 |

The decisive source is `raw_sources/space/mao2017_boss_dr12_voids.tsv:709`.

The `Reff <= Dbound` cut is a reasonable sensitivity filter. Calling this sample definitively “clean interior” overstates what a spherical-equivalent radius can establish about an irregular watershed. [Mao et al. discuss the boundary problem explicitly.](https://arxiv.org/pdf/1602.02771#page=5)

### Local Void

The 60 Mpc conversion to 195.7 Mly and the resulting 90.2nd and 1.2nd percentiles reproduce.

The saved Space JSON nevertheless retains an obsolete **88th percentile** in its narrative note.

[Tully et al. (2019)](https://iopscience.iop.org/article/10.3847/1538-4357/ab2597) give approximate dimensions of 69 × 51 × 60 Mpc at a specified density contour. Treating 60 Mpc as a characteristic scale is reasonable. Its comparison with equivalent spherical diameters needs qualification. Using the published 51–69 Mpc dimensional range moves the SDSS percentile from 70.8 to 97.0.

## 5. Master figure and presentation

I inspected the actual rendered PNG as well as `render_master_v3.py`.

- Panel 2 repeats the invalid 309/312 statistic and labels the terrain “Seafloor Karst” despite unresolved geological origin.
- Panel 3 correctly uses the half-open NPZ grid. Its three annotated cells are ranks **1, 4, and 10**, despite the source comment describing the top three.
- The air map displays 629 eligible cells containing 3,164,957 reports and 17,871 severe reports. The displayed national reference uses the larger inclusive box. Distinguish these populations.
- The air color scale saturates at 35/1,000, visually compressing the difference between the two highest cells.
- Panel 4's 41,322 stars are the plotted square subset of Barnard 68's 56,403 G-band sources. This is legitimate, though the subset should be labeled.
- The renderer's claim of zero hard-coded numbers is false. The ZDV rate, 12.7× multiplier, tile counts, and several other annotations are literals.
- The actual indexed PNG is **335,089 bytes**, versus 335,900 in REPORT.md:135. The temporary comparison JPEG is unavailable for independent ratio verification.
- **Em dash audit passed.** No literal or escaped em dashes were found in the requested report, scripts, or Wave 2 JSONs.

## Final court disposition

### BLOCKING

1. **Ocean rejection denominator.** Recompute after applying consistent native-depth and geometry criteria, with candidate deduplication.
2. **Ocean completeness.** Remove or disclose the top-12 cap and reconcile the two additional qualifying candidates.
3. **Ocean provenance.** Audit rim and escape-path contributors, downgrade the Dry Tortugas result, and harmonize C1 comparisons.
4. **Air correctness.** Repair the turbulence denominator, derived rate, raw rankings, threshold sensitivity statement, and Banning rounding.
5. **Air interpretation.** Remove unsupported traffic-bias elimination and mountain-wave causation claims.
6. **Space correctness.** Replace the erroneous BOSS fractions and ID 6142 properties.
7. **Gaia geometry.** Resolve clipped control annuli and recompute affected contrasts and diameters.
8. **Publication artifacts.** Regenerate the figure and reconcile the report against the corrected machine-readable outputs.

### NON-BLOCKING

- Correct Black Sink's metric relief.
- Distinguish nominal land footprint from valid coverage.
- Disclose local escape-window sensitivity and coarse candidate selection.
- Replace unavailable FGS numeric matches with null values.
- Qualify OSM proximity classifications and protected-area containment.
- Document altitude exclusions, ARTCC coverage, deduplication differences, and selected-cell uncertainty.
- Remove the stale Local Void percentile and qualify its dimensional comparison.
- Correct figure metadata and hard-coded annotation claims.

**Red Team recommendation:** Return Wave 2 for targeted correction and mandatory re-audit. Preserve the validated Millhopper measurements, the ZLA/ZDV ranking reversal, the leading Banning cell, the SDSS statistics, and the conservative zero-discovery conclusion.

**VERDICT: REJECT**