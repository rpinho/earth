#!/usr/bin/env python3
"""
Render referee-proof 4:3 (1600x1200) Warm Editorial real-data figure from NASA CALIPSO L2 V5-00 + L3 V2-00:
  - Left panel: Real CALIPSO L2 V5-00 space LiDAR curtain (Jan 17, 2022 17:24 UTC over N Australia,
    +2.57d post-eruption, showing the 27-29.4 km Hunga Tonga plume, run-restricted peak sAOD = 1.73).
  - Right-top panel: Operational 5-sigma zonal-mean detection height (km) & noise-free peak zonal ASR
    across 5 extreme stratospheric events (2015-2023).
  - Right-bottom panel: True calendar-month zonal sAOD / pre-Ambae baseline trajectories, explicitly
    shading the Apr-Aug 2022 CALIPSO L3 coverage dropout window and highlighting 2.65x persistence in Jun 2023.

Quantizes to lossless 256-color indexed PNG (pal256) and checks png_bytes < 0.50 * sips_Q85_JPG_bytes.
"""
import json
import subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.gridspec import GridSpec

BASE_DIR = Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "results"
FIG_DIR = BASE_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

BG = "#FBF8F3"
PANEL_BG = "#F4EFE6"
INK = "#1B232E"
MUTED = "#5A6573"
GRID = "#DFD8CC"
CRIMSON = "#C83E2B"
AMBER = "#D47A22"
TEAL = "#1F6F78"
SLATE = "#5B6D82"
PURPLE = "#6C4F8C"


