# Blue Hole Hunt | Independent adversarial verdict

**VERDICT: NO_VERIFIED_UNCATALOGED_KARST.** Nine real seafloor lows, two rejected as probable flank scour, seven unresolved, zero demonstrated new karst sinkholes. No whole pit is explained by resampling alone. No individual match to the checked catalog sites was established. Calling this list “verified karst” conflates a bathymetric observation, a geological interpretation and a novelty claim.

C8 is the clearest rejection. C6 is a weaker, threshold-sensitive rejection. C1 and C4 merit the first follow-up if the objective is collapse rather than mapping scour. Neither justifies a discovery announcement. **The West Florida Shelf calibration is wrong geographically.** Two original locations miss the USGS sites by 34.73 and 51.46 km. The corrected tiles still miss the deep shafts.

## Decisions in input order

|ID|Latitude, longitude|Verdict|Decisive evidence and strongest objection|
|---|---|---|---|
|C1|24.773856, −80.419792|REAL_KARST_OR_SCOUR_AMBIGUOUS|Steep, deep, no substantial mound within 500 m. Its 035° axis, floor 150 m southwest of centroid and northeast extension fit current modification. A tiny coverage break cuts the floor. The rest of the bowl is real.|
|C2|24.736945, −80.440848|REAL_KARST_OR_SCOUR_AMBIGUOUS|Deep, steep western margin beside a curved southward trough. East wall much gentler. Scour along an escarpment remains plausible even without a tall isolated mound. A small generalized patch compromises local slopes.|
|C3|24.782429, −80.432097|REAL_KARST_OR_SCOUR_AMBIGUOUS|A high 18.2 m above background sits 150 m SSW. The low wraps its edge, transverse to flow. The depth, steepness and 40.7 m conservative closure rival Marathon. Reject any claim of an isolated flat-terrace pit.|
|C4|24.744468, −80.443346|REAL_KARST_OR_SCOUR_AMBIGUOUS|Best compact footprint, aspect 1.15 and 29.0 m closure for 31.4 m relief. No large residual mound. The angular plan and 99 m southwest floor offset still allow scour.|
|C5|24.773773, −80.435777|REAL_KARST_OR_SCOUR_AMBIGUOUS|A sideways extension, uneven walls and 19.2 m closure weaken a 28.8 m claim. Isolated positive return NW needs checking. No large mound or source break explains it outright.|
|C6|24.738280, −80.491156|CURRENT_SCOUR_MOAT_KILLED|The floor hugs a broad NW bank. Just 18.3 of 31.2 m closes. The east side is gentle and the steep side follows the bank. Prefer flank scour, with lower confidence than C8. A single 2015 survey supplies the entire half-depth footprint within this mosaic.|
|C7|24.712525, −80.481137|REAL_KARST_OR_SCOUR_AMBIGUOUS|Strong scour alternative. A +17.5 m high 182 m SW sits almost directly upstream and the low runs across flow. Yet 18.3 of 21.9 m closes. A pre-existing pit beside a mound remains viable.|
|C8|24.726754, −80.501328|CURRENT_SCOUR_MOAT_KILLED|A south-opening trench along a +20.3 m ridge. Only 7.8 m closes. Its nominal 713 m diameter merges adjoining low terrain. The locally closed core has aspect 4.5.|
|C9|24.357248, −81.831149|REAL_KARST_OR_SCOUR_AMBIGUOUS|A real shallow closed low, 13.7 m closure. The +7.3 m rise 226 m SW and subdued walls fit a small flank hollow too. No collapse-specific morphology.|

“Killed” here rejects the **standalone karst target** on the balance of bathymetric evidence. It does not date erosion, identify a mound's composition, or exclude buried karst. No sonar backscatter, raw soundings, repeat change surface, subsurface profile or imagery of these nine floors was available in the tile set.

![Nine lows and the Marathon control at identical horizontal and colour scales](../figures/astra_morphology.png)

