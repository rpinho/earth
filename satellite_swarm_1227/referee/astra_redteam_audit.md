# Astra independent Sentinel-2 referee report

**ACCEPT_WITH_CAVEATS** for a two-date change inventory. All six sets of pixel counts, projected areas, acres and mean index changes reproduce. I reject the quantitative open-water interpretation at Marmara and any claim that the six sites are undocumented discoveries. The strongest result is the expansion of Lake Abijatta between the two December acquisitions. The clearest implementation defect is the return of excluded cloud and snow classes to the Llullaillaco mask.

## Independent measurements

A verdict grades the physical claim described in each section. PASS means the stated two-date result survives the checks. PASS_WITH_CAVEAT requires a narrower label or a correction. REJECT means the reported physical quantity is not identified by the rule. All six computational reproductions pass, including Marmara.

| Site | Output m | Change pixels | Exact grid km² | Acres | Mean index change | Verdict |
|---|---:|---:|---:|---:|---|---|
| La Pampa | 10 | 357,510 | 35.751000 | 8,834.264 | NDVI -0.670728 | PASS_WITH_CAVEAT |
| Merian | 10 | 107,129 | 10.712900 | 2,647.215 | NDVI -0.673172 | PASS_WITH_CAVEAT |
| Stargate Abilene | 10 | 31,959 | 3.195900 | 789.724 | NDBI +0.015240 | PASS_WITH_CAVEAT |
| Llullaillaco | 10 | 116,139 | 11.613900 | 2,869.857 | MNDWI +0.961516 | PASS_WITH_CAVEAT |
| Lake Marmara | 10 | 131,911 | 13.191100 | 3,259.592 | MNDWI -1.157606 | REJECT |
| Lake Abijatta | 12 | 635,886 | 91.567584 | 22,626.843 | NDWI +0.626505 | PASS |

| Site | UTM EPSG | Grid side in pixels / km | Common valid pixels | Before (DOY) | After (DOY) | Signed ΔDOY |
|---|---:|---:|---:|---|---|---:|
| La Pampa | 32719 | 2000 / 20 | 3,807,830 | 2017-07-24 (205) | 2024-08-16 (229) | +24 |
| Merian | 32621 | 1400 / 14 | 1,950,492 | 2018-09-07 (250) | 2026-09-02 (245) | -5 |
| Abilene | 32614 | 800 / 8 | 640,000 | 2023-10-09 (282) | 2026-10-08 (281) | -1 |
| Llullaillaco | 32719 | 2000 / 20 | 3,772,432 | 2020-10-10 (284) | 2026-10-09 (282) | -2 |
| Marmara | 32635 | 1800 / 18 | 3,238,665 | 2017-08-26 (238) | 2026-08-26 (238) | 0 |
| Abijatta | 32637 | 2000 / 24 | 3,925,362 | 2017-12-15 (349) | 2026-12-13 (347) | -2 |

All differences use after minus before. DOY is one-based and includes February 29 in 2020 and 2024. Calendar-day separations within the year are therefore one day smaller in magnitude at La Pampa and Llullaillaco. Even perfect matching leaves interannual rainfall, water management, crop rotation and illumination uncontrolled.

## Reproduction and limits of evidence

Run `.venv/bin/python referee/astra_verify.py` from the project root. The verifier uses the six local `raw_sources/*_stack.npz` files. It imports neither study script. It reconstructs validity from positive NIR and SCL classes 2, 4, 5, 6, 7 and 11 at both dates, then reconstructs each change rule from the five reflectance bands. It uses 3 × 3 minimum then maximum filters for opening, the reverse for closing, zero padding and four-neighbor component labels. Both reconstructed masks have **zero differing pixels** against their respective saved arrays at every site. The saved masks serve only as checks. Refinement overwrote the original sweep masks.

I used float32 normalized differences (denominator increment 0.000001) and float64 accumulation over selected pixels. NDVI uses NIR and red, NDWI green and NIR, MNDWI green and SWIR1, and NDBI SWIR1 and NIR, in that order. Area is pixel count times squared pitch in m², divided by 1,000,000 for km² or 4,046.8564224 for international acres. The study's approximate 247.105 multiplier gives the same tenths of an acre. All tested fields in `results/top6_refined.json` agree at the study's precision with its rounding order. Marmara's exact valid area of 323.8665 km² rounds to 323.867 in the sweep's floating-point multiplication order.

