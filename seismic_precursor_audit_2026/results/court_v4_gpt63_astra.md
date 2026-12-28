## Round-4 independent referee sign-off

The three nominated correction categories pass. **One explicit Round-3 blocking requirement remains unresolved.**

| Check | Status |
|---|---|
| All eight specified numerical findings dynamically derived from JSON/CSV | PASS |
| README regenerates byte-for-byte | PASS |
| Control exclusion consistently stated as `[0, +30d]` | PASS |
| Approximate exchangeability qualified, GK 885–1,010 days versus 365 days | PASS |
| Unpadded regional boundary truncation disclosed | PASS |
| Cross-triplet baseline and precursor overlap disclosed | PASS |
| Palette-quantized PNG correctly described | PASS |
| Coverage-restricted sensitivity disclosed | **FAIL** |

I independently modified the JSON and CSV inputs in memory and confirmed that every nominated numerical finding updated correctly.

### Remaining blocker

[Round-3 Astra, line 53](results/court_v3_gpt63_astra.md#L53) explicitly requires adequate catalog padding or disclosure of the coverage-restricted sensitivity. [README.md, line 72](README.md#L72) acknowledges truncation but omits that sensitivity.

I independently reproduced its results across all 200 draws.

| Rate-ratio result | Full cohort | Fully covered subset |
|---|---:|---:|
| Cases | 48 | 26 |
| Primary AUROC | 0.5972 | 0.5899 |
| Primary BH q | 0.032703 | 0.184352 |
| Draws passing BH | 95.5% | 20.5% |

This exploratory sensitivity materially qualifies the robustness claim, although reduced power and geographical composition preclude attributing the difference specifically to boundary bias.

**Required correction:** Programmatically incorporate the coverage-restricted sensitivity into the README and qualify its interpretation. No other Round-3 blocking defect remains.

No repository files were modified.

VERDICT: REJECT