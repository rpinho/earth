#!/usr/bin/env python3
"""
Render a snappy 28.0s 9:16 portrait (1080x1920, 30 fps) real-data NASA CALIPSO video
with >= 85px side margins, subtle @rpinho_sci top-right safe-corner watermark,
zero AI b-roll, and muxed plain Charon narration (vo_charon.wav).
"""
import json
import math
import subprocess
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
RES_DIR = BASE_DIR / "results"
VID_DIR = BASE_DIR / "video"
VID_DIR.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 30
MARGIN_X = 88  # >= 70px side margins strictly enforced
BG_CREAM = (251, 248, 243)
BG_DARK = (16, 22, 31)
INK = (27, 35, 46)
MUTED = (90, 101, 115)
CRIMSON = (200, 62, 43)
AMBER = (212, 122, 34)
TEAL = (31, 111, 120)
SLATE = (91, 109, 130)
LASER_GREEN = (56, 232, 126)
WHITE = (248, 249, 251)


def load_font(size: int, bold: bool = False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_curtain_layer(curtain_npz: Path, out_png: Path):
    """Pre-render crisp real CALIPSO L2 V5-00 curtain at 904x820 px."""
    c = np.load(curtain_npz)
    lat, alt, trop, bs = c["lat"], c["alt"], c["trop"], c["bs"]
    order = np.argsort(lat)[::-1]
    lat_s, trop_s, bs_s = lat[order], trop[order], bs[order, :]
    am = (alt >= 10.0) & (alt <= 30.2)
    alt_sub = alt[am]
    bs_sub = bs_s[:, am].T
    bs_plot = np.where((bs_sub > 1e-4) & (bs_sub < 0.5), bs_sub, np.nan)

    fig, ax = plt.subplots(figsize=(9.04, 8.20), dpi=100, facecolor="#10161F")
    ax.set_facecolor("#10161F")
    pcm = ax.pcolormesh(lat_s, alt_sub, bs_plot, norm=LogNorm(vmin=3e-4, vmax=3e-2), cmap="magma", shading="auto")
    trop_clean = np.where((trop_s > 8) & (trop_s < 20), trop_s, np.nan)
    ax.plot(lat_s, trop_clean, color="#7FE5F0", lw=2.4, ls="--")
    ax.set_xlim(-5, -35)
    ax.set_ylim(10, 30.2)
    ax.set_xlabel("Latitude (deg S, ~108E E Indian Ocean)", fontsize=14, color="#E8EEF5", labelpad=8)
    ax.set_ylabel("Altitude (km)", fontsize=15, color="#E8EEF5")
    ax.tick_params(colors="#D0DAE5", labelsize=13)
    for sp in ax.spines.values():
        sp.set_color("#3C4A5E")
    ax.text(-33.5, 14.8, "Tropopause", color="#7FE5F0", fontsize=13, fontweight="bold", ha="right")
    ax.annotate(
        "Hunga Tonga Run\n25-27.3 km | sAOD = 2.27",
        xy=(-19.2, 26.3), xytext=(-21.8, 21.3),
        color="#FFF8EC", fontsize=13.5, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#1B232E", edgecolor="#C83E2B", lw=2.0),
        arrowprops=dict(arrowstyle="->", color="#FFB84D", lw=2.5),
    )
    cb = fig.colorbar(pcm, ax=ax, orientation="horizontal", pad=0.12, fraction=0.05)
    cb.set_label("532 nm Total Backscatter (km^-1 sr^-1)", fontsize=12.5, color="#E8EEF5")
    cb.ax.tick_params(labelsize=11.5, colors="#D0DAE5")
    fig.tight_layout(pad=0.6)
    fig.savefig(out_png, dpi=100, facecolor="#10161F")
    plt.close(fig)


def render_persistence_layer(l3_json: dict, out_png: Path, max_t: float):
    """Pre-render persistence curves up to month max_t."""
    ev_map = {e["id"]: e for e in l3_json["events"]}
    fig, ax = plt.subplots(figsize=(9.04, 7.6), dpi=100, facecolor="#FBF8F3")
    ax.set_facecolor("#F4EFE6")
    ax.axhline(1.0, color="#5A6573", ls="--", lw=1.8, label="Quiet baseline (1.0x)")

    curves = [
        ("hunga_tonga_2022", "Hunga Tonga 2022 (2.65x at +16 mo)", "#C83E2B", 4.2, "o"),
        ("aus_black_summer_2020", "Australia Fires 2020 (t1/2 = 4.3 mo)", "#D47A22", 3.0, "s"),
        ("raikoke_2019", "Raikoke 2019 (t1/2 = 3.3 mo)", "#1F6F78", 3.0, "^"),
        ("calbuco_2015", "Calbuco 2015 (t1/2 = 2.9 mo)", "#5B6D82", 2.6, "D"),
    ]
    ax.axvspan(2.0, 6.0, color="#D9CBB8", alpha=0.45, zorder=1)
    for eid, lbl, col, lw, mk in curves:
        e = ev_map[eid]
        base = e["reference_baseline_saod_mean"]
        pts = [x for x in e["monthly_series"] if 0 <= x["cal_months_post_peak"] <= max_t]
        ts = [x["cal_months_post_peak"] for x in pts]
        ys = [x["saod"] / base for x in pts]
        if ts:
            ax.plot(ts, ys, color=col, lw=lw, marker=mk, markersize=6.5, label=lbl, zorder=5 if eid == "hunga_tonga_2022" else 3)

    ax.set_xlim(-0.3, 17.5)
    ax.set_ylim(0.7, 5.85)
    ax.set_xlabel("Months After Peak Optical Depth", fontsize=14, color="#1B232E", labelpad=8)
    ax.set_ylabel("Zonal sAOD / Quiet Baseline (x)", fontsize=14, color="#1B232E")
    ax.tick_params(colors="#1B232E", labelsize=13)
    ax.grid(color="#DFD8CC", lw=1.0)
    ax.legend(loc="upper right", frameon=True, facecolor="#FBF8F3", edgecolor="#DFD8CC", fontsize=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.6)
    fig.savefig(out_png, dpi=100, facecolor="#FBF8F3")
    plt.close(fig)


def draw_watermark(draw: ImageDraw.ImageDraw, font_wm, dark: bool):
    col = (210, 220, 232) if dark else (105, 115, 128)
    draw.text((W - MARGIN_X, 96), "@rpinho_sci", font=font_wm, fill=col, anchor="ra")


def main():
    audio_path = VID_DIR / "vo_charon.wav"
    dur_str = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        text=True,
    ).strip()
    audio_dur = float(dur_str)
    total_dur = round(audio_dur + 0.77, 2)  # ~28.0s
    n_frames = int(round(total_dur * FPS))
    print(f"Audio duration: {audio_dur:.2f}s -> Video duration: {total_dur:.2f}s ({n_frames} frames @ {FPS} fps)")

    l3_json = json.loads((RES_DIR / "l3_comparative_audit.json").read_text())
    curtain_png = VID_DIR / "_layer_curtain.png"
    render_curtain_layer(RES_DIR / "best_l2_curtain.npz", curtain_png)
    curtain_img = Image.open(curtain_png).convert("RGB")

    # Pre-render 17 persistence frames (0..16 months) for smooth line growth in Scene 4
    pers_imgs = []
    for m in range(17):
        p = VID_DIR / f"_layer_pers_{m:02d}.png"
        render_persistence_layer(l3_json, p, float(m))
        pers_imgs.append(Image.open(p).convert("RGB"))

    f_title = load_font(58, bold=True)
    f_sub = load_font(34, bold=False)
    f_kpi = load_font(74, bold=True)
    f_med = load_font(38, bold=True)
    f_body = load_font(30, bold=False)
    f_small = load_font(25, bold=False)
    f_wm = load_font(28, bold=True)

    out_mp4 = VID_DIR / "calipso_hunga_tonga_9x16_v2.mp4"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", f"{total_dur:.2f}",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # Scene timings synchronized to VO script:
    # 0.0 - 7.5s:  Scene 1 - Space LiDAR diagram + 193 NASA CALIPSO orbits hook
    # 7.5 - 16.0s: Scene 2 - Real Jan 17, 2022 CALIPSO L2 curtain reveal + 0/74 control + 102 km/h
    # 16.0 - 22.0s: Scene 3 - 5-event altitude bars (30.1 km vs 20.4/19.3/18.6 km) + 96% droplets
    # 22.0 - end:  Scene 4 - 17-month persistence curves (2.36x plateau vs rapid decay)
    bars = [
        ("Hunga Tonga 2022", 24.7, 29.7, CRIMSON, "Peak 24.7 | 5σ zonal det. 29.7 km"),
        ("Australia Fires 2020", 16.4, 20.4, AMBER, "Peak 16.4 | 5σ zonal det. 20.4 km"),
        ("Calbuco Volcano 2015", 16.8, 19.3, SLATE, "Peak 16.8 | 5σ zonal det. 19.3 km"),
        ("Raikoke Volcano 2019", 13.2, 18.6, TEAL, "Peak 13.2 | 5σ zonal det. 18.6 km"),
    ]

    for fi in range(n_frames):
        t = fi / FPS
        if t < 7.5:
            # SCENE 1: Space LiDAR Concept & Scope (Dark night sky)
            img = Image.new("RGB", (W, H), BG_DARK)
            d = ImageDraw.Draw(img)
            draw_watermark(d, f_wm, dark=True)

            d.text((MARGIN_X, 180), "SPACE LiDAR vs.", font=f_title, fill=LASER_GREEN)
            d.text((MARGIN_X, 255), "HUNGA TONGA", font=f_title, fill=WHITE)
            d.text((MARGIN_X, 345), "Green laser pulses from orbit slice", font=f_sub, fill=(195, 208, 222))
            d.text((MARGIN_X, 392), "straight through Earth's stratosphere.", font=f_sub, fill=(195, 208, 222))

            # Animated satellite + green laser beam scanning down to Earth limb
            sat_x = int(200 + 680 * min(1.0, t / 7.5))
            sat_y = 600
            # Earth horizon arc at y=1320
            d.ellipse((-450, 1240, W + 450, 2400), fill=(24, 46, 76), outline=(88, 155, 210), width=4)
            # Stratosphere band
            d.arc((-450, 1080, W + 450, 2240), start=200, end=340, fill=(200, 62, 43), width=6)
            d.text((MARGIN_X, 1055), "Stratosphere (20-30 km)", font=f_small, fill=(240, 125, 105))

            # Pulsing green 532 nm laser beam
            pulse = 0.5 + 0.5 * math.sin(t * 14.0)
            beam_w = int(6 + 6 * pulse)
            d.line([(sat_x, sat_y + 28), (sat_x, 1280)], fill=LASER_GREEN, width=beam_w)
            # Satellite body
            d.rectangle((sat_x - 36, sat_y - 18, sat_x + 36, sat_y + 18), fill=(225, 232, 240), outline=LASER_GREEN, width=3)
            d.rectangle((sat_x - 95, sat_y - 8, sat_x - 40, sat_y + 8), fill=(62, 120, 190))
            d.rectangle((sat_x + 40, sat_y - 8, sat_x + 95, sat_y + 8), fill=(62, 120, 190))
            d.text((sat_x, sat_y - 52), "NASA CALIPSO (532 nm)", font=f_small, fill=LASER_GREEN, anchor="ma")

            # Scope KPIs
            d.rounded_rectangle((MARGIN_X, 1440, W - MARGIN_X, 1745), radius=24, fill=(26, 36, 50), outline=(65, 86, 112), width=2)
            d.text((MARGIN_X + 42, 1475), "193 NASA Orbits", font=f_med, fill=WHITE)
            d.text((MARGIN_X + 42, 1530), "Jan 10-31, 2022 (74 pre-eruption controls)", font=f_body, fill=(185, 200, 218))
            d.text((MARGIN_X + 42, 1605), "100 Monthly Global Scans", font=f_med, fill=LASER_GREEN)
            d.text((MARGIN_X + 42, 1660), "Jan 2015 to Jun 2023 (5 extreme plumes)", font=f_body, fill=(185, 200, 218))

        elif t < 16.0:
            # SCENE 2: Real Jan 17, 2022 CALIPSO L2 Curtain Sweep Reveal
            p = (t - 7.5) / 8.5
            img = Image.new("RGB", (W, H), BG_DARK)
            d = ImageDraw.Draw(img)
            draw_watermark(d, f_wm, dark=True)

            d.text((MARGIN_X, 175), "ZERO CONTROL PLUMES", font=f_title, fill=(127, 229, 240))
            d.text((MARGIN_X, 250), "THEN 30 KM OVER AUSTRALIA", font=f_med, fill=WHITE)
            d.text((MARGIN_X, 315), "Real CALIPSO L2 V5-00 curtain: Jan 19, 2022 (+4.62d)", font=f_small, fill=(185, 200, 218))

            # Progressive horizontal laser wipe reveal of the real curtain
            reveal_frac = min(1.0, p / 0.45)
            cw, ch = curtain_img.size
            vis_w = max(1, int(cw * reveal_frac))
            crop = curtain_img.crop((0, 0, vis_w, ch))
            img.paste(crop, (MARGIN_X, 390))
            if reveal_frac < 1.0:
                scan_x = MARGIN_X + vis_w
                d.line([(scan_x, 390), (scan_x, 390 + ch)], fill=LASER_GREEN, width=5)

            # Bottom metrics cards
            d.rounded_rectangle((MARGIN_X, 1270, W - MARGIN_X, 1495), radius=22, fill=(26, 36, 50), outline=CRIMSON, width=3)
            d.text((MARGIN_X + 38, 1300), "0 / 74", font=f_kpi, fill=(127, 229, 240))
            d.text((MARGIN_X + 275, 1315), "Pre-eruption control orbits", font=f_body, fill=WHITE)
            d.text((MARGIN_X + 275, 1358), "with plumes (Jan 10-14, 2022)", font=f_small, fill=(185, 200, 218))
            d.text((MARGIN_X + 38, 1412), "Run-restricted peak sAOD = 2.27 (Jan 16-19)", font=f_body, fill=(255, 184, 77))

            if p > 0.35:
                d.rounded_rectangle((MARGIN_X, 1530, W - MARGIN_X, 1745), radius=22, fill=(26, 36, 50), outline=(72, 165, 130), width=3)
                d.text((MARGIN_X + 38, 1558), "91 km/h", font=f_kpi, fill=LASER_GREEN)
                d.text((MARGIN_X + 355, 1572), "Westward drift (5 orbits)", font=f_body, fill=WHITE)
                d.text((MARGIN_X + 355, 1615), "25.2 m/s | p = 0.019 | R^2 = 0.88", font=f_small, fill=(185, 200, 218))
                d.text((MARGIN_X + 38, 1668), "Reached central Indian Ocean in 4.7 days", font=f_body, fill=(210, 222, 235))

        elif t < 22.0:
            # SCENE 3: 5-Event Injection Height Bars + 96% Droplets (Warm Editorial Cream)
            p = (t - 16.0) / 6.0
            ease = 1.0 - (1.0 - min(1.0, p / 0.45)) ** 3
            img = Image.new("RGB", (W, H), BG_CREAM)
            d = ImageDraw.Draw(img)
            draw_watermark(d, f_wm, dark=False)

            d.text((MARGIN_X, 175), "10 KM HIGHER THAN", font=f_title, fill=INK)
            d.text((MARGIN_X, 248), "MAJOR WILDFIRE PLUMES", font=f_title, fill=CRIMSON)
            d.text((MARGIN_X, 332), "NASA CALIPSO L3 V2-00 (2015-2023, 5σ plume top)", font=f_small, fill=MUTED)

            bar_x = MARGIN_X
            max_bar_w = W - 2 * MARGIN_X
            y0 = 440
            for idx, (label, pk, top, col, desc) in enumerate(bars):
                yb = y0 + idx * 230
                d.text((bar_x, yb), label, font=f_med, fill=CRIMSON if idx == 0 else INK)
                # Track background
                d.rounded_rectangle((bar_x, yb + 54, bar_x + max_bar_w, yb + 126), radius=14, fill=(236, 230, 220))
                # 5-sigma top bar (soft)
                w_top = int(max_bar_w * (top / 35.0) * ease)
                soft_col = tuple(min(255, int(c * 0.4 + 255 * 0.6)) for c in col)
                if w_top > 12:
                    d.rounded_rectangle((bar_x, yb + 54, bar_x + w_top, yb + 126), radius=14, fill=soft_col, outline=col, width=2)
                # Peak bar (solid)
                w_pk = int(max_bar_w * (pk / 35.0) * ease)
                if w_pk > 12:
                    d.rounded_rectangle((bar_x, yb + 54, bar_x + w_pk, yb + 126), radius=14, fill=col)
                d.text((bar_x, yb + 138), desc, font=f_body, fill=CRIMSON if idx == 0 else MUTED)

            # Composition callout box
            d.rounded_rectangle((MARGIN_X, 1410, W - MARGIN_X, 1735), radius=24, fill=(244, 239, 230), outline=CRIMSON, width=3)
            d.text((MARGIN_X + 40, 1445), "96.4% Spherical Particles", font=f_med, fill=CRIMSON)
            d.text((MARGIN_X + 40, 1508), "2,366 of 2,455 contiguous bins had PDR < 0.05", font=f_body, fill=INK)
            d.text((MARGIN_X + 40, 1560), "(median PDR = 0.0111; consistent with sulfate droplets)", font=f_small, fill=MUTED)
            d.text((MARGIN_X + 40, 1625), "High-PDR bins sat lower in 5/5 orbits (+0.81 km)", font=f_body, fill=INK)
            d.text((MARGIN_X + 40, 1672), "Suggestive layering (orbit-clustered CI [-0.6, +2.5] km)", font=f_small, fill=MUTED)

        else:
            # SCENE 4: 17-Month Persistence Curve Reveal (Warm Editorial Cream)
            p = (t - 22.0) / max(0.1, total_dur - 22.0)
            m_idx = min(16, int(p * 20))
            img = Image.new("RGB", (W, H), BG_CREAM)
            d = ImageDraw.Draw(img)
            draw_watermark(d, f_wm, dark=False)

            d.text((MARGIN_X, 175), "STILL 2.65x BASELINE", font=f_title, fill=CRIMSON)
            d.text((MARGIN_X, 248), "16 MONTHS PAST PEAK", font=f_title, fill=INK)
            d.text((MARGIN_X, 332), "Shaded band: Apr-Aug 2022 L3 coverage dropout", font=f_small, fill=MUTED)

            img.paste(pers_imgs[m_idx], (MARGIN_X, 410))

            d.rounded_rectangle((MARGIN_X, 1230, W - MARGIN_X, 1735), radius=24, fill=(244, 239, 230), outline=(210, 200, 186), width=2)
            d.text((MARGIN_X + 40, 1265), "Stratospheric Persistence (CALIPSO L3)", font=f_med, fill=INK)
            d.text((MARGIN_X + 40, 1340), "Hunga Tonga 2022:   2.65x baseline at +16 mo", font=f_body, fill=CRIMSON)
            d.text((MARGIN_X + 40, 1405), "Australia Fires 2020:  4.3 mo half-life (cleared)", font=f_body, fill=AMBER)
            d.text((MARGIN_X + 40, 1470), "Raikoke Volcano 2019:  3.3 mo half-life (cleared)", font=f_body, fill=TEAL)
            d.text((MARGIN_X + 40, 1535), "Calbuco Volcano 2015:  2.9 mo half-life (cleared)", font=f_body, fill=SLATE)
            d.text((MARGIN_X + 40, 1625), "NASA CALIPSO L2 V5-00 + L3 Stratospheric V2-00", font=f_small, fill=MUTED)
            d.text((MARGIN_X + 40, 1665), "DOI: 10.5067/CALIOP/CALIPSO/LID_L3_STRATOSPHERIC_APRO-STANDARD-V2-00", font=load_font(20), fill=MUTED)

        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {ret}")
    print(f"Rendered {out_mp4} ({out_mp4.stat().st_size // 1024:,} KB)")

    # Cleanup temp layer PNGs
    curtain_png.unlink(missing_ok=True)
    for m in range(17):
        (VID_DIR / f"_layer_pers_{m:02d}.png").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