Grid pitch agrees with twice the scout half-width divided by the actual array width and the stored scalar. The 2,000-pixel cap makes Abijatta 144 m² per cell. Using 100 m² would give 63.5886 km². UTM zones were derived from scout centers. I checked dates embedded in sweep scene IDs against date fields and the refined records. The NPZs lack geotransforms, acquisition timestamps, source DNs and processing metadata. These checks establish internal consistency only. Absolute registration, catalog identity and radiometric history remain unauthenticated. Locations quoted below assume the sweep's centered north-up grids. Row and column indices start at zero. Each RGB display uses the same fixed stretch within its comparison.

The source pipeline resamples optical bands bilinearly and SCL by nearest neighbor. [Sentinel-2 L2A band specifications](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) give 10 m for the visible and broad NIR bands and 20 m for SWIR1 and SCL. The extra output samples carry correlated information. Decimal places quantify exact grid arithmetic. They do not measure classification accuracy or compensate for projection scale, mixed pixels or registration errors.

## Adversarial findings

### La Pampa, Peru | PASS_WITH_CAVEAT

**Report vegetation loss within the window.** The 0.45 baseline NDVI floor, minimum 0.25 decline, opening and 500-pixel cutoff yield 64 patches. Before, 356,101 changed pixels were SCL vegetation. After, 319,027 were non-vegetated and 11,194 water. The visible pond and bare-ground mosaic supports a major mining contribution. Yet 3.9871 km² still has NDVI ≥0.40. Raising the baseline to 0.60 and the decline to 0.35 reduces the result to 29.9926 km².

The largest seasonal mismatch coincides with 19,788 selected pixels within 60 m of flagged cloud or shadow. No selected pixel directly carries those flags. Pale deposits can also trigger brightness tests. Selected strips follow the meandering river south of the main disturbed area. Three illustrative bend windows contain 2,291 selected pixels, 669 with later SCL water or positive MNDWI. Bank migration is a plausible alternative there. This sample gives no basin-wide correction. A total of 694 selected pixels touch the frame. The endpoints cannot identify the effect of the 2019 crackdown, prove forest type, or separate all mining from natural channel change.

### Merian, Suriname | PASS_WITH_CAVEAT

**A likely cloud false positive survives the 500-pixel cutoff by 13 pixels.** The same NDVI rule selects 33 patches. The isolated northeastern patch spans rows 255 through 285 and columns 1275 through 1301, centered near 5.158474° N, 54.496839° W. It follows a white plume with an adjacent dark feature over previously green forest. The later scene's only four SCL cloud pixels occupy a tiny hole in this patch. The surrounding 513 selected pixels carry no explicit cloud flag.

![Merian cloud and neighboring shadow with the same patch outlined in red at both dates and the later SCL core in cyan](astra_merian_suriname.png)

Median blue rises from 0.0210 to 0.1394, while NIR rises from 0.2848 to 0.3342. Later visible medians are nearly neutral, NDVI is still 0.391 and just 15 pixels reach blue 0.20. A high-blue rule alone misses much of this feature. A 60 m buffer around later cloud flags removes 134 pixels of the patch before component filtering. The remainder fails the cutoff and the rerun gives **10.6616 km²**, exactly the result of dropping 0.0513 km². Buffering both dates gives 10.3666 km², a sensitivity case that may discard real mine edges. A third clear date would test persistence.

The main pits, dumps and tailings margins show substantial loss. A stricter NDVI pair of 0.60 and 0.35 gives 8.0189 km². The southern change runs off-frame and outlying clearings lack operator boundaries. Attribute the gross loss to the vicinity of Merian.

### Stargate / Lancium, Abilene | PASS_WITH_CAVEAT

**The 3 km radius does not truncate any qualifying cluster in the 8 km frame.** The code comment says 4.5 km. The executed radius is 3.0 km. Removing it changes zero pixels. The farthest selected center under the code's convention is 2,448.1 m away. Correcting the half-pixel center convention changes zero pixels. Radii of 1.5, 2.0 and 2.5 km yield 2.4927, 2.9085 and 3.1959 km² respectively.

![Abilene change outlined in red inside the cyan crop with the three least securely attributed patches numbered](astra_stargate_abilene_tx.png)

Ten components survive. The largest covers 2.0611 km² and follows the hall complex. Three detached patches are especially sensitive to the definition of campus. Distances below are nearest selected pixel centers to the largest component, so smaller patches may lie between them.

