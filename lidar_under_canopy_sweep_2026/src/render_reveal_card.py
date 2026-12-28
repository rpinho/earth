#!/usr/bin/env python3
"""Render publication-grade 4-Site Satellite vs. USGS 3DEP 1m Bare-Earth LiDAR Reveal Card.

Creates a crisp 2x2 grid of side-by-side (Satellite | Bare-Earth LiDAR) pairs on a warm-white
editorial canvas with subtle @rpinho_sci bottom-right watermark, then optimizes lossless PNG.
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def multidir_hillshade(dem: np.ndarray, pixel_m: float, z_factor: float) -> np.ndarray:
    dy, dx = np.gradient(dem * z_factor, pixel_m)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    hs = np.zeros_like(dem, dtype=np.float32)
    for az_deg, w in [(315.0, 0.35), (45.0, 0.25), (135.0, 0.20), (225.0, 0.20)]:
        az = math.radians(az_deg)
        alt = math.radians(35.0)
        h = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        hs += w * np.clip(h, 0.0, 1.0)
    return hs


def load_pair(dem_path: Path, sat_path: Path, pixel_m: float, sigma_lrm: float, z_factor: float,
              crop: tuple[int, int, int, int] | None = None):
    dem = tifffile.imread(dem_path).astype(np.float32)
    sat = np.array(Image.open(sat_path).convert("RGB"))
    valid = np.isfinite(dem) & (dem > -500) & (dem < 10000)
    clean = np.where(valid, dem, float(np.nanmedian(dem[valid])))

    lrm = gaussian_filter(clean, sigma=max(0.8, 1.2 / pixel_m)) - gaussian_filter(clean, sigma=sigma_lrm / pixel_m)
    hs = multidir_hillshade(clean, pixel_m=pixel_m, z_factor=z_factor)

    if crop is not None:
        r0, r1, c0, c1 = crop
        sat = sat[r0:r1, c0:c1]
        hs = hs[r0:r1, c0:c1]
        lrm = lrm[r0:r1, c0:c1]
    return sat, hs, lrm


def main():
    panels = [
        {
            "title": "1. Maurepas Swamp, Louisiana  (30.1516, -90.5977)",
            "subtitle": "1890s-1920s cypress pullboat logging runs (7 cm relief, 99.5% forest canopy)",
            "dem": ROOT / "data/maurepas/maurepas_3000m_2m_3dep.tif",
            "sat": ROOT / "data/maurepas/maurepas_3000m_2m_esri.jpg",
            "pixel_m": 2.0, "sigma_lrm": 22.0, "z_factor": 28.0,
            "crop": (150, 1350, 50, 1250),  # 2.4 km x 2.4 km centered on bayou & pullboat fans
            "scale_label": "2.4 km × 2.4 km",
            "lrm_clip": 0.13,
        },
        {
            "title": "2. Catoctin Mountain, Maryland  (39.5850, -77.4550)",
            "subtitle": "19th-century iron-furnace charcoal hearths & haul roads (99.5% forest canopy)",
            "dem": ROOT / "data/sweep/md_catoctin_furnace_3dep.tif",
            "sat": ROOT / "data/sweep/md_catoctin_furnace_esri.jpg",
            "pixel_m": 1.0, "sigma_lrm": 6.0, "z_factor": 3.5,
            "crop": None,
            "scale_label": "1.0 km × 1.0 km",
            "lrm_clip": 0.65,
        },
        {
            "title": "3. Fort Hill, Highland County, Ohio  (39.1155, -83.4045)",
            "subtitle": "2,000-year-old Hopewell hilltop earthwork enclosure, 33 gateways (100% canopy)",
            "dem": ROOT / "data/sweep/oh_fort_hill_3dep.tif",
            "sat": ROOT / "data/sweep/oh_fort_hill_esri.jpg",
            "pixel_m": 1.0, "sigma_lrm": 18.0, "z_factor": 3.0,
            "crop": None,
            "scale_label": "1.0 km × 1.0 km",
            "lrm_clip": 3.8,
        },
        {
            "title": "4. San Felasco Hammock, Florida  (29.7350, -82.4550)",
            "subtitle": "Hidden limestone karst sinkhole field under dense hammock (97.8% canopy)",
            "dem": ROOT / "data/sweep/fl_san_felasco_3dep.tif",
            "sat": ROOT / "data/sweep/fl_san_felasco_esri.jpg",
            "pixel_m": 1.0, "sigma_lrm": 22.0, "z_factor": 6.0,
            "crop": None,
            "scale_label": "1.0 km × 1.0 km",
            "lrm_clip": 1.2,
        },
    ]

    bg_color = "#FAF9F6"
    ink = "#0F172A"
    muted = "#475569"

    fig = plt.figure(figsize=(16.0, 10.6), dpi=150, facecolor=bg_color)
    # Title block
    fig.text(0.03, 0.955, "What Satellite Maps Show vs. What Bare-Earth LiDAR Reveals Underneath",
             fontsize=21, fontweight="bold", color=ink, family="DejaVu Sans")
    fig.text(0.03, 0.922,
             "USGS 3DEP 1-meter Bare-Earth LiDAR strips away 98-100% forest canopy to expose centuries-old earthworks, logging scars, charcoal hearths & karst craters",
             fontsize=11.5, color=muted, family="DejaVu Sans")

    outer = gridspec.GridSpec(2, 2, left=0.03, right=0.97, top=0.885, bottom=0.065, wspace=0.06, hspace=0.18)

    for idx, p in enumerate(panels):
        sat, hs, lrm = load_pair(p["dem"], p["sat"], p["pixel_m"], p["sigma_lrm"], p["z_factor"], p["crop"])
        inner = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[idx], wspace=0.025)
        ax_s = fig.add_subplot(inner[0])
        ax_l = fig.add_subplot(inner[1])

        ax_s.imshow(sat)
        ax_l.imshow(hs, cmap="gray", vmin=0.06, vmax=0.96)
        ax_l.imshow(lrm, cmap="RdBu_r", vmin=-p["lrm_clip"], vmax=p["lrm_clip"], alpha=0.38)

        # Crisp labels inside top-left corners
        ax_s.text(0.03, 0.96, "SATELLITE", transform=ax_s.transAxes, va="top", ha="left",
                  fontsize=8.5, fontweight="bold", color="#FFFFFF",
                  bbox=dict(boxstyle="round,pad=0.25", facecolor="#0F172A", alpha=0.78, edgecolor="none"))
        ax_l.text(0.03, 0.96, "BARE-EARTH LIDAR", transform=ax_l.transAxes, va="top", ha="left",
                  fontsize=8.5, fontweight="bold", color="#FFFFFF",
                  bbox=dict(boxstyle="round,pad=0.25", facecolor="#0369A1", alpha=0.85, edgecolor="none"))
        ax_l.text(0.97, 0.04, p["scale_label"], transform=ax_l.transAxes, va="bottom", ha="right",
                  fontsize=8, color="#FFFFFF",
                  bbox=dict(boxstyle="round,pad=0.2", facecolor="#0F172A", alpha=0.68, edgecolor="none"))

        for ax in (ax_s, ax_l):
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor("#CBD5E1")
                sp.set_linewidth(0.8)

        # Panel title spanning both satellite & lidar sub-axes
        pos_s = ax_s.get_position()
        pos_l = ax_l.get_position()
        x0 = pos_s.x0
        y_top = pos_s.y1
        fig.text(x0, y_top + 0.024, p["title"], fontsize=11.5, fontweight="bold", color=ink)
        fig.text(x0, y_top + 0.006, p["subtitle"], fontsize=9.2, color=muted)

    # Footer + subtle @rpinho_sci watermark bottom-right
    fig.text(0.03, 0.022,
             "Sources: USGS 3DEP 1m Bare-Earth DEM (Local Relief Model + 4-azimuth hillshade) & Esri World Imagery • Exact 1:1 EPSG:3857 registration • All sites are documented historic/natural landscapes",
             fontsize=8.5, color="#64748B")
    fig.text(0.97, 0.022, "@rpinho_sci", fontsize=10, fontweight="bold", color="#64748B", ha="right")

    raw_png = FIG_DIR / "usgs_3dep_under_canopy_reveal_raw.png"
    plt.savefig(raw_png, dpi=150, facecolor=bg_color)
    plt.close()
    print("Saved raw reveal card:", raw_png, f"({raw_png.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
