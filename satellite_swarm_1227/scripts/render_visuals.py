#!/usr/bin/env python3
"""
Render crisp, publication-grade true-color Before / After Sentinel-2 L2A comparison PNGs
directly from raw downloaded Sentinel-2 surface reflectance arrays (ZERO AI imagery).
Includes: exact dates, exact lat/lon, metric scale bar, area change callout,
optional change-contour panel or 3-panel (Before | After | Detected Change Mask),
and subtle @rpinho_sci watermark.
"""
import json
import pathlib
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw_sources"
RES_DIR = BASE_DIR / "results"
VIS_DIR = BASE_DIR / "visuals"
VIS_DIR.mkdir(parents=True, exist_ok=True)


def make_rgb(r, g, b, p_low=None, p_high=None):
    rgb = np.stack([r, g, b], axis=-1).astype(np.float32)
    if p_low is None or p_high is None:
        valid = rgb > 0.001
        if valid.any():
            p_low = np.percentile(rgb[valid], 1.5)
            p_high = np.percentile(rgb[valid], 98.5)
        else:
            p_low, p_high = 0.0, 0.3
    out = np.clip((rgb - p_low) / max(p_high - p_low, 1e-4), 0.0, 1.0)
    # Mild gamma boost (0.85) for crisp natural-color satellite clarity
    out = np.power(out, 0.85)
    return out, p_low, p_high


def add_scale_bar(ax, width_px: int, height_px: int, res_m: float):
    total_km = (width_px * res_m) / 1000.0
    # Choose nice round scale bar length (~20% of image width)
    for km in [5.0, 4.0, 3.0, 2.0, 1.0, 0.5]:
        if km <= total_km * 0.30:
            bar_km = km
            break
    else:
        bar_km = 0.5
    bar_px = (bar_km * 1000.0) / res_m
    x0 = width_px * 0.05
    y0 = height_px * 0.92
    ax.add_patch(patches.Rectangle((x0 - 6, y0 - 24), bar_px + 12, 34, facecolor="#0B1120", alpha=0.72, edgecolor="none"))
    ax.plot([x0, x0 + bar_px], [y0, y0], color="#FFFFFF", linewidth=3.0, solid_capstyle="butt")
    label = f"{bar_km:.0f} km" if bar_km >= 1 else f"{int(bar_km*1000)} m"
    ax.text(x0 + bar_px / 2.0, y0 - 8, label, color="#FFFFFF", fontsize=9.5, fontweight="bold", ha="center", va="bottom")


def render_site(cid: str, custom_title: str = None, custom_subtitle: str = None, out_name: str = None):
    mpath = RES_DIR / f"{cid}_metrics.json"
    if not mpath.exists():
        print(f"Missing metrics for {cid}")
        return None
    m = json.loads(mpath.read_text())
    npz = np.load(m["npz_path"])
    res_m = float(npz["pixel_res_m"][0])
    h, w = npz["b_red"].shape

    # Shared radiometric stretch across Before and After so brightness is strictly apples-to-apples!
    b_raw = np.stack([npz["b_red"], npz["b_green"], npz["b_blue"]], axis=-1)
    a_raw = np.stack([npz["a_red"], npz["a_green"], npz["a_blue"]], axis=-1)
    both = np.concatenate([b_raw[b_raw > 0.001], a_raw[a_raw > 0.001]])
    p_low = float(np.percentile(both, 1.5))
    p_high = float(np.percentile(both, 98.5))

    b_rgb, _, _ = make_rgb(npz["b_red"], npz["b_green"], npz["b_blue"], p_low, p_high)
    a_rgb, _, _ = make_rgb(npz["a_red"], npz["a_green"], npz["a_blue"], p_low, p_high)

    # Create masked overlay on desaturated After image
    mask = npz["change_mask"].astype(bool)
    gray = 0.299 * a_rgb[..., 0] + 0.587 * a_rgb[..., 1] + 0.114 * a_rgb[..., 2]
    overlay = np.stack([gray * 0.72, gray * 0.72, gray * 0.78], axis=-1)
    # Highlight color by category
    cat = m["category"]
    if cat == "mining":
        hi_color = np.array([0.96, 0.26, 0.21])  # Crimson/coral for deforestation/pits
    elif cat == "infrastructure":
        hi_color = np.array([0.06, 0.72, 0.51])  # Emerald/teal for engineered footprint
    else:
        hi_color = np.array([0.98, 0.55, 0.09])  # Amber/orange for water/earth change
    overlay[mask] = 0.35 * overlay[mask] + 0.65 * hi_color

    fig, axes = plt.subplots(1, 3, figsize=(15.6, 6.2), dpi=160, facecolor="#0B1120")
    plt.subplots_adjust(left=0.02, right=0.98, top=0.81, bottom=0.09, wspace=0.04)

    titles = [
        f"BEFORE  ({m['before_date']})",
        f"AFTER  ({m['after_date']})",
        f"DETECTED CHANGE  ({m['changed_km2']:.2f} km²)",
    ]
    imgs = [b_rgb, a_rgb, overlay]

    for ax, img, t in zip(axes, imgs, titles):
        ax.imshow(img, interpolation="nearest")
        ax.set_title(t, color="#F8FAFC", fontsize=11.5, fontweight="bold", pad=8)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#334155")
            sp.set_linewidth(1.0)
        add_scale_bar(ax, w, h, res_m)

    title = custom_title or m["name"]
    lat_s = f"{abs(m['lat']):.4f}°{'N' if m['lat'] >= 0 else 'S'}"
    lon_s = f"{abs(m['lon']):.4f}°{'E' if m['lon'] >= 0 else 'W'}"
    sub = custom_subtitle or (
        f"Coords: {lat_s}, {lon_s}  |  Change: {m['changed_km2']:.2f} km² ({m['changed_acres']:,.0f} acres / "
        f"{m['changed_football_fields']:,.0f} NFL fields)  |  Clear-sky AOI: {m['clear_sky_aoi_pct']:.1f}%"
    )
    fig.suptitle(title, color="#FFFFFF", fontsize=15.5, fontweight="bold", y=0.955)
    fig.text(0.5, 0.895, sub, color="#CBD5E1", fontsize=10.5, ha="center", va="center")

    footer = (
        f"Source: ESA Copernicus Sentinel-2 L2A (10m) via Element 84 Earth Search STAC  |  "
        f"Scenes: {m['before_scene_id']} -> {m['after_scene_id']}"
    )
    fig.text(0.02, 0.032, footer, color="#94A3B8", fontsize=7.8, ha="left", va="center")
    fig.text(0.98, 0.032, "@rpinho_sci", color="#94A3B8", fontsize=9.5, fontweight="bold", ha="right", va="center")

    out_path = VIS_DIR / (out_name or f"{cid}_before_after_v1.png")
    fig.savefig(out_path, dpi=160, facecolor="#0B1120")
    plt.close(fig)
    print(f"Rendered {out_path}", flush=True)
    return str(out_path)


if __name__ == "__main__":
    for cid in sys.argv[1:]:
        render_site(cid)
