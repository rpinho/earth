#!/usr/bin/env python3
"""
Render crisp, real-bathymetry 2D/3D contour & cross-section figures with @rpinho_sci watermark.
ZERO AI b-roll: 100% real NOAA BlueTopo (W00424 / H07793 / H08013 / NGS lidar) elevation grids.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import rasterio
from pyproj import Transformer

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES_DIR = os.path.join(BASE_DIR, "data", "tiles")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "figure.facecolor": "#FAF9F6",
    "axes.facecolor": "#FFFFFF",
})


def extract_patch(tile, lat, lon, half_m=700.0):
    tif = os.path.join(TILES_DIR, f"{tile}.tiff")
    with rasterio.open(tif) as src:
        tr = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
        x, y = tr.transform(lon, lat)
        r, c = src.index(x, y)
        res = abs(src.transform.a)
        hp = int(round(half_m / res))
        r0, r1 = max(0, r - hp), min(src.height, r + hp + 1)
        c0, c1 = max(0, c - hp), min(src.width, c + hp + 1)
        z = src.read(1, window=((r0, r1), (c0, c1))).astype(np.float32)
        v = np.isfinite(z) & (z < -0.5) & (z > -2000.0)
        z_fill = np.where(v, z, np.nanmedian(z[v]) if v.any() else np.nan)
        xs = (np.arange(c0, c1) - c) * res
        ys = (r - np.arange(r0, r1)) * res  # north positive
        return xs, ys, z_fill, v, res, r - r0, c - c0


def render_top_targets_2d_3d():
    targets = [
        {
            "label": "Candidate C1 (Upper Pourtales Terrace)",
            "sub": "24.7739°N, 80.4198°W | NOAA W00424 | Drop 68.1 m | Ambiguous (Karst vs Scour)",
            "tile": "BF2HB2K7", "lat": 24.773856, "lon": -80.419792,
            "bg_m": -194.7, "bot_m": -262.8, "half_m": 650.0,
        },
        {
            "label": "Candidate C4 (Upper Pourtales Terrace)",
            "sub": "24.7445°N, 80.4433°W | NOAA W00424 | Drop 31.4 m | Aspect 1.15 | Escape 29.0 m",
            "tile": "BF2HB2K7", "lat": 24.744468, "lon": -80.443346,
            "bg_m": -184.3, "bot_m": -215.7, "half_m": 550.0,
        },
        {
            "label": "Calibration Control: Marathon Sinkhole",
            "sub": "24.2559°N, 80.9053°W | NOAA W00424 | Drop 61.0 m | Known Karst Collapse (Reed et al.)",
            "tile": "BF2H92K5", "lat": 24.25586, "lon": -80.90529,
            "bg_m": -465.9, "bot_m": -526.9, "half_m": 650.0,
        },
    ]

    fig = plt.figure(figsize=(16.5, 14.5), dpi=180, facecolor="#FAF9F6")
    gs = fig.add_gridspec(3, 3, width_ratios=[1.15, 1.25, 1.15], hspace=0.34, wspace=0.22, left=0.05, right=0.97, top=0.91, bottom=0.06)
    ls = LightSource(azdeg=315, altdeg=40)

    for row_idx, t in enumerate(targets):
        xs, ys, z, v, res, cr, cc = extract_patch(t["tile"], t["lat"], t["lon"], half_m=t["half_m"])
        z_rel = z - t["bg_m"]
        vmin = min(-35.0, float(np.nanpercentile(z_rel, 0.5)))
        vmax = max(12.0, float(np.nanpercentile(z_rel, 99.5)))

        # Col 1: 2D shaded-relief contour map
        ax1 = fig.add_subplot(gs[row_idx, 0])
        rgb = ls.shade(z_rel, cmap=plt.cm.viridis, vert_exag=2.5, blend_mode="soft", vmin=vmin, vmax=vmax)
        ext = [xs[0], xs[-1], ys[-1], ys[0]]
        ax1.imshow(rgb, extent=ext, origin="upper")
        step = 10.0 if (t["bg_m"] - t["bot_m"]) > 40 else 5.0
        levels = np.arange(np.floor(vmin / step) * step, np.ceil(vmax / step) * step + 1, step)
        ax1.contour(xs, ys, z_rel, levels=levels, colors="white", linewidths=0.55, alpha=0.8)
        ax1.axhline(0, color="#F97316", lw=1.2, ls="--", alpha=0.9, label="W-E profile")
        ax1.axvline(0, color="#38BDF8", lw=1.2, ls=":", alpha=0.9, label="S-N profile")
        ax1.plot(0, 0, "+", color="#EF4444", ms=9, mew=2.0)
        ax1.set_title(f"{t['label']}\n2D Shaded Bathymetry ({int(step)} m contours)", fontsize=10, fontweight="bold", color="#0F172A", pad=6)
        ax1.set_xlabel("East-West offset (m)", fontsize=8.5, color="#334155")
        ax1.set_ylabel("North-South offset (m)", fontsize=8.5, color="#334155")
        ax1.tick_params(labelsize=8)

        # Col 2: True 3D bathymetry surface (subsampled to ~55x55 for crisp wireframe+surface)
        ax2 = fig.add_subplot(gs[row_idx, 1], projection="3d", facecolor="#FAF9F6")
        stride = max(1, z.shape[0] // 55)
        X, Y = np.meshgrid(xs[::stride], ys[::stride])
        Z3 = z[::stride, ::stride]
        ax2.plot_surface(X, Y, Z3, cmap=plt.cm.viridis, linewidth=0.25, edgecolor="#0F172A", alpha=0.92, antialiased=True)
        ax2.view_init(elev=32, azim=-128)
        ax2.set_title("True-Data 3D Bathymetry Relief", fontsize=10, fontweight="bold", color="#0F172A", pad=4)
        ax2.set_xlabel("E-W (m)", fontsize=7.5, labelpad=2)
        ax2.set_ylabel("N-S (m)", fontsize=7.5, labelpad=2)
        ax2.set_zlabel("Depth (m)", fontsize=7.5, labelpad=2)
        ax2.tick_params(labelsize=7)
        ax2.xaxis.pane.fill = False
        ax2.yaxis.pane.fill = False
        ax2.zaxis.pane.fill = False

        # Col 3: Quantitative W-E and S-N elevation cross-sections
        ax3 = fig.add_subplot(gs[row_idx, 2])
        prof_we = z[cr, :]
        prof_sn = z[:, cc]
        ax3.axhline(t["bg_m"], color="#64748B", lw=1.1, ls="-.", label=f"Terrace bg ({t['bg_m']:.1f} m)")
        ax3.plot(xs, prof_we, color="#EA580C", lw=2.0, label="W -> E profile")
        ax3.plot(ys, prof_sn, color="#0284C7", lw=2.0, alpha=0.9, label="S -> N profile")
        ax3.fill_between(xs, prof_we, t["bg_m"], where=(prof_we < t["bg_m"]), color="#EA580C", alpha=0.12)
        ax3.annotate(
            f"Floor {t['bot_m']:.1f} m\n(Drop {t['bg_m'] - t['bot_m']:.1f} m)",
            xy=(0, t["bot_m"]), xytext=(t["half_m"] * 0.22, t["bot_m"] + (t["bg_m"] - t["bot_m"]) * 0.12),
            fontsize=8, fontweight="bold", color="#0F172A",
            arrowprops=dict(arrowstyle="->", color="#0F172A", lw=1.0),
            bbox=dict(boxstyle="round,pad=0.25", fc="#FFFFFF", ec="#CBD5E1", alpha=0.92),
        )
        ax3.set_title(f"Cross-Sections | {t['sub'].split('|')[2].strip()}", fontsize=10, fontweight="bold", color="#0F172A", pad=6)
        ax3.set_xlabel("Distance from floor minimum (m)", fontsize=8.5, color="#334155")
        ax3.set_ylabel("Elevation (m, NAVD88/MLLW)", fontsize=8.5, color="#334155")
        ax3.grid(True, ls=":", alpha=0.45, color="#94A3B8")
        ax3.legend(loc="lower left", fontsize=7.5, framealpha=0.92)
        ax3.tick_params(labelsize=8)

    fig.suptitle(
        "NOAA BlueTopo Real-Bathymetry Audit: Pourtales Terrace Deep Depressions vs. Marathon Sinkhole Control",
        fontsize=14, fontweight="bold", color="#0F172A", y=0.975
    )
    fig.text(
        0.5, 0.942,
        "100% real NOAA Ship Nancy Foster multibeam (W00424) | Cross-lab GPT-6.3 Astra verdict: 0 verified new karst (C1 & C4 top karst-vs-scour follow-up targets)",
        ha="center", fontsize=10, color="#475569"
    )
    fig.text(0.975, 0.015, "@rpinho_sci", ha="right", va="bottom", fontsize=10, fontweight="bold", color="#64748B", alpha=0.85)
    fig.text(0.05, 0.015, "Source: NOAA OCS BlueTopo (BF2HB2K7, BF2H92K5; Survey W00424, Sept 2011) | Rendered from native GeoTIFF elevation bands", ha="left", va="bottom", fontsize=8, color="#64748B")

    out = os.path.join(FIG_DIR, "pourtales_top_targets_2d_3d.png")
    plt.savefig(out, dpi=180, facecolor="#FAF9F6")
    plt.close()
    print(f"Saved {out}")


def render_wfs_calibration_gap():
    """4-panel cross-section comparison showing why public BlueTopo misses WFS blue holes but resolves Marathon Sinkhole."""
    panels = [
        {
            "title": "Amberjack Hole (WFS, USGS coords)",
            "coords": "27.2874°N, 83.1603°W | BF2GX2KH (8 m)",
            "source": "1950 Smooth Sheet H07793.interpolated",
            "true_drop": "True: ~34 m rim -> >107 m bottom",
            "tile": "BF2GX2KH", "lat": 27.2874, "lon": -83.1603, "half_m": 600.0,
            "color": "#DC2626", "status": "NOT RESOLVED (0.5 m drop)"
        },
        {
            "title": "Green Banana (WFS, USGS coords)",
            "coords": "27.1371°N, 83.4399°W | BC25Z26M (16 m)",
            "source": "1952-54 Smooth Sheet H08013.interpolated",
            "true_drop": "True: ~47 m rim -> ~130 m bottom",
            "tile": "BC25Z26M", "lat": 27.13712, "lon": -83.43993, "half_m": 600.0,
            "color": "#DC2626", "status": "NOT RESOLVED (1.2 m drop)"
        },
        {
            "title": "Jewfish Sink (WFS, CaveAtlas coords)",
            "coords": "28.4293°N, 82.7091°W | BH4S457J (4 m)",
            "source": "2020 NGS Aerial Topobathy Lidar",
            "true_drop": "True: ~4.6 m shaft -> >40 m bottom",
            "tile": "BH4S457J", "lat": 28.429333, "lon": -82.709145, "half_m": 250.0,
            "color": "#D97706", "status": "NOT RESOLVED (1.5 m drop)"
        },
        {
            "title": "Marathon Sinkhole (Pourtales Control)",
            "coords": "24.2559°N, 80.9053°W | BF2H92K5 (8 m)",
            "source": "2011 NOAA Multibeam W00424",
            "true_drop": "Published: 61 m relief (Reed et al.)",
        "tile": "BF2H92K5", "lat": 24.25586, "lon": -80.90529, "half_m": 650.0, "ref_bg": -465.9,
        "color": "#059669", "status": "RESOLVED (61.0 m drop)"
    },
    ]

    fig, axes = plt.subplots(1, 4, figsize=(17, 4.8), dpi=180, facecolor="#FAF9F6")
    for ax, p in zip(axes, panels):
        xs, ys, z, v, res, cr, cc = extract_patch(p["tile"], p["lat"], p["lon"], half_m=p["half_m"])
        prof = z[cr, :]
        med = p.get("ref_bg", float(np.nanmedian(prof)))
        rel = prof - med
        ax.axhline(0, color="#94A3B8", lw=1.0, ls="--")
        ax.plot(xs, rel, color=p["color"], lw=2.2)
        ax.fill_between(xs, rel, 0, where=(rel < 0), color=p["color"], alpha=0.16)
        ax.set_ylim(-70, 15)
        ax.set_title(f"{p['title']}\n{p['coords']}", fontsize=9, fontweight="bold", color="#0F172A")
        ax.set_xlabel("W-E offset (m)", fontsize=8.5, color="#334155")
        ax.text(
            0.04, 0.06,
            f"{p['status']}\n{p['source']}\n{p['true_drop']}",
            transform=ax.transAxes, fontsize=7.5, va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=0.3", fc="#FFFFFF", ec=p["color"], alpha=0.94)
        )
        ax.grid(True, ls=":", alpha=0.45, color="#94A3B8")
        ax.tick_params(labelsize=8)
    axes[0].set_ylabel("Depth relative to local median (m)", fontsize=9, color="#334155")

    fig.suptitle("Calibration Audit: Why Legacy NOAA BlueTopo Misses West Florida Shelf Blue Holes", fontsize=13, fontweight="bold", color="#0F172A", y=0.98)
    fig.text(0.5, 0.905, "Same vertical scale (-70 m to +15 m) | 1950s interpolated smooth sheets & coastal lidar flatten 30-50 m WFS shafts; modern multibeam (W00424) resolves Marathon Sinkhole to 0.01 m", ha="center", fontsize=9, color="#475569")
    fig.text(0.985, 0.02, "@rpinho_sci", ha="right", va="bottom", fontsize=9.5, fontweight="bold", color="#64748B", alpha=0.85)
    plt.tight_layout(rect=[0, 0.04, 1, 0.88])

    out = os.path.join(FIG_DIR, "wfs_calibration_gap.png")
    plt.savefig(out, dpi=180, facecolor="#FAF9F6")
    plt.close()
    print(f"Saved {out}")


if __name__ == "__main__":
    render_top_targets_2d_3d()
    render_wfs_calibration_gap()
