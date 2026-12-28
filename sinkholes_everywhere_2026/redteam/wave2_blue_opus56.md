# Blue Team Brief: Wave 2

**Verdict: accept after corrections.** The headline results hold, but seven statements in REPORT.md need fixing.

**Scope:** I recomputed Space from raw catalogs, Air from cached monthly denominators plus the raw severe extract, and reran the Ocean sweep. Land was checked against JSON and code only. OSM, FGS and literature values were not requeried.

## 1. Verified
- **Land:** Millhopper is 33.78 m (110.8 ft), with rim relief of 114.0 to 116.7 ft and a 57.9° maximum wall. Big Dismal is 61.6 ft and the deepest Kentucky doline 85.7 ft. The 29 leads split 3/10/3/13 (10/29 = 34.5%), with zero new discoveries.
- **Ocean:** 57 + 44 = 101 tiles, 1.78 GB. The rerun gave 309 rejections and 3 survivors (77.3, 65.9, 57.2 ft). C1 (68.1 m) and Marathon (61.0 m) match the Wave 1 audit.
- **Air:** 3,666,201 global and 3,339,347 CONUS reports; 19,927 severe/extreme (5.967/1k). ZLA is 17.38/1k (2.91x average) and ZDV 7.85/1k (#7). The Banning cell is 336/4,419 = 76.03/1k (12.7x).
- **Space:** Star-count drops are 99.45, 98.58, 97.72 and 91.52%. SDSS has 805 interior voids, median 150.2 Mly. BOSS has 1,106 clean voids, median 508.3 Mly. Local Void percentiles are 90.2 and 1.2. The conversion is 4.8420 Mly per h⁻¹ Mpc.

## 2. Discrepancies

**Must fix**
1. **BOSS fractions:** the report says 58.6% (δ ≤ -0.80) and 12.8% (δ ≤ -0.90). Raw data and JSON give **57.5%** and **2.7%** (30/1,106).
2. **BOSS void 6142:** the report says z = 0.525, Reff 89.26, 864.4 Mly. Correct values are **0.471, 90.625, 877.6 Mly**.
3. **CONUS turbulence reports:** the report says 1,878,864 and 10.606/1k. Correct values are **1,862,599** and **10.698/1k**.
4. **Cell ranking:** "Identical Top-1/Top-5 ordering at N ≥ 2,000" is false. Only Top-1 is unchanged; cells #2 and #5 drop out.
5. **"309/312 deep depressions (≥ 15 m)":** the 298 floor-provenance rejections were counted before the 15 m test, and 75 of them fall below it. At ≥ 15 m the count is **234/237 (98.7%)**. Candidates were also capped at 12 per tile, and a few are duplicates.
6. **Dry Tortugas pit:** its 19.71 m vertical uncertainty exceeds its 17.4 m drop. The report omits this, so it is not a secure detection.
7. **"Proving" mountain-wave dominance:** PIREP rates do not identify cause. Use "consistent with."

**Minor**
- Black Sink is 13.09 m, not 13.11.
- The JSON note says 88th percentile; its computed field says 90.2.
- The figure is 335,089 B, not 335,900.
- C1's Wave 1 record lists W00424 only, not W00406.
- About 500 km² is nominal tile area; NoData leaves roughly 400 km².
- Blind-sweep land depths use 440 m windows, so they can be lower bounds.
- Air numerators are deduplicated but denominators are not. Without deduplication ZLA (19.72/1k), Banning (86.2/1k) and ZDV at #7 all hold, though ranks 2 to 5 shuffle.

## 3. Why the method is sound
- **Land:** closed-basin escape routing is a defined, repeatable measure. The FGS outage is not counted as zero matches, and no discovery is claimed.
- **Ocean:** the provenance gate removes synthesis fills and survey seams. Survivors stay karst-or-scour ambiguous.
- **Air:** normalization addresses reporting volume. ZLA also leads per turbulence report (49.99/1k) and under the strict severe-only filter (9.65/1k). The report correctly disclaims hazard per flight-hour.
- **Space:** fixed-center drops are disclosed beside refined ones, including Barnard 72's 21.35%. This matters because refined centers are chosen to minimize counts. Dust is distinguished from emptiness, and δmin from void volume.

None of the corrections overturns a realm's main conclusion.