| Label | Approximate centroid (lat, lon) | Distance m | km² |
|---|---|---:|---:|
| 7 | 32.493262, -99.764112 | 984 | 0.0743 |
| 9 | 32.484362, -99.789371 | 730 | 0.2260 |
| 10 | 32.485580, -99.780023 | 1018 | 0.1155 |

Omitting these three yields **2.7801 km²**. Their combined 0.4158 km² is 13.0% of the mask. The [city's development plan](https://www.abilenetx.gov/DocumentCenter/View/43785/SP-2026-18-617-FM-2404---Lancium-Building-9--10-PDF#page=20) distinguishes data buildings, utilities, neighboring power works and drainage. A disconnected staging lot could serve the campus. The images and plan do not establish the parcel assignment of all three. Their removal is a sensitivity test, and a parcel overlay would be needed for an ownership claim.

All changed pixels are later SCL 5. The selection uses visible mean ≥0.18, increase ≥0.06 and NDVI <0.22, with opening, closing and a 500-pixel cutoff. The visible mean increases by **0.179485**, while NDBI changes by only +0.015240. The visible mean is a brightness proxy. It omits darker roofs, roads and unbrightened facilities, and can pick up other grading. Tightening the increase to 0.08 gives 3.1238 km². Closing includes 0.1226 km² that fails the initial spectral test. Report bright surface change near the campus. Neither full engineered area nor total land ownership follows from this mask.

### Salar de Llullaillaco (Ganfeng Lithium), Argentina | PASS_WITH_CAVEAT

**Correct the final exclusion step.** The study accepts MNDWI or NDWI increases ≥0.18 with the corresponding later index >-0.05. It initially excludes both dates' class 11 pixels, opens and closes the result, and retains components of at least 1,500 pixels. Closing fills holes. It restores **44 baseline class 8 pixels outside valid** and **88 later class 11 pixels**, disjoint. The claim of zero snow-class pixels fails. These labels may themselves reflect bright salt or pond confusion.

Intersecting the output with validity and both snow exclusions gives **11.6007 km²**. Requiring every retained pixel to pass the initial rule gives 11.6000 km². Omitting closing gives 11.5976 km². Apply hard exclusions after morphology and repeat the size check before publication.

The three patches contain 4,010, 6,211 and 105,918 pixels and trace regular evaporation cells. The later median blue of 0.6802 is extreme, yet NIR is 0.0662 and SWIR1 0.0461. Only 827 of 114,952 visibly bright pixels also meet the high-NIR screen. Later SCL labels 102,640 pixels water. Both spectral branches concur on 11.5696 km² and mean NDWI rises 0.913800. Pond development fits better than a large cloud. The rule measures pond-like conversion and cannot inventory wells, roads, or the entire project.

### Lake Marmara, Türkiye | REJECT for quantitative open-water loss

**The dark center contains both water-like and vegetation-like surfaces.** Accept a decrease in the study's water proxy. The images do not identify 29.2341 km² of open water or a precise percentage of open-water loss. They also contradict a uniformly dry 2026 lakebed.

The baseline accepts class 6, MNDWI > -0.02 or NDWI > 0.02, opens and keeps the largest component ≥2 km². The later test accepts class 6, MNDWI > 0 or NDWI > 0.05 only inside that footprint. It cannot register gains beyond the former shoreline. Baseline 42.8436 minus retained 29.2341 gives **13.6095 km²** (31.7655% decrease). Opening removes 0.4184 km² from that difference to yield **13.1911 km²**. The two numbers answer different questions.

![Marmara baseline outline in yellow, later RGB, later NDVI and two 500 m samples marked in white](astra_marmara_golu_turkey.png)

I used two illustrative 500 m radius disks picked from the dark RGB interior, plus a whole-basin test to limit the effect of sample choice. Each disk has 7,845 pixels. Values below are 2026 medians, except for counts.

| Region (row, column) | SCL 6 / pixels | NDVI | NDWI | MNDWI | NIR | SWIR1 |
|---|---:|---:|---:|---:|---:|---:|
| West (945, 700) | 1,528 / 7,845 | +0.743 | -0.631 | -0.358 | 0.2404 | 0.1127 |
| East (875, 1190) | 7,845 / 7,845 | -0.271 | +0.532 | +0.708 | 0.0117 | 0.0066 |
| Entire retained class | 281,727 / 292,341 | +0.421 | -0.289 | +0.339 | 0.0598 | 0.0137 |
| Retained more than 500 m inside baseline | 190,173 / 197,788 | +0.395 | -0.261 | +0.450 | 0.0608 | 0.0122 |

The west favors vegetation, consistent with emergent marsh. The east has strong open-water evidence. In the entire retained class, **20.0172 km² has NDVI >0.30 and 9.3100 km² exceeds 0.50**. A conservative check requiring SCL 6, NDVI <0.20, NIR <0.05 and SWIR1 <0.03 retains 6.2175 km². That screen can omit shallow or turbid water. Positive NDVI can reflect emergent or floating plants, algal mats and mixed shore pixels. The five bands cannot determine which, or detect all water beneath a canopy.

Independent largest-component tests applied symmetrically to both dates give 37.6871 to 27.5107 km² for SCL 6 alone, 42.7293 to 19.5723 for the Abijatta rule and 42.8117 to 28.6823 for Marmara's later rule. The direction survives, the magnitude depends heavily on classification and connectivity. The 32,089 baseline class 2 pixels in the loss mask merit particular caution. Local reporting [describes renewed inundation in 2026](https://www.aa.com.tr/tr/gundem/marmara-golunde-canlanan-yaban-hayati-icin-denetimler-artirildi/4016772), consistent with some water returning after the earlier dry period. Verify open water, wet vegetation and exposed substrate separately with contemporaneous high-resolution labels, multiple dates and radar before assigning hectares to those classes.

### Lake Abijatta, Ethiopia | PASS for two-date expansion

**Expansion survives every alternative tested.** The largest opened component ≥5 km² with MNDWI >0.05 or NDWI >0.08 grows from 71.213184 to 162.852912 km². Their centroids stay on the central lake. The other lakes at the frame edges do not replace the target. The old mask falls entirely inside the new one. The net gain is **91.639728 km² (+128.6837%)**. A final opening removes 501 cells or 0.072144 km², leaving 91.567584 km². One component contains 635,822 of the 635,886 selected pixels.

SCL water covers 624,287 changed pixels after and zero before. Bright baseline shoreline sediment is plausible given 627,949 baseline class 5 pixels and the ring visible around the old shore. Only 17 changed pixels have later blue ≥0.20. There are 42,128 changed pixels within 60 m of cloud or shadow flags in either date, so the shoreline may be censored. Even deleting all of those pixels from the final mask leaves 85.501152 km². Alternative largest-component gains before final opening are 91.535760 km² for MNDWI alone, 93.879216 for NDWI alone and 99.133920 for class 6 alone. The result contradicts a simple extrapolation of historical shrinkage. Two dates cannot establish a permanent recovery or its cause.

## Cloud, snow and radiometric judgment

Appendices A and B give the numerical tests for every site. Validity systematically retains dark class 2, uncertain class 7 and snow class 11. The term “clear sky” describes a screening rule. The 19,844 and 30,216 common-valid snow labels at Llullaillaco and Merian's visible cloud demonstrate its limits. No changed pixel at any site has SCL 3, 9 or 10. Only Llullaillaco contains class 8 or 11 in the final mask. A nearby flag can indicate true atmospheric leakage or a bright surface mistaken for cloud. The proximity counts are sensitivity indicators, without independent labels for commission or omission error.

**No gross scene-wide 0.10 reflectance shift is evident.** The [L2A processing baseline change](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) corresponds to 1,000 DN at scale 0.0001. The sweep bypasses the listed offset when the Earth Search applied-offset flag is true, otherwise uses asset metadata or defaults. [Element 84's offset discussion](https://github.com/Element84/earth-search/issues/9) documents why this distinction matters. Absolute median control shifts are all below 0.020. La Pampa has a smaller blue shift (+0.0138), and Abilene's red and SWIR1 brighten beyond the selected patches. Neither looks like a uniform single missed or doubled offset.

Clipping and resampling can hide errors. In 2026 Marmara, 20,756 valid blue and 3,740 valid NIR values are at or below 0.0001. Within the retained water class 2.0181 km² has at least one band at that floor. Ratios over dark water deserve extra scrutiny. At Abijatta 1,305 valid later NIR samples reach the floor, with none in the gain mask. The stacks cannot exclude shared offsets or recover values clipped upstream. Archive the original STAC items, band scales, offset flags, transforms and source windows to validate this step independently.

## Novelty audit

**No site qualifies as demonstrably undocumented.** The saved results measure search visibility. The English geosearch returns at most ten geotagged pages within 10 km. The field called title search comes from a five-hit text query using only the name before the first comma. The Overpass query spans ±0.04° per axis, selects a narrow set of way and node tags, omits relations, returns at most 25 objects and samples eight. A name, unrelated place or quarry tag can fill a slot. An empty result says little about local-language sources, satellite studies, permit documents or the freshness of a mapped outline.

| Site | Saved English Wikipedia and OSM evidence | Independent finding |
|---|---|---|
| La Pampa | No hits in either Wikipedia list, six gold-search labels | Well documented. [MAAP's 2019 analysis](https://www.maapprogram.org/lapampa_opermercury/) already presents mining change, imagery and an interactive history. |
| Merian | No direct article in results, unrelated first hit, 25 OSM objects including quarries | Documented industrial mine. The [Merian technical report site map](https://minedocs.com/20/Merian-TR-12312018.pdf#page=182) shows pits, dumps and storage phases. |
| Abilene | No text hits, nearby unrelated pages, 25 OSM objects | Well known. [Crusoe's project account](https://www.crusoe.ai/about/communities/texas/abilene) and the [municipal site plan](https://www.abilenetx.gov/DocumentCenter/View/43785/SP-2026-18-617-FM-2404---Lancium-Building-9--10-PDF#page=1) document construction and lot areas. |
| Llullaillaco | Company result only, zero OSM hits | Sparse in this screen, documented locally. Salta's January 2023 provincial press announcement describes filling the first 50 ha evaporation pond. A later opening date cannot date the first pond. |
| Marmara | 221-word direct article, one OSM place | Stub-length English coverage. [Prior Landsat research](https://dergipark.org.tr/en/pub/tuzal/article/1134783) measures lake change, and the 2026 refilling was publicly reported. |
| Abijatta | 313-word direct article, one named OSM lake | Short English entry. [A 35-year satellite analysis under the spelling Abiyata](https://www.sciencedirect.com/science/article/pii/S2214581824002118) documents historical decline through 2020. The December 2026 endpoint remains a separate observation. |

The exact pair-specific estimates may be useful updates. This search cannot establish priority for any estimate. Word counts refer to the supplied snapshot. “Stub-length” describes brevity and makes no claim about formal Wikipedia quality ratings.

## Publication conditions

1. Preserve the six exact mask areas as reproducible grid statistics. State the signed interval, site window, thresholds and the gross or net definition with each result. Preserve the original and refined masks separately.
2. Reapply hard exclusions after closing, remove or independently verify the Merian plume and separate ambiguous parcels at Abilene. Reclassify Marmara before claiming a quantitative open-water area.
3. Disclose that the sweep ranks candidate pairs from a limited first page and the six sites use tailored rules after screening. The threshold experiments above measure sensitivity. Without independently labeled reference samples, they supply no confidence intervals. Use held-out dates, parcel or concession outlines and stratified validation samples before publishing precise causal or ownership totals.

The companion `astra_verdict.json` includes the raw archive hashes, scene IDs, full histograms, reflectance summaries, component diagnostics and comparison results. The verifier binds the human judgments to those reviewed archives.

## Appendix A. Scene classification and brightness

Exact class counts below are for the common valid mask and the final change mask. Classes appear in the order **2, 4, 5, 6, 7, 8, 11** (dark or topographic shadow, vegetation, non-vegetated, water, unclassified, medium cloud, snow or ice). Every omitted class is zero here, including cloud shadow 3, high cloud 9 and cirrus 10. The JSON provides the full 0 through 11 histograms for both masks and the unmasked grids.

| Site and year | Valid counts in class order | Change counts in class order |
|---|---|---|
| La Pampa 2017 | 20708 / 3171980 / 466894 / 44298 / 103950 / 0 / 0 | 106 / 356101 / 784 / 0 / 519 / 0 / 0 |
| La Pampa 2024 | 7514 / 2872468 / 854940 / 45520 / 27388 / 0 / 0 | 201 / 21297 / 319027 / 11194 / 5791 / 0 / 0 |
| Merian 2018 | 9150 / 1764034 / 148254 / 13216 / 15838 / 0 / 0 | 423 / 105550 / 872 / 0 / 284 / 0 / 0 |
| Merian 2026 | 12250 / 1678564 / 246182 / 8788 / 4708 / 0 / 0 | 3057 / 9610 / 92414 / 1403 / 645 / 0 / 0 |
| Abilene 2023 | 0 / 176020 / 462008 / 256 / 1716 / 0 / 0 | 0 / 16540 / 15353 / 0 / 66 / 0 / 0 |
| Abilene 2026 | 4 / 47048 / 591508 / 412 / 1028 / 0 / 0 | 0 / 0 / 31959 / 0 / 0 / 0 / 0 |
| Llullaillaco 2020 | 3396 / 0 / 3698144 / 11112 / 39936 / 0 / 19844 | 0 / 0 / 115117 / 0 / 978 / 44 / 0 |
| Llullaillaco 2026 | 3828 / 0 / 3601404 / 115672 / 21312 / 0 / 30216 | 0 / 0 / 13411 / 102640 / 0 / 0 / 88 |
| Marmara 2017 | 41284 / 1120556 / 1681604 / 377951 / 17270 / 0 / 0 | 32089 / 12062 / 6 / 83569 / 4185 / 0 / 0 |
| Marmara 2026 | 0 / 1111732 / 1844234 / 282355 / 344 / 0 / 0 | 0 / 64216 / 67695 / 0 / 0 / 0 / 0 |
| Abijatta 2017 | 37808 / 5026 / 3061520 / 766047 / 54961 / 0 / 0 | 41 / 2229 / 627949 / 0 / 5667 / 0 / 0 |
| Abijatta 2026 | 643 / 4937 / 2435314 / 1475444 / 9024 / 0 / 0 | 0 / 0 / 5979 / 624287 / 5620 / 0 / 0 |

Blue and bright counts refer only to changed pixels. B20 and B30 use blue reflectance ≥0.20 and ≥0.30. Bright requires each visible band ≥0.20 and their mean ≥0.25. The last column adds NIR ≥0.30. These are stress tests. Bright roofs, dry sediment, salt and brine can also pass them.

| Site and year | B20 | B30 | Bright | Bright with high NIR |
|---|---:|---:|---:|---:|
| La Pampa 2017 | 0 | 0 | 0 | 0 |
| La Pampa 2024 | 7715 | 0 | 7654 | 7654 |
| Merian 2018 | 0 | 0 | 0 | 0 |
| Merian 2026 | 4441 | 60 | 3437 | 3118 |
| Abilene 2023 | 0 | 0 | 0 | 0 |
| Abilene 2026 | 11169 | 1321 | 10165 | 9538 |
| Llullaillaco 2020 | 49467 | 7782 | 48234 | 48234 |
| Llullaillaco 2026 | 115452 | 113989 | 114952 | 827 |
| Marmara 2017 | 0 | 0 | 0 | 0 |
| Marmara 2026 | 0 | 0 | 0 | 0 |
| Abijatta 2017 | 84166 | 9 | 84127 | 84127 |
| Abijatta 2026 | 17 | 3 | 16 | 14 |

Distances are Euclidean between output pixel centers, to the nearest SCL 3, 8, 9 or 10 in either full scene. Counts are cumulative. Proximity measures exposure to possible leakage. Some flagged cores lie on bright land.

| Site | Overlap | ≤20 m | ≤60 m | ≤120 m | SCL 11 either date in change |
|---|---:|---:|---:|---:|---:|
| La Pampa | 0 | 2371 | 19788 | 59144 | 0 |
| Merian | 0 | 307 | 2230 | 6800 | 0 |
| Abilene | 0 | 0 | 0 | 0 | 0 |
| Llullaillaco | 44 | 1227 | 3830 | 7620 | 88 |
| Marmara | 0 | 19 | 96 | 354 | 0 |
| Abijatta | 0 | 9877 | 42128 | 85767 | 0 |

## Appendix B. Reflectance and offset checks

Common-valid bottom-of-atmosphere reflectance, unitless. Each cell gives P01 / P50 / P99. The JSON also gives these percentiles inside the change mask and floor counts by band.

| Site and year | Blue | Green | Red | NIR | SWIR1 |
|---|---|---|---|---|---|
| La Pampa 2017 | 0.0094 / 0.0156 / 0.1869 | 0.0221 / 0.0348 / 0.2727 | 0.0129 / 0.0205 / 0.3525 | 0.0915 / 0.2484 / 0.3865 | 0.0324 / 0.1354 / 0.3999 |
| La Pampa 2024 | 0.0231 / 0.0302 / 0.1887 | 0.0330 / 0.0446 / 0.2659 | 0.0203 / 0.0282 / 0.3607 | 0.0653 / 0.2640 / 0.3916 | 0.0260 / 0.1426 / 0.4145 |
| Merian 2018 | 0.0167 / 0.0212 / 0.1317 | 0.0325 / 0.0422 / 0.1857 | 0.0162 / 0.0219 / 0.2722 | 0.0839 / 0.2738 / 0.3756 | 0.0472 / 0.1538 / 0.4134 |
| Merian 2026 | 0.0175 / 0.0222 / 0.1920 | 0.0359 / 0.0445 / 0.2451 | 0.0196 / 0.0249 / 0.3026 | 0.0561 / 0.2791 / 0.3809 | 0.0512 / 0.1568 / 0.4481 |
| Abilene 2023 | 0.0253 / 0.0545 / 0.1859 | 0.0454 / 0.0847 / 0.2308 | 0.0383 / 0.1083 / 0.2858 | 0.1486 / 0.2336 / 0.3724 | 0.1524 / 0.2674 / 0.4172 |
| Abilene 2026 | 0.0330 / 0.0703 / 0.2469 | 0.0509 / 0.0986 / 0.3071 | 0.0459 / 0.1411 / 0.3943 | 0.1417 / 0.2348 / 0.4477 | 0.1514 / 0.3003 / 0.4937 |
| Llullaillaco 2020 | 0.0686 / 0.0910 / 0.4492 | 0.0878 / 0.1208 / 0.5075 | 0.1156 / 0.1702 / 0.5735 | 0.1189 / 0.1824 / 0.6033 | 0.0981 / 0.1792 / 0.4888 |
| Llullaillaco 2026 | 0.0683 / 0.0911 / 0.7129 | 0.0874 / 0.1219 / 0.6899 | 0.1157 / 0.1722 / 0.5791 | 0.0591 / 0.1814 / 0.6012 | 0.0433 / 0.1807 / 0.4791 |
| Marmara 2017 | 0.0228 / 0.0635 / 0.1564 | 0.0271 / 0.0983 / 0.2038 | 0.0174 / 0.1078 / 0.2586 | 0.0175 / 0.2778 / 0.5898 | 0.0030 / 0.2551 / 0.4443 |
| Marmara 2026 | 0.0006 / 0.0562 / 0.1507 | 0.0117 / 0.0954 / 0.2143 | 0.0066 / 0.1208 / 0.3035 | 0.0099 / 0.2904 / 0.5297 | 0.0068 / 0.2679 / 0.4476 |
| Abijatta 2017 | 0.0199 / 0.1019 / 0.2077 | 0.0228 / 0.1439 / 0.2792 | 0.0212 / 0.1924 / 0.3370 | 0.0192 / 0.2687 / 0.4075 | 0.0144 / 0.3576 / 0.4881 |
| Abijatta 2026 | 0.0078 / 0.0949 / 0.1973 | 0.0054 / 0.1289 / 0.2467 | 0.0051 / 0.1739 / 0.2980 | 0.0050 / 0.2349 / 0.3755 | 0.0063 / 0.3236 / 0.4548 |

Paired control pixels lie outside the change mask, pass the common validity test and retain the same SCL class 4 or 5. Entries are median per-pixel shifts. Class stability is a rough control for scene-wide additive errors and allows real surface changes within a class.

| Site | Control pixels | Blue | Green | Red | NIR | SWIR1 |
|---|---:|---:|---:|---:|---:|---:|
| La Pampa | 3070523 | +0.0138 | +0.0090 | +0.0070 | +0.0121 | +0.0048 |
| Merian | 1702692 | +0.0008 | +0.0020 | +0.0028 | +0.0057 | +0.0017 |
| Abilene | 487927 | +0.0103 | +0.0076 | +0.0172 | +0.0007 | +0.0194 |
| Llullaillaco | 3537951 | +0.0000 | +0.0009 | +0.0009 | +0.0008 | +0.0040 |
| Marmara | 2099754 | -0.0133 | -0.0062 | -0.0016 | +0.0133 | -0.0057 |
| Abijatta | 2425198 | +0.0108 | +0.0032 | +0.0018 | -0.0102 | -0.0053 |
