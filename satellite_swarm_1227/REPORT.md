# Satellite Swarm 1227: Two-Date Sentinel-2 Surface-Change Measurements at Six Sites

**Domain hub:** `rpinho/earth`
**Report date:** 2026-12-27
**Status:** `ACCEPT_WITH_CAVEATS` (cross-lab adversarial audit by `gpt-6.3-astra`, reasoning effort high)
**Audit scope, verbatim:** "Two-date grid measurements. Reject blanket discovery and open-water precision claims."

> **Review status.** "Refereed" here means an adversarial audit by a model from a different lab. It is not human peer review, and no field validation was performed.

## Executive Summary

We measured surface change at six sites using paired Sentinel-2 L2A scenes acquired between 2017 and 2026, then submitted every mask to an independent adversarial audit. The audit reproduced all six masks pixel for pixel. It accepted five measurements (one `PASS`, four `PASS_WITH_CAVEAT`) and rejected the sixth, Lake Marmara, because its later-date class mixes water with vegetation and cannot support a precise open-water loss figure. Lake Marmara is reported below but excluded from all verified totals. The largest verified change is at Lake Abijatta, Ethiopia, where mapped water was more extensive in December 2026 than in December 2017. None of the six sites is unknown globally: the contribution is a set of reproducible, dated area measurements, not site discovery.

**Headline numbers (five verified sites)**

| Quantity | Value |
|---|---:|
| Sites accepted | 5 of 6 |
| Lake Abijatta water gain, opened mask | 91.568 km2 |
| Vegetation loss to pit or bare ground, La Pampa and Merian | 46.464 km2 |
| Engineered footprint, Stargate Abilene and Salar de Llullaillaco (Ganfeng Lithium) | 14.810 km2 |
| Arithmetic sum, as measured | 152.842 km2 |
| Arithmetic sum, with Astra's Merian and Llullaillaco exclusions | 152.777 km2 |

The sums combine unlike processes (water gain, vegetation loss, construction). They are for bookkeeping only and have no single physical interpretation.

## Master Table

Areas are the original pipeline outputs. Audit-adjusted values appear in the site notes. One NFL field is about 5,351 m2, including end zones. Paths are relative to `./`.

| Site | Category | Coordinates (lat, lon) | Dates and scene IDs | Changed area | Primary spectral delta (mean in mask) | Wikipedia / OSM novelty | Astra verdict | Visual path (source stack) |
|---|---|---|---|---|---|---|---|---|
| **La Pampa**, Madre de Dios, Peru | Mining | -12.98, -69.98 | 2017-07-24: `S2A_19LCF_20170724_0_L2A`<br>2024-08-16: `S2A_19LCF_20240816_0_L2A` | 35.751 km2<br>8,834.3 acres<br>6,681.1 fields | NDVI -0.6707 | Wikipedia geosearch 0, title search 0; OSM 6 | `PASS_WITH_CAVEAT` | `raw_sources/la_pampa_peru_stack.npz` |
| **Merian gold mine**, Suriname | Mining | 5.12, -54.55 | 2018-09-07: `S2B_21NYF_20180907_0_L2A`<br>2026-09-02: `S2A_21NYF_20260902_0_L2A` | 10.713 km2<br>2,647.2 acres<br>2,002.0 fields | NDVI -0.6732 | Wikipedia geosearch 1, no dedicated mine article in title results; OSM 25 | `PASS_WITH_CAVEAT` | `raw_sources/merian_suriname_stack.npz` |
| **Stargate / Lancium Clean Campus**, Abilene, Texas, USA | Infrastructure | 32.503, -99.785 | 2023-10-09: `S2A_14SMB_20231009_0_L2A`<br>2026-10-08: `S2B_14SMB_20261008_0_L2A` | 3.196 km2<br>789.7 acres<br>597.2 fields | Albedo +0.1795; NDBI +0.0152 | Wikipedia geosearch 10 (none about the campus), title search 0; OSM 25 | `PASS_WITH_CAVEAT` | `raw_sources/stargate_abilene_tx_stack.npz` |
| **Salar de Llullaillaco (Ganfeng Lithium)**, Salar de Llullaillaco, Argentina | Infrastructure | -24.87, -68.25 | 2020-10-10: `S2A_19JEN_20201010_1_L2A`<br>2026-10-09: `S2C_19JEN_20261009_0_L2A` | 11.614 km2<br>2,869.9 acres<br>2,170.4 fields | MNDWI/NDWI +0.9615 | Wikipedia geosearch 0, title search 1 (company article); OSM 0 | `PASS_WITH_CAVEAT` | `raw_sources/llullaillaco_lithium_ar_stack.npz` |
| **Lake Abijatta**, Ethiopia | Earth change | 7.61, 38.60 | 2017-12-15: `S2A_37NDJ_20171215_0_L2A`<br>2026-12-13: `S2B_37NDJ_20261213_0_L2A` | 91.568 km2<br>22,626.8 acres<br>17,112.2 fields | NDWI +0.6265 | Wikipedia geosearch 1 (dedicated article, 313 words); OSM 1 | `PASS` | `raw_sources/lake_abijatta_ethiopia_stack.npz` |
| **Lake Marmara**, Manisa, Türkiye | Earth change | 38.615, 28.00 | 2017-08-26: `S2B_35SNC_20170826_0_L2A`<br>2026-08-26: `S2A_35SNC_20260826_1_L2A` | 13.191 km2<br>3,259.6 acres<br>2,465.2 fields<br>**Excluded from verified totals** | MNDWI -1.1576 | Wikipedia geosearch 6 (including a dedicated article, 221 words); OSM 1 | **`REJECT`** | `raw_sources/marmara_golu_turkey_stack.npz` |

