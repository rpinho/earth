# Prior art: EMIT methane plumes vs EPA GHGRP facility reports

Draft, 2026-12-15. Literature check for the question: *which large EMIT methane plumes
(EMITL2BCH4PLM) sit on US facilities whose own GHGRP reports show little or no methane
for that year?*

Status tags: **[READ]** = the source itself, or its abstract or the official page, was read in
this check. **[SECONDARY]** = known only through a press release, news story, or another
paper's text. **UNVERIFIED** = named in the brief or a search result, but not confirmed.

---

## 1. What is already known

### 1.1 The EMIT methane product
- **Thorpe et al. 2023** [READ, abstract]. First EMIT CH4/CO2 point-source attribution, from the first 30 days of data. CH4 sources ranged from **0.3 to 73 t/h**, across oil and gas, waste and energy. Rates came from IME plus wind. (UNVERIFIED, from a search summary only: the paper says attribution gets hard below about 1 km.)
- **EMIT L2B GHG User Guide, JPL D-107867, June 2024** [READ]. The PLM product (COG, GeoJSON and PNG) is identified by a global plume-complex ID, not by orbit or scene. Its timestamp is that of the **earliest scene the plume intersects**, and the ID "does not monotonically increase". A plume is published only after **three scientists** confirm it. Expected latency is about 1-2 weeks. The guide says per-pixel uncertainty and **emission rates were "planned for the near future"**, so V001 had no rates.
- **EMIT GHG ATBD** (emit-sds/emit-sds-tgp, `docs/EMIT_L2B_TRACE_GAS_ATBD.md`) [READ]. Its change log: v0.0 Aug 2023; v0.2 Mar 2025 (V002 enhancements with per-pixel uncertainty and sensitivity); **v2.0, 20 Nov 2025, "V002 Plume Estimates"**, described as "including quantification for select plumes". Section 4.2.5, "Simple IME": Q = w·IME/fetch, using a 500 ppm·m mask threshold, a 1 km radius and 200 m connectivity. Wind is **HRRR 10 m** over CONUS and **ERA5-Land 10 m** elsewhere; the wind uncertainty is the standard deviation of 18 grid points. Plumes are **excluded from quantification** if they have multiple origins ("plume complexes"), come from a distributed or area source, have stagnant wind, or have an origin far from the apparent source. In those cases the rate is "N/A". Section 6.3: the rate uncertainty is a **lower bound** (wind plus measurement noise only).
- **EMITL2BCH4PLM V002** (DOI 10.5067/EMIT/EMITL2BCH4PLM.002) [READ, data.nasa.gov landing page]. The GeoJSON holds the plume outline, source scenes, **coordinates of the maximum enhancement**, the emission rate estimate (N/A when Section 4.2.5 fails) and its uncertainty. Temporal coverage runs from 2022-08-09 to at least 2026-12-07. There is **no data from 2022-09-13 to 2023-01-06** (a power issue). **V001 was decommissioned on 2026-03-26** [SECONDARY, Earthdata search snippet].
- **GEE V001 mirror** [READ]. Its properties are `Max_Plume_Concentration`, `Latitude/Longitude_of_max_concentration`, `Concentration_Uncertainty`, `Plume_ID`, `Orbit`, `DAAC_Scene_Names` and `DCID`. It has **no rate field**, and its coverage runs 2022-08-10 to 2024-10-26.
- **VISIONS portal / ARSET Q&A** [SECONDARY, search snippet]. The circles on the portal sit at the **bounding-box centre, which "is not intended to identify the methane source"**.
- **Eldering et al. 2026, "Methane Plume Detection and Quantification Intercomparison Analysis Based on EMIT Measurements"**, Data Foundation / NIST, doi:10.15868/socialsector.52028 [READ, landing page]. Eight teams worked on four EMIT scenes. Rate estimates had a **COV of 30-50%** in most cases. Origins spread by about **50-120 m, i.e. 1-2 EMIT pixels**.
- **Batchu et al. 2026, MAPL-EMIT**, arXiv:2604.10094 [READ, abstract]. A deep-learning model recovers 84% of L2B plume complexes and finds about 1.5x as many plausible plumes. So **the L2B catalogue is incomplete by construction**.
- **Detection limit** [SECONDARY]. A NASA ARSET Q&A gives "100s of kg/hr", about 200 kg/h at best, depending on surface brightness, wind and geometry. One Carbon Mapper abstract snippet gives a 10% POD of 275 kg/h (UNVERIFIED context). No single-blind controlled-release probability-of-detection curve for EMIT was found.

