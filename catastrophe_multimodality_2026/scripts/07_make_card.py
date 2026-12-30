#!/usr/bin/env python3
"""Render clean 4:3 Warm Editorial pal256 card (v3) directly from v2/v3 JSON results."""
import json
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES = json.load(open(ROOT / "results" / "analysis_summary.json"))
RIG = json.load(open(ROOT / "results" / "rigor_checks.json"))
OUT_RAW = ROOT / "assets" / "hurricane_ri_multimodality_card_v3_raw.png"
OUT_PNG = ROOT / "assets" / "hurricane_ri_multimodality_card_v3.png"
OUT_PNG.parent.mkdir(parents=True, exist_ok=True)


def main():
    bg = "#FBF8F1"
    card_bg = "#F3EDE0"
    ink = "#1F2421"
    muted = "#5A605C"
    accent = "#B84A39"
    teal = "#2A6F77"
    slate = "#6E7A85"
    grid = "#DDD5C5"

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig = plt.figure(figsize=(16, 12), dpi=100, facecolor=bg)

    # Title & Subtitle (zero em dashes, strictly accurate RI terminology)
    fig.text(0.045, 0.935, "Adding Satellite Lightning Improves Hurricane Rapid Intensification Detection",
             fontsize=21.5, fontweight="bold", color=ink)
    fig.text(0.045, 0.895,
             "1,338 over-water Atlantic fixes (2020-2024, 91 storms, 17,952 NOAA files / 9.80 GB) | 24h Rapid Intensification (>=30 kt)",
             fontsize=13.0, color=muted)

    line = plt.Line2D([0.045, 0.955], [0.873, 0.873], color="#C8BEA9", linewidth=1.2, transform=fig.transFigure)
    fig.add_artist(line)

    # LEFT PANEL: 5-Fold Leave-One-Season-Out AUROC
    ax1 = fig.add_axes([0.20, 0.205, 0.36, 0.595], facecolor=bg)
    loso = RES["loso_logreg"]
    items = [
        ("Best-Track + Lightning", "B0_plus_GLM", accent, "p = 0.001, q = 0.005 (5/5 yrs)"),
        ("All 3 Sensors + Track", "FULL_Fusion", teal, "p = 0.50 LOSO | 0.800 in 23-24"),
        ("Best-Track + Rain (ABI)", "B0_plus_ABI", teal, "p = 0.47, q = 0.65"),
        ("Best-Track Baseline", "B0_Track", slate, "HURDAT2 persistence ref"),
        ("3 Sensors Only (No Track)", "Sensors_3mod_only", "#7C6A52", "40.6% Rec@10%FPR"),
        ("Lightning Alone (GLM)", "M1_GLM_only", "#A89F91", "Chance without track"),
    ]
    y_pos = np.arange(len(items))[::-1]
    b0_auc = loso["B0_Track"]["auroc"]

    ax1.axvline(b0_auc, color=slate, linestyle="--", linewidth=1.4, alpha=0.8, zorder=1)
    ax1.axvline(0.5, color="#C8BEA9", linestyle=":", linewidth=1.2, zorder=1)

    for yi, (label, key, col, note) in zip(y_pos, items):
        r = loso[key]
        auc = r["auroc"]
        lo, hi = r["auroc_ci95"]
        ax1.barh(yi, auc - 0.40, left=0.40, height=0.52, color=col, alpha=0.88 if key == "B0_plus_GLM" else 0.72, zorder=2)
        ax1.errorbar(auc, yi, xerr=[[auc - lo], [hi - auc]], fmt="o", color=ink, ecolor=ink, elinewidth=1.8, capsize=4, markersize=5.5, zorder=3)
        ax1.text(hi + 0.012, yi + 0.10, f"{auc:.3f}", fontsize=12.5, fontweight="bold", color=ink, va="center")
        ax1.text(hi + 0.012, yi - 0.15, note, fontsize=9.3, color=muted, va="center")

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels([x[0] for x in items], fontsize=11.3, fontweight="bold", color=ink)
    ax1.set_xlim(0.40, 1.07)
    ax1.set_xticks([0.45, 0.50, 0.60, 0.70, 0.80, 0.90])
    ax1.set_xlabel("Out-of-Sample AUROC (5-Fold LOSO, B=10,000 Storm-Clustered CI)", fontsize=10.8, color=ink, labelpad=8)
    ax1.set_title("A. Out-of-Sample 24h RI Detection (LOSO CV)", fontsize=14, fontweight="bold", color=ink, loc="left", pad=14)
    ax1.grid(axis="x", color=grid, linestyle="-", linewidth=0.8, zorder=0)
    for sp in ("top", "right"):
        ax1.spines[sp].set_visible(False)
    ax1.spines["left"].set_color("#B5AA96")
    ax1.spines["bottom"].set_color("#B5AA96")

    # RIGHT PANEL: Exploratory 1:2 Matched Negative Controls (All-Storm Resampling)
    ax2 = fig.add_axes([0.59, 0.205, 0.365, 0.595], facecolor=bg)
    ax2.axis("off")
    ax2.text(0.0, 1.035, "B. Exploratory Matched Controls (Wind, Lat, DOY)",
             fontsize=13.5, fontweight="bold", color=ink, transform=ax2.transAxes)
    ax2.text(0.0, 0.975, "99 RI vs 198 non-RI (53 storms; all-storm B=10,000; none q<0.05)",
             fontsize=9.9, color=muted, transform=ax2.transAxes)

    mc_map = {f["feature"]: f for f in RES["matched_control_1to2"]["features"]}
    f_glm = mc_map["glm_rate_outer_per_min"]
    f_eng = mc_map["glm_log_energy_inner"]
    f_abi = mc_map["abi_rr_octant_sym"]
    f_sst = mc_map["oisst_sst_mean_c"]

    cards = [
        ("1. GOES-16 GLM Outer Lightning (100-300 km)", "Lower mean before RI (q = 0.136)",
         f"Mean {f_glm['ri_mean']:.2f} vs {f_glm['ctrl_mean']:.2f}/min (med {f_glm['ri_median']:.1f} vs {f_glm['ctrl_median']:.1f})",
         f"All-storm p = {f_glm['all_storm_boot_p']:.3f} | log10 inner energy p = {f_eng['all_storm_boot_p']:.3f}",
         accent, 0.67),
        ("2. GOES-16 ABI Active-Rain Octant Coverage", "+10.9 pp higher coverage (q = 0.136)",
         f"{f_abi['ri_mean']*100:.1f}% vs {f_abi['ctrl_mean']*100:.1f}% active octants (>=2 mm/hr)",
         f"Nominal all-storm p = {f_abi['all_storm_boot_p']:.3f} (unmatched dV12: 10.0 vs 5.6 kt)",
         teal, 0.36),
        ("3. NOAA OISST Prior-Day Ocean Temp (t - 1d)", "+0.35 C warmer (n.s. all-storm)",
         f"{f_sst['ri_mean']:.2f} C vs {f_sst['ctrl_mean']:.2f} C",
         f"All-storm p = {f_sst['all_storm_boot_p']:.3f}, q = {f_sst['bh_fdr_q']:.3f} (retrospective OISST v2.1)",
         "#C07A28", 0.05),
    ]

    for title, headline, vals, detail, col, y0 in cards:
        rect = mpatches.FancyBboxPatch(
            (0.01, y0), 0.96, 0.255,
            boxstyle="round,pad=0.012,rounding_size=0.02",
            facecolor=card_bg, edgecolor="#D8CEBC", linewidth=1.2,
            transform=ax2.transAxes
        )
        ax2.add_patch(rect)
        bar = mpatches.Rectangle((0.01, y0), 0.022, 0.255, facecolor=col, edgecolor="none", transform=ax2.transAxes)
        ax2.add_patch(bar)
        ax2.text(0.055, y0 + 0.202, title, fontsize=10.8, fontweight="bold", color=ink, transform=ax2.transAxes)
        ax2.text(0.055, y0 + 0.132, headline, fontsize=13.5, fontweight="bold", color=col, transform=ax2.transAxes)
        ax2.text(0.055, y0 + 0.072, vals, fontsize=10.4, fontweight="bold", color=ink, transform=ax2.transAxes)
        ax2.text(0.055, y0 + 0.022, detail, fontsize=8.9, color=muted, transform=ax2.transAxes)

    # Bottom takeaway strip + footer + @rpinho_sci watermark
    strip = mpatches.FancyBboxPatch(
        (0.045, 0.055), 0.91, 0.078,
        boxstyle="round,pad=0.005,rounding_size=0.008",
        facecolor="#EFE7D6", edgecolor="#D8CEBC", linewidth=1.0,
        transform=fig.transFigure
    )
    fig.add_artist(strip)
    fig.text(0.06, 0.100,
             "KEY FINDING: Lightning alone is chance (0.498), yet adding GLM to best-track lifts LOSO AUROC in 5/5 seasons (+0.045, p = 0.001, q = 0.005).",
             fontsize=11.0, fontweight="bold", color=ink)
    fig.text(0.06, 0.071,
             "2023-24 holdout: B0+GLM reaches 0.731 (q = 0.042, 6.8% FPR, 12/24 major-2024 hits); FULL reaches 0.800 (q = 0.042, 18.9% FPR) but is n.s. in 5-yr LOSO (p = 0.50).",
             fontsize=10.0, color=muted)

    fig.text(0.045, 0.022,
             "Data: NOAA NHC HURDAT2, GOES-16 GLM-L2-LCFA, GOES-16 ABI-L2-RRQPEF, NCEI OISST v2.1 (retrospective; no atmospheric shear baseline) | CC-BY-4.0",
             fontsize=9.4, color=muted)
    fig.text(0.955, 0.022, "@rpinho_sci", fontsize=11.5, fontweight="bold", color="#7A7265", ha="right")

    fig.savefig(OUT_RAW, dpi=100, facecolor=bg)
    plt.close(fig)

    # Quantize to 256-color indexed PNG directly inside script
    subprocess.run([
        "ffmpeg", "-y", "-i", str(OUT_RAW),
        "-vf", "split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=full[p];[s1][p]paletteuse=dither=none",
        str(OUT_PNG),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    OUT_RAW.unlink(missing_ok=True)
    print("Saved pal256 card:", OUT_PNG, f"({OUT_PNG.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