No rendered image paths were included in the audited metrics record, so the last column points to the source stack for each site.

**Reading the novelty counts.** Wikipedia geosearch used a 10 km radius. Returns of exactly 10 (Wikipedia, Abilene) or 25 (OSM, Merian and Abilene) may reflect query limits and should be read as minimum counts. A sparse search result is evidence of thin coverage in that source, not evidence that a site is undocumented.

## Methodology and Radiometric Harmonization

**Data source.** Sentinel-2 L2A Cloud Optimized GeoTIFFs were obtained through Element 84 Earth Search. Each site uses one earlier and one later scene from the same MGRS tile, clipped to a fixed UTM window. Grids are 10 m, except Lake Abijatta, which is resampled to 12 m.

**Reflectance offset.** Processing Baseline 04.00 and later introduced an additive bottom-of-atmosphere (BOA) offset equal to -0.1 in reflectance. Earth Search items carry the property `earthsearch:boa_offset_applied`, which states whether the offset is already included in the served pixels. Checking this property prevented the pipeline from subtracting 0.1 twice, an error that would have biased band ratios and could have created false change between scenes.

**Control-pixel check.** Astra compared reflectance over 0.49 million to 3.54 million stable control pixels per site and found no gross offset error. Every median band difference is below 0.02 in absolute value, compared with the 0.1 expected from a missed or doubled offset.

| Site | Blue | Green | Red | NIR | SWIR16 |
|---|---:|---:|---:|---:|---:|
| La Pampa | +0.0138 | +0.0090 | +0.0070 | +0.0121 | +0.0048 |
| Merian | +0.0008 | +0.0020 | +0.0028 | +0.0057 | +0.0017 |
| Stargate Abilene | +0.0103 | +0.0076 | +0.0172 | +0.0007 | +0.0194 |
| Salar de Llullaillaco (Ganfeng Lithium) | +0.0000 | +0.0009 | +0.0009 | +0.0008 | +0.0040 |
| Lake Marmara | -0.0133 | -0.0062 | -0.0016 | +0.0133 | -0.0057 |
| Lake Abijatta | +0.0108 | +0.0032 | +0.0018 | -0.0102 | -0.0053 |

This check excludes gross offset errors. It does not remove smaller atmospheric, illumination, or seasonal differences.

**Masking and cleanup.** Scene Classification Layer (SCL) flags removed cloud and shadow. Site-specific index thresholds were then applied, followed by morphological filtering and, where stated, connected-component area filters.

| Site | Change rule | Spatial filter | Clear-sky AOI | Valid area |
|---|---|---|---:|---:|
| La Pampa | NDVI before >= 0.45 and NDVI decrease >= 0.25 | 3x3 opening; clusters >= 0.05 km2 | 95.20% | 380.783 km2 |
| Merian | Same as La Pampa | 3x3 opening; clusters >= 0.05 km2 | 99.51% | 195.049 km2 |
| Stargate Abilene | Albedo after >= 0.18, albedo increase >= 0.06, NDVI after < 0.22, central 3.0 km radius | 3x3 opening and closing; clusters >= 0.05 km2 | 100.00% | 64.000 km2 |
| Salar de Llullaillaco (Ganfeng Lithium) | SCL not snow; MNDWI increase >= 0.18 with MNDWI after > -0.05, or NDWI increase >= 0.18 with NDWI after > -0.05 | 3x3 opening and closing; clusters >= 0.15 km2 | 94.31% | 377.243 km2 |
| Lake Marmara | 2017 basin (SCL water, MNDWI > -0.02, or NDWI > 0.02; >= 2 km2) minus 2026 water (SCL water, MNDWI > 0, or NDWI > 0.05) | 3x3 opening | 99.96% | 323.867 km2 |
| Lake Abijatta | Contiguous 2026 lake (MNDWI > 0.05 or NDWI > 0.08; >= 5 km2) minus contiguous 2017 lake | 3x3 opening | 98.13% | 565.252 km2 |