## 1. Pixel provenance and uncertainty

I ran [independent Python code](../scripts/astra_redteam.py) with `.venv/bin/python` on the three native BlueTopo bands and matched contributor values to each TIFF's own XML RAT by field name. C1–C8 are in BF2HB2K7, C9 in BF2H62K6 and Marathon in BF2H92K5. Coordinates were projected into each tile's CRS, then indexed to the containing pixel. Every submitted bottom agrees to 0.01 m. Elevations below are signed grid metres, approximately negative water depth. The tiles carry a NAVD88 label and the source names contain MLLW. No tide conversion was applied. Relative heights are the defensible comparison.

**The 8 m raster is not 8 m independent multibeam evidence.** ID 201386 is W00424_MB_16m_MLLW_3of3. ID 29956 is W00424_4m_MLLW_Xof3.upsampled. Their RAT bathy_coverage values are 1 and 0 respectively. W00406 uses 28685 and 201385 in the same roles. The repeated pattern is typically one 16 m source cell per 2 × 2 raster block, three filled cells. Treating both as measured inflates coverage. Counting every change of ID as a survey break makes virtually every pit look suspect. The 16 m cells are themselves gridded estimates.

Let R be half the submitted diameter. I counted all cells out to 2R and tested every horizontal and vertical pair with both ends inside. Floor is 0–0.5R, wall 0.5–1.25R, rim 1.25–2R. Background is 600–900 m on the two survey families. The JSON includes per-zone ID counts and Band 2 distributions, same-ID steps, cross-ID steps and actual survey changes. Here “16 m” includes only the explicit MB contributors. U is median Band 2 in metres. The residual is the 95th percentile absolute difference of an upsampled cell from the mean of opposite, same-campaign 16 m neighbours along rows, columns or diagonals. It tests local interpolation, not absolute accuracy.

|ID|ID changes / pairs|Floor / rim U, all|Floor / wall / background U, 16 m|Residual m|16 m relief m|16 m cells in half-depth low|
|---|---:|---:|---:|---:|---:|---:|
|C1|6144 / 12264|5.87 / 4.92|2.92 / 2.12 / 1.36|4.32|68.12|420|
|C2|5822 / 11644|5.54 / 4.66|2.34 / 2.00 / 1.32|2.69|56.42|376|
|C3|11464 / 22928|5.71 / 4.94|2.34 / 2.02 / 1.36|3.23|58.24|727|
|C4|4136 / 8264|5.15 / 4.67|1.80 / 1.85 / 1.32|3.13|31.34|274|
|C5|5860 / 11724|5.27 / 4.90|1.67 / 1.31 / 1.25|1.85|28.70|382|
|C6|11729 / 23292|5.22 / 4.52|1.40 / 1.37 / 1.35|1.40|31.28|672|
|C7|5056 / 10112|5.22 / 4.88|2.28 / 2.25 / 1.42|2.10|21.88|323|
|C8|24740 / 49492|4.86 / 4.45|1.30 / 1.43 / 1.21|0.91|22.97|1869, open|
|C9|3664 / 7320|5.11 / 4.81|1.26 / 1.32 / 1.24|1.71|14.76|241|
|Marathon|23868 / 47780|11.10 / 10.25|3.09 / 2.57 / 2.60|1.52|60.99|413|

**Actual defects.** The signed median interpolation residual is only +0.015 to +0.090 m for the nine, yet individual residuals reach 18.83 m at C3. Fine-scale scarps and maximum slopes deserve skepticism. Band 2 varies with source and depth. Dividing relief by mean U does not yield a calibrated detection significance.

