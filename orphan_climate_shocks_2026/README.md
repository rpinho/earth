# Northern Hemisphere Tree-Ring vs. `eVolv2k` v4 Orphan Cooling Shock Audit (750-1898 CE)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25773630.svg)](https://doi.org/10.5281/zenodo.25773630)
[![Concept DOI](https://img.shields.io/badge/Concept%20DOI-10.5281%2Fzenodo.25773629-blue)](https://doi.org/10.5281/zenodo.25773629)

Cross-audit of Northern Hemisphere tree-ring summer temperature reconstructions (**NTREND2015**, **Schneider et al. 2015** pure MXD, **Guillet et al. 2017**, **Buntgen et al. 2021**) and deduplicated **PAGES 2k v2.0.0** Southern Hemisphere tree rings against the **eVolv2k v4** bipolar ice-core volcanic stratospheric sulfur injection catalog (Sigl & Toohey 2024) over **750-1898 CE**.

![Northern Hemisphere Tree-Ring vs. eVolv2k v4 Orphan Shock Audit](figures/orphan_shocks_summary.png)

## Key Findings

- **Honest null result on record-wide significant orphan shocks:** Across all 5 tested specifications, **0/5** yield a narrow-window unmatched ("orphan") year outside `[E-2, E+3]` clearing record-wide FWER ($p < 0.05$) under a replication-dependent heteroscedastic 20,000-draw multivariate VAR(1) null (strongest narrow-window orphan: `1699 CE`, minimum heteroscedastic orphan FWER $p_{\text{orph}} = 0.1764 \pm 0.0027$, $p_{\text{all}} = 0.4099 \pm 0.0035$). All six NTREND M1 5-region positive controls also fail record-wide FWER under both nulls, bounding detectability within this composite's power.
- **Evidence for volcanic enrichment (re-estimated & fixed-$Z_{\text{cov}}$ circular displacement):** Across the pooled 6-test Holm-Bonferroni family (`3` thresholds x `2` networks), `3/3` tests in the overlapping Schneider 2015 pure-MXD sensitivity network pass Holm (`p = 0.01567, 0.02176, 0.02785`) while `0/3` pass in NTREND (`0.05222, 0.12185, 0.12359`). Under fixed-$Z_{\text{cov}}$ alignment alone, only Schneider $Z_{\text{cov}} \le -2.5$ passes Holm. Under the wider `[E-2, E+5]` window including all `eVolv2k` v4 events, `0/12` NTREND and `0/10` Schneider shocks with $Z_{\text{cov}} \le -3.0$ remain unmatched (`4` NTREND and `2` Schneider if restricted to VSSI $\ge 3$ TgS).
- **1699 CE delayed cold extreme (+4 yr post-1695):** Building on D'Arrigo et al. (2020), `1699 CE` ranks `#1` in NTREND M1 5-region ($Z_{\text{cov}} = -3.996$, `30/33` raw sites negative, `17/17` M1 pure-MXD negative; `14/17` negative and `-1.054°C` relative to the 1680-1692 pre-eruption NH baseline), occurring 4 years after the 1695 CE eruption (15.74 TgS) and catalog-matched under `[E-2, E+5]`.

## Full Report & Reproducibility

See [REPORT.md](REPORT.md) for full methodology, provenance crosswalk, tables, and references. Primary public data are hosted at NOAA NCEI (Studies `19743`, `18875`, `21171`, `guillet2017`, `buentgen2021`) and PANGAEA (`10.1594/PANGAEA.971968`).

**Author:** Ricardo Pinho, PhD (ORCID: `0009-0006-2744-2599`) | **License:** CC-BY-4.0