**Independent reproduction.** Astra's recomputed validity and change masks matched the originals exactly at all six sites: `valid_xor = 0` and `change_xor = 0`. This confirms that the calculation is reproducible. It does not by itself confirm that a spectral class has the correct physical label, as the Lake Marmara result shows.

## Site-by-Site Findings and Adversarial Audit Notes

Block quotes reproduce Astra's caveats verbatim.

### 1. Lake Abijatta, Ethiopia: `PASS`

Mapped water increased from 71.213 km2 on 2017-12-15 to 162.853 km2 on 2026-12-13. The net difference is +91.640 km2 (+128.7%). The morphologically opened gain mask, which is the headline measurement, covers 91.568 km2. The acquisition dates differ by only two days in day of year, which limits seasonal mismatch.

> "The 12 m grid is resampled. Cloud flags near the shore can censor the margin."
>
> "Opened gain differs from net change. Two scenes cannot establish a lasting trend reversal."

**Novelty.** Astra: "Short English article, documented history." The 313-word Wikipedia article still frames the lake as shrinking, whereas this scene pair shows a larger lake at the later date. The two statements can both be true over different periods. The result supports updating the article with a dated area, not declaring a long-term reversal. The scene pair does not identify a cause.

### 2. La Pampa, Peru: `PASS_WITH_CAVEAT`

The mask records 35.751 km2 of strong vegetation loss between 2017-07-24 and 2024-08-16, with a mean NDVI change of -0.6707. The landscape is a known alluvial gold-mining area, but the measurement should be read as vegetation-to-bare-or-pit change within the frame, not as an area attributable only to mining.

> "A 24-day DOY mismatch and river migration confound exclusive mining attribution."
>
> "The scar crosses frame edges. Two scenes cannot isolate the 2019 intervention."

The later scene falls 24 days later in the calendar year. Because the scar is truncated by the frame, the figure is not a total for La Pampa.

**Novelty.** Astra: "Well documented, empty English search." Both Wikipedia searches returned zero results. OSM returned six features, all sampled as "Busqueda de oro". The area has substantial scientific and journalistic coverage.

### 3. Merian Gold Mine, Suriname: `PASS_WITH_CAVEAT`

The original mask measures 10.713 km2 of vegetation loss between 2018-09-07 and 2026-09-02, with a mean NDVI change of -0.6732. Astra identified a 513-pixel (0.0513 km2) candidate at a cloud edge. Applying a 60 m cloud buffer to the later scene gives **10.6616 km2**, the preferred conservative value.

> "A 513-pixel cloud-edge candidate survives. A 60 m later-scene cloud buffer leaves 10.6616 km²."
>
> "The window includes disturbances beyond the industrial mine and truncates southern change."

Commercial production began in 2016, so the 2018 baseline shows an operating mine. The result is subsequent expansion and other disturbance within the window, not total mine footprint.

**Novelty.** Astra: "Documented mine, weak English search." Geosearch returned one article (Pamacca, 4,057 m away). Title search returned related pages, including Newmont and Mining industry of Suriname, but no dedicated mine article. OSM returned 25 features, with all sampled entries tagged as quarry.

### 4. Stargate / Lancium Clean Campus, Abilene, Texas, USA: `PASS_WITH_CAVEAT`

The mask detects 3.196 km2 of new bright, sparsely vegetated surface between 2023-10-09 and 2026-10-08. Mean albedo rose by 0.1795. Mean NDBI changed by only +0.0152, so the detection depends on brightness rather than on a built-up index. The area divides into a core of about **2.78 km2** and three detached patches totaling about **0.42 km2** on adjacent parcels.

> "Removing the 3 km crop has zero effect in-frame. Three detached patches total 0.4158 km² with uncertain attribution."
>
> "Visible brightness misses darker surfaces and cannot establish campus acreage."

The measurement is a bright-surface footprint. It is not a building area, a parcel area, or an indicator of computing capacity.