* **C1** has seven ID 0 generalization cells and three ID 138028 GMRT cells within the floor zone. At the 16 edges against other products, the maximum step is **30.54 m** about 51 m from the floor point. Maximum floor U is 23.13 m. Only 2 of 120 neighbouring cells around the 16 m half-depth component lack the matching MB ID.
* **C2** has one generalization cell in the floor and nine in the wall. The 16 external edges reach **14.21 m** near 80 m, with maximum floor U 22.67 m. Only 3 of 113 perimeter neighbours lack the matching MB ID. Both pits remain tens of metres deep when restricted to W00424. Neither floor is seamless.
* **C6** has 215 cross-campaign edges starting 184 m from the centre. Median absolute change is 0.89 m, p95 5.49 m, maximum 9.63 m. Across 68 bracketing 16 m pairs, subtracting the mean of the flanking increments leaves a signed median of +0.15 m toward W00406, absolute p95 3.69 m. All 672 half-depth cells and 138 perimeter neighbours are W00406. Its own rim median exceeds its floor minimum by 35.61 m. The seam can affect the flank but cannot explain the basin. The input already lists both campaigns. [W00406](https://www.ngdc.noaa.gov/nos/W00001-W02000/W00406.html) dates to June 2015. Its catalog locality is southwest of Marquesas Keys, geographically surprising here. The ID and dates are from the local RAT, without independent trackline confirmation.
* **C3–C5 and C7–C9** have only the W00424 pair in the nominal floor, wall and rim. Their half-depth perimeter neighbours are all ID 201386. No evidence of a campaign boundary manufacturing those lows. This cannot detect every within-survey processing error.

## 2. Closure, local highs and flow

I used the median W00424/W00406 elevation at 600–900 m as a local background, not a presumed flat terrace. Coverage there ranges from 83.7% to 100%. The 10th–90th percentile spread reaches 34.0 m at C6 and 26.1 m at C8. I also tested 400–600 and 800–1000 m rings and a plane iteratively fitted after trimming large residuals. A 5 × 5 cell median suppresses isolated peaks when measuring positive relief within 500 m. Highs can be banks, ledges or bioherms. The grid cannot determine lithology.

I sampled the 16 m contributor lattice through each minimum, excluding other IDs. The half-depth footprint is the eight-connected region below the midpoint of bottom and background. Diameter is equal-area, aspect and axis come from the covariance of cell centres. Wall slope is p95 of 32 m central-difference slopes near the half-depth boundary, within four grid steps on each side. Only valid MB neighbourhoods enter slopes. The supplied 045° is a test direction in grid coordinates, not a measured local current.

**Escape relief** is the smallest rise required along any eight-neighbour path from the bottom to the 975 m limit. Unlike a maximum in each angular sector it allows a winding escape channel. First value treats contact with unavailable MB data as escape. Second blocks gaps. These are local sensitivity bounds, not confidence intervals. The third value uses all 8 m products. A missing cell inside C1 or C2 can depress the first bound dramatically. The full grid can impose a false dam. The JSON includes 500 and 750 m checks.

|ID|Background / bottom m|Relief m|Escape m, contact / blocked / full|Half diameter m|Aspect|Axis / miss from 045°|Wall p95|
|---|---:|---:|---:|---:|---:|---:|---:|
|C1|−194.7 / −262.8|68.1|19.6 / 58.5 / 55.2|370†|1.58|035° / 10°|38.4°|
|C2|−185.7 / −242.3|56.5|12.3 / 47.9 / 48.0|350†|2.11|159° / 66°|36.1°|
|C3|−199.4 / −257.7|58.3|40.7 / 58.6 / 48.7|487|1.98|140° / 85°|38.2°|
|C4|−184.3 / −215.7|31.4|29.0 / 29.0 / 29.0|299|1.15|093° / 48°|29.1°|
|C5|−194.0 / −222.8|28.8|19.2 / 19.2 / 19.2|353|1.74|110° / 65°|21.0°|
|C6|−184.7 / −215.9|31.2|18.3 / 18.3 / 18.4|468|1.32|151° / 74°|25.3°|
|C7|−195.6 / −217.6|21.9|18.3 / 18.3 / 18.3|324|1.61|129° / 84°|19.4°|
|C8|−183.0 / −206.1|23.0|7.8 / 7.8 / 7.9|781‡|1.27|158° / 67°|19.7°|
|C9|−192.7 / −207.5|14.8|13.7 / 13.7 / 13.8|280|1.46|075° / 30°|11.2°|
|Marathon|−465.9 / −526.9|61.0|41.2 / 41.2 / 41.3|367|1.60|098° / 53°|40.5°|
|Kraken 2-19 vicinity|−199.3 / −247.8|48.5|26.2 / 29.9 / 30.2|530|3.40|014° / 31°|32.2°|

† Internal missing support. ‡ Open at analysis boundary. C8's alternative backgrounds produce diameters of 675–1,128 m and axes of 164° and 040°, both open. Its footprint at half of **escape** relief is only 194 m equivalent diameter and trends 006°. A single aspect ratio for the merged footprint hides the trench.

|ID|High above median / plane m|Range / bearing of high|Area ≥10 m high, ha|Floor offset from centroid m / bearing|NE minus SW elevation m|
|---|---:|---:|---:|---:|---:|
|C1|1.6 / 0.6|497 / 296°|0|150 / 216°|−47.3|
|C2|5.6 / 6.9|499 / 254°|0|88 / 215°|−33.0|
|C3|18.2 / 16.9|150 / 205°|6.53|116 / 231°|−53.6|
|C4|6.3 / 2.8|497 / 273°|0|99 / 231°|−18.0|
|C5|7.4 / 6.7|498 / 186°|0|88 / 229°|−16.4|
|C6|16.9 / 16.1|498 / 323°|21.48|105 / 219°|−29.7|
|C7|17.5 / 19.0|182 / 218°|4.50|85 / 273°|−23.6|
|C8|20.3 / 22.1|418 / 265°|29.68|553 / 340°‡|−18.0|
|C9|7.3 / 9.0|226 / 238°|0|42 / 246°|−8.4|
|Marathon|9.7 / 5.7|499 / 344°|0|85 / 262°|−28.1|
|Kraken 2-19 vicinity|11.2 / 7.3|418 / 306°|0.44|68 / 296°|−13.3|

The last column compares medians in ±30° sectors 96–256 m from the floor. **All nine** are deeper toward the NE there. C1–C6 place the deepest point within 10° of SW from their centroid, yet only C1's major axis is within 15° of NE. This shared asymmetry is striking. Marathon shows the same sign, and the sites share regional terrain, survey processing and selection. No independent-trials significance claim is warranted. Near-circular axes are unstable. [Reed et al. 2005, Table 1](https://sedarweb.org/docs/wsupp/S22_RD11_SinkholesKeys.pdf#page=6) report local currents toward 080° and 090° at A3 and A4. A fixed 045° filter cannot eliminate scour.

**Decision rule and sensitivity.** I rejected a target as probable flank scour where at least 10 ha within 500 m rise ≥10 m above the median, the peak after detrending is ≥10 m, and even blocking gaps leaves <⅔ of apparent relief closed. This is a retrospective screening rule, not a validated genetic classifier. C6 and C8 meet it. This deliberately narrow screen misses the Kraken 2-19 escarpment analogue, which has only 0.44 ha above +10 m. The seven unresolved lows could include further scour. Using the plane for the area test too leaves C8 at 29.0 ha but reduces C6 to 7.5 ha, moving C6 to ambiguous. C3 and C7 have close highs but strong closure. C6's north/east/south/west wall p90 values are 22°/8°/22°/27°, C7's are 6°/7°/22°/18°. Both warrant checking for a steep obstacle side and gentler downstream floor. None requires a complete horseshoe.

### Two controls limit the interpretation

At **24.2555, −80.9045** I recover −525.24 m, and the supplied ±1 km square gives −529.81 m minimum and −469.41 m median. The square includes neighbouring lows. I recentered the comparison on the deepest cell within 350 m, 80 m west and 40 m north. Its 61.0 m relief closely matches the published 61 m at Marathon. Reed's 860 m top width and 610 m base width use different boundaries from the measured 367 m half-depth component. The control does not validate the detector's diameter. See [Reed et al., site descriptions](https://sedarweb.org/docs/wsupp/S22_RD11_SinkholesKeys.pdf#page=13).

For a counterexample I used the [2011 FLoSEE II Leg 2 station table and dive account, pp. 23–25](https://repository.library.noaa.gov/view/noaa/988/noaa_988_DS1.pdf#page=25). Kraken 2-19 visited rock scarps above a depression interpreted as scour, approximately 246 m deep east of Alligator. The deepest cell within 500 m of the reported end position lies 216 m west and 120 m south, at −247.76 m. This is a **local scour analogue**, not proof the ROV passed through that exact pixel. Its steep wall and appreciable closure defeat the proposed shortcut from relief to karst.

![Kraken 2-19 local scour analogue on the same scale](../figures/astra_scour_control.png)

## 3. Excavation, wreck and infrastructure alternatives

|ID|Input diameter m|Along / across 045° span m|Half-footprint deficit, million m³|Isolated peak m|
|---|---:|---:|---:|---:|
|C1|356.2|520 / 328|5.16|0.42|
|C2|346.8|328 / 486|3.75|0.21|
|C3|486.4|373 / 701|7.90|8.28|
|C4|293.3|407 / 362|1.53|0.46|
|C5|347.4|362 / 453|1.93|4.43|
|C6|489.6|419 / 520|3.91|1.14|
|C7|323.0|283 / 430|1.28|1.11|
|C8|712.5|1086 / 1188‡|7.18‡|2.59|
|C9|275.6|305 / 272|0.66|0.54|

Spans use projected cell centres. Deficit sums 256 m² times depth below the local median over the half-depth component. It measures scale, not excavated volume. C8 includes merged terrain. Isolated peak is the largest positive height over **every** 16 m contributor cell in a 48–64 m ring, searching within five grid steps of the footprint with full neighbourhood support.

* **Dredge or borrow pit: very unlikely throughout.** Local background depths span 183.0–199.4 m and bottoms 206.1–262.8 m. Even the shallowest background exceeds the [100 m maximum for a large Boskalis hopper dredger](https://boskalis.com/media/n3llil3y/prins-der-nederlanden.pdf) by 83 m. Combined with the scale and irregular boundaries, routine sand borrowing is a poor explanation. One vessel specification is not a universal engineering limit.
* **Wreck scour: unsupported, incompletely excluded.** The proposed size veto is invalid. [Majcher's shipwreck scour review](https://pure.ulster.ac.uk/ws/portalfiles/portal/104042835/2022MajcherJPhD.pdf#page=16) documents marks extending hundreds of metres. Here the cross-flow spans alone are 272–701 m for the bounded or internally interrupted footprints. C3's strongest compact return is at (+112, −272) m relative to the floor, elevation −185.59 m. C5's is at (−112, +192) m and −193.02 m. Neither is a demonstrated wreck. The JSON flags returns above 4 m for follow-up. The others have ≤2.59 m isolated relief by this test. Small, buried or elongated objects can escape the ring test and 16 m gridding. No wreck register or sidescan clearance is claimed.
* **Oil or gas platform: weak alternative for all nine.** [BOEM's Straits of Florida history](https://www.boem.gov/oil-gas-energy/atlantic-ocs-lease-status-information) places three historic exploration wells near the Dry Tortugas and reports no active leases. The grid gives no positive identification of infrastructure. Depth alone cannot exclude a platform, nor can present lease status clear every historic installation. No point-by-point well registry was supplied.

## 4. Prior art and protection boundaries

WGS84 geodesic distances in km to [Reed et al. 2005, Table 1](https://sedarweb.org/docs/wsupp/S22_RD11_SinkholesKeys.pdf#page=6), cross-checked against the [SAFMC table](https://safmc.net/documents/attach4_ce-ba1_appendices-pdf/#page=32). A3 and A4 are Alligator Bioherms #3 and #4, KW is Key West Bioherm, MS and JS are Marathon and Jordan sinkholes. The last column is the nearest published start or end of Kraken II dives 18, 19, 20 and 26 in the [cruise station list](https://repository.library.noaa.gov/view/noaa/988/noaa_988_DS1.pdf#page=21). Endpoints are sparse samples, never full tracks.

|ID|A3|A4|KW|MS|JS|Nearest endpoint, km|
|---|---:|---:|---:|---:|---:|---|
|C1|12.31|5.15|151.43|75.56|83.51|19 end, 2.27|
|C2|8.41|2.13|148.22|71.08|79.22|18 end, 2.19|
|C3|11.97|4.99|150.52|75.49|83.21|19 end, 3.48|
|C4|8.54|1.67|148.21|71.54|79.57|18 end, 2.00|
|C5|11.05|4.00|149.88|74.51|82.29|19 end, 2.82|
|C6|4.32|3.26|143.37|67.93|75.51|18 start, 2.31|
|C7|3.72|4.21|143.57|66.37|74.36|18 start, 2.51|
|C8|2.68|4.67|142.03|66.29|73.89|20 end, 2.28|
|C9|138.65|145.42|1.62|94.74|81.20|26 start, 3.24|

**The terrain was known. Individual novelty is unproved.** The published coordinates represent summits or bottom observations, not the polygons of whole systems. A4 alone was mapped as an approximately 3 km long feature with depressions on its flanks. A 1.67 km summit separation for C4 cannot clear it of association. Conversely the [cruise description of A4](https://repository.library.noaa.gov/view/noaa/988/noaa_988_DS1.pdf#page=24) places scour to the north and a depression to the south. C4 lies almost due east of the published summit. Similar depths do not establish identity. The multiple sinkholes described around Marathon are tens of kilometres away.

[NOAA W00424](https://www.ngdc.noaa.gov/nos/W00001-W02000/W00424.html) is the September 2011 Nancy Foster survey. [Reed et al. 2013](https://nsuworks.nova.edu/occ_facarticles/110/) establishes regional habitat mapping and dive coverage. Neither the surveyed swath nor a habitat polygon is an inventory of named pits. I screened centres against the [Pourtales Terrace HAPC coordinates in 50 CFR 622.224](https://www.law.cornell.edu/cfr/text/50/622.224), using Mercator straight segments for rhumb lines and approximating the distant southern EEZ return by a chord. **C1–C8 lie inside the screen and C9 is outside**, west of it. This is geographic context only. No point is a demonstrated duplicate of those five sites. An exhaustive gazetteer, unpublished dive logs and all geological inventories were not available. “No checked match” cannot justify “uncataloged.”

## 5. West Florida Shelf calibration audit

**Reject the claim of 100% accuracy.** I reproduced all three original point values, square extrema, medians, drops and ±200 m survey lists to the stored precision. The script's “1 km” is a square extending approximately 1 km each way, clipped by data availability, retaining −2000 < z < −0.5 m. Drop is median minus minimum anywhere in that square. Independent radii of 50, 200 and 1,000 m are in the JSON.

|Site and coordinate source|Latitude, longitude|Tile / grid|Point m|Square min / median / max m|Drop m|Valid / possible|Point ID|
|---|---|---|---:|---:|---:|---:|---:|
|Amberjack input|27.000000, −83.300000|BF2GX2KG / 8 m|−46.12|−46.12 / −46.12 / −44.32|0.00|31602 / 63001|47865|
|Amberjack USGS|27.287400, −83.160300|BF2GX2KH / 8 m|−33.33|−33.92 / −33.42 / −32.63|0.50|63001 / 63001|49511|
|Green Banana input|26.801200, −83.082000|BF2GZ2KG / 8 m|−38.84|−38.85 / −38.84 / −37.94|0.01|63001 / 63001|47865|
|Green Banana USGS|27.137120, −83.439930|BC25Z26M / 16 m|−46.86|−47.92 / −46.68 / −45.91|1.24|15625 / 15625|47865|
|Jewfish input|28.429300, −82.709100|BH4S457J / 4 m|−1.88|−2.96 / −1.49 / −0.63|1.47|185212 / 251001|98062|
|Jewfish CaveAtlas|28.429333, −82.709145|BH4S457J / 4 m|−1.89|−2.96 / −1.49 / −0.63|1.47|185706 / 251001|98062|

* The [USGS field activity descriptions](https://cmgds.marine.usgs.gov/catalog/spcmsc/WFS_Radioisotope_Study.faq.html) identify the actual sampling positions, distinct from nearby control stations. [NOAA's expedition account](https://oceanexplorer.noaa.gov/expedition/20blue-holes/) gives roughly 34 m and 47 m rims, with bottoms deeper than 107 m and around 130 m. The corrected BlueTopo values reproduce rim-scale depths but nothing approaching the bottoms.
* **Amberjack** moves 34.73 km. Its corrected square has 62,992 interpolated [H07793](https://www.ngdc.noaa.gov/nos/H06001-H08000/H07793.html) cells and only nine ID 49487 H07793 cells, dated 1950. All 121 cells within 50 m are interpolated, spanning −33.38 to −33.29 m. The original test also straddles a tile boundary. BF2GX2KH contributes 31,399 valid cells in its corresponding square, with no value at the input point and 0.51 m drop on that side. The published zero is specific to one tile.
* **Green Banana** moves 51.46 km. Its corrected square has 15,619 interpolated cells and six ID 47863 [H08013](https://www.ngdc.noaa.gov/nos/H08001-H10000/H08013.html) cells from the 1952–54 survey. All 29 cells within 50 m are interpolated, spanning −47.01 to −46.70 m. RAT ID 47865 is H08013.interpolated. The smooth-sheet explanation is credible here and the original two input points share that ID.
* **Jewfish** moves only 5.7 m using the [CaveAtlas position and historical dimensions](https://www.caveatlas.com/systems/system.asp?ID=138&co=US). ID 98062 is the 2020 NGS Michael topobathy DEM, RAT dates February–May 2020, consistent with [NOAA lidar metadata](https://www.fisheries.noaa.gov/inport/item/69338). The reported approximately 4.6 m shaft is barely one cell wide. The 489 cells within 50 m of the alternate position range from −1.96 to −1.74 m. The 1.47 m square statistic is no shaft detection. The grid cannot distinguish lack of returns, filtering, infill or registration error.

The defensible null is **no deep shaft resolved at these checked locations in these BlueTopo products**. This does not estimate regional sensitivity. It cannot establish that the WFS lacks holes or validate classification of much larger features in multibeam coverage.

## Reproduction and next discriminating evidence

From the project root run `MPLCONFIGDIR=/tmp/astra_mpl .venv/bin/python scripts/astra_redteam.py`. It regenerates [the measured JSON and decisions](astra_redteam_verdict.json) and both figures. The two input JSON files supply candidate positions, reported scales and control metadata. No detector routine was imported. The JSON preserves tile-specific RAT entries, zero-based rows and columns, sensitivity results and the screening rule. C1–C9 follow input order.

For C1 inspect the original beams across the GMRT patch. For C4 compare the full A4 dive tracks and mapped flank boundaries. For C3 and C5 inspect the compact positive returns in backscatter or imagery. For C6 separate the two source surveys before attributing individual scarps. A collapse interpretation needs evidence such as disrupted or down-dropped strata, breakdown debris or a shaft, alongside tests for current erosion. A named discovery also requires a fuller feature inventory. **Until then the count of verified new sinkholes is zero.**
