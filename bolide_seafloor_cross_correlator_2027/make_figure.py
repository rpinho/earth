#!/usr/bin/env python3
"""Generate 2400x1800 pal256 editorial figure for the Global Bolide & Seafloor Cross-Correlator."""

import json
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_DIR = Path(__file__).resolve().parent
RESULTS_PATH = REPO_DIR / "results.json"
RAW_PNG = REPO_DIR / "_tmp_raw_2400x1800.png"
OUT_PNG = REPO_DIR / "bolide_seafloor_cross_correlator_v1.png"

BG = "#FAF6EE"
PANEL_BG = "#FFFDF9"
INK = "#1E2226"
MUTED = "#5A626A"
GRID = "#E3DDD2"
C_BLUE = "#1F5A8A"
C_ORANGE = "#C85A17"
C_TEAL = "#1C7C6B"
C_RED = "#B22222"
C_PURPLE = "#6A4C93"


def main() -> None:
    data = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#C9C1B4",
            "axes.linewidth": 1.0,
            "xtick.color": INK,
            "ytick.color": INK,
            "text.color": INK,
        }
    )

    fig = plt.figure(figsize=(12, 9), dpi=200, facecolor=BG)
    gs = fig.add_gridspec(2, 2, left=0.075, right=0.965, top=0.865, bottom=0.085, wspace=0.25, hspace=0.32)

    fig.text(
        0.075,
        0.945,
        "Multi-Network Bolide Airburst & Deep-Sea Hydrophone Cross-Correlator",
        fontsize=18,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.075,
        0.910,
        "4/4 CNEOS bolides recovered across EarthScope, CTBTO & Raspberry Shake (p < 1e-4); Mojave GMN null rejected; OOI seafloor audited",
        fontsize=9.8,
        color=MUTED,
    )

    # Panel A: 2026-08-14 Central Washington Moveout
    ax_a = fig.add_subplot(gs[0, 0], facecolor=PANEL_BG)
    wa = [e for e in data["positive_controls"] if e["id"] == "2026-08-14_Washington"][0]
    for st in wa["stations"]:
        ng = st["network_group"]
        ch = st["channel_type"]
        if ng == "RShake":
            col, mk, lbl = C_ORANGE, "o", "Raspberry Shake (AM HDF)"
        elif st["nslc"].startswith("IM."):
            col, mk, lbl = C_TEAL, "D", "CTBTO Array (IM.I56US BDF)"
        elif ch == "infrasound":
            col, mk, lbl = C_PURPLE, "s", "Volcano Infrasound (CC BDF)"
        else:
            col, mk, lbl = C_BLUE, "^", "EarthScope Seismic (UW HHZ)"
        ax_a.scatter(
            st["t_peak_s"],
            st["r3d_km"],
            c=col,
            marker=mk,
            s=62,
            edgecolors=INK,
            linewidths=0.6,
            zorder=4,
            label=lbl,
        )
    # Deduplicate legend
    handles, labels = ax_a.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    t_line = np.linspace(40, 740, 100)
    c_fit = wa["vespagram_best_c3d_kms"]
    ax_a.plot(t_line, c_fit * t_line, "--", color=INK, lw=1.4, alpha=0.75, label=f"Best 3D celerity ({c_fit:.3f} km/s)")
    by_label[f"Best 3D celerity ({c_fit:.3f} km/s)"] = ax_a.lines[-1]
    ax_a.set_title("A. 2026-08-14 Washington Bolide (0.13 kt): 3-Network Moveout", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_a.set_xlabel("Arrival Time After CNEOS Origin (s)", fontsize=9.5)
    ax_a.set_ylabel("3D Slant Range from Burst (km)", fontsize=9.5)
    ax_a.grid(True, color=GRID, lw=0.7)
    ax_a.legend(by_label.values(), by_label.keys(), fontsize=7.8, loc="upper left", frameon=True, facecolor=PANEL_BG, edgecolor=GRID)
    ax_a.annotate(
        "IM.I56US array\nmedian r = 0.851\nclosure = 0.05 s",
        xy=(598, 184),
        xytext=(435, 85),
        fontsize=8.2,
        color=C_TEAL,
        fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.1),
    )

    # Panel B: T_3rd Order Statistic vs 10,000-Trial MC Null p99.9
    ax_b = fig.add_subplot(gs[0, 1], facecolor=PANEL_BG)
    ev_list = data["positive_controls"] + [data["uncataloged_gmn_search"]]
    short_names = [
        "Cape Cod\n1.10 kt",
        "Washington\n0.13 kt",
        "Georgia\n0.48 kt",
        "Ohio\n0.37 kt",
        "Mojave GMN\n(Uncataloged)",
    ]
    t3_vals = [e["vespagram_t3_score"] for e in ev_list]
    null_999 = [e["mc_null_10k_t3"]["null_p999"] for e in ev_list]
    colors_b = [C_BLUE, C_BLUE, C_BLUE, C_BLUE, C_RED]
    x_pos = np.arange(len(ev_list))
    bars = ax_b.bar(x_pos, t3_vals, width=0.52, color=colors_b, edgecolor=INK, linewidth=0.7, zorder=3, label="Observed T_3rd (3rd-largest site)")
    ax_b.scatter(x_pos, null_999, color="#111111", marker="_", s=520, linewidths=2.6, zorder=5, label="10k MC Null 99.9th Percentile")
    for i, (v, n9) in enumerate(zip(t3_vals, null_999)):
        tag = "p < 1e-4" if i < 4 else "p = 0.280\n(Null)"
        ax_b.text(i, max(v, n9) + 0.18, tag, ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=INK if i < 4 else C_RED)
    ax_b.set_xticks(x_pos)
    ax_b.set_xticklabels(short_names, fontsize=8.4)
    ax_b.set_ylim(0, 6.4)
    ax_b.set_ylabel("Site-Grouped T_3rd Score (log1p z)", fontsize=9.5)
    ax_b.set_title("B. Multi-Site Detection Score vs. 10,000-Trial MC Null", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_b.grid(True, axis="y", color=GRID, lw=0.7)
    ax_b.legend(fontsize=8.0, loc="upper right", frameon=True, facecolor=PANEL_BG, edgecolor=GRID)

    # Panel C: 4-Site Synthetic Friedlander Injection-Recovery
    ax_c = fig.add_subplot(gs[1, 0], facecolor=PANEL_BG)
    inj = data["synthetic_injection_recovery"]["amplitudes"]
    amps = [r["inband_peak_pa"] for r in inj]
    rates = [r["recovery_rate"] * 100.0 for r in inj]
    x_idx = np.arange(len(amps))
    ax_c.plot(x_idx, rates, "-o", color=C_TEAL, lw=2.2, markersize=7, markeredgecolor=INK, zorder=4, label="4-site network recovery (>=3/4 coherent)")
    ax_c.axhline(90.0, color=MUTED, ls=":", lw=1.1, label="90% completeness reference")
    for xi, rt in zip(x_idx, rates):
        ax_c.text(xi, rt + 3.0, f"{rt:.0f}%", ha="center", fontsize=8.0, color=INK)
    ax_c.set_xticks(x_idx)
    ax_c.set_xticklabels([f"{a:.2f}" for a in amps], fontsize=8.5)
    ax_c.set_ylim(-5, 108)
    ax_c.set_xlabel("Injected In-Band (0.5-5 Hz) Peak Overpressure (Pa)", fontsize=9.5)
    ax_c.set_ylabel("4-Site Recovery Rate (%)", fontsize=9.5)
    ax_c.set_title("C. Synthetic Friedlander Injection-Recovery (Incl. 0.00 Pa Blank)", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_c.grid(True, color=GRID, lw=0.7)
    ax_c.legend(fontsize=8.0, loc="lower right", frameon=True, facecolor=PANEL_BG, edgecolor=GRID)
    ax_c.annotate(
        "Blank control (0.00 Pa):\n0/100 false recoveries",
        xy=(0, 0),
        xytext=(0.7, 32),
        fontsize=8.2,
        color=C_ORANGE,
        fontweight="bold",
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.1),
    )

    # Panel D: NSF OOI Seafloor Hydrophone-Seismometer Coherence (OO.AXBA1, -2607 m)
    ax_d = fig.add_subplot(gs[1, 1], facecolor=PANEL_BG)
    sp = data["ooi_seafloor_hydrophone_analysis"]["axial_spectral_profile"]
    freqs = np.array(sp["freqs_hz"], dtype=float)
    coh = np.array(sp["coherence"], dtype=float)
    ax_d.plot(freqs, coh, color=C_BLUE, lw=1.5, label="OO.AXBA1 HDH-HHZ Coherence (-2,607 m)")
    ax_d.axvspan(0.2, 1.0, color=C_ORANGE, alpha=0.18, label="Microseism band (0.2-1.0 Hz): mean 0.536")
    ax_d.set_xlim(0.0, 20.0)
    ax_d.set_ylim(0.0, 1.02)
    ax_d.set_xlabel("Frequency (Hz)", fontsize=9.5)
    ax_d.set_ylabel("Magnitude-Squared Coherence C^2(f)", fontsize=9.5)
    ax_d.set_title("D. NSF OOI Axial Seamount Seafloor Coherence", fontsize=11.5, fontweight="bold", loc="left", pad=8)
    ax_d.grid(True, color=GRID, lw=0.7)
    ax_d.legend(fontsize=8.0, loc="upper right", frameon=True, facecolor=PANEL_BG, edgecolor=GRID)
    ax_d.text(
        4.2,
        0.58,
        "Pre-event 200 s: 0.612 | Post-event 200 s: 0.536\n"
        "Confirms persistent ambient Rayleigh microseism\n"
        "(not a bolide transient). Offshore 2022-06-07\n"
        "Mendocino air+water window: SNR = 4.06 (null).",
        fontsize=8.1,
        color=INK,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG, edgecolor=GRID),
    )

    fig.text(
        0.075,
        0.018,
        "Sources: NASA CNEOS Fireball API, Global Meteor Network (GMN), EarthScope/IRIS FDSNWS (N4/UW/CC/IM/NE/US/OH/CI/OO), Raspberry Shake FDSNWS (AM).",
        fontsize=8.0,
        color=MUTED,
    )
    fig.text(
        0.965,
        0.018,
        "@rpinho_sci",
        fontsize=9.5,
        fontweight="bold",
        color=MUTED,
        ha="right",
    )

    fig.savefig(RAW_PNG, dpi=200, facecolor=BG)
    plt.close(fig)

    # Quantize to crisp 256-color indexed PNG (pal256) using ffmpeg palettegen/paletteuse dither=none
    pal_png = REPO_DIR / "_tmp_palette.png"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(RAW_PNG), "-vf", "palettegen=max_colors=256:stats_mode=full", str(pal_png)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(RAW_PNG), "-i", str(pal_png), "-lavfi", "paletteuse=dither=none", str(OUT_PNG)],
        check=True,
    )
    RAW_PNG.unlink(missing_ok=True)
    pal_png.unlink(missing_ok=True)
    print(f"Wrote {OUT_PNG} ({OUT_PNG.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
