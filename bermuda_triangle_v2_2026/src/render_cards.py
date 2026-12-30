#!/usr/bin/env python3
"""Render Warm Editorial 4:3 pal256 scorecard and 1280x640 GitHub social preview (v2.1 verified)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results" / "bermuda_v2_audit.json"
FIG_DIR = ROOT / "figures"
ASSET_DIR = ROOT / "assets"
FIG_DIR.mkdir(parents=True, exist_ok=True)
ASSET_DIR.mkdir(parents=True, exist_ok=True)

BG = "#FAFAF7"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#E2E8F0"
INK = "#0F172A"
MUTED = "#475569"
SUBTLE = "#64748B"
RED_BADGE = "#B91C1C"
TEAL_BADGE = "#0F766E"
TEAL_SOFT = "#F0FDFA"
ACCENT_AMBER = "#B45309"
BAR_BG = "#E2E8F0"


def quantize_pal256(src_png: Path, dst_png: Path) -> dict:
    palette = src_png.with_suffix(".palette.png")
    jpg_tmp = src_png.with_suffix(".q85.jpg")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_png),
         "-vf", "palettegen=max_colors=256:stats_mode=full", str(palette)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_png), "-i", str(palette),
         "-lavfi", "paletteuse=dither=none", str(dst_png)],
        check=True,
    )
    subprocess.run(
        ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(src_png), "--out", str(jpg_tmp)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    png_b = dst_png.stat().st_size
    jpg_b = jpg_tmp.stat().st_size
    ratio = png_b / jpg_b if jpg_b else 99.0
    palette.unlink(missing_ok=True)
    jpg_tmp.unlink(missing_ok=True)
    return {"png_bytes": png_b, "sips_q85_jpg_bytes": jpg_b, "ratio": round(ratio, 3), "pass_lt_0_50": ratio < 0.50}


def render_scorecard_4x3(data: dict) -> Path:
    fig = plt.figure(figsize=(9.6, 7.2), dpi=150, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((0, 98.4), 100, 1.6, boxstyle="square,pad=0", fc=INK, ec="none"))

    ax.text(4.0, 94.0, "BERMUDA TRIANGLE REAL-DATA AUDIT  •  4 PRIMARY US GOVERNMENT DATASETS",
            fontsize=10.5, fontweight="bold", color=ACCENT_AMBER, family="DejaVu Sans")
    ax.text(4.0, 88.0, "What Four Government Datasets Actually Show",
            fontsize=22.5, fontweight="bold", color=INK, family="DejaVu Sans")
    ax.text(4.0, 83.4, "Auditing 27,025 NTSB accidents, 126 yrs of magnetic maps, 1M buoy hours, and 325K GPS fixes",
            fontsize=11.2, color=MUTED, family="DejaVu Sans")

    ntsb_bt = data["modality_1_ntsb_aviation"]["regions"]["bermuda_triangle"]["offshore_gt_5km_clean"]
    ntsb_pool = data["modality_1_ntsb_aviation"]["comparisons"]["triangle_vs_pooled_controls_offshore_gt_5km_clean"]
    ntsb_ctrl_rate = ntsb_pool["pooled_ctrl_acc_per_100k_km2"]
    lower_pct = round((1.0 - ntsb_pool["total"]["rr"]) * 100)
    mag_dist_mi = round(data["modality_2_noaa_geomagnetic"]["distance_miami_to_agonic_2026_miles"])
    ndbc_in = data["modality_3_noaa_ndbc_buoys"]["groups"]["triangle_interior_2"]["pooled_rate_hs_gt_6m_per_10k_hrs"]
    ndbc_natl = data["modality_3_noaa_ndbc_buoys"]["groups"]["natl_control"]["pooled_rate_hs_gt_6m_per_10k_hrs"]
    wave_ratio = ndbc_natl / ndbc_in
    gdp_gs = data["modality_4_noaa_gdp_drifters"]["regions"]["florida_current_gulf_stream_core"]["all"]
    gdp_cal = data["modality_4_noaa_gdp_drifters"]["regions"]["california_coast"]["all"]

    rows = [
        {
            "title": "1. OVER-WATER PLANE ACCIDENTS (NTSB)",
            "verdict": "NOT SUPPORTED",
            "metric": f"{lower_pct}% LOWER",
            "metric_sub": "offshore accident density\nvs. pooled US waters",
            "detail": f"Triangle: {ntsb_bt['acc_per_100k_km2']:.2f} accidents per 100k km² ({ntsb_bt['n_accidents']} offshore,\n5 fatal, 2008-2026). Pooled US comparison waters:\n{ntsb_ctrl_rate:.2f} per 100k km² (unresolved vs. NE Atlantic).",
            "bar_label_a": "Triangle", "bar_val_a": ntsb_bt["acc_per_100k_km2"],
            "bar_label_b": "US Comparison", "bar_val_b": ntsb_ctrl_rate,
            "bar_max": 5.8, "bar_unit": "/100k km²",
        },
        {
            "title": "2. \"COMPASS GOES CRAZY\" (0° LINE)",
            "verdict": "MYTH",
            "metric": f"{mag_dist_mi} mi WEST",
            "metric_sub": "0° agonic line exited\nTriangle in 1964.73",
            "detail": "True north = magnetic north left 25°N in 1957 and\npassed west of Miami in 1964.73 (IGRF-14). Today\nit sits in the Gulf (92°W). Main field is normal.",
            "bar_label_a": "Triangle", "bar_val_a": 0.40,
            "bar_label_b": "N. Atlantic", "bar_val_b": 0.39,
            "bar_max": 0.60, "bar_unit": "°/100km",
        },
        {
            "title": "3. UNIQUELY EXTREME WAVES & STORMS",
            "verdict": "NOT UNIQUE",
            "metric": f"{wave_ratio:.1f}x FEWER",
            "metric_sub": "extreme wave hours\n(>20 ft) vs. N. Atlantic",
            "detail": f"1,002,840 NOAA buoy hours (2015-2024): interior\nbuoys log {ndbc_in:.1f} extreme wave hrs/10k vs. {ndbc_natl:.1f} off\nthe US East Coast (28x higher 3h-bin drop rate).",
            "bar_label_a": "Triangle (in)", "bar_val_a": ndbc_in,
            "bar_label_b": "N. Atlantic", "bar_val_b": ndbc_natl,
            "bar_max": 66.0, "bar_unit": " hrs/10k",
        },
        {
            "title": "4. GULF STREAM GATEWAY MOVES DRIFTERS FAST",
            "verdict": "REAL",
            "metric": f"{round(gdp_gs['frac_end_gt_50mi_radius_72h']*100)}% EXIT",
            "metric_sub": "a 50-mile radius\nwithin 72 hours",
            "detail": f"NOAA GPS drifters in the Miami-Bahamas Gulf\nStream gateway: median {round(gdp_gs['drift_72h_median_miles'])} mi (90th pct {round(gdp_gs['drift_72h_p90_miles'])} mi)\nin 72h (80% for 15m drogued), vs. {round(gdp_cal['frac_end_gt_50mi_radius_72h']*100)}% off California.",
            "bar_label_a": "Gulf Stream", "bar_val_a": gdp_gs["frac_end_gt_50mi_radius_72h"] * 100,
            "bar_label_b": "California", "bar_val_b": gdp_cal["frac_end_gt_50mi_radius_72h"] * 100,
            "bar_max": 82.0, "bar_unit": "%",
        },
    ]

    card_h = 16.6
    gap = 2.0
    top_y = 79.8

    for idx, r in enumerate(rows):
        y0 = top_y - (idx + 1) * card_h - idx * gap
        is_real = (r["verdict"] == "REAL")
        badge_bg = TEAL_BADGE if is_real else RED_BADGE
        card_ec = TEAL_BADGE if is_real else CARD_BORDER
        card_fc = TEAL_SOFT if is_real else CARD_BG
        lw = 1.8 if is_real else 1.2

        ax.add_patch(FancyBboxPatch(
            (4.0, y0), 92.0, card_h,
            boxstyle="round,pad=0.3,rounding_size=1.2",
            fc=card_fc, ec=card_ec, lw=lw,
        ))

        badge_w = 17.5 if len(r["verdict"]) > 6 else 10.2
        badge_fs = 10.2 if len(r["verdict"]) > 6 else 12.2
        ax.add_patch(FancyBboxPatch(
            (5.8, y0 + 10.6), badge_w, 4.2,
            boxstyle="round,pad=0.2,rounding_size=0.8",
            fc=badge_bg, ec="none",
        ))
        ax.text(5.8 + badge_w / 2.0, y0 + 12.7, r["verdict"], fontsize=badge_fs, fontweight="bold",
                color="#FFFFFF", ha="center", va="center", family="DejaVu Sans")

        ax.text(5.8, y0 + 7.1, r["metric"], fontsize=15.0, fontweight="bold",
                color=badge_bg, va="center", family="DejaVu Sans")
        ax.text(5.8, y0 + 2.9, r["metric_sub"], fontsize=8.2,
                color=MUTED, va="center", linespacing=1.25, family="DejaVu Sans")

        ax.text(27.0, y0 + 13.3, r["title"], fontsize=10.5, fontweight="bold",
                color=INK, va="center", family="DejaVu Sans")
        ax.text(27.0, y0 + 6.2, r["detail"], fontsize=9.1,
                color=MUTED, va="center", linespacing=1.38, family="DejaVu Sans")

        bx0 = 75.2
        bw = 18.6
        bar_h = 2.6
        for b_idx, (lbl, val, col) in enumerate([
            (r["bar_label_a"], r["bar_val_a"], TEAL_BADGE if is_real else "#334155"),
            (r["bar_label_b"], r["bar_val_b"], "#94A3B8" if is_real else "#B91C1C" if idx in (0, 2) else "#94A3B8"),
        ]):
            by = y0 + (9.6 if b_idx == 0 else 3.0)
            ax.text(bx0, by + 3.2, f"{lbl}: {val:.1f}{r['bar_unit']}" if r["bar_unit"] != "%" else f"{lbl}: {round(val)}%",
                    fontsize=8.2, fontweight="bold" if b_idx == 0 else "normal",
                    color=INK if b_idx == 0 else MUTED, family="DejaVu Sans")
            ax.add_patch(FancyBboxPatch((bx0, by), bw, bar_h, boxstyle="round,pad=0,rounding_size=0.5", fc=BAR_BG, ec="none"))
            fill_w = max(0.8, bw * min(1.0, val / r["bar_max"]))
            ax.add_patch(FancyBboxPatch((bx0, by), fill_w, bar_h, boxstyle="round,pad=0,rounding_size=0.5", fc=col, ec="none"))

    ax.text(4.0, 3.0, "Sources: NTSB (2008-2026)  •  NOAA WMM2025/IGRF-14  •  NOAA NDBC (14 buoys)  •  NOAA AOML GDP (2019-2024)",
            fontsize=8.1, color=SUBTLE, family="DejaVu Sans")
    ax.text(96.0, 3.0, "@rpinho_sci", fontsize=9.5, fontweight="bold",
            color="#64748B", ha="right", family="DejaVu Sans")

    raw_png = FIG_DIR / "bermuda_triangle_v2_card_raw.png"
    pal_png = FIG_DIR / "bermuda_triangle_v2_card_pal256.png"
    fig.savefig(raw_png, dpi=150, facecolor=BG)
    plt.close(fig)
    q = quantize_pal256(raw_png, pal_png)
    raw_png.unlink(missing_ok=True)
    print(f"[CARD 4:3] {pal_png.name} -> {q}")
    return pal_png


def render_social_preview_1280x640(data: dict) -> Path:
    fig = plt.figure(figsize=(12.8, 6.4), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((0, 97.5), 100, 2.5, boxstyle="square,pad=0", fc=INK, ec="none"))
    ax.text(5.0, 88.0, "OPEN SCIENCE  •  rpinho/ocean/bermuda_triangle_v2_2026",
            fontsize=12, fontweight="bold", color=ACCENT_AMBER, family="DejaVu Sans")
    ax.text(5.0, 76.0, "Bermuda Triangle Real-Data Audit (v2)",
            fontsize=32, fontweight="bold", color=INK, family="DejaVu Sans")
    ax.text(5.0, 66.5, "4 Primary Government Datasets: What Real Aviation, Magnetic, Buoy & Drifter Records Show",
            fontsize=14.8, color=MUTED, family="DejaVu Sans")

    lower_pct = round((1.0 - data["modality_1_ntsb_aviation"]["comparisons"]["triangle_vs_pooled_controls_offshore_gt_5km_clean"]["total"]["rr"]) * 100)
    mag_mi = round(data["modality_2_noaa_geomagnetic"]["distance_miami_to_agonic_2026_miles"])
    tiles = [
        ("NOT SUPPORTED", RED_BADGE, CARD_BG, CARD_BORDER, "Plane Accidents", f"{lower_pct}% Lower", "Offshore NTSB density\nvs. pooled US waters"),
        ("MYTH", RED_BADGE, CARD_BG, CARD_BORDER, "Compass 0° Line", f"{mag_mi} mi West", "Exited whole Triangle\nin 1964.73 (IGRF-14)"),
        ("NOT UNIQUE", RED_BADGE, CARD_BG, CARD_BORDER, "Extreme Waves", "4.2x Fewer", "Interior >20 ft wave hrs\nvs. US North Atlantic"),
        ("REAL", TEAL_BADGE, TEAL_SOFT, TEAL_BADGE, "Gulf Stream Drift", "71% Exit 50mi", "Leave 50-mi radius in\n72h (80% for 15m drogued)"),
    ]
    tw = 21.0
    gap = 2.0
    for i, (badge, col, fc, ec, title, big, sub) in enumerate(tiles):
        x0 = 5.0 + i * (tw + gap)
        ax.add_patch(FancyBboxPatch((x0, 18.0), tw, 41.0, boxstyle="round,pad=0.3,rounding_size=1.5", fc=fc, ec=ec, lw=1.8 if badge == "REAL" else 1.2))
        bw_tile = 16.5 if len(badge) > 10 else (13.0 if len(badge) > 6 else 7.8)
        bfs_tile = 9.5 if len(badge) > 6 else 11.0
        ax.add_patch(FancyBboxPatch((x0 + 1.5, 50.0), bw_tile, 6.2, boxstyle="round,pad=0.2,rounding_size=0.8", fc=col, ec="none"))
        ax.text(x0 + 1.5 + bw_tile / 2.0, 53.1, badge, fontsize=bfs_tile, fontweight="bold", color="#FFFFFF", ha="center", va="center", family="DejaVu Sans")
        ax.text(x0 + 1.5, 43.0, title, fontsize=12.5, fontweight="bold", color=INK, family="DejaVu Sans")
        ax.text(x0 + 1.5, 33.5, big, fontsize=18.5, fontweight="bold", color=col, family="DejaVu Sans")
        ax.text(x0 + 1.5, 22.0, sub, fontsize=10.3, color=MUTED, linespacing=1.35, family="DejaVu Sans")

    ax.text(5.0, 7.5, "NTSB (2008-2026)  •  NOAA WMM2025 / IGRF-14  •  NOAA NDBC (1M buoy hrs)  •  NOAA AOML GDP (325K GPS fixes)",
            fontsize=10.3, color=SUBTLE, family="DejaVu Sans")
    ax.text(95.0, 7.5, "@rpinho_sci", fontsize=12, fontweight="bold", color="#64748B", ha="right", family="DejaVu Sans")

    raw_png = ASSET_DIR / "social_preview_raw.png"
    pal_png = ASSET_DIR / "social_preview.png"
    fig.savefig(raw_png, dpi=100, facecolor=BG)
    plt.close(fig)
    q = quantize_pal256(raw_png, pal_png)
    raw_png.unlink(missing_ok=True)
    print(f"[SOCIAL 1280x640] {pal_png.name} -> {q}")
    return pal_png


def main() -> None:
    data = json.loads(RESULTS.read_text())
    render_scorecard_4x3(data)
    render_social_preview_1280x640(data)


if __name__ == "__main__":
    main()