**Novelty.** Astra: "Well documented, public site plans." The title search returned zero results. The 10 geosearch results concern nearby places, institutions, and radio stations, not the campus.

### 5. Salar de Llullaillaco (Ganfeng Lithium), Salar de Llullaillaco, Argentina: `PASS_WITH_CAVEAT`

The mask measures 11.614 km2 of new water-like surface between 2020-10-10 and 2026-10-09, consistent with evaporation-pond development. The mean index change is +0.9615. Morphological closing restored 44 cloud-masked (invalid) pixels and 88 snow-flagged pixels. Reapplying both exclusions gives **11.6007 km2**, the preferred conservative value.

> "Closing restores 44 invalid pixels and 88 SCL snow pixels. Reapplying both exclusions leaves 11.6007 km²."
>
> "Brine and salt complicate cloud and snow flags. The rule omits other facilities."

The figure describes ponds and similar wet surfaces. It does not measure the full project footprint, including roads, wells, and camps.

**Novelty.** Astra: "Documented project despite sparse search." There are zero Wikipedia articles within 10 km and zero OSM features in the query, the sparsest result of the six. Title search returned only the Ganfeng Lithium company article. Corporate press coverage exists, so the project is under-mapped in these sources rather than unknown.

### 6. Lake Marmara, Türkiye: `REJECT`

The pipeline mapped water-class area falling from 42.844 km2 on 2017-08-26 to 29.234 km2 on 2026-08-26, a net difference of -13.610 km2 (-31.8%). The opened loss mask covers 13.191 km2. **These values are retained for transparency and should not be cited as verified open-water loss.**

> "The retained class mixes dark water and vegetation. A marsh, submerged or floating vegetation and algae cannot be separated reliably."
>
> "The later class is restricted to the old basin. Opened loss differs from the restricted area difference."

The dark center in the 2026 scene is a mix of emergent vegetation or marsh and shallow water. Consequently, 29.234 km2 cannot be treated as remaining open water, and 13.191 km2 cannot be treated as a precise loss. The masks reproduced exactly and the dates share the same day of year, so the rejection concerns the physical interpretation, not the arithmetic. A revised claim would need a separate vegetation class and independent reference data.

**Novelty.** Astra: "Short English article, documented lake change." The dedicated Wikipedia article has 221 words. OSM returned one feature, Tekelioğlu.

## Limitations

- **Two dates only.** Scene pairs measure differences between dates. They do not establish trends, timing, or cause.
- **No field validation.** No confidence intervals or independent accuracy estimates were produced. Decimal places reflect pixel counting, not real-world certainty.
- **Fixed windows.** Change outside each frame is not measured. This matters most at La Pampa and Merian.
- **Limited novelty search.** The queries covered Wikipedia and OSM. They were not a systematic review of scientific, governmental, or local-language sources.

## Reproducibility and Compute Accounting

**Files**

| Item | Location or status |
|---|---|
| Project root | `./` |
| Raw stacks | `raw_sources/<site_id>_stack.npz`, one per site, listed in the master table |
| Scripts | Filenames were not included in the audited record; they should be listed here before release |
| `.npz` hashes | Not included in the audited record; generate them with the command below |

```sh
cd .
shasum -a 256 raw_sources/*_stack.npz | tee raw_sources/SHA256SUMS
```

**Reproduction procedure**

1. Retrieve the listed scene IDs from Element 84 Earth Search.
2. Read `earthsearch:boa_offset_applied` for each item, and apply the BOA offset only if required and not already applied.
3. Clip to the site window and resample to the stated grid.
4. Apply the SCL mask, change rule, and spatial filter from the methodology table.
5. Compare the validity and change masks with the archived result. The expected XOR count is zero for both.
6. For the conservative values, apply the 60 m later-scene cloud buffer at Merian, and reapply the invalid and snow exclusions after closing at Llullaillaco.

**Compute**

| Component | Recorded usage |
|---|---:|
| OpenRouter spend | $0.00 |
| `claude-opus-5-6` scout, input tokens | 6 |
| `claude-opus-5-6` scout, output tokens | 13,015 |
| `claude-opus-5-6` scout, cache-read input tokens | 1,947 |
| `claude-opus-5-6` scout, cache-creation input tokens | 11,005 |
| `claude-opus-5-6` scout, thinking tokens | 5,547 |
| `gpt-6.3-astra` red-team, total tokens | 102,687 |

Scout usage is a snapshot taken before this report was written, so it excludes report drafting. Thinking tokens are listed as recorded and should not be added to output tokens without checking whether they are already included. The $0.00 figure covers OpenRouter only and is not an estimate of total compute cost.