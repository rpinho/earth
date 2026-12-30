#!/usr/bin/env python3
"""Render visual QC contact sheet for top candidates + check regional overview."""
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
import rasterio
from pyproj import Transformer

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES_DIR = os.path.join(BASE_DIR, "data", "tiles")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def make_contact_sheet():
    with open(os.path.join(BASE_DIR, "results", "raw_candidates.json")) as f:
        cands = json.load(f)

    # Filter to multi-pixel real-survey candidates
    good = [
        c for c in cands
        if c["halfmax_diam_m"] >= 35
        and c["depth_drop_m"] >= 10.0
        and c["real_survey_frac"] >= 0.80
        and c["aspect_ratio"] <= 2.2
        and c["valid_frac"] >= 0.90
    ]

    # Deduplicate any candidates within 250m of a deeper candidate
    dedup = []
    for c in good:
        if any(np.hypot((c["lat"] - d["lat"]) * 111000, (c["lon"] - d["lon"]) * 101000) < 250 for d in dedup):
            continue
        dedup.append(c)

    print(f"Deduplicated multi-pixel candidates: {len(dedup)}")
    top16 = dedup[:16]

    fig, axes = plt.subplots(4, 4, figsize=(18, 18), dpi=150)
    ls = LightSource(azdeg=315, altdeg=45)

    for idx, (ax, c) in enumerate(zip(axes.flat, top16), 1):
        tif = os.path.join(TILES_DIR, f"{c['tile']}.tiff")
        with rasterio.open(tif) as src:
            tr = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
            x, y = tr.transform(c["lon"], c["lat"])
            r, col = src.index(x, y)
            res = abs(src.transform.a)
            half_m = max(600.0, 2.2 * c["halfmax_diam_m"])
            hp = int(round(half_m / res))
            r0, r1 = max(0, r - hp), min(src.height, r + hp + 1)
            c0, c1 = max(0, col - hp), min(src.width, col + hp + 1)
            z = src.read(1, window=((r0, r1), (c0, c1))).astype(np.float32)
            v = np.isfinite(z) & (z > -2000) & (z < 0)
            z_fill = np.where(v, z, np.nanmedian(z[v]))
            vmin, vmax = np.percentile(z[v], [1, 99])
            rgb = ls.shade(z_fill, cmap=plt.cm.viridis, vert_exag=2.0, blend_mode="soft", vmin=vmin, vmax=vmax)
            ext = [-(col - c0) * res, (c1 - col) * res, -(r1 - r) * res, (r - r0) * res]
            ax.imshow(rgb, extent=ext, origin="upper")
            # Contours every 10m (or 5m for smaller drops)
            step = 10.0 if c["depth_drop_m"] >= 25 else 5.0
            levels = np.arange(np.floor(vmin / step) * step, np.ceil(vmax / step) * step, step)
            xs = np.linspace(ext[0], ext[1], z.shape[1])
            ys = np.linspace(ext[3], ext[2], z.shape[0])
            ax.contour(xs, ys, z_fill, levels=levels, colors="white", linewidths=0.45, alpha=0.7)
            ax.plot(0, 0, "r+", markersize=8, markeredgewidth=1.5)
            ax.set_title(
                f"#{idx} {c['tile']} ({c['lat']:.4f}, {c['lon']:.4f})\n"
                f"Drop {c['depth_drop_m']:.1f}m | Diam {c['halfmax_diam_m']:.0f}m | Slp {c['max_slope_deg']:.0f}° | SNR {c['snr']}",
                fontsize=8.5, fontweight="bold"
            )
            ax.set_xlabel("m", fontsize=7)
            ax.tick_params(labelsize=7)

    plt.suptitle("NOAA BlueTopo Multi-Pixel Closed Depression Candidates (Top 16 Contact Sheet)", fontsize=14, fontweight="bold", y=0.995)
    plt.tight_layout(rect=[0, 0, 1, 0.985])
    out = os.path.join(FIG_DIR, "qc_contact_sheet_top16.png")
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"Saved {out}")

    # Save deduplicated list
    with open(os.path.join(BASE_DIR, "results", "dedup_candidates.json"), "w") as f:
        json.dump(dedup, f, indent=2)


if __name__ == "__main__":
    make_contact_sheet()