### 1.2 Carbon Mapper and airborne super-emitter work
- **Duren et al. 2019**, *Nature* 575:180-184, doi:10.1038/s41586-019-1720-3 [SECONDARY]. This California AVIRIS-NG survey found that super-emitters make up about a third of the state budget, and that landfills are the largest point-source sector.
- **Cusworth et al. 2021**, "Intermittency of large methane emitters in the Permian Basin", *ES&T Lett.* 8:567-573 [SECONDARY, cited in Cusworth 2026]. Persistence and intermittency of sources seen on 3 or more flights.
- **Cusworth et al. 2022**, *PNAS* 119:e2202338119, doi:10.1073/pnas.2202338119 [SECONDARY]. Five basins (San Joaquin, Uinta, DJ, Permian, Marcellus). Point sources above about 10 kg/h make up about 40% of the TROPOMI-inversion flux on average. Long- and short-lived events each account for about half.
- **Hmiel et al. 2023**, *ERL* 18:024029, doi:10.1088/1748-9326/acb27e [READ, landing page]. Permian operator-level "super-emitter loss rates" for 14 operators, from 2019-2021 aircraft data, with attribution to operators via imagery and GIS assets. The paper itself only *mentions* Subpart W, saying it lacks site-specific, time-stamped data. **RMI (Schadel, Gordon & Reuland, 19 Oct 2023)** cites this paper for "super-emitter intensities more than 6x GHGRP". We could not trace where that 6x comparison is in the paper (UNVERIFIED; possibly in the SI or done by RMI).
- **Cusworth et al. 2024**, "Quantifying methane emissions from United States landfills", *Science*, doi:10.1126/science.adi7735 [SECONDARY]. Aircraft flights over **200+ GHGRP-reporting landfills** in 2016-2022. **52%** had observable point sources, **60%** of those persisted, and aerial rates averaged **1.4x GHGRP**. The dataset is on data.gov. This is the **closest published template**: point-source plumes compared facility by facility to GHGRP, but on aircraft data and with the landfill list chosen *from* GHGRP.
- **Cusworth et al. 2026**, "Duration of super-emitting oil and gas methane sources", *Nat. Commun.* 17:2011, doi:10.1038/s41467-026-68804-7 [READ]. New Mexico Permian, 2024: over 500 super-emitters, 300 seen repeatedly, and only 18 persistent through the whole campaign. Super-emitters make up about **50% (37-73%)** of the basin total. It notes that the **2024 Subpart W revision requires reporting "other large releases" above 100 kg/h**, that this reporting depends on estimates of event duration, and that operators often lack duration data.
- **UCLA Emmett Institute STOP Methane** "Spotlight" lists (2025-2026) [SECONDARY]. They rank persistent US oil and gas and landfill plumes from **Carbon Mapper data (Tanager-1 + EMIT)**, requiring 3 or more detections and at least 50% persistence. They add a "potentially responsible operator" column that does **not** come from Carbon Mapper. No GHGRP comparison was found in them.
- **Carbon Mapper data portal** [UNVERIFIED]. It re-processes EMIT and sorts plumes into sectors. The product guide URL returned 404, so its facility-attribution fields were not checked.

