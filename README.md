![rpinho/earth: Open-Science Earth, Atmosphere & Climate Audits](assets/social_preview.png)

# earth

**Open-science hub for terrestrial Earth, atmosphere, methane, and climate audits.**

This repository indexes seven Zenodo-archived open-science releases (eight total releases) covering seismic precursor audits, Sentinel-2 surface-change measurements, Nordic wild bilberry yield and retail-price audits, NASA EMIT methane cross-matches, eclipse river-temperature signatures, historical meteorology, and long-horizon European weather records.

**Marine & oceanography studies** (`rogue_waves_2026/`, `noaa-seabed-wreck-audit-2026`, `antarctic-seamount-2026`, and `bermuda-triangle-shipping-2026`) now live canonically in **[`rpinho/ocean`](https://github.com/rpinho/ocean)**. The frozen [`rogue_waves_2026/`](rogue_waves_2026/) folder remains in this repository so existing commit and DOI links stay unbroken.

All existing standalone repositories remain live at their original URLs so published links and Zenodo DOIs stay intact. Going forward, new terrestrial Earth, atmosphere, and climate studies will be added as subfolders inside this hub.

**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) · **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) · **License:** [CC-BY-4.0](LICENSE)

Sister hubs: [ocean](https://github.com/rpinho/ocean) · [mh370](https://github.com/rpinho/mh370) · [biology](https://github.com/rpinho/biology) · [math](https://github.com/rpinho/math) · [physics](https://github.com/rpinho/physics) · [space](https://github.com/rpinho/space) · [history](https://github.com/rpinho/history) · [science](https://github.com/rpinho/science) · [aliens](https://github.com/rpinho/aliens)

## Indexed Earth, Atmosphere & Climate Studies (8 Open-Science Releases)

| Study | Summary | Zenodo DOI | Repository |
|---|---|---|---|
| **Global Seismic Precursor & Matched-Control Audit (2015-2026)** | Retrospective epicenter-conditioned audit of three earthquake precursors across 48 symmetric-eligibility `M >= 6.5` mainshocks vs. 96 1:2 matched controls (7 USGS ComCat regions, 2014-only `M_c`, exact DP permutations, 200 control draws). Empirical foreshock rate ratio clears BH-FDR in 95.5% of draws at `R = 150 km` (200-draw median AUROC `0.6421`, primary `0.5972`, `q = 0.0327`, weakened at `R = 100 km` and in the `>= 300 km` interior subset); epicentral migration fails (`0.5676`, `9.0%` draws); `b`-value drop is inconclusive/fails (`0.4091`, `0.0%` draws). Cross-lab `Opus 5.6` + `GPT-6.3 Astra` double `ACCEPT`. | [`10.5281/zenodo.25704946`](https://doi.org/10.5281/zenodo.25704946) | [`seismic_precursor_audit_2026/`](seismic_precursor_audit_2026/) |
| **Satellite Swarm 1227: Sentinel-2 Surface-Change Measurements (2017-2026)** | Paired Sentinel-2 L2A surface-change measurements across six sites (Lake Abijatta +91.568 km2 water gain, La Pampa 35.751 km2, Merian 10.713 km2, Salar de Llullaillaco 11.614 km2, Stargate Abilene 3.196 km2; Lake Marmara rejected by referee), pixel-for-pixel verified (`valid_xor = 0`, `change_xor = 0`) in an adversarial audit by `GPT-6.3 Astra` (`ACCEPT_WITH_CAVEATS`). | Pending | [`satellite_swarm_1227/`](satellite_swarm_1227/) |
| **Swedish Wild Bilberry Yield Forecast Audit (2016-2025)** | Walk-forward and leave-one-year-out audit of pre-fruiting April-May SMHI weather vs. trailing regional median for Swedish wild bilberry (*Vaccinium myrtillus*) density and production (SLU Table 2.6). Null result, numerically reproduced: none of five spring-weather models cleared zero against the trailing regional median. | [`10.5281/zenodo.25699722`](https://doi.org/10.5281/zenodo.25699722) | [`bilberry_forecast/`](bilberry_forecast/) |
| **Nordic Wild Bilberry Retail Price Gap & Picker Audit (2000-2026)** | Audit of Swedish wild bilberry retail-to-wholesale/first-sale ratios (Eurostat Comext CN8 08119050, ECB EUR/SEK, Ruokavirasto MarSi 2000-2025, Mathem Dec 2026 snapshot, 6% Swedish food VAT). Frozen 10-matched-lot bar returns a null for lack of matched data (0 matched lots); post-hoc MarSi berry-vs-mushroom contrast (+76.0%) is confounded by the 2024 Thai-picker visa shock. | [`10.5281/zenodo.25699912`](https://doi.org/10.5281/zenodo.25699912) | [`berry_price_gap/`](berry_price_gap/) |
| **EMIT Methane vs. EPA GHGRP Cross-Match** | Pre-registered open cross-match (counts only) of NASA EMIT methane plumes sitting on US facilities that report little or no methane to EPA GHGRP. | [`10.5281/zenodo.25244657`](https://doi.org/10.5281/zenodo.25244657) | [`emit-methane-ghgrp-crossmatch-2026`](https://github.com/rpinho/emit-methane-ghgrp-crossmatch-2026) |
| **Rain After Bombing Raids** | Pre-registered matched daily test of the "rain follows battles" belief on WWII bombing raids (THOR, ECA&D, 20CRv3). Verdict: inconclusive (underpowered); no support for the belief. | [`10.5281/zenodo.25134831`](https://doi.org/10.5281/zenodo.25134831) | [`rain-after-bombing-raids`](https://github.com/rpinho/rain-after-bombing-raids) |
| **River Shadow (Eclipse Water Temperatures)** | Two 31-day tests using USGS gauge observations to check whether river water temperatures pick out a solar eclipse day. | [`10.5281/zenodo.25125212`](https://doi.org/10.5281/zenodo.25125212) | [`river-shadow`](https://github.com/rpinho/river-shadow) |
| **European Weather Lore Audit** | Pre-registered test of eight traditional European weather sayings across up to 250 years of daily records, including the Julian-calendar shift. | [`10.5281/zenodo.25134257`](https://doi.org/10.5281/zenodo.25134257) | [`weather-lore-2026`](https://github.com/rpinho/weather-lore-2026) |

For deep-water rogue waves, NOAA seabed wrecks, Antarctic seamounts, and maritime casualty audits, see **[`rpinho/ocean`](https://github.com/rpinho/ocean)**.

## Verification & AI Disclosure

These are unrefereed open-science studies directed by Ricardo Pinho and executed with AI research agents, using pre-registered protocols, null controls, and independent cross-model blind AI referee audits where noted in each repository. They are not peer-reviewed journal articles.
