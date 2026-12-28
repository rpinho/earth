# Round-3 independent referee report

**Recommendation: REJECT pending targeted corrections.**

The README regenerates byte-for-byte from the current generator. Most Round-2 corrections are present, but the fully programmatic reporting requirement remains unsatisfied.

## Acceptance checklist

| Requirement | Finding |
|---|---|
| Zero hard-coded numerical findings | **FAIL** |
| Non-NA `Mc = 4.3–4.7` | **PASS** |
| Radius headline, 100 km `q=0.0943`, 250 km `q=0.0495` | **PASS** |
| Primary significance and ≥80% draw PASS rule | **PASS** |
| `q<0.0001` formatting | **PASS** |
| INCONCLUSIVE b-value verdict | **PASS** |
| 200 draws sharing the same 48 cases | **PASS** |
| GK versus 365-day eligibility qualification | **PARTIAL** |
| Boundary truncation disclosure | **PARTIAL** |
| Cross-triplet overlap and absence of independent replication | **PASS** |
| FFmpeg pal256 reproduction instructions | **PASS** |
| Premature adjudication claim removed | **PASS** |

## Remaining blocking defects

### 1. Hard-coded numerical findings remain

`scripts/generate_readme.py` still contains the following literals.

| Lines | Hard-coded finding |
|---|---|
| 85, 197 | Two active b-value regions |
| 87, 89, 91 | 200 draws and 48 cases |
| 147 | Regional `Mc` differences of 0.1 |
| 178–180 | `Mc <= 2.2`, 62 cases, 80 events |
| 195 | GK duration of approximately 885–988 days |

I independently tested the generator with modified JSON values in memory. It produced contradictory output including:

```text
GK-declustered only (asymmetric, 62 cases) | 61 / 124
Undeclustered all M >= 6.5 (80 events) | 79 / 160
```

Changing the draw count to 100 also left the table heading and verdict explanation reporting 200 draws.

The corrected non-NA `Mc` range and dynamically calculated `191/200` count are genuine fixes.

### 2. Eligibility and coverage qualifications remain incomplete

`README.md:72–73` acknowledges asymmetric GK screening, insufficient historical coverage, spatial truncation and overlapping triplets.

However, the second Round-2 report explicitly required an exchangeability justification and either adequate catalog padding or disclosure of the coverage-restricted sensitivity. Neither is fully supplied. The latter sensitivity yielded `q=0.184352` and only 20.5% of draws passing BH among 26 interior cases.

Two additional textual inconsistencies remain.

- `README.md:11` gives the additional control exclusion as `[-30d, 0]`. The implementation and line 72 correctly specify `[0, +30d]`.
- The stated GK upper duration of 988 days is too low. The archived Chile M8.3 case gives approximately 1,010 days under `scripts/run_audit.py:138–141`.

## Reproduction and disclosure

The plotting script correctly produces the raw PNG. The documented FFmpeg filters successfully produced a 256-entry indexed PNG in an in-memory test. The premature Round-2 adjudication statement has been removed.

This was a targeted text-and-consistency verification. I did not rerun the full scientific analysis or modify repository files.

**The remaining defects are sufficiently specific to correct without repeating the entire audit.**

VERDICT: REJECT