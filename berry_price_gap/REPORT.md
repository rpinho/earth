# Do Swedish wild bilberry price premiums survive matching?

Unrefereed open-science study. Data snapshot: 27 December 2026. All calculated figures come from `results.json`.

## Summary

**The frozen test returns a null: it cannot be run on the retrieved data and the ten Mathem product pages we read.** It needs ten retail lots matched to first sales. We found zero. We could retrieve prices for only four frozen Swedish wild listings, all at Mathem. ICA refused access and we did not query Willys. For Coop, Hemköp and City Gross, no price matched in the visible page text after stripping scripts and tags. A price that a script loads or stores would be missed, so four is what this method could see. Other shops may display prices in a full browser. Even if every one of the four counted as a pair, that is four of ten.

What the retrieved data do show:

1. **The striking price gap compares different fruit.** Fresh blueberries (2 listings) cost 2.05 times as much per kilo as frozen wild Swedish bilberries (4 listings). The fresh ones are imports from Morocco and South Africa. Among frozen berries the order flips: the median wild Swedish listing (of 4) costs 1.65 times the median cultivated one (of 2). Three of the four wild Swedish packs are organic. The one that is not gives 1.68, so the direction also holds for that pack. These ratios describe class medians. Origin, brand and pack size differ too.
2. **Frozen wild Swedish bilberries sell for 5.79 times the 2025 Finnish picker price, before VAT.** The ratio is 3.75 against Swedish import values. These are benchmark ratios, not margins. The gap has to cover cleaning, freezing, packing, transport, storage and retail, and we found no public source for those costs.
3. **Finnish picker prices for berries rose 75.4% in 2024-25 against 2022-23, while mushrooms moved -0.4%.** The contrast between the two is +76.0%, the largest of 23 two-year windows since 2000. It weakens with a longer baseline: +44.7% and second of 20 windows with five years, +35.5% and fourth of 15 with ten. We chose this comparison after a pilot had seen the series, so its p values are descriptive.
4. **The cause cannot be separated.** The jump came in 2024: bilberries rose from 1.40 to 2.31 EUR/kg. That followed the September 2023 inspections in an alleged cartel case and the Thai visa suspension of March 2024. Prices then stayed high in 2025 (2.39 EUR/kg), after a seasonal employment rule took effect on 17 February 2025. That rule was not yet in force during the 2024 harvest season; anticipation effects cannot be assessed with these data. We make no causal claim and no collusion claim.

## 1. The question and the frozen bar

The test was fixed on 19 December 2026 (02:17 UTC), eight days before this snapshot. The full text is in [PROTOCOL.json](PROTOCOL.json). It asks: "Do Swedish wild bilberry retail price premiums persist after matching species, season and processing?"

- **Metric:** median matched retail to first-sale price ratio per kilogram.
- **Bar:** "Require ten matched pairs and a lower confidence bound above one after documented costs. No inference about collusion from prices alone."
- **Sealed test:** new Swedish lots from the 2027 harvest. This study did not touch it.

| Requirement in the frozen bar | Needed | Found | Met |
|---|---:|---:|---|
| Retail lots matched to a first sale by species, season, processing and weight | 10 | 0 | No |
| Documented costs between picker and shelf | yes | none found | No |
| Lower confidence bound above one | above 1 | not computed | No |

| Context (not in the frozen bar) | Found |
|---|---:|
| Frozen Swedish wild listings with a price we could retrieve, the best case if each counted as a pair | 4 |
| Fresh Swedish wild bilberry listings among the ten Mathem pages | 0 |

**No parser counted the two zeros.** The ten pages were inspected by the AI research agent directly from the saved product page text (not yet independently re-audited by a human). The zeros are tied to the SHA-256 of those pages and of the URL list. If any of them changes, `analyze.py` reports `null` instead of zero. None of the ten pages states a harvest year, a lot or a purchase price. Both fresh packs are imports, from Morocco and South Africa.

**Verdict: null for lack of data.** This is not evidence that the premium is absent. We did not compute a confidence bound, because four listings from one shop set against national averages are not a sample of matched lots.

Three things are missing from the retrieved data. The ten Mathem product pages we read do not state harvest year or lot. We found no public Swedish first-sale price series. The Finnish survey we retrieved stops at the 2025 harvest. Other shops may display prices in a full browser, and we did not read those pages that way.

### What was fixed in advance, and what was not

Only the matched-pair test is in [PROTOCOL.json](PROTOCOL.json). The berry and mushroom comparison in section 4 was specified later, after an earlier pilot had already looked at the same Finnish series. Read its p values as descriptive.

The pilot began just before the test was fixed. By then it had fetched four of the ten Mathem listings used here, with their prices (9893, 9173, 13435 and 5457), so the protocol was not written blind to the shelf gap.

`PROTOCOL.json` carries a SHA-256 of the protocol text, and `analyze.py` checks it. A checksum inside the same file detects accidental changes. It does not prove when the text was written. We did not register the protocol with an outside service, so its date rests on our own record.

## 2. Data