### 1.3 Inversions and inventories that compare to GHGRP or the GHGI
- **Jacob et al. 2022**, *ACP* 22:9617, review [READ, abstract]. Sets out the split between area flux mappers and point-source imagers (pixels under 60 m).
- **Lu et al. 2023**, *PNAS* 120:e2217900120 [SECONDARY]. GOSAT-based US oil and gas emissions for 2010-2019 come to 14.8 Tg/yr, about 70% above EPA. How the paper treats Subpart W is UNVERIFIED.
- **Nesser et al. 2024**, *ACP* 24:5069 [READ, abstract]. A 2019 TROPOMI inversion: **70 landfills are a median 77% above their GHGRP reports**. This is the closest *satellite* facility-level GHGRP comparison, but it uses an inversion at about 25 km, not plumes.
- **Sherwin et al. 2024**, *Nature* 627:328-334, doi:10.1038/s41586-024-07117-5 [SECONDARY]. About 1M aerial site measurements across six regions give about 3x the GHGI. This compares to the GHGI, not to GHGRP facilities.
- **Warren et al. 2025**, *ACP* 25:10661 (MethaneAIR) [SECONDARY]. Over 400 point sources above 150 kg/h. **Non-oil and gas sources are 50-80%** of point-source emissions in some "oil and gas" basins, so plume-to-sector attribution matters.
- The brief also named **Omara** (2022 *Nat. Commun.* 13:2085, low-production wells, cited in Cusworth 2026), **Maasakkers** (landfills), **Wang** (landfills) and **Williams** (EGUsphere 2024, small sources). All are UNVERIFIED in this check; none was found to do a plume-to-GHGRP cross-match.

### 1.4 UNEP IMEO / MARS
- **Eye on Methane 2024** [SECONDARY, UNEP press release]. About **1,200 notifications** over two years and **about 1% response**. Argus reports 1,225 notifications in the first nine months of 2024, of which 43% were *acknowledged*. The difference comes from what counts as a response.
- **Eye on Methane 2025** (22 Oct 2025) [SECONDARY, UNEP press release]. More than **3,500 alerts**, with responses up to **about 12%** (one UNEP technical highlight says 10%). 25 mitigation cases in 10 countries. A "response" means detailed event information. The hub now publishes country-level rolling 12-month rates. MARS uses EMIT among its satellites (MARS FAQ).
- **The US** receives notifications. A US response rate of "2%", from Earthworks citing the 2025 UNEP report, is **UNVERIFIED**.

### 1.5 Regulatory context
- **EPA Super Emitter Program** (40 CFR 60 OOOOb/c) [READ, EPA pages and search snippets]. Certified third parties notify EPA within 15 days of detection. The 2025 interim final rule delayed implementation to **22 Jan 2027**, and a Dec 2025 FR notice extended it again. A **Nov 2026 EPA proposal to rescind** the program is reported by Holland & Knight [SECONDARY]. The list of certified notifiers was not retrieved (UNVERIFIED).
- **GHGRP Subpart W 2024 revision** (89 FR, 14 May 2024): it adds "other large release events" [SECONDARY, via Cusworth 2026].
- **GWP**: the April 2024 GHGRP rule (89 FR 31802) moves Table A-1 to **AR5 100-yr GWPs (CH4 = 28) from 1 Jan 2025**. Earlier reporting years used AR4 (CH4 = 25) [SECONDARY: search results quoting EPA and the Cornell LII. The header of every GHGRP summary sheet used here (RY2010–2023) says "GWP's from IPCC's AR4", checked by the R1 referee].

### 1.6 Journalism and NGO case studies
- **GARP Risk Intelligence** [READ]. GHGSat saw a 2023 Texas compressor station that came to about 25% of its midstream operator's **basin-wide EPA-reported** emissions. It is GHGSat, not EMIT, and the operator is not named.
- Targeted searches found **no Bloomberg, Inside Climate News or Washington Post story** that matches EMIT or Carbon Mapper plumes to GHGRP facility totals. Such stories may exist (UNVERIFIED), because the search coverage of paywalled outlets is weak.

## 2. Closest prior work to our exact question
1. **Cusworth et al. 2024 (*Science*)**: point-source plumes vs GHGRP, facility by facility, for landfills. It used aircraft, a GHGRP-first sample, and report years 2016-2022. It asks "how much higher", not "who reports about zero".
2. **Nesser et al. 2024 (*ACP*)**: TROPOMI inversion vs GHGRP for 70 landfills.
3. **Hmiel et al. 2023 + RMI 2023**: Permian operator intensities, with RMI's reported 6x vs GHGRP (UNVERIFIED where it is computed).
4. **GHGSat compressor case (GARP)**: one site vs the operator's basin total.
5. **UCLA STOP Methane**: public ranked persistent EMIT and Tanager plumes with operator guesses, but no GHGRP join was found.

