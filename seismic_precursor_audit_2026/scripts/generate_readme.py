#!/usr/bin/env python3
"""
Programmatically generate README.md directly from results/audit_results.json
and results/matched_windows_table.csv with zero hard-coded numerical findings.
Zero em dashes.
"""
import json
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"


def fmt_ci(ci):
    if ci is None:
        return "N/A (<3 regions)"
    return f"`[{ci[0]:.4f}, {ci[1]:.4f}]`"


def fmt_pct(x):
    return f"{x * 100:.1f}%"


def fmt_q(q):
    if q < 0.0001:
        return "q<0.0001"
    return f"q={q:.4f}"


def gk_days(m):
    return 10.0 ** (0.032 * m + 2.7389)


def main():
    with open(RESULTS_DIR / "audit_results.json") as f:
        d = json.load(f)
    df_win = pd.read_csv(RESULTS_DIR / "matched_windows_table.csv")

    sc = d["summary_counts"]
    ba = d["b_value_attrition"]
    prim = d["primary_precursors"]
    diag = d["diagnostic_metrics"]
    md = d["multi_draw_control_robustness"]
    sens = d["sensitivities"]
    regs = d["regions"]

    rr = prim["foreshock_rate_ratio"]
    mig = prim["epicentral_migration"]
    bd = prim["b_value_drop"]

    md_rr = md["foreshock_rate_ratio"]
    md_mig = md["epicentral_migration"]
    md_bd = md["b_value_drop"]

    dense = sens["dense_local_catalogs_ca_ak"]["primary_precursors"]
    r100 = sens["radius_100km"]["primary_precursors"]["foreshock_rate_ratio"]
    r250 = sens["radius_250km"]["primary_precursors"]["foreshock_rate_ratio"]
    int_cov = sens["fully_covered_interior_300km"]
    int_rr = int_cov["primary_precursors"]["foreshock_rate_ratio"]
    int_md_rr = int_cov["multi_draw_control_robustness"]["foreshock_rate_ratio"]
    int_pass_n = int(round(int_md_rr["frac_draws_q_lt_05"] * int_md_rr["n_draws"]))

    # Dynamically compute every derived quantity from JSON + CSV
    non_na_mcs = [
        rv["mc_selected_2014"]
        for rk, rv in regs.items()
        if rk not in ("california_nevada", "alaska")
    ]
    non_na_mc_min, non_na_mc_max = min(non_na_mcs), max(non_na_mcs)
    n_draws = md_rr["n_draws"]
    n_prim_cases = sc["primary_symmetric_mainshocks"]
    rr_pass_n = int(round(md_rr["frac_draws_q_lt_05"] * n_draws))
    mig_pass_n = int(round(md_mig["frac_draws_q_lt_05"] * n_draws))
    bd_pass_n = int(round(md_bd["frac_draws_q_lt_05"] * n_draws))
    ca_mc = regs["california_nevada"]["mc_selected_2014"]
    ak_mc = regs["alaska"]["mc_selected_2014"]
    b_active_regs = bd["n_active_regions"]

    # Regions where 2014 Mc is below descriptive 2015-2026 Mc
    lower_mc_regs = [
        f"{rv['label']} ({rv['mc_2015_2026_descriptive'] - rv['mc_selected_2014']:.1f})"
        for rv in regs.values()
        if rv["mc_2015_2026_descriptive"] > rv["mc_selected_2014"] + 1e-9
    ]
    lower_mc_note = (
        "; note that 2014 `M_c` is below the 2015-2026 descriptive estimate in " + ", ".join(lower_mc_regs)
        if lower_mc_regs else ""
    )

    # Exact GK duration span across primary cases
    case_mags = df_win.loc[df_win["is_case"] == 1, "mag"].dropna()
    min_case_mag = float(case_mags.min())
    max_case_mag = float(case_mags.max())
    gk_min_d = int(round(gk_days(min_case_mag)))
    gk_max_d = int(round(gk_days(max_case_mag)))

    gk_asym_n = sens["gk_declustered_asymmetric_62"]["n_cases"]
    undecl_n = sens["undeclustered_all_m65"]["n_cases"]

    lines = [
        "# Global Seismic Precursor & Matched-Control Foreshock / b-Value Audit (USGS ComCat, 2015-2026)",
        "",
        "[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25704946.svg)](https://doi.org/10.5281/zenodo.25704946)",
        "",
        "![Global Seismic Precursor Audit](assets/seismic_precursor_audit_v1_pal256.png)",
        "",
        "**Author:** Ricardo Pinho ([ORCID 0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599)) · **X:** [`@rpinho_sci`](https://x.com/rpinho_sci) · **Zenodo DOI:** [`10.5281/zenodo.25704946`](https://doi.org/10.5281/zenodo.25704946) · **License:** CC-BY-4.0",
        "",
        "## Summary",
        "",
        f"We audited three widely claimed short-term earthquake precursors in pre-event `[-30d, 0)` epicenter-conditioned windows across **{n_prim_cases} symmetric-eligibility `M >= 6.5` mainshocks** (from {sc['raw_m65_2015_2026']} raw `M >= 6.5` earthquakes and {sc['gk_declustered_m65']} causal Gardner-Knopoff declustered events, 2015-2026) and **{sc['primary_matched_controls']} location-, region-, and completeness-matched non-mainshock control windows (1:2 design)** from official USGS ComCat FDSNWS catalogs across seven tectonic regions (`{sc['raw_events_2014_2026']:,}` raw events archived, 2014-2026; `{sc['events_ge_mc_rounded']:,}` events at `mag_rounded >= M_c`).",
        "",
        f"Regional completeness `M_c` is calibrated **strictly on 2014** (`2014-01-01` to `2014-12-31`, zero 2015-2026 look-ahead), magnitudes are rounded to `0.1` prior to completeness filtering and exact discrete geometric `b`-value MLE estimation, both arms enforce zero prior `M >= 6.5` events within `300 km` in `[-365d, 0)` (with the additional causal Gardner-Knopoff screen on cases and `[0, +30d]` non-mainshock screen on controls qualified below), `p`-values are computed via **exact conditional within-triplet permutation dynamic programming**, and control-sampling variance is quantified across **{n_draws} control draws sharing the same {n_prim_cases} cases** (a PASS verdict in the summary table requires both `q_BH < 0.05` on the primary seeded draw and `>= 80%` of control draws clearing `q_BH < 0.05`).",
        "",
        "**Headline findings (Benjamini-Hochberg FDR at alpha = 0.05 across 3 primary tests):**",
        "",
        f"1. **Empirical foreshock rate ratio (`30d / 335d` with 0.5 baseline pseudocount) SURVIVES BH-FDR across control draws at R = 150 km (mixed across radii and interior coverage):** across **{n_draws} 1:2 control draws (sharing the same {n_prim_cases} cases)**, median `AUROC = {md_rr['auroc_median']:.4f}` (2.5-97.5% draw range `[{md_rr['auroc_p025_p975'][0]:.4f}, {md_rr['auroc_p025_p975'][1]:.4f}]`), median exact `p = {md_rr['p_exact_median']:.6f}`, median `q_BH = {md_rr['q_bh_median']:.6f}`, clearing `q_BH < 0.05` in **{md_rr['frac_draws_q_lt_05']*100:.1f}% ({rr_pass_n}/{n_draws}) of draws**. In the primary seeded draw (`N = {rr['n_cases']}/{rr['n_controls']}`), `AUROC = {rr['auroc']:.4f}` (triplet 95% CI {fmt_ci(rr['auroc_ci95_triplet_boot'])}, region-clustered CI {fmt_ci(rr['auroc_ci95_region_boot'])}, exact `p = {rr['p_exact_one_sided']:.6f}`, `q_BH = {rr['q_bh_fdr']:.6f}`). Across fixed-control radius checks, `R = 100 km` does not clear BH-FDR (`AUROC = {r100['auroc']:.4f}`, `q = {r100['q_bh_fdr']:.4f}`) and `R = 250 km` is borderline (`AUROC = {r250['auroc']:.4f}`, `q = {r250['q_bh_fdr']:.4f}`). Restricting to the **fully covered interior subset** (`>= 300 km` inside regional bounding boxes, `N = {int_cov['n_cases']}/{int_cov['n_controls']}`) yields primary `AUROC = {int_rr['auroc']:.4f}` (`q = {int_rr['q_bh_fdr']:.6f}`), with {n_draws}-draw median `AUROC = {int_md_rr['auroc_median']:.4f}` and **{int_md_rr['frac_draws_q_lt_05']*100:.1f}% ({int_pass_n}/{n_draws})** of draws clearing BH-FDR (materially qualifying robustness, though reduced sample size and geographic composition preclude attributing the drop solely to boundary bias). In the dense local-catalog subgroup (`CA/NV + Alaska`, `M_c <= {ak_mc:.1f}`, `N = {dense['foreshock_rate_ratio']['n_cases']}/{dense['foreshock_rate_ratio']['n_controls']}`), `AUROC = {dense['foreshock_rate_ratio']['auroc']:.4f}` (exact `p = {dense['foreshock_rate_ratio']['p_exact_one_sided']:.6f}`, underpowered but directionally consistent). In-sample conditional false-alarm rates remain substantial (`FPR = {fmt_pct(rr['fpr_at_50pct_recall']['fpr'])}` at `{fmt_pct(rr['fpr_at_50pct_recall']['recall'])}` recall on matched controls).",
        f"2. **Epicentral migration toward the eventual epicenter (`mean_dist_base - mean_dist_pre`) FAILS BH-FDR and is NOT robust:** primary seeded draw `AUROC = {mig['auroc']:.4f}` (`N = {mig['n_cases']}/{mig['n_controls']}`, exact `p = {mig['p_exact_one_sided']:.6f}`, `q_BH = {mig['q_bh_fdr']:.6f}`, **FAIL**). Across {n_draws} control draws, median `AUROC = {md_mig['auroc_median']:.4f}` (draw range `[{md_mig['auroc_p025_p975'][0]:.4f}, {md_mig['auroc_p025_p975'][1]:.4f}]`), median `q_BH = {md_mig['q_bh_median']:.6f}`, clearing `q_BH < 0.05` in only **{md_mig['frac_draws_q_lt_05']*100:.1f}% ({mig_pass_n}/{n_draws}) of draws**.",
        f"3. **Gutenberg-Richter `b`-value drop (`b_base - b_pre`, exact discrete geometric MLE, `N_pre >= 10`) FAILS BH-FDR (INCONCLUSIVE / no directional support):** primary seeded draw `AUROC = {bd['auroc']:.4f}` (`N = {bd['n_cases']}/{bd['n_controls']}`, exact `p = {bd['p_exact_one_sided']:.6f}`, `q_BH = {bd['q_bh_fdr']:.6f}`, **INCONCLUSIVE**); across {n_draws} control draws, median `AUROC = {md_bd['auroc_median']:.4f}` (draw range `[{md_bd['auroc_p025_p975'][0]:.4f}, {md_bd['auroc_p025_p975'][1]:.4f}]`), clearing `q_BH < 0.05` in **{md_bd['frac_draws_q_lt_05']*100:.1f}% ({bd_pass_n}/{n_draws}) of draws**. Sample attrition limits statistical power: of {ba['total_primary_mainshocks']} primary mainshocks, {ba['cases_n_pre_ge_10']} reach `N_pre >= 10`, {ba['cases_n_pre_ge_10_and_n_base_ge_20']} also satisfy `N_base >= 20`, and {ba['cases_with_finite_b_drop_and_matched_control']} have an eligible matched control (all in {b_active_regs} active regions: California / Nevada and Alaska).",
        "",
        f"## Primary Results & {n_draws}-Draw Control Robustness (R = 150 km, Symmetric 365d/300km Eligibility)",
        "",
        f"Table verdict rule: **PASS** requires `q_BH < 0.05` on the primary seeded draw AND `>= 80%` of the {n_draws} control draws (sharing the same {n_prim_cases} cases) clearing `q_BH < 0.05`.",
        "",
        f"| Precursor Metric | Cases / Controls (1:2 / 1:1 sets) | Primary AUROC | Triplet Boot 95% CI | Region Boot 95% CI | Exact DP `p` | BH-FDR `q` | {n_draws}-Draw Median AUROC `[2.5%, 97.5%]` | Draws `q < 0.05` | Verdict |",
        "|---|---:|---:|---|---|---:|---:|---|---:|---|",
    ]

    for key, label in [
        ("foreshock_rate_ratio", "**Foreshock Rate Ratio** (`30d/335d`)"),
        ("epicentral_migration", "**Epicentral Migration** (`mean_dist` drop)"),
        ("b_value_drop", "**Gutenberg-Richter `b`-Value Drop** (`N>=10`)"),
    ]:
        r = prim[key]
        m = md[key]
        if key == "b_value_drop" and not r["survives_fdr_05"]:
            verdict = "**INCONCLUSIVE (FAIL)**"
        elif r["survives_fdr_05"] and m["frac_draws_q_lt_05"] >= 0.80:
            verdict = "**PASS**"
        else:
            verdict = "**FAIL**"
        lines.append(
            f"| {label} | {r['n_cases']} / {r['n_controls']} ({r['n_complete_1_2_sets']} / {r['n_partial_1_1_sets']}) | "
            f"**{r['auroc']:.4f}** | {fmt_ci(r['auroc_ci95_triplet_boot'])} | {fmt_ci(r['auroc_ci95_region_boot'])} | "
            f"{r['p_exact_one_sided']:.6f} | **{r['q_bh_fdr']:.6f}** | "
            f"**{m['auroc_median']:.4f}** `[{m['auroc_p025_p975'][0]:.4f}, {m['auroc_p025_p975'][1]:.4f}]` | "
            f"{m['frac_draws_q_lt_05']*100:.1f}% | {verdict} |"
        )

    lines += [
        "",
        "## Primary & Diagnostic Operating Metrics (Primary Seeded Draw, Conditional on 1:2 Cohort)",
        "",
        "| Metric | Cases / Controls | AUROC | Triplet Boot 95% CI | Region Boot 95% CI | Conditional AUPRC (Base) | FPR @ >=50% Rec | Recall @ <=10% FPR | Exact DP `p` |",
        "|---|---:|---:|---|---|---:|---:|---:|---:|",
    ]

    all_rows = [
        ("Primary: Foreshock Rate Ratio (`30d/335d`)", prim["foreshock_rate_ratio"]),
        ("Primary: Epicentral Migration (`mean_dist` drop)", prim["epicentral_migration"]),
        ("Primary: `b`-Value Drop (`N_pre>=10`)", prim["b_value_drop"]),
        ("Diagnostic: 30-Day Poisson Rate Z-Score", diag["poisson_z_30d"]),
        ("Diagnostic: 7-Day Foreshock Rate Ratio (`7d/335d`)", diag["rate_ratio_7d"]),
        ("Diagnostic: Inter-Event Clustering (`N_pre>=2`)", diag["interevent_clustering"]),
        ("Diagnostic: `b`-Value Drop (`N_pre>=5`)", diag["b_value_drop_n5"]),
        ("Diagnostic: Raw Low `b`-Value (`-b_pre`, `N>=10`)", diag["neg_b_pre"]),
    ]
    for label, r in all_rows:
        lines.append(
            f"| {label} | {r['n_cases']} / {r['n_controls']} | {r['auroc']:.4f} | "
            f"{fmt_ci(r['auroc_ci95_triplet_boot'])} | {fmt_ci(r['auroc_ci95_region_boot'])} | "
            f"{r['auprc']:.4f} ({r['auprc_baseline_prevalence']:.3f}) | "
            f"{fmt_pct(r['fpr_at_50pct_recall']['fpr'])} | {fmt_pct(r['low_fpr_10pct_point']['recall'])} | "
            f"{r['p_exact_one_sided']:.6f} |"
        )

    lines += [
        "",
        "## Regional Catalogs & Strictly Historical 2014 Completeness (`M_c`)",
        "",
        f"Regional `M_c` was calibrated strictly on `2014-01-01` to `2014-12-31` using 0.1-rounded magnitudes via `max(MAXC + 0.2, GFT_90)` when GFT90 passes (and `MAXC + 0.2` fallback when GFT90 fails, flagged explicitly). Post-2014 `M_c` is shown descriptively only and is never used for filtering{lower_mc_note}.",
        "",
        "| Region | Raw Events (2014-26) | 2014 Cal `N` | `M_c` (2014 Selected) | GFT90 Passed | 2015-26 `M_c` (Desc.) | Events `>= M_c` (Rounded) | Raw `M>=6.5` | GK Declustered | Symmetric Primary |",
        "|---|---:|---:|---:|:---:|---:|---:|---:|---:|---:|",
    ]
    for rkey, rv in regs.items():
        gft_str = f"Yes ({rv['mc_2014_gft90']:.1f})" if rv["mc_2014_gft90_passed"] else "No (MAXC+0.2)"
        lines.append(
            f"| {rv['label']} | {rv['total_events_raw']:,} | {rv['cal_2014_events']:,} | "
            f"{rv['mc_selected_2014']:.1f} | {gft_str} | {rv['mc_2015_2026_descriptive']:.1f} | "
            f"{rv['events_ge_mc_rounded']:,} | {rv['raw_m65_2015_2026']} | "
            f"{rv['gk_declustered_m65']} | {rv['symmetric_eligible_mainshocks']} |"
        )
    lines.append(
        f"| **Total** | **{sc['raw_events_2014_2026']:,}** | - | - | - | - | "
        f"**{sc['events_ge_mc_rounded']:,}** | **{sc['raw_m65_2015_2026']}** | "
        f"**{sc['gk_declustered_m65']}** | **{n_prim_cases}** |"
    )

    lines += [
        "",
        "## All Seven Sensitivity Analyses (Fixed Controls Preserved Across Radii & Subgroups)",
        "",
        "| Specification | Cases / Controls | Foreshock Rate Ratio AUROC (`q_BH`) | Epicentral Migration AUROC (`q_BH`) | `b`-Value Drop AUROC (`q_BH`) |",
        "|---|---:|---|---|---|",
    ]
    sens_rows = [
        ("**Primary** (`R=150 km`, symmetric 365d/300km + GK)", n_prim_cases, sc["primary_matched_controls"], prim),
        ("Radius `R=100 km` (fixed controls, 300 km excl.)", sens["radius_100km"]["n_cases"], sens["radius_100km"]["n_controls"], sens["radius_100km"]["primary_precursors"]),
        ("Radius `R=250 km` (fixed controls, 300 km excl.)", sens["radius_250km"]["n_cases"], sens["radius_250km"]["n_controls"], sens["radius_250km"]["primary_precursors"]),
        ("Shallow only (`depth <= 70 km`, fixed controls)", sens["shallow_le_70km"]["n_cases"], sens["shallow_le_70km"]["n_controls"], sens["shallow_le_70km"]["primary_precursors"]),
        (f"Fully covered interior (`>= 300 km` from box borders; {int_md_rr['frac_draws_q_lt_05']*100:.1f}% draws `q<0.05`)", int_cov["n_cases"], int_cov["n_controls"], int_cov["primary_precursors"]),
        (f"Dense local catalogs (`CA/NV + Alaska`, `M_c <= {ak_mc:.1f}`)", sens["dense_local_catalogs_ca_ak"]["n_cases"], sens["dense_local_catalogs_ca_ak"]["n_controls"], sens["dense_local_catalogs_ca_ak"]["primary_precursors"]),
        (f"GK-declustered only (asymmetric, {gk_asym_n} cases)", gk_asym_n, sens["gk_declustered_asymmetric_62"]["n_controls"], sens["gk_declustered_asymmetric_62"]["primary_precursors"]),
        (f"Undeclustered all `M >= 6.5` ({undecl_n} events)", undecl_n, sens["undeclustered_all_m65"]["n_controls"], sens["undeclustered_all_m65"]["primary_precursors"]),
    ]
    for lbl, nc, nk, pp in sens_rows:
        lines.append(
            f"| {lbl} | {nc} / {nk} | "
            f"{pp['foreshock_rate_ratio']['auroc']:.4f} (`{fmt_q(pp['foreshock_rate_ratio']['q_bh_fdr'])}`) | "
            f"{pp['epicentral_migration']['auroc']:.4f} (`{fmt_q(pp['epicentral_migration']['q_bh_fdr'])}`) | "
            f"{pp['b_value_drop']['auroc']:.4f} (`{fmt_q(pp['b_value_drop']['q_bh_fdr'])}`) |"
        )

    lines += [
        "",
        "## Methodological Safeguards & Limitations",
        "",
        "1. **Retrospective epicenter-conditioned design:** Event selection uses a `150 km` epicentral disk (2D Haversine distance, without focal depth) centered on the eventual mainshock coordinates `(lat_i, lon_i)`, with identical coordinates used for its 1:2 matched controls. Accordingly, all metrics measure retrospective epicenter-conditioned discrimination rather than prospective real-time forecasting.",
        f"2. **Eligibility qualification, exchangeability & boundary coverage:** Completeness thresholds are calibrated strictly on `2014` data. All precursor windows use `[t_0 - 30d, t_0)` with `max(t_pre) < t_0` asserted in code, and baselines use `[t_0 - 365d, t_0 - 30d)`. Both cases and controls enforce zero prior `M >= 6.5` events within `300 km` during `[-365d, 0)`. Cases additionally undergo causal Gardner-Knopoff (1974) declustering (whose temporal window spans `{gk_min_d}`-`{gk_max_d}` days across the observed primary magnitudes `M = {min_case_mag:.1f}`-`{max_case_mag:.1f}`, longer than both the 365-day symmetric exclusion and the 1-year 2014 pre-history for early-2015 targets), while controls additionally exclude any `M >= 6.5` in `[0, +30d]`. Exact within-triplet exchangeability is therefore approximate where a prior `M >= 6.5` occurred 366-{gk_max_d} days earlier. Regional bounding boxes are not spatially padded beyond the listed coordinates, so border-adjacent disks and exclusion circles are truncated identically for cases and location-matched controls; results are conditional on the archived regional bounding boxes and 2014-2026 catalog coverage rather than globally padded catalogs.",
        f"3. **Dependence & control-draw robustness:** Distinct matched triplets in active regions share overlapping catalog events in both their 365-day baselines and 30-day precursor windows, so triplet bootstrap intervals treat triplets as approximately independent and should be read with that caveat. The {n_draws}-draw resampling check quantifies control-sampling variance across the same {n_prim_cases} mainshocks and is not an independent external replication.",
        f"4. **Catalog depth & `b`-value power:** Outside California/Nevada (`M_c = {ca_mc:.1f}`) and Alaska (`M_c = {ak_mc:.1f}`), USGS ComCat primarily reflects NEIC global PDE completeness (`M_c = {non_na_mc_min:.1f}-{non_na_mc_max:.1f}`). Thus the `b`-value drop test is restricted to {ba['cases_with_finite_b_drop_and_matched_control']} matched cases across {b_active_regs} active regions and is inconclusive for lower-magnitude completeness in Japan, Chile, New Zealand, or the Mediterranean.",
        "5. **Conditional operating metrics:** Reported AUPRC and FPR values are conditional on the 1:2 matched case-control cohort and do not represent operational false-alarm rates over continuous background time.",
        "",
        "## Reproduction",
        "",
        "```bash",
        "python3 scripts/fetch_usgs_catalogs.py   # Downloads official USGS ComCat CSVs (2014-2026)",
        f"python3 scripts/run_audit.py                # Runs v2 symmetric audit, {n_draws} control draws & 6 sensitivities",
        f"python3 scripts/add_coverage_sensitivity.py # Adds >=300 km interior coverage sensitivity ({n_draws} draws)",
        "python3 scripts/generate_readme.py          # Regenerates README.md directly from results/audit_results.json",
        "python3 scripts/plot_audit_figure.py     # Renders assets/seismic_precursor_audit_v1_raw.png",
        "# Quantize raw PNG to 256-color indexed PNG:",
        "ffmpeg -y -i assets/seismic_precursor_audit_v1_raw.png -vf 'palettegen=max_colors=256:stats_mode=full' /tmp/pal.png",
        "ffmpeg -y -i assets/seismic_precursor_audit_v1_raw.png -i /tmp/pal.png -lavfi 'paletteuse=dither=none' assets/seismic_precursor_audit_v1_pal256.png",
        "```",
        "",
        "## Cross-Lab Adversarial Court & AI Disclosure",
        "",
        "This is an unrefereed open-science audit directed by Ricardo Pinho and executed with AI research agents (`Gemini`, with independent cross-lab adversarial reviews by `Claude Opus 5.6` and `GPT-6.3 Astra`). Full unedited court transcripts across audit rounds are archived in `results/court_*.md`. This is not a peer-reviewed journal article.",
        "",
    ]

    readme_path = BASE_DIR / "README.md"
    text = "\n".join(lines)
    assert "\u2014" not in text, "EM DASH DETECTED in README!"
    readme_path.write_text(text, encoding="utf-8")
    print(f"Generated {readme_path} ({len(text):,} chars, 0 em dashes, GK={gk_min_d}-{gk_max_d}d)")


if __name__ == "__main__":
    main()