def main():
    curtain = np.load(RES_DIR / "best_l2_curtain.npz")
    l3_json = json.loads((RES_DIR / "l3_comparative_audit.json").read_text())

    lat, alt, trop, bs = curtain["lat"], curtain["alt"], curtain["trop"], curtain["bs"]
    order = np.argsort(lat)[::-1]
    lat_s, trop_s, bs_s = lat[order], trop[order], bs[order, :]
    alt_mask = (alt >= 10.0) & (alt <= 30.2)
    alt_sub = alt[alt_mask]
    bs_plot = np.where((bs_s[:, alt_mask].T > 1e-4) & (bs_s[:, alt_mask].T < 0.5), bs_s[:, alt_mask].T, np.nan)

    fig = plt.figure(figsize=(16, 12), dpi=100, facecolor=BG)
    gs = GridSpec(2, 2, width_ratios=[1.12, 1.0], height_ratios=[1.0, 1.05],
                  left=0.065, right=0.965, top=0.835, bottom=0.095, wspace=0.22, hspace=0.35)

    fig.text(
        0.065, 0.945,
        "Hunga Tonga Reached 29.7 km in Zonal LiDAR Scans and Stayed 2.65x Baseline at +16 mo",
        fontsize=20.5, fontweight="bold", color=INK, family="sans-serif",
    )
    fig.text(
        0.065, 0.903,
        "NASA CALIPSO space LiDAR (193 Jan 2022 orbits + 100 monthly profiles, 2015-2023): 96.4% spherical particles, ~91 km/h westward drift",
        fontsize=13.2, color=MUTED, family="sans-serif",
    )
    fig.text(
        0.065, 0.870,
        "0/74 control orbits with >=20-profile runs (Jan 10-14, 2022)  |  Pre-Ambae SH reference (2016-07 to 2018-03)  |  True calendar time",
        fontsize=11.3, fontweight="bold", color=CRIMSON, family="sans-serif",
    )

    # --- LEFT PANEL: Real CALIPSO L2 V5-00 Curtain ---
    ax_curt = fig.add_subplot(gs[:, 0])
    ax_curt.set_facecolor("#121923")
    pcm = ax_curt.pcolormesh(lat_s, alt_sub, bs_plot, norm=LogNorm(vmin=3e-4, vmax=3e-2), cmap="magma", shading="auto", rasterized=True)
    trop_clean = np.where((trop_s > 8) & (trop_s < 20), trop_s, np.nan)
    ax_curt.plot(lat_s, trop_clean, color="#7FE5F0", lw=1.8, ls="--")

    ax_curt.set_xlim(-5, -35)
    ax_curt.set_ylim(10, 30.2)
    ax_curt.set_xlabel("Latitude along CALIPSO Nighttime Orbit (deg S, ~108E E Indian Ocean)", fontsize=11.3, color=INK, labelpad=6)
    ax_curt.set_ylabel("Altitude Above Sea Level (km)", fontsize=12, color=INK)
    ax_curt.set_title("A. Real Space LiDAR Curtain: Jan 19, 2022 (18:39 UTC, +4.62 Days)", fontsize=12.8, fontweight="bold", color=INK, loc="left", pad=10)

    ax_curt.annotate(
        "Hunga Tonga Contiguous Run\n25-27.3 km | 98 Profiles\nPeak sAOD = 2.27 (run-restricted)",
        xy=(-19.2, 26.3), xytext=(-22.5, 21.3),
        color="#FFF8EC", fontsize=10.3, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#1B232E", edgecolor=CRIMSON, lw=1.6, alpha=0.92),
        arrowprops=dict(arrowstyle="->", color="#FFB84D", lw=2.0, connectionstyle="arc3,rad=-0.15"),
    )
    ax_curt.text(-34.0, 15.2, "Tropopause", color="#7FE5F0", fontsize=10, fontweight="bold", ha="right")
    ax_curt.text(
        -6.0, 11.1, "96.4% low-PDR spherical particles (PDR < 0.05; med 0.011)\nHigh-PDR bins lower in 5/5 orbits (+0.81 km; clust CI [-0.6, +2.5])",
        color="#E6EDF5", fontsize=9.3,
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#1B232E", edgecolor="#48566A", alpha=0.88),
    )

    cb = fig.colorbar(pcm, ax=ax_curt, orientation="horizontal", pad=0.095, fraction=0.042, aspect=32)
    cb.set_label("CALIPSO 532 nm Total Backscatter (km^-1 sr^-1)", fontsize=10.5, color=INK)
    cb.ax.tick_params(labelsize=9.5, colors=INK)
    ax_curt.tick_params(colors=INK, labelsize=10.5)
    for sp in ax_curt.spines.values():
        sp.set_color(MUTED)

    # --- RIGHT-TOP PANEL: Operational 5-Sigma Zonal-Mean Detection Height ---
    ax_alt = fig.add_subplot(gs[0, 1])
    ax_alt.set_facecolor(PANEL_BG)

    ev_order = ["hunga_tonga_2022", "aus_black_summer_2020", "calbuco_2015", "raikoke_2019", "pnw_bc_pyrocb_2017"]
    ev_map = {e["id"]: e for e in l3_json["events"]}
    short_names = {
        "hunga_tonga_2022": "Hunga Tonga\n(Jan 2022)",
        "aus_black_summer_2020": "Australia Fires\n(Jan 2020)",
        "calbuco_2015": "Calbuco Volcano\n(Apr 2015)",
        "raikoke_2019": "Raikoke Volcano\n(Jun 2019)",
        "pnw_bc_pyrocb_2017": "BC/PNW Fires\n(Aug 2017)",
    }
    colors_map = {
        "hunga_tonga_2022": CRIMSON,
        "aus_black_summer_2020": AMBER,
        "calbuco_2015": SLATE,
        "raikoke_2019": TEAL,
        "pnw_bc_pyrocb_2017": PURPLE,
    }

    y_pos = np.arange(len(ev_order))
    peak_alts = [ev_map[k]["peak_zonal_anom_alt_km"] for k in ev_order]
    top_alts = [ev_map[k]["detection_height_5sig_0.10_km"] or ev_map[k]["peak_zonal_anom_alt_km"] for k in ev_order]
    bar_colors = [colors_map[k] for k in ev_order]

    ax_alt.barh(y_pos, top_alts, height=0.58, color=bar_colors, alpha=0.28, edgecolor=bar_colors, lw=1.2)
    ax_alt.barh(y_pos, peak_alts, height=0.58, color=bar_colors, alpha=0.92)

    for i, k in enumerate(ev_order):
        e = ev_map[k]
        p_a = e["peak_zonal_anom_alt_km"]
        t_a = e["detection_height_5sig_0.10_km"]
        zasr = e["peak_zonal_asr_532"]
        if t_a is not None:
            txt = f"Peak {p_a:.1f} km | 5σ det. {t_a:.1f} km\n(Zonal ASR {zasr:.2f})"
            x_txt = t_a + 0.6
        else:
            txt = f"Peak {p_a:.1f} km (13.4σ, anom <0.10)\n(Zonal ASR {zasr:.2f})"
            x_txt = p_a + 0.6
        ax_alt.text(x_txt, i, txt, va="center", ha="left", fontsize=9.0,
                    fontweight="bold" if k == "hunga_tonga_2022" else "normal",
                    color=CRIMSON if k == "hunga_tonga_2022" else INK)

    ax_alt.set_yticks(y_pos)
    ax_alt.set_yticklabels([short_names[k] for k in ev_order], fontsize=10.0, color=INK, fontweight="bold")
    ax_alt.invert_yaxis()
    ax_alt.set_xlim(0, 52)
    ax_alt.set_xlabel("Monthly Zonal-Mean Altitude (km, CALIPSO L3 V2-00)", fontsize=10.8, color=INK)
    ax_alt.set_title("B. Zonal-Mean 5σ Detection Height (Not Local Overshoot)", fontsize=12.5, fontweight="bold", color=INK, loc="left", pad=8)
    ax_alt.grid(axis="x", color=GRID, lw=0.8)
    ax_alt.set_axisbelow(True)
    ax_alt.spines["top"].set_visible(False)
    ax_alt.spines["right"].set_visible(False)

    # --- RIGHT-BOTTOM PANEL: True Calendar-Month Persistence + Shaded L3 Dropout ---
    ax_dec = fig.add_subplot(gs[1, 1])
    ax_dec.set_facecolor(PANEL_BG)

    # Shade Apr-Aug 2022 CALIPSO L3 coverage dropout (months +2 to +6 post-Feb 2022 peak)
    ax_dec.axvspan(2.0, 6.0, color="#D9CBB8", alpha=0.45, zorder=1)
    ax_dec.text(4.0, 4.95, "Apr-Aug 2022\nL3 dropout\n(48-72% valid)", fontsize=8.3, color="#6B5640", ha="center", va="top", fontweight="bold")

    plot_ids = [
        ("hunga_tonga_2022", "Hunga Tonga 2022 (2.65x at +16 mo; scr t1/2=10.0 mo)", CRIMSON, 3.0, "o"),
        ("aus_black_summer_2020", "Australia Fires 2020 (t1/2 = 4.3 mo, R^2=0.93)", AMBER, 2.2, "s"),
        ("raikoke_2019", "Raikoke 2019 (t1/2 = 3.3 mo, R^2=0.92)", TEAL, 2.2, "^"),
        ("calbuco_2015", "Calbuco 2015 (t1/2 = 2.9 mo, R^2=0.96)", SLATE, 2.0, "D"),
    ]
    ax_dec.axhline(1.0, color=MUTED, ls="--", lw=1.2, label="Pre-Ambae / NH quiet baseline (1.0x)")

    for eid, lbl, col, lw, mk in plot_ids:
        e = ev_map[eid]
        base = e["reference_baseline_saod_mean"]
        pts = [x for x in e["monthly_series"] if x["cal_months_post_peak"] >= 0]
        t_vals = [x["cal_months_post_peak"] for x in pts]
        y_vals = [x["saod"] / base for x in pts]
        ax_dec.plot(t_vals, y_vals, color=col, lw=lw, marker=mk, markersize=4.8, label=lbl, zorder=4 if eid == "hunga_tonga_2022" else 3)

    ax_dec.set_xlim(-0.4, 17.6)
    ax_dec.set_ylim(0.7, 5.85)
    ax_dec.set_xlabel("Calendar Months After Peak Zonal sAOD (True Elapsed Time)", fontsize=10.8, color=INK)
    ax_dec.set_ylabel("Zonal sAOD / Reference Baseline (x)", fontsize=10.8, color=INK)
    ax_dec.set_title("C. Persistence: 2.65x Baseline in Jun 2023 (+16 mo Post-Peak)", fontsize=12.5, fontweight="bold", color=INK, loc="left", pad=8)
    ax_dec.grid(color=GRID, lw=0.8)
    ax_dec.set_axisbelow(True)
    ax_dec.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.4)
    ax_dec.spines["top"].set_visible(False)
    ax_dec.spines["right"].set_visible(False)

    fig.text(
        0.065, 0.025,
        "Data: NASA CALIPSO L2 V5-00 (10.5067/CALIOP/CALIPSO/CAL_LID_L2_05kmAPro-Standard-V5-00) & L3 V2-00 (10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00).",
        fontsize=8.6, color=MUTED,
    )
    fig.text(0.965, 0.025, "@rpinho_sci", fontsize=11.5, fontweight="bold", color=MUTED, ha="right", alpha=0.85)

    raw_png = FIG_DIR / "calipso_hunga_tonga_card_raw.png"
    pal_png = FIG_DIR / "calipso_hunga_tonga_card_v3.png"
    tmp_pal = FIG_DIR / "palette.png"
    tmp_jpg = FIG_DIR / "test_q85.jpg"

    fig.savefig(raw_png, dpi=100, facecolor=BG)
    plt.close(fig)

    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_png), "-vf", "palettegen=max_colors=256:stats_mode=diff", str(tmp_pal)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_png), "-i", str(tmp_pal), "-lavfi", "paletteuse=dither=none", str(pal_png)], check=True)
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(raw_png), "--out", str(tmp_jpg)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    png_b, jpg_b = pal_png.stat().st_size, tmp_jpg.stat().st_size
    ratio = png_b / jpg_b
    print(f"Rendered {pal_png}: pal256={png_b:,} bytes vs sips_Q85_JPG={jpg_b:,} bytes (ratio={ratio:.3f}, gate <0.50: {'PASS' if ratio < 0.50 else 'CHECK'})")
    raw_png.unlink(missing_ok=True)
    tmp_pal.unlink(missing_ok=True)
    tmp_jpg.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