**No public, reproducible cross-match of EMITL2BCH4PLM plumes to GHGRP facilities was found.**
That covers papers, GitHub, the NASA/LP DAAC docs, UCLA, RMI and the journalism searches. The
absence is the finding, but it is search-limited (paywalls, grey literature, Carbon Mapper
internal attribution).

## 3. What would be new in an open, reproducible EMIT x GHGRP cross-match
- The **satellite (EMIT) catalogue as the sampling frame**, not GHGRP. That reaches facilities that report but are not in aircraft campaigns, across all CONUS sectors at once (landfills, coal, processing plants, compressor stations, Subpart W facilities with a point location).
- Use of the **V002 rates** (ATBD v2.0, Nov 2025) with their stated lower-bound uncertainty, and a year-matched GHGRP join using the GWP of the right year.
- An explicit **"low or zero reported" screen**, not an average ratio: a plume rate × a defensible duration floor vs the annual reported CH4. This is the asymmetric test none of the above publishes.
- Fully open code and frozen selection rules, a published unmatched list (plumes on non-reporters), and attribution confidence levels.

## 4. Pitfalls to freeze around (declare before looking at results)
1. **Subpart W onshore production and gathering & boosting**: the reporting "facility" is operator × AAPG basin (EPA, "GHGRP and the Oil and Gas Industry"; the 98.238 definitions). Its location in FLIGHT is not a site. **Exclude these segments from point matching**, or compare only at the operator-basin level with a clear caveat. The single-representative-lat/lon detail is UNVERIFIED here; check pub_dim_facility.
2. **Reporting thresholds**: 25,000 t CO2e/yr for most source categories. A facility below the threshold is *absent*, not "reported zero". Keep "non-reporter" separate from "reports ~0 CH4".
3. **GWP switch**: CH4 = 25 (AR4) through RY2024, and 28 (AR5) from RY2025. Convert CO2e back to tonnes CH4 with the GWP of that year, or better, use the gas-level CH4 table.
4. **Snapshot vs annual**: EMIT is one overpass of about 1 s. Super-emitters are intermittent (Cusworth 2021, 2022, 2026; only 18 of over 500 were persistent). Never annualise one plume. Use persistence across revisits, or a conservative minimum duration, and report both.
5. **Detection limit and incompleteness**: about 200-1,000 kg/h depending on scene. The L2B list is human-curated, so selection is not random (MAPL-EMIT finds about 1.5x more). Bright surfaces and arid basins are overrepresented.
6. **Rate availability**: V001 has no rates. In V002 the rate is N/A for plume complexes, diffuse sources, stagnant wind, and offset origins, which often means the largest or messiest sources. Do not drop N/A plumes silently; report them with max ppm·m only.
7. **Location**: use the max-enhancement coordinates or the manual origin, not the bounding-box centre. Origin uncertainty is 1-2 pixels (60-120 m), and dense infrastructure breaks one-to-one attribution (the Carbon Mapper system preprint makes this point; see also Warren 2025 on non-oil and gas sources).
8. **Rate uncertainty**: the ATBD gives a lower bound. The inter-team COV is 30-50%. Use HRRR 10 m wind for US plumes, as the ATBD does.
9. **Temporal attribution**: the PLM timestamp is the earliest intersecting scene, and IDs are not chronological. Map each plume to the GHGRP reporting year of its acquisition date. Watch for the 2022-09-13 to 2023-01-06 data gap.
10. **Data revisions**: GHGRP data are resubmitted and revised, and the RY2025 deadline moved to 30 Oct 2026. Freeze the FLIGHT/Envirofacts download date and version.
11. **Model-based reporting**: landfill (Subpart HH) and many Subpart W numbers are calculated, not measured. A low report means "the method yields low", not fraud. Use neutral wording: *observed vs reported*.
12. **Naming facilities**: wording about named operators needs the attribution-confidence tier and the snapshot caveat next to it.

