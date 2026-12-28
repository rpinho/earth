#!/usr/bin/env python3
"""
Render publication-grade warm-white Nature-style figure for v2
Global Seismic Precursor & Matched-Control Audit (USGS ComCat, 2015-2026).
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def get_matched_xy(df, col):
    sub = df[np.isfinite(df[col])].copy()
    valid = []
    for tid, grp in sub.groupby("triplet_id"):
        if (grp["is_case"] == 1).sum() == 1 and (grp["is_case"] == 0).sum() >= 1:
            valid.append(tid)
    sub = sub[sub["triplet_id"].isin(valid)]
    return sub["is_case"].values.astype(int), sub[col].values.astype(float)


def main():
    with open(RESULTS_DIR / "audit_results.json") as f:
        res = json.load(f)
    df = pd.read_csv(RESULTS_DIR / "matched_windows_table.csv")

    prim = res["primary_precursors"]
    diag = res["diagnostic_metrics"]
    md = res["multi_draw_control_robustness"]
    sens = res["sensitivities"]
    counts = res["summary_counts"]

    BG = "#FAFAF7"
    INK = "#111827"
    MUTED = "#4B5563"
    GRID = "#E5E7EB"
    TEAL = "#0F766E"
    AMBER = "#D97706"
    RED = "#DC2626"
    SLATE = "#64748B"

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.facecolor": BG,
        "figure.facecolor": BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.edgecolor": "#D1D5DB",
        "axes.linewidth": 0.9,
    })

    fig = plt.figure(figsize=(15.2, 7.9), dpi=130)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.28], wspace=0.45, left=0.06, right=0.97, top=0.81, bottom=0.14)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    fig.text(
        0.06, 0.935,
        "Global Seismic Precursor Audit: Only Foreshock Rate Ratio Survives Symmetric Controls",
        fontsize=15.8, fontweight="bold", color=INK
    )
    fig.text(
        0.06, 0.885,
        f"USGS ComCat (2015-2026) | {counts['primary_symmetric_mainshocks']} symmetric-eligibility M>=6.5 mainshocks vs. "
        f"{counts['primary_matched_controls']} 1:2 matched controls | 2014-only Mc | 200-draw control check",
        fontsize=10.0, color=MUTED
    )

    # Panel A: ROC Curves (primary seeded draw)
    ax1.plot([0, 1], [0, 1], color="#9CA3AF", linestyle=":", linewidth=1.2, label="Chance (AUROC = 0.500)")

    curves = [
        ("rate_ratio", TEAL, "-", 2.6,
         f"Foreshock rate ratio (AUROC {prim['foreshock_rate_ratio']['auroc']:.3f}; 200-draw med {md['foreshock_rate_ratio']['auroc_median']:.3f})"),
        ("migration_km", AMBER, "-", 2.2,
         f"Epicentral migration (AUROC {prim['epicentral_migration']['auroc']:.3f}; 200-draw med {md['epicentral_migration']['auroc_median']:.3f})"),
        ("clustering_km", SLATE, "--", 1.7,
         f"Inter-event clustering (AUROC {diag['interevent_clustering']['auroc']:.3f}, p={diag['interevent_clustering']['p_exact_one_sided']:.3f})"),
        ("b_drop", RED, "-", 2.2,
         f"b-value drop (AUROC {prim['b_value_drop']['auroc']:.3f}; 200-draw med {md['b_value_drop']['auroc_median']:.3f})"),
    ]

    for col, color, ls, lw, lbl in curves:
        y, s = get_matched_xy(df, col)
        fpr, tpr, _ = roc_curve(y, s)
        ax1.plot(fpr, tpr, color=color, linestyle=ls, linewidth=lw, label=lbl)

    fpr50 = prim["foreshock_rate_ratio"]["fpr_at_50pct_recall"]["fpr"]
    ax1.axhline(0.50, color="#CBD5E1", linestyle="-.", linewidth=0.9, zorder=1)
    ax1.scatter([fpr50], [0.50], color=TEAL, s=55, zorder=6, edgecolor="white", linewidth=1.0)
    ax1.annotate(
        f"50% recall -> {fpr50*100:.1f}% conditional FPR",
        xy=(fpr50, 0.50), xytext=(fpr50 + 0.08, 0.39),
        fontsize=8.8, fontweight="bold", color=TEAL,
        arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.1),
        bbox=dict(boxstyle="round,pad=0.25", fc="#F0FDFA", ec=TEAL, lw=0.8)
    )

    ax1.set_title("A. Pre-Event [-30d, 0) ROC Curves (Primary Draw)", fontsize=11.8, fontweight="bold", loc="left", pad=10)
    ax1.set_xlabel("Conditional False-Alarm Rate (Matched Controls)", fontsize=10.0)
    ax1.set_ylabel("Mainshock Recall (True-Positive Rate)", fontsize=10.0)
    ax1.set_xlim(-0.02, 1.02)
    ax1.set_ylim(-0.02, 1.02)
    ax1.grid(True, color=GRID, linewidth=0.7)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="lower right", frameon=True, facecolor=BG, edgecolor="#E5E7EB", fontsize=8.0)

    # Panel B: 200-Draw Robustness & Sensitivities Forest Plot
    rows = [
        ("Foreshock Rate Ratio\n(200-Draw Median, N=48/96)", md["foreshock_rate_ratio"]["auroc_median"],
         md["foreshock_rate_ratio"]["auroc_p025_p975"], None, TEAL, True,
         f"{md['foreshock_rate_ratio']['auroc_median']:.3f}  (PASS: {md['foreshock_rate_ratio']['frac_draws_q_lt_05']*100:.1f}% q<0.05)"),
        ("  Primary Seeded Draw (N=48/96)", prim["foreshock_rate_ratio"]["auroc"],
         prim["foreshock_rate_ratio"]["auroc_ci95_triplet_boot"], prim["foreshock_rate_ratio"]["auroc_ci95_region_boot"], TEAL, False,
         f"{prim['foreshock_rate_ratio']['auroc']:.3f}  (q={prim['foreshock_rate_ratio']['q_bh_fdr']:.4f})"),
        ("  Sens: R=100 km (N=48/96)", sens["radius_100km"]["primary_precursors"]["foreshock_rate_ratio"]["auroc"],
         sens["radius_100km"]["primary_precursors"]["foreshock_rate_ratio"]["auroc_ci95_triplet_boot"], None, TEAL, False,
         f"{sens['radius_100km']['primary_precursors']['foreshock_rate_ratio']['auroc']:.3f}  (q={sens['radius_100km']['primary_precursors']['foreshock_rate_ratio']['q_bh_fdr']:.4f})"),
        ("  Sens: Dense CA/NV+AK (N=15/30)", sens["dense_local_catalogs_ca_ak"]["primary_precursors"]["foreshock_rate_ratio"]["auroc"],
         sens["dense_local_catalogs_ca_ak"]["primary_precursors"]["foreshock_rate_ratio"]["auroc_ci95_triplet_boot"], None, "#0D9488", False,
         f"{sens['dense_local_catalogs_ca_ak']['primary_precursors']['foreshock_rate_ratio']['auroc']:.3f}  (p={sens['dense_local_catalogs_ca_ak']['primary_precursors']['foreshock_rate_ratio']['p_exact_one_sided']:.3f})"),
        ("Epicentral Migration\n(200-Draw Median, N=33/63)", md["epicentral_migration"]["auroc_median"],
         md["epicentral_migration"]["auroc_p025_p975"], None, AMBER, True,
         f"{md['epicentral_migration']['auroc_median']:.3f}  (FAIL: {md['epicentral_migration']['frac_draws_q_lt_05']*100:.1f}% q<0.05)"),
        ("  Primary Seeded Draw (N=33/63)", prim["epicentral_migration"]["auroc"],
         prim["epicentral_migration"]["auroc_ci95_triplet_boot"], prim["epicentral_migration"]["auroc_ci95_region_boot"], AMBER, False,
         f"{prim['epicentral_migration']['auroc']:.3f}  (q={prim['epicentral_migration']['q_bh_fdr']:.3f})"),
        ("b-Value Drop (Discrete MLE)\n(200-Draw Median, N=11/22)", md["b_value_drop"]["auroc_median"],
         md["b_value_drop"]["auroc_p025_p975"], None, RED, True,
         f"{md['b_value_drop']['auroc_median']:.3f}  (FAIL: {md['b_value_drop']['frac_draws_q_lt_05']*100:.1f}% q<0.05)"),
        ("  Primary Seeded Draw (N=11/22)", prim["b_value_drop"]["auroc"],
         prim["b_value_drop"]["auroc_ci95_triplet_boot"], None, RED, False,
         f"{prim['b_value_drop']['auroc']:.3f}  (q={prim['b_value_drop']['q_bh_fdr']:.3f})"),
    ]

    y_pos = np.arange(len(rows))[::-1]
    ax2.axvline(0.50, color="#9CA3AF", linestyle=":", linewidth=1.3, zorder=1)

    for yp, (label, auc, ci1, ci2, color, is_head, tag) in zip(y_pos, rows):
        if ci2 is not None:
            ax2.plot([ci2[0], ci2[1]], [yp, yp], color=color, alpha=0.32, linewidth=2.0, zorder=2)
        if ci1 is not None:
            ax2.plot([ci1[0], ci1[1]], [yp, yp], color=color, alpha=0.95, linewidth=3.4 if is_head else 2.0, zorder=3)
        ax2.scatter([auc], [yp], color=color, s=75 if is_head else 40,
                    marker="D" if is_head else "o", edgecolor="white", linewidth=0.9, zorder=5)
        ax2.text(0.86, yp, tag, va="center", ha="left",
                 fontsize=8.6 if is_head else 8.2,
                 fontweight="bold" if is_head else "normal",
                 color=color if is_head else MUTED)

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([r[0] for r in rows], fontsize=8.6)
    for tick_lbl, r in zip(ax2.get_yticklabels(), rows):
        if r[5]:
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color(INK)
    ax2.set_xlim(0.18, 1.38)
    ax2.set_xticks([0.2, 0.4, 0.6, 0.8])
    ax2.set_xlabel("AUROC (diamonds: 200-draw 2.5-97.5% range; circles: 95% triplet CI)", fontsize=9.5)
    ax2.set_title("B. 200-Draw Control Robustness & Sensitivities", fontsize=11.8, fontweight="bold", loc="left", pad=10)
    ax2.grid(True, axis="x", color=GRID, linewidth=0.7)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    regs = res["regions"]
    mc_str = ", ".join(
        f"{v['label']} ({v['mc_selected_2014']:.1f})" + ("; 0 M>=6.5" if v["raw_m65_2015_2026"] == 0 else "")
        for v in regs.values()
    )
    fig.text(
        0.06, 0.036,
        "Symmetric eligibility: zero M>=6.5 within 300 km in [-365d, 0) for both cases and controls. Exact DP conditional within-triplet permutation p-values.\n"
        f"2014-calibrated Mc: {mc_str}. Source: USGS ComCat.",
        fontsize=8.0, color=MUTED
    )
    fig.text(0.97, 0.022, "@rpinho_sci", fontsize=9.5, fontweight="bold", color="#6B7280", ha="right", alpha=0.85)

    raw_png = ASSETS_DIR / "seismic_precursor_audit_v1_raw.png"
    fig.savefig(raw_png, dpi=130, facecolor=BG)
    plt.close(fig)
    print(f"Saved raw PNG: {raw_png} ({raw_png.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
