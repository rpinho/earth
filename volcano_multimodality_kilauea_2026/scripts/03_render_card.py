#!/usr/bin/env python3
"""
Render clean, zero-overlap 4:3 Warm Editorial summary card (1600x1200) for
Kilauea Episode 59 5-modality volcano eruption detector, quantize to 256-color
indexed PNG (ffmpeg palettegen/paletteuse dither=none), and verify byte gate.
"""

import os
import json
import subprocess
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

import os as _os
BASE = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
RES = f"{BASE}/results"
FIG = f"{BASE}/figures"
os.makedirs(FIG, exist_ok=True)

BG = "#FAF8F4"
PANEL = "#FFFFFF"
INK = "#1C1917"
MUTED = "#57534E"
GRID = "#E7E5E4"
CRIMSON = "#B91C1C"
AMBER = "#D97706"
TEAL = "#0F766E"
NAVY = "#1D4ED8"
SLATE = "#78716C"
PURPLE = "#6D28D9"


def main():
    wdf = pd.read_csv(f"{RES}/waveforms_5min_40windows.csv")
    gdf = pd.read_csv(f"{RES}/goes18_fdcf_40windows.csv")
    ndf = pd.read_csv(f"{RES}/nexrad_phwa_ep59.csv")

    ep_w = wdf[wdf["window_id"] == "EP59"].sort_values("rel_min").copy()
    ep_w["hflf"] = ep_w["seis_rsam_5_15_um_s"] / (ep_w["seis_rsam_1_5_um_s"] + 1e-9)
    ep_w["hflf_s"] = ep_w["hflf"].rolling(6, min_periods=2).median()
    ep_g = gdf[gdf["window_id"] == "EP59"].sort_values("rel_min").copy()
    ep_n = ndf[ndf["window_id"] == "EP59"].sort_values("rel_min").copy()

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig = plt.figure(figsize=(16, 12), dpi=100, facecolor=BG)

    # Header
    fig.text(0.035, 0.948, "Kilauea Episode 59: Two Real-Time Open Sensors Catch Eruptions Hours Early",
             fontsize=22.5, fontweight="bold", color=INK)
    fig.text(0.035, 0.916,
             "Dec 28, 2026 (6:15-8:15 AM HST)  |  20 eruptions vs 20 matched quiet days  |  Strictly causal (zero lookahead)  |  USGS, EarthScope, UNR & NOAA",
             fontsize=12.0, color=MUTED)

    # Fact-check banner (2 clean wrapped lines, zero overflow)
    fc_box = mpatches.FancyBboxPatch((0.035, 0.840), 0.93, 0.058, boxstyle="round,pad=0.008",
                                     facecolor="#FEF3C7", edgecolor="#F59E0B", linewidth=1.2,
                                     transform=fig.transFigure)
    fig.patches.append(fc_box)
    fig.text(0.048, 0.879,
             "FACT-CHECK:  2h duration (shortest since Dec 2024), 23,000 ft plume & 6.2M m3 CONFIRMED; 1,580 m3/s prelim (~1,600 m3/s Dec 29).",
             fontsize=10.8, fontweight="bold", color="#92400E", va="center")
    fig.text(0.048, 0.856,
             "USGS DEC 29 REVISION:  Maximum lava fountains revised UP +36% from 650 ft (200 m) to 885 ft (270 m); avg rate revised 460 -> 550 m3/s.",
             fontsize=10.8, fontweight="bold", color="#B45309", va="center")

    # ------------------------------------------------------------------
    # LEFT PANEL: Episode 59 5-Modality Forensic Timeline (x=0.085..0.445)
    # ------------------------------------------------------------------
    fig.text(0.035, 0.805, "Episode 59 Multi-Sensor Timeline (Dec 28, 2026)",
             fontsize=14.5, fontweight="bold", color=INK)

    specs = [
        (0.655, "1. Seismic Spectral Shift (HV.RIMD 5-15 / 1-5 Hz)", TEAL, ep_w["rel_min"] / 60.0, ep_w["hflf_s"], "HF/LF"),
        (0.495, "2. Orbital Thermal (GOES-18 FRP, 35,786 km)", CRIMSON, ep_g["rel_min"] / 60.0, ep_g["frp_sum_mw"].fillna(0) / 1000.0, "GW"),
        (0.335, "3. Acoustic Infrasound (HV.AHUD 0.5-10 Hz)", AMBER, ep_w["rel_min"] / 60.0, ep_w["infra_rms_pa"], "Pa"),
        (0.175, "4. Doppler Weather Radar (NEXRAD PHWA)", PURPLE, ep_n["rel_min"] / 60.0, ep_n["max_dbz"], "dBZ"),
    ]
    for idx, (y0, title, col, tx, ty, unit) in enumerate(specs):
        ax = fig.add_axes([0.085, y0, 0.365, 0.115], facecolor=PANEL)
        ax.axvspan(-12, 0, color="#FEF2F2", alpha=0.50, zorder=0)
        ax.axvspan(0, 2.0, color="#FEE2E2", alpha=0.95, zorder=0)
        ax.axvline(0, color=CRIMSON, linestyle="--", linewidth=1.5, zorder=4)
        ax.plot(tx, ty, color=col, linewidth=2.1, zorder=3)
        ax.fill_between(tx, 0, ty, color=col, alpha=0.14, zorder=2)
        ax.set_xlim(-12, 3.0)
        ax.grid(True, color=GRID, linewidth=0.7)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_ylabel(unit, fontsize=9.5, color=MUTED)
        ax.tick_params(labelsize=9.0, colors=MUTED)
        ax.set_title(title, fontsize=10.2, fontweight="bold", color=col, loc="left", pad=4)

        if idx == 0:
            ax.set_ylim(0, 1.25)
            ax.text(0.15, 1.12, "Fountaining\n6:15-8:15 AM", fontsize=8.0, fontweight="bold", color=CRIMSON, va="top")
            ax.text(-11.6, 0.96, "HVO human WATCH VAN issued\n-576m early (8:39 PM Dec 27)",
                    fontsize=8.3, fontweight="bold", color=NAVY, va="top",
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="#EFF6FF", edgecolor=NAVY, lw=0.9))
        elif idx == 1:
            ax.set_ylim(0, 19.5)
            ax.annotate("2.9 GW at -3.0h\n8.9 GW at -20m", xy=(-3.0, 2.93), xytext=(-11.3, 12.5),
                        fontsize=8.5, fontweight="bold", color=CRIMSON,
                        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2))
            ax.text(-0.2, 16.8, "16.4 GW peak", fontsize=8.5, fontweight="bold", color=CRIMSON, ha="right")
        elif idx == 2:
            ax.set_ylim(0, 4.6)
            ax.text(-11.5, 3.5, "Pre-onset: 0.94 Pa (4.9x ctrl)\nPeak roar: 4.02 Pa (21x ctrl)",
                    fontsize=8.4, color="#92400E", va="top")
        elif idx == 3:
            ax.set_ylim(0, 78)
            ax.annotate("68.5 dBZ tephra column\n>17,917 ft (6.25 deg beam cap)", xy=(1.3, 68.5), xytext=(-11.5, 50.0),
                        fontsize=8.4, fontweight="bold", color=PURPLE,
                        arrowprops=dict(arrowstyle="->", color=PURPLE, lw=1.2))
            ax.set_xlabel("Hours Relative to Episode 59 Onset (0 = 6:15 AM HST, Dec 28, 2026)",
                          fontsize=10.2, fontweight="bold", color=INK)
        if idx < 3:
            ax.set_xticklabels([])

    # ------------------------------------------------------------------
    # RIGHT PANEL: Out-of-Sample Pre-Eruption AUROC (x=0.59..0.96)
    # ------------------------------------------------------------------
    ax_r = fig.add_axes([0.595, 0.375, 0.370, 0.410], facecolor=PANEL)
    ax_r.set_title("Pre-Eruption Detection (Strictly Before Fountaining)\nLeave-One-Pair-Out CV: 20 Episodes vs 20 Quiet Controls",
                   fontsize=13.0, fontweight="bold", color=INK, pad=10, loc="left")

    order = [
        ("Infrasound\n(HV.AHUD Pa)", 0.5025, SLATE, "Wind-masked pre-onset\n(0.9000 co-eruptive)"),
        ("Seismic Naive\n(1-5 Hz RSAM)", 0.5250, SLATE, "Amplitude FAILS pre-onset\n(0.9775 co-eruptive)"),
        ("GOES-18 Space\n(Thermal FRP)", 0.8900, AMBER, "16/20 online >=105m early\n(4 no FDCF detection)"),
        ("3-Sensor Stream\n(Seis+Infra+GOES)", 0.9525, NAVY, "11/20 online | 1/20 FP\n(wind noise hurts fusion)"),
        ("Seismic Spectral\n(5-15 / 1-5 Hz)", 0.9875, TEAL, "16/20 online | 590m lead\n2.3x on 2nd station BYL"),
        ("2-Sensor Fusion\n(Seis HF/LF+GOES)", 1.0000, CRIMSON, "20/20 online | 0/20 FP!\n205m med lead | 5/5 fwd"),
    ]
    y_pos = np.arange(len(order))
    vals = [x[1] for x in order]
    cols = [x[2] for x in order]
    labels = [x[0] for x in order]

    bars = ax_r.barh(y_pos, vals, color=cols, height=0.62, edgecolor="none", zorder=3)
    ax_r.axvline(0.5, color=MUTED, linestyle=":", linewidth=1.2, zorder=2)
    ax_r.set_xlim(0.0, 1.62)
    ax_r.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_r.set_yticks(y_pos)
    ax_r.set_yticklabels(labels, fontsize=10.0, fontweight="bold", color=INK)
    ax_r.set_xlabel("Out-of-Sample AUROC (Strict Zero Lookahead)", fontsize=10.5, fontweight="bold", color=INK)
    ax_r.grid(True, axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)

    for bar, (_, val, col, note) in zip(bars, order):
        ax_r.text(val + 0.025, bar.get_y() + bar.get_height() / 2 + 0.14, f"{val:.3f}",
                  fontsize=11.0, fontweight="bold", color=col, va="center")
        ax_r.text(val + 0.025, bar.get_y() + bar.get_height() / 2 - 0.14, note,
                  fontsize=7.6, color=MUTED, va="center", linespacing=1.15)

    # Bottom-Right Callout Box
    box_br = mpatches.FancyBboxPatch((0.520, 0.125), 0.445, 0.175, boxstyle="round,pad=0.012",
                                     facecolor="#F0FDFA", edgecolor=TEAL, linewidth=1.3,
                                     transform=fig.transFigure)
    fig.patches.append(box_br)
    fig.text(0.535, 0.280, "WHY MULTI-MODALITY WINS + CROSS-VOLCANO CHECK",
             fontsize=11.2, fontweight="bold", color=TEAL)
    fig.text(0.535, 0.244,
             "1. GOES-18 had no pre-onset detection on 4/20 episodes; seismic HF/LF catches all 4.",
             fontsize=10.0, color=INK)
    fig.text(0.535, 0.212,
             "2. Zero-GPS 2-sensor fusion catches 20/20 online (0/20 FP), 165m early on Ep 59.",
             fontsize=10.0, color=INK)
    fig.text(0.535, 0.180,
             "3. Single-event Etna case study (June 2, 2025, INGV IV.ECPN): 23.4x tremor",
             fontsize=10.0, color=INK)
    fig.text(0.535, 0.152,
             "    ramp triggered 6.5h before fountaining (7.8h before PDC, 0 control FP).",
             fontsize=10.0, color=INK)

    # Footer & Subtle @rpinho_sci Watermark
    fig.text(0.035, 0.052,
             "Primary Sources: USGS HVO Notices (Dec 27-29, 2026) & Eruption Catalog | EarthScope FDSN (HV.RIMD, HV.BYL, HV.AHUD) | UNR IGS20 GPS | NOAA GOES-18 & NEXRAD PHWA | INGV IV.ECPN",
             fontsize=8.6, color=MUTED)
    fig.text(0.965, 0.022, "@rpinho_sci", fontsize=11.5, fontweight="bold", color=MUTED,
             ha="right", va="bottom", alpha=0.72)

    raw_png = f"{FIG}/kilauea_ep59_multimodality_card_raw.png"
    pal_png = f"{FIG}/kilauea_ep59_multimodality_card_v4.png"
    jpg_tmp = f"{FIG}/_tmp_q85.jpg"
    fig.savefig(raw_png, dpi=100, facecolor=BG)
    plt.close(fig)

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", raw_png,
        "-vf", "palettegen=max_colors=256:stats_mode=diff",
        f"{FIG}/_pal.png"
    ], check=True)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", raw_png, "-i", f"{FIG}/_pal.png",
        "-lavfi", "paletteuse=dither=none", pal_png
    ], check=True)
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", raw_png, "--out", jpg_tmp],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    png_b = os.path.getsize(pal_png)
    jpg_b = os.path.getsize(jpg_tmp)
    ratio = png_b / jpg_b
    print(f"[CARD] {pal_png}: pal256={png_b:,} bytes vs sips_Q85_JPG={jpg_b:,} bytes (ratio={ratio:.3f}, gate < 0.50: {'PASS' if ratio < 0.50 else 'CHECK'})")
    for tmp in (raw_png, f"{FIG}/_pal.png", jpg_tmp):
        if os.path.exists(tmp):
            os.remove(tmp)


if __name__ == "__main__":
    main()