## 1.7 Positive-control source (added after referee R1)
- **Menoud, M., Abichou, T., Irakulis-Loitxate, I., France, J. L., Calcan, A. (2025).** Improved estimations of waste-related methane emissions using satellite observations: a case study on a US landfill. EGU General Assembly 2025, EGU25-16833, doi:10.5194/egusphere-egu25-16833 [READ, abstract]. Four EMIT CH4 plumes at the Miramar landfill (San Diego), Aug 2023–Aug 2024, "detected and quantified" through UNEP IMEO's MARS: 1.69 ± 0.85, 2.74 ± 1.38, 4.79 ± 2.41 and 38.7 ± 19.4 t/h. The operator reports 1.56 and 0.526 t CH4/h under the two EPA methods. The abstract does not say whether the plumes are in the public L2B catalogue.

## 5. Reference list
- Thorpe, A.K., Green, R.O., Thompson, D.R., Brodrick, P.G., Chapman, J.W., Elder, C.D., Irakulis-Loitxate, I., Cusworth, D.H., Ayasse, A.K., Duren, R.M., Frankenberg, C. (2023). Attribution of individual methane and carbon dioxide emission sources using EMIT observations from space. *Science Advances* 9(46):eadh2391. doi:10.1126/sciadv.adh2391. [READ abstract]
- JPL (2024). EMIT L2B GHG User Guide V1, JPL D-107867. https://lpdaac.usgs.gov/documents/1695/EMIT_L2B_GHG_User_Guide_V1.pdf [READ]
- EMIT team. EMIT Greenhouse Gas Algorithms ATBD (v2.0, 20 Nov 2025). https://github.com/emit-sds/emit-sds-tgp/blob/main/docs/EMIT_L2B_TRACE_GAS_ATBD.md [READ]
- NASA LP DAAC. EMIT L2B Estimated Methane Plume Complexes 60 m V002. doi:10.5067/EMIT/EMITL2BCH4PLM.002; https://data.nasa.gov/dataset/emit-l2b-estimated-methane-plume-complexes-60-m-v002 [READ]
- Google Earth Engine catalogue, NASA/EMIT/L2B/CH4PLM. https://developers.google.com/earth-engine/datasets/catalog/NASA_EMIT_L2B_CH4PLM [READ]
- Eldering, A., Guanter, L., Roger, J., Maasakkers, J., et al. (2026). Methane Plume Detection and Quantification Intercomparison Analysis Based on EMIT Measurements. Data Foundation. doi:10.15868/socialsector.52028 [READ landing page]
- Batchu, V.V., Conserva, M., Wilson, A., Michalak, A.M., Gulshan, V., Brodrick, P.G., Thorpe, A.K., Arsdale, C.V. (2026). Global monitoring of methane point sources using deep learning on hyperspectral radiance measurements from EMIT. arXiv:2604.10094 [READ abstract]
- Duren, R.M., Thorpe, A.K., Foster, K.T., et al. (2019). California's methane super-emitters. *Nature* 575:180-184. doi:10.1038/s41586-019-1720-3 [SECONDARY]
- Cusworth, D.H., et al. (2021). Intermittency of large methane emitters in the Permian Basin. *Environ. Sci. Technol. Lett.* 8:567-573. [SECONDARY; DOI not checked]
- Cusworth, D.H., Thorpe, A.K., Ayasse, A.K., et al. (2022). Strong methane point sources contribute a disproportionate fraction of total emissions across multiple basins in the United States. *PNAS* 119:e2202338119. doi:10.1073/pnas.2202338119 [SECONDARY]
- Hmiel, B., Lyon, D.R., Warren, J.D., Yu, J., Cusworth, D.H., Duren, R.M., Hamburg, S.P. (2023). Empirical quantification of methane emission intensity from oil and gas producers in the Permian basin. *Environ. Res. Lett.* 18:024029. doi:10.1088/1748-9326/acb27e [READ landing page]
- Schadel, S., Gordon, D., Reuland, F. (2023, Oct 19). Oil and gas companies are missing significant methane emissions; here's how to fix that. RMI. https://rmi.org/oil-and-gas-companies-are-missing-significant-methane-emissions-heres-how-to-fix-that/ [READ]
- Cusworth, D.H., et al. (2024). Quantifying methane emissions from United States landfills. *Science*. doi:10.1126/science.adi7735 [SECONDARY]
- Cusworth, D.H., et al. (2026). Duration of super-emitting oil and gas methane sources. *Nature Communications* 17:2011. doi:10.1038/s41467-026-68804-7 [READ]
- Jacob, D.J., et al. (2022). Quantifying methane emissions from the global scale down to point sources using satellite observations of atmospheric methane. *ACP* 22:9617-9646. https://acp.copernicus.org/articles/22/9617/2022/ [READ abstract]
- Lu, X., et al. (2023). [US/Canada/Mexico oil and gas methane trends, 2010-2019, from GOSAT] *PNAS* 120(17):e2217900120. [SECONDARY; title not confirmed]
- Nesser, H., et al. (2024). High-resolution US methane emissions inferred from an inversion of 2019 TROPOMI satellite data. *ACP* 24:5069. https://acp.copernicus.org/articles/24/5069/2024/ [READ abstract]
- Sherwin, E.D., et al. (2024). US oil and gas system emissions from nearly one million aerial site measurements. *Nature* 627:328-334. doi:10.1038/s41586-024-07117-5 [SECONDARY]
- Warren, J.D., Sargent, M., Williams, J.P., et al. (2025). Sectoral contributions of high-emitting methane point sources from major US onshore oil and gas producing basins using airborne measurements from MethaneAIR. *ACP* 25:10661. https://acp.copernicus.org/articles/25/10661/2025/ [SECONDARY]
- UNEP IMEO (2024). An Eye on Methane 2024 (press release: "Methane emissions tracking system proves its worth..."). https://unep.org/news-and-stories/press-release/methane-emissions-tracking-system-proves-its-worth-action-plug-leaks [SECONDARY]
- UNEP IMEO (2025). An Eye on Methane 2025 (press release: "Better data driving action on methane emissions..."). https://www.unep.org/en/news-and-stories/press-release/better-data-driving-action-methane-emissions-more-work-needed [SECONDARY]
- UNEP. MARS FAQ. https://www.unep.org/topics/energy/methane/international-methane-emissions-observatory/mars-frequently-asked-questions [SECONDARY]
- US EPA. Methane Super Emitter Program pages. https://www.epa.gov/compliance/methane-super-emitter-program-owners-operators [SECONDARY]
- US EPA (2024). GHGRP final revisions, 89 FR 31802 (25 Apr 2024); Table A-1 GWPs (CH4 = 28). https://www.govinfo.gov/content/pkg/FR-2024-04-25/pdf/2024-07413.pdf [SECONDARY]
- US EPA. GHGRP and the Oil and Gas Industry (Subpart W facility = operator × basin). https://epa.gov/ghgreporting/ghgrp-and-oil-and-gas-industry [SECONDARY]
- GARP Risk Intelligence. The role of satellite-detected emissions data in climate risk assessments. https://www.garp.org/risk-intelligence/sustainability-climate/role-satellite-detected-260929 [READ]
- UCLA Emmett Institute. Spotlight on the Top 10 Largest Persistent Methane Plumes in 2025: U.S. Oil & Gas. https://law.ucla.edu/news/spotlight-top-10-largest-persistent-methane-plumes-2025-us-oil-gas [SECONDARY]
- Menoud, M., Abichou, T., Irakulis-Loitxate, I., France, J. L., Calcan, A. (2025). EGU25-16833. doi:10.5194/egusphere-egu25-16833 [READ abstract]
- UNVERIFIED, not found or not read: Carbon Mapper product guide (404); Omara 2022; Maasakkers (landfills); Wang (landfills); Williams 2024 (EGUsphere); the EPA third-party notifier list; Bloomberg, Inside Climate News and Washington Post stories on EMIT and GHGRP.