| Source | Used for |
|---|---|
| [MarSi 2025](https://www.ruokavirasto.fi/globalassets/tuet/elintarvikkeet/marsi-raportit/marjojen-ja-sienten-kauppaantulomaarat-2025-raportti.pdf), Finnish Food Authority | Prices paid to pickers and volumes sold, 2000-2025 |
| [MarSi 2024](https://www.ruokavirasto.fi/globalassets/tuet/elintarvikkeet/marsi-raportit/marsi-2024-raportti.pdf) and the [2017 appendix](https://www.ruokavirasto.fi/globalassets/tuet/elintarvikkeet/marsi-raportit/marsi-2017-raportin-liitteet.pdf) | Labour facts and a volume cross-check |
| [Eurostat Comext DS-045409](https://ec.europa.eu/eurostat/web/international-trade-in-goods/database) | Import and export unit values for Sweden and Finland |
| [ECB reference rates](https://data.ecb.europa.eu/) | EUR to SEK. Annual averages for yearly figures (11.4325 in 2024, 11.0663 in 2025). Monthly averages for the trade windows, for each month from October 2025 to September 2026 |
| [Mathem](https://www.mathem.se/) product pages | Ten shelf prices on 27 December 2026 |
| [Swedish government](https://www.regeringen.se/pressmeddelanden/2026/09/livsmedelspriserna-sjonk-med-55-procent-efter-halveringen-av-matmomsen/) | Food VAT rate |

**VAT is 6%, not 12%.** Sweden cut food VAT from 12% to 6% for 1 April 2026 to 31 December 2027. We remove 6% from the December 2026 prices. Tables also show what 12% would have given.

**MarSi prices** are what pickers receive, with no VAT and no buyer commission. The survey is voluntary. In 2025 it used purchase data from 38 firms.

**MarSi volumes before 2009** appear only as labels on bar charts in the reports we used. We read those labels from the PDF. They match the printed tables for all six species in 2015-2025, and for bilberries in 2009-2015.

**Two misprints in the source reports.** Page 30 of MarSi 2025 lists the 2025 cloudberry price as 83.0. That number is income in thousand euros, and the price is 13.85. Page 14 of the 2017 appendix prints euros in its 2017 kilogram column for bilberries. We use neither.

## 3. Retail against first sale and trade values

### 3.1 The shelf on 27 December 2026

| Item | Brand | Type | Pack (g) | SEK | SEK/kg | Without 6% VAT | If VAT were 12% |
|---|---|---|---:|---:|---:|---:|---:|
| [9893](https://www.mathem.se/se/products/9893-blabar-klass1/) | none stated | Fresh, cultivated import | 125 | 42.95 | 343.60 | 324.15 | 306.79 |
| [15864](https://www.mathem.se/se/products/15864-blabar-klass1/) | none stated | Fresh, cultivated import | 300 | 96.95 | 323.17 | 304.87 | 288.54 |
| [9173](https://www.mathem.se/se/products/9173-magnihill-blabar-frysta/) | Magnihill | Frozen, wild, Swedish | 500 | 82.95 | 165.90 | 156.51 | 148.12 |
| [13435](https://www.mathem.se/se/products/13435-magnihill-blabar-frysta-eko-krav/) | Magnihill | Frozen, wild, Swedish | 250 | 49.95 | 199.80 | 188.49 | 178.39 |
| [6588](https://www.mathem.se/se/products/6588-garant-eko-blabar-eko-krav-fryst/) | Garant Eko | Frozen, wild, Swedish | 225 | 35.00 | 155.56 | 146.75 | 138.89 |
| [69936](https://www.mathem.se/se/products/69936-finnerodja-vilda-blabar-eko-krav-fryst/) | Finnerödja | Frozen, wild, Swedish | 1000 | 159.00 | 159.00 | 150.00 | 141.96 |
| [8915](https://www.mathem.se/se/products/8915-eldorado-blabar-frysta/) | Eldorado | Frozen, wild-picked, made in Poland, berry origin not stated | 450 | 47.95 | 106.56 | 100.52 | 95.14 |
| [5457](https://www.mathem.se/se/products/5457-garant-blabar-frysta/) | Garant | Frozen, type and origin not stated | 225 | 29.95 | 133.11 | 125.58 | 118.85 |
| [64825](https://www.mathem.se/se/products/64825-eldorado-odlade-blabar-frysta/) | Eldorado | Frozen, cultivated, made in Poland | 500 | 41.95 | 83.90 | 79.15 | 74.91 |
| [5578](https://www.mathem.se/se/products/5578-garant-stora-blabar-odlade-frysta/) | Garant | Frozen, cultivated, made in Poland | 225 | 25.50 | 113.33 | 106.92 | 101.19 |

**How the ten were chosen.** We screened all 113 product URLs in Mathem's sitemap with "blabar" in the address. We kept every pack of plain whole berries, fresh or frozen, with nothing else in it. That left 10 and excluded 103:

| Reason for exclusion | Entries |
|---|---:|
| Mixed with other fruit (items 8057, 9374, 9439) | 3 |
| Dried or freeze-dried (items 2387, 67575) | 2 |
| Blueberry only as an ingredient, flavour or scent: dairy, jam, drinks, cereal, baby food, sweets, tea, soap | 98 |

The AI research agent sorted the entries from their URLs, and the excluded pages were not saved. The reasons were written down after the selection. A product without "blabar" in its address would be missed. The full URL list is in `data/mathem_sitemap_blabar_urls.txt`. The sorting holds only for that exact list. If its SHA-256 changes, `analyze.py` marks the list as unreviewed and reports `null` for the exclusions.

Types follow the wording on each page. Five points matter:

- Item 15864 does not say it is cultivated. We infer that from its South African origin.
- Item 6588 is classed as wild from "plockade i svenska skogar" (picked in Swedish forests). The page never uses the word wild, and its text on the KRAV label says the berries are "odlade" (grown) in a sustainable way. We read that as general label text. Without this item, the wild to cultivated ratio in section 3.2 is 1.68 instead of 1.65.
- Item 6588 was also on offer. Its regular price was 39.50 SEK, or 175.56 SEK/kg.
- Item 8915 is wild-picked and made in Poland. The page does not say where the berries grew.
- Item 5457 says it was made in Sweden. It does not say where the berries grew or whether they were wild.

**Other shops.** For Coop, Hemköp and City Gross, no price matched in the visible page text after stripping scripts and tags. That visible text does not mention blueberries at all, so these look like page shells that a script fills in later. `analyze.py` does not run the scripts or search inside them, and a normal browser may well show a price. The count of four listings has to be read with that in mind. ICA refused the request with HTTP 403. Willys limits robots to morning hours, so we did not request product pages. We did not work around any of these.

### 3.2 How much of the raw gap is a mismatch

| Comparison, class medians | Listings | Ratio |
|---|---:|---:|
| Fresh cultivated import over frozen wild Swedish (the raw gap) | 2 and 4 | 2.05 |
| Fresh cultivated import over frozen cultivated (also changes origin, freight and pack size) | 2 and 2 | 3.38 |
| Frozen cultivated over frozen wild Swedish (also changes origin, organic status, brand and pack size) | 2 and 4 | 0.61 |
| **Frozen wild Swedish over frozen cultivated** | 4 and 2 | **1.65** |

The second and third rows multiply to the first. VAT has no effect here, because it cancels when one shelf price is divided by another.

In these class medians, the raw gap appears between fresh and frozen, not between wild and cultivated. **That describes the medians. It does not show what causes the gap**, because each step changes several things at once:

- **Fresh against frozen** also changes origin, freight and pack size.
- **Wild Swedish against cultivated** also changes origin, organic status, brand and pack size.

**Organic status.** Three of the four Swedish wild listings are organic, and neither cultivated pack is labelled organic. The one Swedish wild pack that is not organic (item 9173) gives 1.68. That is a single pack, so it supports the direction and not the size.

**Pack size.** The fresh packs are 125 and 300 g, the frozen cultivated ones 225 and 500 g, and the frozen wild Swedish ones 225 to 1,000 g. At equal pack size the wild pack still costs more: 1.98 times at 500 g (9173 over 64825) and 1.37 times at 225 g (6588 over 5578). Each is a single pair. The first compares two brands. The second compares an organic pack on offer with one that is not organic.

**The direction is the same in all 8 pairs of these two classes.** The cheapest of the four frozen wild Swedish listings costs 155.56 SEK/kg, and the dearer of the two cultivated ones costs 113.33. One wild-picked pack costs less than that: Eldorado 8915, at 106.56 SEK/kg. Its page does not state where the berries grew, so it sits outside the Swedish wild class and is in none of the 8 pairs.

Within one brand, frozen wild-picked berries cost 1.27 times cultivated ones at Eldorado. At Garant the ratio is 1.37, or 1.55 at the regular price. The Garant wild pack is organic and the cultivated one is not, and the Eldorado wild pack has no stated berry origin. The two Eldorado packs also differ in size, 450 and 500 g.

### 3.3 Frozen wild Swedish bilberries against benchmarks

The median Swedish wild price is 162.45 SEK/kg with VAT, and 153.25 without.

| Benchmark | Months with data | Tonnes | SEK/kg | Median ratio | Range over 4 listings | If VAT were 12% | Gap, SEK/kg |
|---|---:|---:|---:|---:|---:|---:|---:|
| Finnish picker price 2025, all bilberries | n/a | n/a | 26.45 | 5.79 | 5.55 to 7.13 | 5.48 | 126.81 |
| Finnish picker price 2025, uncleaned | n/a | n/a | 26.12 | 5.87 | 5.62 to 7.22 | 5.55 | 127.14 |
| Finnish picker price 2025, cleaned | n/a | n/a | 39.79 | 3.85 | 3.69 to 4.74 | 3.64 | 113.46 |
| Finnish picker price 2024, all bilberries | n/a | n/a | 26.41 | 5.80 | 5.56 to 7.14 | 5.49 | 126.85 |
| Swedish imports, world, Oct 2025 to Sep 2026 | 12 of 12 | 3,656 | 40.83 | 3.75 | 3.59 to 4.62 | 3.55 | 112.42 |
| Swedish imports, world, Jul to Sep 2026 | 3 of 3 | 630 | 49.97 | 3.07 | 2.94 to 3.77 | 2.90 | 103.28 |
| Swedish imports, from Finland, Oct 2025 to Sep 2026 | 12 of 12 | 1,425 | 34.38 | 4.46 | 4.27 to 5.48 | 4.22 | 118.87 |
| Swedish imports, from Finland, Jul to Sep 2026 | 3 of 3 | 99 | 49.72 | 3.08 | 2.95 to 3.79 | 2.92 | 103.53 |
| Swedish exports, world, Oct 2025 to Sep 2026 | 12 of 12 | 3,498 | 57.73 | 2.65 | 2.54 to 3.27 | 2.51 | 95.52 |
| Swedish exports, world, Jul to Sep 2026 | 3 of 3 | 956 | 64.21 | 2.39 | 2.29 to 2.94 | 2.26 | 89.04 |
| Finnish exports, world, Oct 2025 to Sep 2026 | 12 of 12 | 2,914 | 45.23 | 3.39 | 3.24 to 4.17 | 3.21 | 108.02 |
| Finnish exports, world, Jul to Sep 2026 | 3 of 3 | 561 | 37.06 | 4.14 | 3.96 to 5.09 | 3.91 | 116.19 |

The picker prices are yearly averages, so they have no month count. All eight trade windows have data for every month. The thinnest is Swedish imports from Finland in July to September 2026, at 99 t.

Every listing sits above every benchmark. The lowest ratio is 2.29. Some gap is expected for a product that has been cleaned, frozen, packed and delivered. The data cannot say how much, so this does not show an excess margin.

The same numbers as a cascade:

| Step | Ratio |
|---|---:|
| Fresh cultivated import, shelf price inc. VAT, over 2025 picker price | 12.61 |
| Switch to frozen wild Swedish (processing, species, origin, freight, organic status, brand and pack size) | 6.14 |
| Remove 6% VAT | 5.79 |
| Use the picker price for cleaned berries | 3.85 |
| Use the Swedish import unit value, Oct 2025 to Sep 2026 | 3.75 |
| Use the Swedish export unit value, Oct 2025 to Sep 2026 | 2.65 |

**The headline ratio falls from 12.61 to 3.75 as the comparison gets fairer.** The largest step, from 12.61 to 6.14, changes several things at once: fresh to frozen, cultivated to wild, origin, freight, organic status, brand and pack size. The frozen cultivated median stands at 3.73 on the same scale. So the class medians go down from 12.61 to 3.73 between fresh imported and frozen cultivated, and up from 3.73 to 6.14 between frozen cultivated and frozen wild Swedish. In class medians, the fall appears in the fresh-to-frozen step. This is a description of the medians and not a causal split. It does not show that freezing lowers the price or that being wild raises it.

The last row uses export values, which are higher and may include packed goods.

What fills the remaining gap is known by name but not by amount. The Swedish Competition Authority lists buyer commission, transport, cleaning, overheads and profit on top of the picker price ([decision 586/2023](https://www.konkurrensverket.se/globalassets/dokument/konkurrens/beslut/avskrivningsbeslut/23-0586.pdf), paragraphs 20 and 28).

### 3.4 Trade unit values

Each cell shows tonnes, EUR/kg and SEK/kg in brackets. Partner is the whole world. Flows under 0.5 t round to 0 t, and we give no unit value for them (n/a).

**Frozen wild bilberries, CN8 08119050**

| Year | Sweden imports | Sweden exports | Finland imports | Finland exports |
|---|---:|---:|---:|---:|
| 2019 | 2,820 t, 3.00 (31.8) | 3,222 t, 3.34 (35.4) | 1,314 t, 3.30 (35.0) | 1,823 t, 3.26 (34.6) |
| 2020 | 2,503 t, 2.92 (30.6) | 3,847 t, 3.55 (37.2) | 1,869 t, 3.04 (31.9) | 903 t, 3.29 (34.5) |
| 2021 | 1,780 t, 2.99 (30.3) | 6,026 t, 3.51 (35.6) | 1,887 t, 3.44 (34.9) | 2,136 t, 2.14 (21.8) |
| 2022 | 2,645 t, 2.80 (29.8) | 9,619 t, 3.73 (39.6) | 5,306 t, 2.90 (30.9) | 4,829 t, 2.57 (27.3) |
| 2023 | 2,372 t, 2.91 (33.4) | 5,600 t, 3.29 (37.8) | 2,343 t, 3.05 (35.0) | 2,756 t, 3.55 (40.8) |
| 2024 | 2,618 t, 2.95 (33.7) | 3,398 t, 2.94 (33.6) | 1,511 t, 3.08 (35.2) | 1,490 t, 2.88 (32.9) |
| 2025 | 3,626 t, 3.48 (38.5) | 3,726 t, 4.18 (46.3) | 1,171 t, 3.71 (41.0) | 3,261 t, 2.17 (24.0) |

**Fresh, coded as wild, CN8 08104030**

| Year | Sweden imports | Sweden exports | Finland imports | Finland exports |
|---|---:|---:|---:|---:|
| 2019 | 816 t, 6.16 (65.2) | 1,398 t, 2.70 (28.6) | 1,060 t, 8.10 (85.8) | 1 t, 11.21 (118.7) |
| 2020 | 1,338 t, 6.10 (64.0) | 1,608 t, 2.34 (24.5) | 1,147 t, 9.15 (96.0) | 17 t, 11.22 (117.6) |
| 2021 | 1,344 t, 6.86 (69.6) | 1,894 t, 2.44 (24.8) | 1,484 t, 8.28 (84.0) | 24 t, 9.80 (99.4) |
| 2022 | 1,595 t, 6.44 (68.4) | 4,521 t, 2.09 (22.2) | 198 t, 7.03 (74.7) | 27 t, 9.46 (100.6) |
| 2023 | 958 t, 8.12 (93.2) | 2,455 t, 1.93 (22.2) | 441 t, 9.24 (106.0) | 6 t, 10.34 (118.7) |
| 2024 | 980 t, 7.50 (85.8) | 63 t, 4.07 (46.5) | 1,565 t, 7.97 (91.1) | 1 t, 12.34 (141.1) |
| 2025 | 2,724 t, 5.76 (63.7) | 26 t, 8.18 (90.5) | 1,603 t, 8.17 (90.5) | 159 t, 5.14 (56.9) |

**Fresh cultivated blueberries and cranberries, CN8 08104050**

| Year | Sweden imports | Sweden exports | Finland imports | Finland exports |
|---|---:|---:|---:|---:|
| 2019 | 1,196 t, 7.59 (80.4) | 0 t, n/a | 601 t, 6.36 (67.3) | 0 t, n/a |
| 2020 | 1,599 t, 7.58 (79.5) | 0 t, n/a | 524 t, 7.42 (77.7) | 0 t, n/a |
| 2021 | 1,715 t, 7.19 (73.0) | 0 t, n/a | 584 t, 6.96 (70.7) | 0 t, n/a |
| 2022 | 1,509 t, 7.04 (74.8) | 0 t, n/a | 1,422 t, 7.65 (81.3) | 0 t, n/a |
| 2023 | 1,311 t, 8.55 (98.1) | 8 t, 8.05 (92.5) | 886 t, 8.65 (99.3) | 4 t, 12.62 (144.8) |
| 2024 | 1,384 t, 8.26 (94.4) | 2 t, 8.47 (96.8) | 857 t, 7.51 (85.8) | 5 t, 7.86 (89.9) |
| 2025 | 2,132 t, 8.80 (97.4) | 506 t, 8.93 (98.9) | 802 t, 9.09 (100.6) | 4 t, 10.58 (117.1) |

**The fresh wild code probably includes cultivated fruit.** In 2025 Sweden imported 1,185 t from Finland under it at 2.57 EUR/kg, close to the picker price. The other 1,539 t came in at 8.22 EUR/kg, close to the 8.80 of the cultivated code. We do not use this code as a wild benchmark.

**The two countries disagree about 2025.** This is the same flow, frozen bilberries from Finland to Sweden:

| Year | Sweden reports, t | EUR/kg | Finland reports, t | EUR/kg |
|---|---:|---:|---:|---:|
| 2020 | 532 | 2.73 | 503 | 2.78 |
| 2021 | 833 | 2.85 | 374 | 2.86 |
| 2022 | 1,553 | 2.06 | 1,736 | 1.88 |
| 2023 | 826 | 1.85 | 828 | 1.89 |
| 2024 | 485 | 2.22 | 513 | 1.91 |
| 2025 | 1,435 | 3.02 | 2,532 | 1.12 |

One month drives the low Finnish price. For August 2025 Finland reports 1,704 t at 0.27 EUR/kg, far below the picker price. It looks like a reporting error, but we cannot confirm that. It pulls Finland's 2025 export value down to 2.17 EUR/kg, against 4.26 without it. The benchmark windows in 3.3 start after that month.

## 4. Berries against mushrooms, Finland 2000-2025

Mushrooms serve as a placebo. They are picked in the same country, are covered by the same survey and are mostly picked by residents. If berry prices rose because of something that hit all wild foods, mushrooms should move too.

We take log prices, average over species and years, and compare 2024-25 with 2022-23. Each species has equal weight.

### 4.1 Result

| Species | 2022 | 2023 | 2024 | 2025 | Price change | Volume change |
|---|---:|---:|---:|---:|---:|---:|
| Bilberry | 1.36 | 1.40 | 2.31 | 2.39 | +70.3% | -40.3% |
| Lingonberry | 0.85 | 0.86 | 1.48 | 1.90 | +96.1% | +0.4% |
| Cloudberry | 6.26 | 8.82 | 10.39 | 13.85 | +61.4% | -89.7% |
| Chanterelle | 6.72 | 5.32 | 5.76 | 6.24 | +0.3% | -32.2% |
| Boletes | 2.88 | 2.77 | 2.88 | 2.41 | -6.7% | +117.0% |
| Milkcaps | 2.64 | 2.77 | 2.61 | 3.13 | +5.7% | -58.5% |
| **Berry basket** | | | | | **+75.4%** | |
| **Mushroom basket** | | | | | **-0.4%** | |
| **Berries relative to mushrooms** | | | | | **+76.0%** | |

Prices are nominal EUR/kg. Changes compare 2024-25 with 2022-23. Volume changes use mean tonnes.

**Adjusted for inflation, the berry rise is slightly larger: 79.5%.** MarSi deflates with Statistics Finland's basic price index for domestic supply (Kotimarkkinoiden perushintaindeksi, formerly the wholesale price index), as the table on page 64 of MarSi 2025 states. It is not the consumer price index. The basic price index fell over these years. Dividing MarSi's nominal prices by its real ones gives 103.9 in 2022, 101.7 in 2023, 100.5 in 2024 and 100 in 2025. The average for 2024-25 is 2.5% below 2022-23, so the older prices shrink a little in 2025 euros and the rise grows. The same index applies to mushrooms, so the contrast barely moves (75.6%). The small difference from 76.0% comes from rounding in the printed prices.

### 4.2 Every two-year window since 2000

| Window | Berries | Mushrooms | Contrast |
|---|---:|---:|---:|
| 2002-2003 | +20.4% | +21.6% | -1.0% |
| 2003-2004 | +20.5% | -24.6% | +59.8% |
| 2004-2005 | -5.1% | -26.8% | +29.7% |
| 2005-2006 | -9.3% | +11.2% | -18.4% |
| 2006-2007 | +17.4% | +45.0% | -19.1% |
| 2007-2008 | +19.4% | +11.8% | +6.9% |
| 2008-2009 | +1.7% | -7.0% | +9.3% |
| 2009-2010 | +2.9% | -10.7% | +15.2% |
| 2010-2011 | +24.8% | -9.0% | +37.1% |
| 2011-2012 | +32.5% | -5.6% | +40.3% |
| 2012-2013 | -5.7% | -10.1% | +4.9% |
| 2013-2014 | -20.2% | -4.1% | -16.8% |
| 2014-2015 | -9.6% | +5.3% | -14.1% |
| 2015-2016 | -16.5% | +0.7% | -17.1% |
| 2016-2017 | -16.7% | -9.7% | -7.8% |
| 2017-2018 | +22.3% | -0.6% | +23.0% |
| 2018-2019 | +47.5% | +16.0% | +27.2% |
| 2019-2020 | +11.1% | +10.0% | +1.1% |
| 2020-2021 | -17.7% | -0.6% | -17.2% |
| 2021-2022 | -27.9% | +5.8% | -31.8% |
| 2022-2023 | -18.8% | +8.0% | -24.8% |
| 2023-2024 | +27.5% | -2.2% | +30.4% |
| 2024-2025 | +75.4% | -0.4% | +76.0% |

2024-25 ranks first of 23, for a rank p of 0.043. The rank p values in this section are one-sided: the share of windows with a contrast at least as large, counting 2024-25 itself. The next largest is 2003-04 at +59.8%. Neighbouring windows share years, so the 23 are not independent. Two stricter versions:

| Windows used | Rank | Rank p |
|---|---:|---:|
| Non-overlapping outcome periods (every second window) | 1 of 12 | 0.083 |
| Fully separate four-year blocks (every fourth window) | 1 of 6 | 0.167 |

In the first version the outcome years never repeat, but each window's baseline is still the outcome period of the one before. Only the second version uses no year more than once. Its six four-year blocks cover 2002-2025, which leaves 2000 and 2001 unused. With six blocks, 0.167 is the lowest p it can give.

### 4.3 Sensitivity

The rows that drop a species use the two-year baseline, which flatters the jump. The second table repeats them with five and ten years.

| Variant | Contrast | Rank | Rank p | Largest earlier window |
|---|---:|---:|---:|---|
| 2-year baseline | +76.0% | 1 of 23 | 0.043 | 2003-2004 (+59.8%) |
| 5-year baseline | +44.7% | 2 of 20 | 0.100 | 2011-2012 (+56.9%) |
| 10-year baseline | +35.5% | 4 of 15 | 0.267 | 2011-2012 (+65.5%) |
| Without bilberry, 2-year baseline | +78.6% | 1 of 23 | 0.043 | 2003-2004 (+70.0%) |
| Without lingonberry, 2-year baseline | +66.4% | 1 of 23 | 0.043 | 2003-2004 (+58.9%) |
| Without cloudberry, 2-year baseline | +83.5% | 1 of 23 | 0.043 | 2004-2005 (+52.6%) |
| Without chanterelle, 2-year baseline | +76.6% | 1 of 23 | 0.043 | 2003-2004 (+63.2%) |
| Without boletes, 2-year baseline | +70.3% | 1 of 23 | 0.043 | 2003-2004 (+69.5%) |
| Without milkcaps, 2-year baseline | +81.3% | 1 of 23 | 0.043 | 2003-2004 (+47.4%) |

| Dropped species | 5-year contrast | Rank | 10-year contrast | Rank |
|---|---:|---:|---:|---:|
| Bilberry | +50.7% | 2 of 20 | +37.6% | 4 of 15 |
| Lingonberry | +35.5% | 2 of 20 | +28.5% | 4 of 15 |
| Cloudberry | +48.4% | 2 of 20 | +40.8% | 3 of 15 |
| Chanterelle | +41.8% | 3 of 20 | +30.7% | 4 of 15 |
| Boletes | +40.9% | 2 of 20 | +27.8% | 4 of 15 |
| Milkcaps | +51.7% | 2 of 20 | +49.0% | 2 of 15 |

**With two years, dropping any one species leaves the jump in first place. With five or ten years it is never first.** 2022 and 2023 were cheap years for berries, so a two-year baseline flatters the jump. Against ten years the contrast is +35.5% and three earlier windows were larger.

### 4.4 Null controls

The first column uses the two-year baseline, which flatters the jump after the dip of 2022-23. Read it together with the other two. All p values here are one-sided: they count only contrasts at least as large as the observed one in the same direction. The bootstrap draws from the yearly changes in the berry-mushroom gap up to 2023, after subtracting their mean, so it assumes no trend.

| Control, p value | 2-year baseline | 5-year | 10-year | Limit |
|---|---:|---:|---:|---|
| All 20 ways to split six species into two groups of three | 0.050 | 0.050 | 0.050 | Cannot go below 0.050, and species are not exchangeable |
| Shuffled years, 20,000 draws | 0.009 | 0.031 | 0.050 | Ignores that prices persist from year to year |
| Bootstrap of yearly changes, single years | 0.001 | 0.159 | 0.275 | Rests on 23 yearly changes |
| Bootstrap of yearly changes, two-year blocks | below 0.001 | 0.138 | 0.245 | Same limit |

**The very small bootstrap values belong to the two-year baseline only.** With five or ten years the jump is not unusual by that test. The rolling ranks in sections 4.2 and 4.3 deserve the most weight, with the caveat that neighbouring windows share years.

**The species split in the first row is weak evidence.** It treats the six species as exchangeable, and they are not. The three berries share buyers, pickers and shocks. In effect it compares one berry group with one mushroom group, so p = 0.050 is weak descriptive evidence.

We also added artificial berry-only jumps to the earlier windows. Each cell is the share of earlier windows where the jump would rank first:

| Added berry-only jump | +0% | +25% | +50% | +75% | +100% |
|---|---:|---:|---:|---:|---:|
| 2-year baseline | 5% | 18% | 41% | 59% | 86% |
| 5-year baseline | 5% | 11% | 58% | 79% | 84% |
| 10-year baseline | 7% | 7% | 43% | 71% | 86% |

The rank test has limited power. At +50%, it puts a true jump first 41% of the time with a 2-year baseline, 58% with a 5-year baseline, and 43% with a 10-year baseline.

## 5. Why this does not identify a cause

Three events fell mainly on the berry trade within 18 months. The first two came before the 2024 season, when prices jumped. The third was not yet in force during the 2024 harvest season; anticipation effects cannot be assessed with these data.

1. **Inspections.** The Finnish Competition and Consumer Authority (KKV) inspected the companies' premises in September 2023, according to its [press release of 27 May 2026](https://www.kkv.fi/en/current/press-releases/the-fcca-proposes-approximately-eur-9-4-million-in-penalty-payments-for-a-cartel-in-the-wild-berry-sector/). Its [briefing slides](https://www.kkv.fi/uploads/sites/2/esitys-27052026.pdf) of the same day (page 6, in Finnish) list five sites in Finland and one in Sweden, in autumn 2023. We cite the slides from the public web and did not save a copy, so they are not in the hash table in section 9. We found no KKV announcement from 2023 itself.
2. **Visas.** Finland stopped receiving Thai berry pickers' Schengen visa applications before the 2024 season (MarSi 2024, page 43). The Finnish government [announced this](https://valtioneuvosto.fi/en/-/foreign-ministry-suspends-reception-of-berry-pickers-visa-applications-in-thailand) in March 2024. That site refuses automated downloads, so no copy is saved here.
3. **Employment law.** Gathering natural products, including wild berries, came under the Seasonal Workers Act on 17 February 2025 (MarSi 2025, page 40). Few foreign pickers gather mushrooms, so it matters mostly for berries.

Share of volume picked by foreign pickers:

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Berries | 93% | 92% | 83% | 85% | 92% | 87% | 36% | 75% |
| Mushrooms | 11% | 5% | 2% | 13% | 16% | 10% | 18% | 1% |

The foreign share of berries fell from 87% to 36% in one season. For mushrooms it has not passed 18% since 2018. **So the placebo cannot remove the labour shock: it falls on berries, like the alleged cartel.** The comparison only rules out causes that hit both groups alike.

Other limits on any causal reading:

- Bilberry volume fell to 1,161 t in 2024 from 4,018 t in 2023. Scarcity alone can raise prices.
- In 2025 the foreign share was back at 75% and bilberry volume at 6,832 t, yet prices stayed high. The new employment costs may explain that. The data cannot say.
- The cartel is alleged to have run from 2013 to 2023. All three baselines fall inside that period, so none is a clean "before".
- The mix of cleaned and uncleaned berries changes between years.

## 6. Competition records

| Case | Status |
|---|---|
| Sweden, [Konkurrensverket 586/2023](https://www.konkurrensverket.se/globalassets/dokument/konkurrens/beslut/avskrivningsbeslut/23-0586.pdf), 14 March 2025 | Closed without finding a violation. The authority says closing is not a position on whether the conduct followed the rules. |
| Finland, [FCCA proposal](https://www.kkv.fi/en/current/press-releases/the-fcca-proposes-approximately-eur-9-4-million-in-penalty-payments-for-a-cartel-in-the-wild-berry-sector/), 27 May 2026 | Proposed penalties of 9,429,159 euros for alleged coordination of picker prices in 2013-2023. The Market Court decides. We found no final judgment. |

These records are context. Nothing in our price data confirms or contradicts them.

## 7. Limitations

- **One shop, one evening.** All ten shelf prices come from Mathem. They say nothing about average Swedish prices.
- **Four Swedish wild listings from three brands.** Three of the four are organic. The counts and types were set by the AI research agent from the page text, not by a parser, and no human has independently re-audited them yet.
- **Finnish picker prices stand in for Swedish ones.** The two markets are linked by trade, but the prices can differ.
- **Season mismatch.** December 2026 packs are set against 2025 picker prices and trade values up to September 2026.
- **Weight basis.** Most berries are sold uncleaned (97.5% of bilberries in 2025). Cleaning loss is not documented, so we show the cleaned price separately.
- **Unit values are averages.** They mix qualities, pack sizes and contracts.
- **Thin markets count as much as large ones.** The baskets are geometric means with equal weights. In 2025 cloudberries (6 t), milkcaps (8 t) and chanterelles (21 t) sold in very small volumes, yet each weighs as much in its basket as bilberries (6,832 t) do in theirs. A few sales can move those prices. Leaving out any one of the three does not lower the two-year contrast.
- **Small series.** Section 4 rests on 26 yearly observations for six species.

## 8. What would settle the question

Ten or more lots from the 2027 Swedish harvest, each followed from first sale to shelf. Each needs the species, harvest date, cleaned or uncleaned weight, purchase price, processing costs and final shelf price without VAT. That is the sealed test already set in [PROTOCOL.json](PROTOCOL.json).

## 9. Reproduce

```
python3 -m pip install -r requirements.txt
python3 fetch_data.py && python3 analyze.py
```

`fetch_data.py` checks every file against its SHA-256 and never changes the archived snapshot. `--refresh` takes a new one into its own folder, and `analyze.py --snapshot DIR` reads it and writes its results there. Shop prices and trade data change, so those numbers can differ. The snapshot date comes from the manifest. The Swedish competition authority refuses `fetch_data.py` (Python urllib, with the script's own User-Agent) with HTTP 403. We had saved its decision earlier the same day with curl and its default User-Agent, as `data/manifest.json` records. After the refusal we did not retry under another identity. No calculation uses the PDF.

**Saved web pages are not in the public deposit.** The raw HTML is third-party material, and we have not cleared its reuse. The deposit keeps what we took from the shop pages in [retail_snapshot.json](retail_snapshot.json): the price table with pack sizes and the wording relied on, every URL, the retrieval times and the SHA-256 of each page. The hashes let anyone who holds the same page confirm it, but they cannot rebuild it.

**The analysis runs offline without those pages.** `analyze.py` then reads `retail_snapshot.json`, writes `results_offline.json` and says whether every result equals the archived `results.json`. The checks that need the pages are listed as skipped in that file. `--output FILE` picks another path.

`analyze.py` runs its checks before writing results, including checksums, cross-checks between report tables, and wording checks on shop pages. Full hashes are in `results.json`.

| File | HTTP | Retrieved (UTC) | SHA-256, first 16 |
|---|---:|---|---|
| `marsi_2025.pdf` | 200 | 2026-12-27T22:07:11Z | `246385f4bd77429c` |
| `marsi_2024.pdf` | 200 | 2026-12-27T22:07:14Z | `00ce43db99b659a3` |
| `marsi_2017_appendix.pdf` | 200 | 2026-12-27T22:07:16Z | `31d7cd3762255bcb` |
| `konkurrensverket_586_2023.pdf` | 200 | 2026-12-27T22:02:53Z | `91c09dc86916e764` |
| `kkv_fi_release_2026-05-27.html` | 200 | 2026-12-27T22:07:10Z | `7f8c74f51ffc3146` |
| `regeringen_food_vat.html` | 200 | 2026-12-27T22:07:10Z | `521b326b548dbb6c` |
| `ecb_eursek_annual.csv` | 200 | 2026-12-27T22:07:12Z | `e8a7b856bab50eeb` |
| `ecb_eursek_monthly.csv` | 200 | 2026-12-27T22:07:15Z | `fc32118aded749bc` |
| `comext_monthly_08119050.json` | 200 | 2026-12-27T22:07:10Z | `1ed07088ef512538` |
| `comext_annual_SE_imports.json` | 200 | 2026-12-27T22:07:11Z | `7a750b7278ce3107` |
| `comext_annual_SE_exports.json` | 200 | 2026-12-27T22:07:13Z | `184f8beea25d7c40` |
| `comext_annual_FI_imports.json` | 200 | 2026-12-27T22:07:14Z | `02d5d67f7db56a08` |
| `comext_annual_FI_exports.json` | 200 | 2026-12-27T22:07:16Z | `dd8ba510f05737c9` |
| `mathem_9893-blabar-klass1.html` | 200 | 2026-12-27T22:07:10Z | `65b191bd7730a6c4` |
| `mathem_15864-blabar-klass1.html` | 200 | 2026-12-27T22:07:11Z | `84dc6256c33880c0` |
| `mathem_9173-magnihill-blabar-frysta.html` | 200 | 2026-12-27T22:07:13Z | `e0c4e5cf8ebe93ac` |
| `mathem_13435-magnihill-blabar-frysta-eko-krav.html` | 200 | 2026-12-27T22:07:15Z | `4776f01e6175383d` |
| `mathem_6588-garant-eko-blabar-eko-krav-fryst.html` | 200 | 2026-12-27T22:07:16Z | `4225c900fe4daf69` |
| `mathem_69936-finnerodja-vilda-blabar-eko-krav-fryst.html` | 200 | 2026-12-27T22:07:18Z | `ea425c3660c4165c` |
| `mathem_8915-eldorado-blabar-frysta.html` | 200 | 2026-12-27T22:07:19Z | `ddb992e2a8ab7589` |
| `mathem_5457-garant-blabar-frysta.html` | 200 | 2026-12-27T22:07:21Z | `c47d437fbac204f5` |
| `mathem_64825-eldorado-odlade-blabar-frysta.html` | 200 | 2026-12-27T22:07:23Z | `9e2e467619101284` |
| `mathem_5578-garant-stora-blabar-odlade-frysta.html` | 200 | 2026-12-27T22:07:24Z | `cd7fd64a9e90fc51` |
| `probe_coop_fresh.html` | 200 | 2026-12-27T22:07:11Z | `f44b927266d6ab23` |
| `probe_coop_frozen_swedish.html` | 200 | 2026-12-27T22:07:12Z | `0111bcc18d49c8d4` |
| `probe_hemkop.html` | 200 | 2026-12-27T22:07:10Z | `95f6ce660e0e4cc1` |
| `probe_citygross.html` | 200 | 2026-12-27T22:07:11Z | `9523b087144311f4` |
| `probe_ica.html` | 403 | 2026-12-27T22:07:11Z | `1151cfb83e879cbc` |
| `mathem_sitemap_blabar_urls.txt` | 200 | 2026-12-27T22:07:41Z | `8b84d47c3f72bca6` |

## Appendix: Finnish picker prices and volumes

EUR/kg, nominal, with tonnes sold in brackets.

| Year | Bilberry | Lingonberry | Cloudberry | Chanterelle | Boletes | Milkcaps |
|---|---:|---:|---:|---:|---:|---:|
| 2000 | 1.61 (2,423) | 0.61 (3,195) | 7.32 (58) | 5.15 (15) | 3.27 (564) | 0.90 (322) |
| 2001 | 1.03 (2,924) | 0.71 (4,465) | 5.11 (358) | 6.00 (20) | 4.22 (275) | 2.20 (255) |
| 2002 | 1.29 (1,222) | 0.84 (3,289) | 8.80 (100) | 7.34 (7) | 3.33 (147) | 3.14 (37) |
| 2003 | 1.14 (2,217) | 0.75 (5,443) | 10.05 (77) | 6.19 (12) | 2.76 (1,165) | 2.08 (446) |
| 2004 | 1.32 (1,402) | 1.18 (1,507) | 8.16 (199) | 4.41 (9) | 3.67 (153) | 1.37 (99) |
| 2005 | 1.32 (3,111) | 0.70 (8,544) | 5.10 (321) | 5.22 (16) | 3.51 (181) | 1.03 (152) |
| 2006 | 2.18 (3,339) | 1.00 (2,438) | 5.92 (211) | 11.99 (3) | 2.88 (375) | 2.28 (45) |
| 2007 | 1.49 (4,928) | 0.87 (5,887) | 9.35 (37) | 5.24 (14) | 4.77 (126) | 1.98 (172) |
| 2008 | 1.85 (1,747) | 1.04 (4,041) | 7.57 (170) | 5.88 (10) | 4.63 (357) | 2.15 (89) |
| 2009 | 1.37 (3,015) | 1.04 (3,678) | 8.32 (74) | 5.76 (29) | 3.84 (354) | 1.95 (154) |
| 2010 | 1.60 (2,780) | 1.33 (6,057) | 8.33 (152) | 6.70 (5) | 3.42 (747) | 1.49 (99) |
| 2011 | 2.41 (3,102) | 1.53 (8,529) | 10.00 (100) | 6.39 (19) | 3.56 (337) | 1.85 (285) |
| 2012 | 1.79 (6,817) | 1.33 (8,668) | 12.93 (112) | 5.34 (17) | 3.00 (136) | 1.55 (50) |
| 2013 | 1.49 (5,008) | 1.16 (10,746) | 8.64 (146) | 6.17 (11) | 2.77 (238) | 1.79 (51) |
| 2014 | 1.71 (5,866) | 0.95 (2,981) | 12.08 (162) | 6.38 (10) | 2.58 (369) | 1.61 (82) |
| 2015 | 1.33 (7,200) | 1.07 (9,615) | 9.01 (160) | 6.83 (10) | 2.89 (62) | 1.98 (77) |
| 2016 | 1.17 (5,512) | 0.88 (11,240) | 7.51 (248) | 4.39 (39) | 2.51 (383) | 1.96 (160) |
| 2017 | 1.82 (3,617) | 0.88 (5,243) | 6.77 (222) | 5.49 (12) | 2.61 (67) | 1.81 (122) |
| 2018 | 1.87 (5,855) | 1.56 (2,076) | 10.49 (73) | 5.66 (16) | 2.97 (275) | 1.87 (88) |
| 2019 | 2.02 (4,239) | 1.35 (5,913) | 10.35 (64) | 6.20 (17) | 2.46 (103) | 2.84 (18) |
| 2020 | 2.05 (4,736) | 1.07 (7,715) | 10.10 (93) | 5.54 (39) | 2.60 (461) | 2.31 (66) |
| 2021 | 1.84 (5,292) | 0.88 (10,651) | 7.48 (232) | 6.64 (15) | 2.79 (672) | 2.13 (79) |
| 2022 | 1.36 (9,360) | 0.85 (8,295) | 6.26 (269) | 6.72 (36) | 2.88 (41) | 2.64 (6) |
| 2023 | 1.40 (4,018) | 0.86 (5,152) | 8.82 (81) | 5.32 (85) | 2.77 (100) | 2.77 (35) |
| 2024 | 2.31 (1,161) | 1.48 (3,957) | 10.39 (30) | 5.76 (61) | 2.88 (27) | 2.61 (9) |
| 2025 | 2.39 (6,832) | 1.90 (9,540) | 13.85 (6) | 6.24 (21) | 2.41 (279) | 3.13 (8) |

## License

The text, code and derived tables of this study are licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). The underlying third-party data remain under their publishers' own terms.

## Disclosure

Unrefereed open-science study directed by Ricardo Pinho (ORCID 0009-0006-2744-2599) and executed with AI research agents. Not a peer-reviewed journal article.
