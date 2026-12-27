#!/usr/bin/env python3
"""Render two 1600x900 deep ocean-blueprint PNG cards for rogue_waves_2026
and quantize to lossless 256-color indexed PNGs (< 0.50 * sips Q85 JPG)."""
import json
import os
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAPA_REC = os.path.join(OUT_DIR, "data", "raw_receipts", "166p1_d08_2022-10-18T175947Z_H24.1m.json")
REANALYSIS = os.path.join(OUT_DIR, "data", "reanalysis_referee_v2.json")

BG = "#0B1F3A"
AX_BG = "#0D2545"
GRID_MAJ = "#3B6998"
GRID_MIN = "#1D4068"
TEXT_MAIN = "#F8FAFC"
TEXT_SUB = "#BAE6FD"
TEXT_MUTE = "#93C5FD"
CYAN = "#38BDF8"
GOLD = "#FACC15"
CORAL = "#FB7185"
MINT = "#34D399"


def quantize_pal256_and_check(src_png, dst_png):
    cmd = [
        "ffmpeg", "-y", "-i", src_png,
        "-vf", "split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=single[p];[s1][p]paletteuse=dither=none",
        "-compression_level", "100",
        dst_png,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp_jpg = dst_png + ".tmp_q85.jpg"
    subprocess.run(
        ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", dst_png, "--out", tmp_jpg],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    png_b = os.path.getsize(dst_png)
    jpg_b = os.path.getsize(tmp_jpg)
    os.remove(tmp_jpg)
    ratio = png_b / max(1, jpg_b)
    print(f"PAL256 CHECK: {os.path.basename(dst_png)} | PNG={png_b:,} B | JPG_Q85={jpg_b:,} B | ratio={ratio:.3f} ({'PASS < 0.50' if ratio < 0.50 else 'WARN >= 0.50'})")
    return png_b, jpg_b, ratio


def draw_container_ship_blueprint(ax, y_keel):
    """Draw a crisp, to-scale side-profile container ship architectural silhouette
    spanning t = 21..49 s, sitting cleanly on y_keel (-10.72 m trough baseline).
    Vertically true-to-scale in meters on the y-axis:
      - Keel: y_keel (-10.72 m)
      - Main deck: -3.50 m
      - 4 stacked shipping-container bays: -3.50 m to +3.00 m
      - Aft bridge roof: y_keel + 18.0 m (+7.28 m)
      - Radar mast tip: y_keel + 21.5 m (+10.78 m)
    Bow faces left into the oncoming rogue wave; aft bridge/mast sit clear on the right."""
    y_deck = -3.50
    y_wl = -7.20
    y_cont_top = 3.00
    y_bridge_top = y_keel + 18.0   # +7.28 m (18.0 m above keel)
    y_mast_top = y_keel + 21.5     # +10.78 m (21.5 m above keel)

    # 1. Hull: bulbous bow + sweeping flared bow sheer + flat long deck + transom stern
    hull = np.array([
        [22.4, y_keel],
        [46.8, y_keel],
        [47.2, y_keel + 1.0],
        [47.2, y_keel + 2.5],
        [48.4, y_wl],
        [49.0, -5.2],
        [49.0, y_deck],
        [24.4, y_deck],
        [23.8, -2.5],
        [21.4, -1.7],
        [20.6, -1.3],
        [21.5, -3.4],
        [22.3, -5.6],
        [22.7, y_wl],
        [22.4, -8.2],
        [21.4, -8.4],
        [20.9, -9.1],
        [21.1, -9.9],
        [21.8, -10.5],
    ])
    ax.add_patch(Polygon(hull, closed=True, facecolor="#1B426C", edgecolor="none",
                         alpha=0.72, zorder=5))
    ax.plot(np.append(hull[:, 0], hull[0, 0]), np.append(hull[:, 1], hull[0, 1]),
            color="#E0F2FE", linewidth=1.55, alpha=0.96, zorder=6)

    # Waterline mark along the hull
    ax.plot([22.7, 48.4], [y_wl, y_wl], color="#7DD3FC", linewidth=1.1,
            linestyle="--", alpha=0.82, zorder=6)
    # Forecastle deck sheer line & bow breakwater detail
    ax.plot([21.3, 24.4], [-2.55, -2.55], color="#BAE6FD", linewidth=0.75, alpha=0.55, zorder=6)
    ax.plot([24.4, 49.0], [y_deck, y_deck], color="#E0F2FE", linewidth=1.3, alpha=0.90, zorder=6)

    # 2. Four distinct stacked shipping-container bays (-3.5 m to +3.0 m)
    bays = [
        (24.85, 28.25),
        (28.70, 32.10),
        (32.55, 35.95),
        (36.40, 39.80),
    ]
    tiers = np.linspace(y_deck, y_cont_top, 4)  # 3 tiers of stacked containers
    shades = ["#214B78", "#2B5E91", "#1D426A", "#30689E"]
    for b_idx, (x0, x1) in enumerate(bays):
        xm = 0.5 * (x0 + x1)
        for t_idx in range(3):
            y0, y1 = tiers[t_idx], tiers[t_idx + 1]
            for c_idx, (cx0, cx1) in enumerate([(x0, xm), (xm, x1)]):
                fc = shades[(b_idx + t_idx + c_idx) % len(shades)]
                ax.add_patch(Rectangle((cx0, y0), cx1 - cx0, y1 - y0,
                                       facecolor=fc, edgecolor="#BAE6FD",
                                       linewidth=0.75, alpha=0.76, zorder=5))
        # Crisp outer bay outline
        ax.add_patch(Rectangle((x0, y_deck), x1 - x0, y_cont_top - y_deck,
                               facecolor="none", edgecolor="#E0F2FE",
                               linewidth=1.35, alpha=0.95, zorder=6))

    # 3. Aft superstructure & navigation bridge (rises from main deck to y_keel + 18.0 m)
    # Lower accommodation block (-3.5 m to +3.0 m)
    acc_lower = Rectangle((40.5, y_deck), 4.7, y_cont_top - y_deck,
                          facecolor="#255380", edgecolor="#E0F2FE",
                          linewidth=1.35, alpha=0.80, zorder=5)
    ax.add_patch(acc_lower)
    for y_sub in [-1.33, 0.83]:
        ax.plot([40.5, 45.2], [y_sub, y_sub], color="#BAE6FD", linewidth=0.75, alpha=0.65, zorder=6)
        for wx in [41.2, 42.1, 43.0, 43.9]:
            ax.add_patch(Rectangle((wx, y_sub - 0.65), 0.45, 0.35,
                                   facecolor="#BAE6FD", edgecolor="none", alpha=0.60, zorder=6))

    # Upper bridge tower (+3.0 m to +5.75 m)
    y_wing = 5.75
    acc_upper = Rectangle((40.8, y_cont_top), 3.8, y_wing - y_cont_top,
                          facecolor="#2B5E91", edgecolor="#E0F2FE",
                          linewidth=1.35, alpha=0.84, zorder=5)
    ax.add_patch(acc_upper)
    ax.plot([40.8, 44.6], [4.35, 4.35], color="#BAE6FD", linewidth=0.75, alpha=0.65, zorder=6)
    for wx in [41.3, 42.2, 43.1]:
        ax.add_patch(Rectangle((wx, 4.80), 0.48, 0.35,
                               facecolor="#BAE6FD", edgecolor="none", alpha=0.65, zorder=6))

    # Cantilevered navigation bridge (+5.75 m to +7.28 m = 18.0 m above keel)
    bridge_head = np.array([
        [40.3, y_wing],
        [44.8, y_wing],
        [44.8, y_bridge_top],
        [39.9, y_bridge_top],
    ])
    ax.add_patch(Polygon(bridge_head, closed=True, facecolor="#32699E", edgecolor="none",
                         alpha=0.88, zorder=5))
    ax.plot(np.append(bridge_head[:, 0], bridge_head[0, 0]),
            np.append(bridge_head[:, 1], bridge_head[0, 1]),
            color="#E0F2FE", linewidth=1.45, alpha=0.98, zorder=6)

    # Crisp bridge windows strip
    ax.add_patch(Rectangle((40.25, 6.22), 4.20, 0.62,
                           facecolor="#E0F2FE", edgecolor="#0B1F3A",
                           linewidth=0.7, alpha=0.92, zorder=7))
    for mx in [41.1, 41.95, 42.8, 43.65]:
        ax.plot([mx, mx], [6.22, 6.84], color="#0B1F3A", linewidth=0.9, zorder=7)

    # Aft engine-room casing supporting the funnel down to main deck
    ax.add_patch(Rectangle((45.2, y_deck), 1.6, 1.8 - y_deck,
                           facecolor="#1E456E", edgecolor="#E0F2FE",
                           linewidth=1.3, alpha=0.82, zorder=5))
    # Angled funnel (smokestack) seated solidly on the engine-room casing
    funnel = np.array([
        [45.1, 1.8],
        [46.8, 1.8],
        [47.2, 6.5],
        [45.5, 6.5],
    ])
    ax.add_patch(Polygon(funnel, closed=True, facecolor="#193A5E", edgecolor="none",
                         alpha=0.86, zorder=5))
    ax.plot(np.append(funnel[:, 0], funnel[0, 0]), np.append(funnel[:, 1], funnel[0, 1]),
            color="#E0F2FE", linewidth=1.35, alpha=0.95, zorder=6)
    # Funnel casing top band
    ax.plot([45.44, 47.14], [5.75, 5.75], color="#38BDF8", linewidth=1.4, alpha=0.90, zorder=6)

    # Thin radar mast reaching +10.8 m (21.5 m above keel)
    mast_x = 42.4
    ax.plot([mast_x, mast_x], [y_bridge_top, y_mast_top], color="#E0F2FE", linewidth=1.7, alpha=0.96, zorder=6)
    ax.plot([mast_x, mast_x + 0.85], [y_bridge_top + 1.5, y_bridge_top], color="#BAE6FD", linewidth=0.95, alpha=0.80, zorder=6)
    ax.plot([mast_x - 0.85, mast_x + 0.85], [9.45, 9.45], color="#E0F2FE", linewidth=1.45, alpha=0.95, zorder=6)
    ax.plot([mast_x - 0.45, mast_x + 0.45], [10.15, 10.15], color="#BAE6FD", linewidth=1.05, alpha=0.88, zorder=6)
    ax.scatter([mast_x], [y_mast_top], color="#E0F2FE", s=14, zorder=7)


def render_card1_papa_blueprint():
    with open(PAPA_REC) as f:
        rec = json.load(f)
    z = np.array(rec["z_m"], dtype=np.float64)
    fs = float(rec["fs_hz"])
    crest_idx = int(np.argmax(z))
    foll_idx = crest_idx + int(np.argmin(z[crest_idx:crest_idx + 16]))
    prec_idx = crest_idx - 16 + int(np.argmin(z[crest_idx - 16:crest_idx]))

    t = (np.arange(len(z)) - crest_idx) / fs
    crest_val = float(z[crest_idx])
    foll_val = float(z[foll_idx])
    prec_val = float(z[prec_idx])
    h_max = crest_val - foll_val
    hs_blk = 11.09

    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    border = Rectangle((0.015, 0.018), 0.970, 0.964, transform=fig.transFigure,
                       fill=False, edgecolor="#3B6998", linewidth=1.4, zorder=10)
    fig.add_artist(border)

    ax = fig.add_axes([0.072, 0.160, 0.850, 0.625], facecolor=AX_BG)

    ax.set_xticks(np.arange(-50, 55, 10))
    ax.set_xticks(np.arange(-50, 52, 2), minor=True)
    ax.set_yticks(np.arange(-14, 18, 2))
    ax.set_yticks(np.arange(-15, 18, 1), minor=True)
    ax.grid(True, which="major", color=GRID_MAJ, linewidth=0.85, alpha=0.55, zorder=0)
    ax.grid(True, which="minor", color=GRID_MIN, linewidth=0.45, alpha=0.45, zorder=0)

    ax.axhline(0.0, color="#E2E8F0", linewidth=1.2, linestyle="-", alpha=0.70, zorder=1)
    ax.text(-48.8, 0.45, "MEAN SEA LEVEL (0 m)", fontsize=8.5, fontweight="bold",
            color="#CBD5E1", ha="left", va="bottom", zorder=4)

    ax.axhspan(-hs_blk / 2.0, hs_blk / 2.0, color=CYAN, alpha=0.07, zorder=1)
    ax.axhline(hs_blk / 2.0, color=CYAN, linewidth=1.0, linestyle="--", alpha=0.55, zorder=1)
    ax.axhline(-hs_blk / 2.0, color=CYAN, linewidth=1.0, linestyle="--", alpha=0.55, zorder=1)
    ax.text(-48.8, hs_blk / 2.0 + 0.45,
            f"BACKGROUND STORM BAND: +/- Hs/2  (17:30-18:00Z Hs = {hs_blk:.2f} m / 36.4 ft)",
            fontsize=9.2, fontweight="bold", color=CYAN, ha="left", va="bottom",
            bbox=dict(boxstyle="round,pad=0.20", facecolor=AX_BG, edgecolor="none", alpha=0.85),
            zorder=5)

    mask = (t >= -50) & (t <= 50)
    ax.plot(t[mask], z[mask], color="#7DD3FC", linewidth=1.9, alpha=0.85, zorder=3)
    ax.scatter(t[mask], z[mask], color="#BAE6FD", s=11, alpha=0.55, zorder=3)

    lo_up = crest_idx - 4
    hi_up = foll_idx + 5
    ax.plot(t[lo_up:hi_up + 1], z[lo_up:hi_up + 1], color=GOLD, linewidth=3.4, zorder=4)
    ax.fill_between(
        t[lo_up:hi_up + 1], 0, z[lo_up:hi_up + 1],
        where=(z[lo_up:hi_up + 1] >= 0),
        color=GOLD, alpha=0.18, interpolate=True, zorder=2,
    )
    ax.fill_between(
        t[lo_up:hi_up + 1], 0, z[lo_up:hi_up + 1],
        where=(z[lo_up:hi_up + 1] <= 0),
        color=CORAL, alpha=0.22, interpolate=True, zorder=2,
    )

    ax.scatter([t[crest_idx]], [crest_val], color=GOLD, s=120, edgecolor=BG, linewidth=2.0, zorder=7)
    ax.scatter([t[foll_idx]], [foll_val], color=CORAL, s=120, edgecolor=BG, linewidth=2.0, zorder=7)
    ax.scatter([t[prec_idx]], [prec_val], color=CYAN, s=75, edgecolor=BG, linewidth=1.5, zorder=7)

    # To-scale container ship silhouette placed cleanly in the open right quadrant (t = 21..49 s)
    draw_container_ship_blueprint(ax, foll_val)
    ax.plot([t[foll_idx], 49.0], [foll_val, foll_val], color=CORAL, lw=1.0, ls=":", alpha=0.75, zorder=4)
    ax.text(35.0, foll_val - 1.05,
            "TO-SCALE CONTAINER SHIP\n(18 m bridge / 21.5 m mast vs. 24.13 m wave)",
            fontsize=8.5, fontweight="bold", color="#E0F2FE", ha="center", va="top",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#08162B", edgecolor="#3B6998", lw=0.95),
            zorder=8)

    # Crest annotation
    ax.annotate(
        f"CREST WALL: +{crest_val:.2f} m (+44.0 ft)\nAbove mean sea level",
        xy=(t[crest_idx], crest_val),
        xytext=(-33.0, 12.8),
        fontsize=10.8, fontweight="bold", color=GOLD,
        arrowprops=dict(arrowstyle="->", color=GOLD, lw=2.0, connectionstyle="arc3,rad=-0.10"),
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#08162B", edgecolor=GOLD, lw=1.3),
        zorder=8,
    )

    # Trailing deep trough ("hole in the sea") annotation
    ax.annotate(
        f"DEEP TRAILING TROUGH (\"HOLE IN THE SEA\")\n{foll_val:.2f} m (-35.2 ft) at t = +{t[foll_idx]:.1f} s",
        xy=(t[foll_idx], foll_val),
        xytext=(-36.0, -13.2),
        fontsize=10.5, fontweight="bold", color=CORAL,
        arrowprops=dict(arrowstyle="->", color=CORAL, lw=2.0, connectionstyle="arc3,rad=0.14"),
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#08162B", edgecolor=CORAL, lw=1.3),
        zorder=8,
    )

    # Preceding trough annotation
    ax.annotate(
        f"Preceding trough: {prec_val:.2f} m (t = {t[prec_idx]:.1f} s)",
        xy=(t[prec_idx], prec_val),
        xytext=(-47.0, -9.0),
        fontsize=9.0, fontweight="bold", color=TEXT_SUB,
        arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.3, connectionstyle="arc3,rad=0.10"),
        bbox=dict(boxstyle="round,pad=0.24", facecolor="#08162B", edgecolor=CYAN, lw=0.9),
        zorder=8,
    )

    # Vertical engineering dimension bracket for Hmax = 24.13 m
    bx = 13.5
    ax.plot([t[crest_idx], bx + 1.2], [crest_val, crest_val], color=GOLD, lw=1.1, ls=":", alpha=0.85, zorder=4)
    ax.annotate(
        "", xy=(bx, crest_val), xytext=(bx, foll_val),
        arrowprops=dict(arrowstyle="<->", color=TEXT_MAIN, lw=2.4),
        zorder=7,
    )
    ax.text(
        bx + 1.4, 14.3,
        f"Hmax = {h_max:.2f} m (79.2 ft)\nAI = 2.18 (UTC block) | 2.24 (FOWD)\nAI = 2.05 (centered) | T = 12.5 s\nSteepness H/L0 = 0.099",
        fontsize=9.6, fontweight="bold", color=TEXT_MAIN, va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#08162B", edgecolor=TEXT_MAIN, lw=1.3),
        zorder=8,
    )

    ax.set_xlim(-50, 50)
    ax.set_ylim(-15.5, 16.5)
    ax.set_xlabel("TIME RELATIVE TO PEAK CREST (SECONDS)  |  2022-10-18 17:59:47 UTC  |  RAW 1.28 Hz DATAWELL BUOY HEAVE",
                  fontsize=10.5, fontweight="bold", color=TEXT_SUB, labelpad=9)
    ax.set_ylabel("SURFACE ELEVATION (METERS)", fontsize=11.5, fontweight="bold", color=TEXT_MAIN, labelpad=8)
    ax.tick_params(axis="both", labelsize=10.5, colors=TEXT_SUB)
    for sp in ["top", "right", "left", "bottom"]:
        ax.spines[sp].set_color("#4A7BB0")
        ax.spines[sp].set_linewidth(1.1)

    ax_ft = ax.twinx()
    ax_ft.set_ylim(-15.5 * 3.28084, 16.5 * 3.28084)
    ax_ft.set_ylabel("SURFACE ELEVATION (FEET)", fontsize=11.0, fontweight="bold", color=TEXT_MUTE, labelpad=8)
    ax_ft.tick_params(axis="y", labelsize=10.0, colors=TEXT_MUTE)
    for sp in ["top", "left", "bottom"]:
        ax_ft.spines[sp].set_visible(False)
    ax_ft.spines["right"].set_color("#4A7BB0")

    fig.text(
        0.072, 0.922,
        "24.13 m (79.2 ft) NORTH PACIFIC ROGUE WAVE AT OCEAN STATION PAPA",
        fontsize=21.5, fontweight="bold", color=TEXT_MAIN, ha="left",
    )
    fig.text(
        0.072, 0.878,
        "CDIP BUOY 166p1 (NDBC 46246)  |  50.03 N, 145.20 W  |  4,255 m DEPTH  |  2022-10-18 17:59:47 UTC  |  NO PRIOR INDIVIDUAL REPORT FOUND",
        fontsize=10.4, fontweight="bold", color=TEXT_SUB, ha="left",
    )

    qc_str = (
        "QC PASS  |  T = 12.50 s (12.29 s interp)  |  L0 = 243.9 m  |  STEEPNESS = 0.099 (< 0.142)  |  "
        "|a_z| = 0.44g (< 0.55g)  |  3D ORBITAL R = 1.25  |  <0.04 Hz DRIFT = 0.7%"
    )
    fig.text(
        0.072, 0.062, qc_str,
        fontsize=9.1, fontweight="bold", color=MINT,
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#08162B", edgecolor=MINT, lw=1.0),
    )

    fig.text(
        0.072, 0.027,
        "Source: Scripps CDIP THREDDS Archive (166p1_d08.nc, raw 1.28 Hz xyz)  |  Adjacent 18:00Z spectral waveHs = 12.52 m (AI = 1.93)",
        fontsize=9.0, color=TEXT_MUTE, ha="left",
    )
    fig.text(
        0.922, 0.027,
        "@rpinho_sci  |  github.com/rpinho/earth",
        fontsize=9.8, fontweight="bold", color=TEXT_MUTE, ha="right",
    )

    raw_png = os.path.join(OUT_DIR, "rogue_wave_blueprint_papa_24m_v3_raw.png")
    pal_png = os.path.join(OUT_DIR, "rogue_wave_blueprint_papa_24m_v3_pal256.png")
    fig.savefig(raw_png, dpi=100, facecolor=BG)
    plt.close(fig)
    quantize_pal256_and_check(raw_png, pal_png)
    os.remove(raw_png)
    return pal_png


def render_card2_catalog_blueprint():
    with open(REANALYSIS) as f:
        all_waves = json.load(f)
    # 6 verified primary waves passing all-window AI > 2.0 + |a_z| < 0.55g + 3D orbital check
    waves = [w for w in all_waves if w["timestamp_utc"] not in ("2025-01-06T19:49:12Z", "2025-03-27T16:10:04Z")]

    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
    border = Rectangle((0.015, 0.018), 0.970, 0.964, transform=fig.transFigure,
                       fill=False, edgecolor="#3B6998", linewidth=1.4, zorder=10)
    fig.add_artist(border)

    ax = fig.add_axes([0.075, 0.160, 0.845, 0.625], facecolor=AX_BG)

    ax.set_xticks(np.arange(1.9, 3.05, 0.1))
    ax.set_xticks(np.arange(1.9, 3.05, 0.05), minor=True)
    ax.set_yticks(np.arange(8, 30, 2))
    ax.set_yticks(np.arange(8, 29, 1), minor=True)
    ax.grid(True, which="major", color=GRID_MAJ, linewidth=0.85, alpha=0.55, zorder=0)
    ax.grid(True, which="minor", color=GRID_MIN, linewidth=0.45, alpha=0.45, zorder=0)

    ax.axvspan(2.0, 3.05, color=CYAN, alpha=0.05, zorder=1)
    ax.axvline(2.0, color=MINT, linewidth=1.6, linestyle="--", alpha=0.85, zorder=2)
    ax.text(2.008, 27.2, "ROGUE WAVE THRESHOLD (AI = 2.0)",
            fontsize=9.5, fontweight="bold", color=MINT, ha="left", va="top",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#08162B", edgecolor=MINT, lw=0.8),
            zorder=5)

    benchmarks = [
        {"name": "Draupner (1995)\nNorth Sea, 70 m depth", "ai": 2.15, "h": 25.60, "dx": 0.12, "dy": 0.3},
        {"name": "Ucluelet (2020)\nVancouver Isl., 45 m depth", "ai": 2.92, "h": 17.60, "dx": -0.25, "dy": 2.0},
    ]
    for bm in benchmarks:
        ax.scatter([bm["ai"]], [bm["h"]], marker="D", s=165, facecolor="none",
                   edgecolor="#CBD5E1", linewidth=2.3, zorder=6)
        ax.annotate(
            f"{bm['name']}\n{bm['h']:.1f} m  |  AI = {bm['ai']:.2f}",
            xy=(bm["ai"], bm["h"]),
            xytext=(bm["ai"] + bm["dx"], bm["h"] + bm["dy"]),
            fontsize=9.4, fontweight="bold", color="#E2E8F0",
            arrowprops=dict(arrowstyle="->", color="#CBD5E1", lw=1.4),
            bbox=dict(boxstyle="round,pad=0.30", facecolor="#08162B", edgecolor="#94A3B8", lw=1.0),
            zorder=7,
        )

    # Plot using AI_cdip_block (exact UTC 30-min block 4*std, consistent across all 6!)
    label_specs = {
        "2022-10-18T17:59:47Z": {
            "text": "#1 Ocean Station Papa (Oct 18, 2022)\n24.13 m (79.2 ft)  |  AI = 2.18 (blk) / 2.24 (FOWD)",
            "xytext": (2.31, 22.3), "color": GOLD, "size": 260, "marker": "*", "edge": "#08162B",
        },
        "2024-09-30T20:30:08Z": {
            "text": "Ocean Station Papa (Sep 30, 2024)\n17.98 m (59.0 ft)  |  AI = 2.13  |  Hole-first",
            "xytext": (2.29, 18.8), "color": CYAN, "size": 125, "marker": "o", "edge": "#08162B",
        },
        "2026-11-14T09:38:35Z": {
            "text": "Point Reyes, CA (Nov 14, 2026, RT)\n16.63 m (54.6 ft)  |  AI = 2.07  |  Hole-first",
            "xytext": (1.92, 19.6), "color": CYAN, "size": 125, "marker": "o", "edge": "#08162B",
        },
        "2026-12-24T12:04:12Z": {
            "text": "CHRISTMAS EVE 2026 (PROVISIONAL RT)\nUmpqua Offshore, OR (Dec 24, 2026)\n16.19 m (53.1 ft)  |  AI = 2.11 (blk) / 2.28 (FOWD)",
            "xytext": (2.28, 14.3), "color": CORAL, "size": 195, "marker": "o", "edge": "#FFFFFF",
        },
        "2026-01-16T11:28:08Z": {
            "text": "Waimea Bay, HI (Jan 16, 2026)\n11.15 m (36.6 ft)  |  AI = 2.38",
            "xytext": (2.52, 11.4), "color": CYAN, "size": 125, "marker": "o", "edge": "#08162B",
        },
        "2026-05-17T17:00:26Z": {
            "text": "Harvest, CA (May 17, 2026)\n11.02 m (36.2 ft)  |  AI = 2.36  |  Hole-first",
            "xytext": (2.05, 9.2), "color": CYAN, "size": 125, "marker": "o", "edge": "#08162B",
        },
    }

    for w in waves:
        ts = w["timestamp_utc"]
        sp = label_specs[ts]
        x_val = w["AI_cdip_block"]
        ax.scatter([x_val], [w["H_max_m"]], marker=sp["marker"], s=sp["size"],
                   facecolor=sp["color"], edgecolor=sp["edge"], linewidth=1.6, zorder=8)
        is_hi = ts in ("2022-10-18T17:59:47Z", "2026-12-24T12:04:12Z")
        ax.annotate(
            sp["text"],
            xy=(x_val, w["H_max_m"]),
            xytext=sp["xytext"],
            fontsize=9.5 if is_hi else 8.9,
            fontweight="bold",
            color=sp["color"] if is_hi else TEXT_MAIN,
            arrowprops=dict(arrowstyle="->", color=sp["color"], lw=1.8 if is_hi else 1.2),
            bbox=dict(boxstyle="round,pad=0.32" if is_hi else "round,pad=0.25",
                      facecolor="#08162B", edgecolor=sp["color"], lw=1.4 if is_hi else 0.9),
            zorder=9 if is_hi else 7,
        )

    leg_handles = [
        plt.Line2D([0], [0], marker="*", color="none", markerfacecolor=GOLD, markeredgecolor="#08162B", markersize=14, label="2022 Archive Discovery: Papa (24.13 m)"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=CORAL, markeredgecolor="#FFFFFF", markersize=10, label="Christmas Eve 2026: Umpqua RT (16.19 m)"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=CYAN, markeredgecolor="#08162B", markersize=9, label="2024-2026 Sweep Verified Hits (4)"),
        plt.Line2D([0], [0], marker="D", color="none", markerfacecolor="none", markeredgecolor="#CBD5E1", markeredgewidth=2.0, markersize=9, label="Historical Benchmarks (Draupner, Ucluelet)"),
    ]
    leg = ax.legend(handles=leg_handles, loc="upper right", frameon=True,
                    facecolor="#08162B", edgecolor="#4A7BB0", fontsize=9.2, labelcolor=TEXT_MAIN)
    leg.set_zorder(10)

    ax.set_xlim(1.90, 3.00)
    ax.set_ylim(8.0, 28.0)
    ax.set_xlabel("ABNORMALITY INDEX  (AI = Hmax / Hs,  ALIGNED 30-MIN UTC BLOCK 4*STD)",
                  fontsize=11.0, fontweight="bold", color=TEXT_SUB, labelpad=9)
    ax.set_ylabel("INDIVIDUAL WAVE HEIGHT Hmax (METERS)", fontsize=11.5, fontweight="bold", color=TEXT_MAIN, labelpad=8)
    ax.tick_params(axis="both", labelsize=10.5, colors=TEXT_SUB)
    for sp in ["top", "right", "left", "bottom"]:
        ax.spines[sp].set_color("#4A7BB0")
        ax.spines[sp].set_linewidth(1.1)

    ax_ft = ax.twinx()
    ax_ft.set_ylim(8.0 * 3.28084, 28.0 * 3.28084)
    ax_ft.set_ylabel("INDIVIDUAL WAVE HEIGHT (FEET)", fontsize=11.0, fontweight="bold", color=TEXT_MUTE, labelpad=8)
    ax_ft.tick_params(axis="y", labelsize=10.0, colors=TEXT_MUTE)
    for sp in ["top", "left", "bottom"]:
        ax_ft.spines[sp].set_visible(False)
    ax_ft.spines["right"].set_color("#4A7BB0")

    fig.text(
        0.075, 0.922,
        "SIX VERIFIED DEEP-OCEAN ROGUE WAVES (2022-2026)",
        fontsize=22.5, fontweight="bold", color=TEXT_MAIN, ha="left",
    )
    fig.text(
        0.075, 0.878,
        "SCRIPPS CDIP 1.28 Hz TELEMETRY  |  DEPTH >= 191 m  |  ALL PASS CENTERED + FOWD + UTC-BLOCK AI > 2.0 & 3D ORBITAL QC",
        fontsize=10.6, fontweight="bold", color=TEXT_SUB, ha="left",
    )

    qc_str = (
        "ALL 6 PASS:  DEPTH >= 191 m  |  |a_z| <= 0.48g (< 0.55g)  |  3D ORBITAL R = 1.15-1.27  |  "
        "STEEPNESS <= 0.099  |  <0.04 Hz DRIFT <= 0.9%  |  2 CANDIDATES EXCLUDED BY AUDIT"
    )
    fig.text(
        0.075, 0.062, qc_str,
        fontsize=9.0, fontweight="bold", color=MINT,
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#08162B", edgecolor=MINT, lw=1.0),
    )

    fig.text(
        0.075, 0.027,
        "Source: Scripps CDIP THREDDS OPeNDAP (2022 archive + 2024-2026 sweep)  |  Benchmarks: Draupner 1995 (Haver 2004), Ucluelet 2020 (Gemmrich & Cicon 2022)",
        fontsize=8.8, color=TEXT_MUTE, ha="left",
    )
    fig.text(
        0.920, 0.027,
        "@rpinho_sci  |  github.com/rpinho/earth",
        fontsize=9.8, fontweight="bold", color=TEXT_MUTE, ha="right",
    )

    raw_png = os.path.join(OUT_DIR, "rogue_wave_catalog_2022_2026_v1_raw.png")
    pal_png = os.path.join(OUT_DIR, "rogue_wave_catalog_2022_2026_v1_pal256.png")
    fig.savefig(raw_png, dpi=100, facecolor=BG)
    plt.close(fig)
    quantize_pal256_and_check(raw_png, pal_png)
    os.remove(raw_png)
    return pal_png


if __name__ == "__main__":
    p1 = render_card1_papa_blueprint()
    p2 = render_card2_catalog_blueprint()
    print("DONE:", p1, p2)
