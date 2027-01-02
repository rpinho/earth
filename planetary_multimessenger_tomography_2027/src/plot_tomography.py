#!/usr/bin/env python3
"""Render publication-grade 2400x1800 Warm Editorial figure for
Planetary Multi-Messenger Solar-Ionosphere-Ground Tomography (2024-2025).
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Warm Editorial Palette
BG = "#FAF7F2"
PANEL_BG = "#FFFDF9"
INK = "#1E242B"
MUTED = "#5C6670"
GRID = "#E6E0D4"
RUST = "#C84B31"
BLUE = "#2A6F97"
GREEN = "#2D6A4F"
AMBER = "#D97706"
PURPLE = "#6D4C9B"


def setup_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": BG,
        "axes.facecolor": PANEL_BG,
        "axes.edgecolor": "#C9C0B1",
        "axes.linewidth": 0.9,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "font.family": "DejaVu Sans",
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "grid.linestyle": "-",
    })


def quantize_pal256(src_png: pathlib.Path, dst_png: pathlib.Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        pal = pathlib.Path(td) / "palette.png"
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_png),
             "-vf", "palettegen=max_colors=256:stats_mode=single", str(pal)],
            check=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_png), "-i", str(pal),
             "-lavfi", "paletteuse=dither=none", str(dst_png)],
            check=True,
        )


def main() -> None:
    setup_style()
    res = json.loads((DATA_DIR / "tomography_results.json").read_text())
    storms = {s["storm_id"]: s for s in res["storms"]}

    # Load May 2024 G5 time series for Panel A
    may_s = storms["2024_05_g5"]
    shock_t = pd.Timestamp(may_s["l1_shock_utc"])
    omni = pd.read_csv(DATA_DIR / "2024_05_g5_omni_1m.csv")
    omni["t"] = pd.to_datetime(omni["timestamp_utc"], utc=True)
    omni = omni.set_index("t").resample("10min").mean(numeric_only=True)

    nmdb = pd.read_csv(DATA_DIR / "2024_05_g5_nmdb_10m.csv")
    nmdb["t"] = pd.to_datetime(nmdb["timestamp_utc"], utc=True)
    nmdb = nmdb.set_index("t")
    q_end = pd.Timestamp("2024-05-09T00:00:00Z")
    fd_cols = []
    for c in ["SOPO", "OULU", "KERG"]:
        s = pd.to_numeric(nmdb[c], errors="coerce")
        base = s[s.index < q_end].median()
        fd_cols.append(-100.0 * (s - base) / base)
    fd_low = pd.concat(fd_cols, axis=1).mean(axis=1)

    t_min = shock_t - pd.Timedelta(hours=12)
    t_max = shock_t + pd.Timedelta(hours=54)
    o_sub = omni[(omni.index >= t_min) & (omni.index <= t_max)]
    f_sub = fd_low[(fd_low.index >= t_min) & (fd_low.index <= t_max)]
    hrs_o = (o_sub.index - shock_t).total_seconds() / 3600.0
    hrs_f = (f_sub.index - shock_t).total_seconds() / 3600.0

    # Exact 2400x1800 px (12x9 inches at 200 DPI)
    fig = plt.figure(figsize=(12.0, 9.0), dpi=200, facecolor=BG)
    fig.suptitle(
        "Planetary Multi-Messenger Tomography Across 4 Major Solar Cycle 25 Storms",
        fontsize=16.0, fontweight="bold", x=0.04, y=0.968, ha="left", color=INK,
    )
    fig.text(
        0.04, 0.928,
        "5 keyless hardware networks: GOES-16 XRS, e-CALLISTO radio FITS, NASA OMNI L1, NMDB neutron monitors (6), INTERMAGNET (12) | 2024-2025",
        fontsize=9.3, color=MUTED, ha="left",
    )

    outer = gridspec.GridSpec(2, 2, figure=fig, left=0.068, right=0.965, top=0.885, bottom=0.075, wspace=0.28, hspace=0.33)

    # ---------------- PANEL A: May 2024 G5 Multi-Messenger Cascade (3 stacked tracks) ----------------
    inner_a = gridspec.GridSpecFromSubplotSpec(3, 1, subplot_spec=outer[0, 0], hspace=0.15)
    ax_a1 = fig.add_subplot(inner_a[0])
    ax_a2 = fig.add_subplot(inner_a[1], sharex=ax_a1)
    ax_a3 = fig.add_subplot(inner_a[2], sharex=ax_a1)

    ax_a1.set_title("A. May 2024 G5 Cascade: L1 IMF -> Ring Current -> Cosmic Rays", fontsize=10.2, fontweight="bold", loc="left", pad=6)
    ax_a1.axhline(0, color="#B8AFA0", lw=0.8, ls="--")
    ax_a1.plot(hrs_o, o_sub["Bz_gsm_nT"], color=RUST, lw=1.4)
    ax_a1.fill_between(hrs_o, np.minimum(0, o_sub["Bz_gsm_nT"]), 0, color=RUST, alpha=0.18)
    ax_a1.axvline(0, color=INK, lw=1.0, ls=":")
    ax_a1.set_ylabel("IMF Bz\n(nT)", fontsize=8.5, fontweight="bold")
    ax_a1.grid(True, alpha=0.7)
    ax_a1.tick_params(labelbottom=False, labelsize=8)
    shock_lbl = shock_t.strftime("%b %d %H:%MZ")
    ax_a1.text(28.5, -34, f"Shock t=0h\n({shock_lbl})", fontsize=7.5, color=INK, fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.25", fc=PANEL_BG, ec=GRID, alpha=0.9))

    ax_a2.plot(hrs_o, o_sub["SYM_H_nT"], color=BLUE, lw=1.6)
    ax_a2.fill_between(hrs_o, o_sub["SYM_H_nT"], 0, color=BLUE, alpha=0.15)
    ax_a2.axvline(0, color=INK, lw=1.0, ls=":")
    ax_a2.set_ylabel("SYM-H\n(nT)", fontsize=8.5, fontweight="bold")
    ax_a2.grid(True, alpha=0.7)
    ax_a2.tick_params(labelbottom=False, labelsize=8)
    ey_may = int(may_s["cross_correlation_lags"]["Ey_south_to_SYMH_min"]["lag_min"])
    ax_a2.text(28.0, -470, f"Min {int(may_s['sym_h_min_nT'])} nT\n(Ey lag +{ey_may}m)", fontsize=7.5, color=BLUE, fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.25", fc=PANEL_BG, ec=GRID, alpha=0.9))

    ax_a3.plot(hrs_f, f_sub, color=GREEN, lw=1.6)
    ax_a3.fill_between(hrs_f, 0, np.maximum(0, f_sub), color=GREEN, alpha=0.16)
    ax_a3.axvline(0, color=INK, lw=1.0, ls=":")
    ax_a3.set_ylabel("NMDB FD\n(% drop)", fontsize=8.5, fontweight="bold")
    ax_a3.set_xlabel("Hours from L1 ICME Shock Arrival (UTC)", fontsize=9, fontweight="bold")
    ax_a3.set_xlim(-12, 54)
    ax_a3.grid(True, alpha=0.7)
    ax_a3.tick_params(labelsize=8)
    fd_may = int(may_s["cross_correlation_lags"]["SYMH_to_FD_lowRc_min"]["lag_min"])
    fd_avg_may = float(np.mean([may_s["nmdb_fd_by_station"][c]["peak_fd_pct"] for c in ["SOPO", "OULU", "KERG"]]))
    ax_a3.text(22.5, 2.2, f"Low-Rc FD avg {fd_avg_may:.1f}%\n(SYM-H lag +{fd_may}m)", fontsize=7.5, color=GREEN, fontweight="bold",
               bbox=dict(boxstyle="round,pad=0.25", fc=PANEL_BG, ec=GRID, alpha=0.9))

    # ---------------- PANEL B: Cross-Storm Propagation Lags ----------------
    ax_b = fig.add_subplot(outer[0, 1])
    ax_b.set_title("B. Cross-Correlation Lags Across 4 Storms (10-min Grid)", fontsize=10.2, fontweight="bold", loc="left", pad=8)

    storm_order = ["2024_03_g4", "2024_05_g5", "2024_10_g4", "2025_01_g4"]
    storm_labels = ["Mar 2024 G4\n(Equinox)", "May 2024 G5\n(NH Summer)", "Oct 2024 G4\n(Equinox)", "Jan 2025 G4\n(SH Summer)"]
    y_pos = np.arange(len(storm_order))

    ey_lags = [storms[s]["cross_correlation_lags"]["Ey_south_to_SYMH_min"]["lag_min"] for s in storm_order]
    fd_lags = [storms[s]["cross_correlation_lags"]["SYMH_to_FD_lowRc_min"]["lag_min"] for s in storm_order]
    hn_lags = [storms[s]["cross_correlation_lags"]["HighNorth_to_HighSouth_absdH_min"]["lag_min"] for s in storm_order]

    h_bar = 0.24
    ax_b.axvline(0, color=INK, lw=1.0, ls="--", alpha=0.7)
    med_ey = int(res["cross_storm_summary"]["median_Ey_to_SYMH_lag_min"])
    med_fd = int(res["cross_storm_summary"]["median_SYMH_to_FD_lag_min"])
    ax_b.barh(y_pos + h_bar, ey_lags, height=h_bar, color=BLUE, alpha=0.88, label=f"L1 Ey -> SYM-H (med +{med_ey}m)")
    ax_b.barh(y_pos, fd_lags, height=h_bar, color=GREEN, alpha=0.88, label=f"SYM-H -> Forbush Drop (med +{med_fd}m)")
    ax_b.scatter(hn_lags, y_pos - h_bar, color=RUST, s=55, zorder=5, label="High-N <-> High-S (all 0.0m)")

    for i in range(len(storm_order)):
        ax_b.text(ey_lags[i] + 6, y_pos[i] + h_bar, f"+{int(ey_lags[i])}m", va="center", fontsize=8, color=BLUE, fontweight="bold")
        ax_b.text(fd_lags[i] + 6, y_pos[i], f"+{int(fd_lags[i])}m", va="center", fontsize=8, color=GREEN, fontweight="bold")
        ax_b.text(10, y_pos[i] - h_bar, "0m", va="center", fontsize=8, color=RUST, fontweight="bold")

    ax_b.set_yticks(y_pos)
    ax_b.set_yticklabels(storm_labels, fontsize=8.5, fontweight="bold")
    ax_b.invert_yaxis()
    ax_b.set_xlabel("Lag in Minutes (Positive = Downstream Response Lags Driver)", fontsize=9, fontweight="bold")
    ax_b.set_xlim(-22, 470)
    ax_b.grid(True, axis="x", alpha=0.7)
    ax_b.legend(loc="lower right", frameon=True, facecolor=PANEL_BG, edgecolor=GRID, fontsize=7.8)

    # ---------------- PANEL C: Cosmic-Ray Rigidity Scaling (6 Global NMDB Stations) ----------------
    ax_c = fig.add_subplot(outer[1, 0])
    ax_c.set_title("C. Forbush Decrease vs. Cutoff Rigidity (6 NMDB Stations)", fontsize=10.2, fontweight="bold", loc="left", pad=8)

    colors_s = {"2024_03_g4": PURPLE, "2024_05_g5": RUST, "2024_10_g4": BLUE, "2025_01_g4": AMBER}
    short_s = {"2024_03_g4": "Mar 2024 G4", "2024_05_g5": "May 2024 G5", "2024_10_g4": "Oct 2024 G4", "2025_01_g4": "Jan 2025 G4"}
    markers_s = {"2024_03_g4": "o", "2024_05_g5": "s", "2024_10_g4": "^", "2025_01_g4": "D"}

    for sid in storm_order:
        sdata = storms[sid]
        fd_map = sdata["nmdb_fd_by_station"]
        pts = sorted([(v["rc_gv"], v["peak_fd_pct"], k) for k, v in fd_map.items()])
        rcs = [p[0] for p in pts]
        fds = [p[1] for p in pts]
        gam = sdata["nmdb_rigidity_fit"]["gamma_apparent"]
        r2 = sdata["nmdb_rigidity_fit"]["r_squared"]
        ax_c.plot(rcs, fds, marker=markers_s[sid], color=colors_s[sid], lw=1.8, ms=6.2,
                  label=f"{short_s[sid]} (gamma={gam:.2f}, R2={r2:.2f})")

    # Annotate station codes along top
    st_ann = [("SOPO\n(2835m)", 0.10, 24.5), ("OULU", 0.81, 16.0), ("KERG", 1.14, 15.2),
              ("NEWK", 2.40, 15.2), ("JUNG\n(3570m)", 4.49, 12.2), ("MXCO\n(2274m)", 8.28, 11.9)]
    for lbl, rx, ry in st_ann:
        ax_c.text(rx, ry, lbl, fontsize=7.2, color=MUTED, ha="center", va="bottom")

    ax_c.set_xscale("log")
    ax_c.set_yscale("log")
    ax_c.set_xlim(0.075, 11.5)
    ax_c.set_ylim(1.5, 34.0)
    ax_c.set_xlabel("Vertical Cutoff Rigidity Rc (GV, log scale)", fontsize=9, fontweight="bold")
    ax_c.set_ylabel("Peak Forbush Decrease (% drop, log)", fontsize=9, fontweight="bold")
    ax_c.grid(True, which="both", alpha=0.55)
    ax_c.legend(loc="lower left", frameon=True, facecolor=PANEL_BG, edgecolor=GRID, fontsize=8)

    # ---------------- PANEL D: Dipole MLAT vs Ground dH/dt Hazard Audit (12 INTERMAGNET) ----------------
    ax_d = fig.add_subplot(outer[1, 1])
    ax_d.set_title("D. Ground dH/dt vs. Dipole |MLAT| (12 INTERMAGNET)", fontsize=10.2, fontweight="bold", loc="left", pad=8)

    # Highlight auroral oval zone 62-71 deg |MLAT|
    ax_d.axvspan(62, 71, color=AMBER, alpha=0.13, label="Peak Auroral Oval (62-71 deg |MLAT|)")

    # Plot May 2024 G5 (circles) and Jan 2025 SH Summer (triangles)
    for sid, mk, sz, alpha_v, tag in [
        ("2024_05_g5", "o", 68, 0.92, "May 2024 G5"),
        ("2025_01_g4", "^", 62, 0.80, "Jan 2025 G4 (SH Summer)"),
    ]:
        st_m = storms[sid]["station_metrics"]
        n_pts = [(abs(v["mlat_dipole"]), v["rms_dHdt_nT_min"], k) for k, v in st_m.items() if v["hemi"] == "N" and v.get("complete_coverage", True)]
        s_pts = [(abs(v["mlat_dipole"]), v["rms_dHdt_nT_min"], k) for k, v in st_m.items() if v["hemi"] == "S" and v.get("complete_coverage", True)]
        ax_d.scatter([p[0] for p in n_pts], [p[1] for p in n_pts], color=BLUE, marker=mk, s=sz, alpha=alpha_v,
                     edgecolors=INK, linewidths=0.6, label=f"North ({tag})")
        ax_d.scatter([p[0] for p in s_pts], [p[1] for p in s_pts], color=RUST, marker=mk, s=sz, alpha=alpha_v,
                     edgecolors=INK, linewidths=0.6, label=f"South ({tag})")

    # Label key high-latitude stations for May 2024 G5
    may_m = storms["2024_05_g5"]["station_metrics"]
    for code, dx, dy, ha_align in [
        ("abk", -1.5, 3.0, "center"),
        ("maw", 1.8, 2.0, "left"),
        ("hrn", 2.0, 2.2, "left"),
        ("sba", 0.5, -4.5, "center"),
        ("ott", -2.5, 2.8, "center"),
    ]:
        if code in may_m:
            v = may_m[code]
            ax_d.text(abs(v["mlat_dipole"]) + dx, v["rms_dHdt_nT_min"] + dy,
                      f"{code.upper()} ({v['mlat_dipole']:+.0f} deg)", fontsize=7.4, fontweight="bold", color=INK, ha=ha_align)

    ax_d.set_xlabel("Absolute Centered Dipole Latitude |MLAT| (degrees)", fontsize=9, fontweight="bold")
    ax_d.set_ylabel("36h Storm RMS |dH/dt| (nT/min)", fontsize=9, fontweight="bold")
    ax_d.set_xlim(4, 91)
    ax_d.set_ylim(0, 65)
    ax_d.grid(True, alpha=0.7)
    ax_d.legend(loc="upper left", frameon=True, facecolor=PANEL_BG, edgecolor=GRID, fontsize=7.6)

    # Footer & subtle @rpinho_sci watermark
    sim = res["synthetic_injection_recovery"]
    fig.text(
        0.04, 0.018,
        f"Injection-recovery (N={sim['n_injection_trials']}, AR(1) phi={sim['ar1_phi']:.2f}): bias {sim['overall_mean_bias_min']:+.1f}m, RMSE {sim['overall_rmse_min']:.1f}m, CI95 cov {sim['overall_ci95_coverage']*100:.1f}%, null p99 r={sim['null_p99_max_r']:.3f} ({sim['null_count_exceeding_0p65']}/{sim['null_n_trials']} >=0.65).",
        fontsize=7.3, color=MUTED, ha="left",
    )
    fig.text(
        0.965, 0.018,
        "@rpinho_sci",
        fontsize=9.2, fontweight="bold", color=MUTED, alpha=0.72, ha="right",
    )

    raw_png = FIG_DIR / "_raw_tomography_v1.png"
    out_png = FIG_DIR / "planetary_multimessenger_tomography_v1.png"
    fig.savefig(raw_png, dpi=200, facecolor=BG)
    plt.close(fig)

    quantize_pal256(raw_png, out_png)
    raw_png.unlink(missing_ok=True)
    print(f"Wrote {out_png} ({out_png.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
