# Wild bilberry prices: forest, border and shelf

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25699912.svg)](https://doi.org/10.5281/zenodo.25699912)


Do Swedish wild bilberries still carry a price premium once you compare the same berry, season and processing?

**We can't tell from the retrieved data and the ten Mathem product pages we read.** The test was fixed in advance ([PROTOCOL.json](PROTOCOL.json)) and needs ten retail lots matched to first sales. We found zero.

On 27 December 2026 we could retrieve prices for only four frozen Swedish wild listings, all at Mathem. ICA refused access and we did not query Willys. For Coop, Hemköp and City Gross, no price matched in the visible page text after stripping scripts and tags. A price that a script loads or stores would be missed, so four is what this method could see and not a count of what those shops sell. Other shops may display prices in a full browser.

## What the retrieved data do show

| Finding | Value |
|---|---:|
| Lot-matched pairs found, of 10 required | **0** |
| Fresh imported blueberries (2 listings) over frozen wild Swedish bilberries (4), per kg, medians | 2.05x |
| Frozen wild Swedish (4 listings) over frozen cultivated (2), per kg, medians | 1.65x |
| Frozen wild Swedish shelf price without VAT, over the 2025 Finnish picker price | 5.79x |
| The same, over the Swedish import value (Oct 2025 to Sep 2026) | 3.75x |
| Finnish berry picker prices, 2024-25 against 2022-23 | +75.4% |
| Finnish mushroom picker prices, same years | -0.4% |
| Berries relative to mushrooms, the contrast between those two | **+76.0%** |

The +75.4% is nominal. It is a geometric mean of three species (bilberry, lingonberry and cloudberry) with equal weights, not weighted by volume. The mushroom figure is built the same way.

- **The big gap on the shelf compares different fruit.** The expensive fresh box is imported and cultivated. Among frozen berries, the median Swedish wild listing costs more than the median cultivated listing. This describes class medians, not the effect of species: origin, organic status, brand and pack size also differ. The direction is the same in all 8 pairs of one frozen wild Swedish listing (lowest 155.56 SEK/kg) and one frozen cultivated listing (highest 113.33). One wild-picked pack costs less, Eldorado 8915 at 106.56 SEK/kg. Its page does not state where the berries grew, so it sits outside the Swedish wild class.
- **Three of the four Swedish wild packs are organic.** The one that is not costs 1.68 times the cultivated median, so the direction also holds for that pack.
- **The ratios are not margins.** They have to cover cleaning, freezing, packing, transport, storage and retail. We found no public source for those costs.
- **The +76.0% contrast depends on the baseline.** These ranks are for berries minus mushrooms, not for the berry rise alone. The contrast ranks first of 23 windows against a two-year baseline. With five years it is +44.7% and ranks second of 20. With ten it is +35.5% and ranks fourth of 15. In six fully separate four-year blocks it ranks first, one-sided p 0.167.
- **The berry and mushroom comparison was chosen after the fact.** We specified it after an earlier pilot had looked at the same Finnish series, so its p values are descriptive, not a test.
- **We make no claim about its cause.** Prices jumped in 2024, after inspections in an alleged cartel case (September 2023) and a visa suspension (March 2024). A new employment rule, in effect from February 2025, was not yet in force during the 2024 harvest season; anticipation effects cannot be assessed with these data. The foreign share of berry picking fell from 87% in 2023 to 36% in 2024, then recovered to 75% in 2025.

Swedish food VAT is 6% for this snapshot. It was 12% until 31 March 2026.

The full analysis, tables and limits are in [REPORT.md](REPORT.md).

## What was fixed in advance

[PROTOCOL.json](PROTOCOL.json) is the test as we fixed it on 19 December 2026, with a checksum that `analyze.py` verifies. A checksum inside the same file detects accidental changes. It does not prove when the text was written, and we did not register it with an outside service. The protocol covers only the matched-pair test. A pilot had already fetched four of the ten shelf listings, with their prices, just before.

The listings come from 113 blueberry URLs in Mathem's sitemap. We kept the 10 packs of plain whole berries. The zero counts for matched lots and fresh Swedish wild berries do not come from a parser. The pages were inspected by the AI research agent directly from the saved product page text (not yet independently re-audited by a human). The zeros are tied to the SHA-256 of those pages, and `analyze.py` reports `null` for any other snapshot. It does the same for the exclusion reasons if the URL list changes. REPORT.md section 3.1 gives the reasons for exclusion.

## Reproduce

```
python3 -m pip install -r requirements.txt
python3 fetch_data.py && python3 analyze.py
```

This works without the saved web pages. The shelf prices then come from [retail_snapshot.json](retail_snapshot.json), the results go to `results_offline.json`, and the script says whether they equal the archived `results.json`. `--output FILE` picks another path.

`fetch_data.py` verifies the files in `data/`. It downloads a missing PDF, trade or exchange-rate file only if the content still matches the manifest.

To take a new snapshot:

```
python3 fetch_data.py --refresh --output new_snapshot
python3 analyze.py --snapshot new_snapshot
```

That goes to its own folder and leaves the archived data and results as they are. Shop prices and trade data change, so the numbers can differ, and the script stops if a product page is gone or reworded.

## Data

- **Picker prices and volumes:** MarSi reports, Finnish Food Authority (Ruokavirasto), produced by Kantar Agri
- **Trade values:** Eurostat Comext, DS-045409
- **Exchange rates:** European Central Bank
- **Shelf prices:** public Mathem product pages, 27 December 2026
- **Competition records:** Konkurrensverket decision 586/2023, closed with no violation found and no position on legality. Finnish Competition and Consumer Authority (KKV) release of 27 May 2026, a proposal still before the Market Court.

**Saved web pages are not in the public deposit.** The raw HTML is third-party material, and we have not cleared its reuse. We keep the extracted price table in `retail_snapshot.json`, with the URL, retrieval time and SHA-256 of each page.

## License

The text, code and derived tables of this study are licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). The underlying third-party data remain under their publishers' own terms.

## Disclosure

Unrefereed open-science study directed by Ricardo Pinho (ORCID 0009-0006-2744-2599) and executed with AI research agents. Not a peer-reviewed journal article.
