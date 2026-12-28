#!/usr/bin/env python3
"""
Render publication-grade warm-white Nature-style 4-realm master figure (Wave 2, Post-Audit):
  figures/sinkholes_everywhere_master_v3_pal256.png
All displayed statistics are computed dynamically from results/*_wave2_*.json and NPZ files.
Quantized to lossless 256-color indexed PNG via ffmpeg palettegen/paletteuse (dither=none)
and gated against sips Q85 JPEG size (ratio < 0.50).
"""
import os, json, math, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
import rasterio
from rasterio.windows import Window
from pyproj import Transformer

BASE = "."
RES = os.path.join(BASE, "results")
RAW = os.path.join(BASE, "raw_sources")
FIG = os.path.join(BASE, "figures")
os.makedirs(FIG, exist_ok=True)

land_w2 = json.load(open(os.path.join(RES, "land_realm_wave2_results.json")))
ocean_w2 = json.load(open(os.path.join(RES, "ocean_realm_wave2_results.json")))
air_w2 = json.load(open(os.path.join(RES, "air_realm_wave2_normalized.json")))
space_w2 = json.load(open(os.path.join(RES, "space_realm_wave2_results.json")))

# --- Panel 1 data: Devil's Millhopper 1m LiDAR cutout ---
m_npz = np.load(os.path.join(RES, "millhopper_1m_cutout_v2.npz"))
z_land = m_npz["z"]
mill = land_w2["verified_classic_natural_anchors"][0]
ky_max = max((ld["d4_escape_depth_ft"] for ld in land_w2["all_leads_audited"] if ld["tile"] == "Mammoth_Cave_KY_1m"), default=0.0)
big_dismal = next((a["d4_escape_relief_ft"] for a in land_w2["verified_classic_natural_anchors"] if "Big Dismal" in a["name"]), 0.0)
n_excl = (land_w2["lead_classification_counts"].get("EXCLUDED_STORMWATER_BASIN_OR_POND", 0)
          + land_w2["lead_classification_counts"].get("EXCLUDED_OR_FLAGGED_SUBURBAN_DRA_LIKELY", 0)
          + land_w2["lead_classification_counts"].get("EXCLUDED_OSM_QUARRY_OR_MINE", 0))
n_leads = len(land_w2["all_leads_audited"])
n_land_tiles = len(land_w2["tiles_swept"])

# --- Panel 2 data: Ocean BlueTopo C1 ---
tdir = "../ocean/blue_holes_2026/data/tiles"
ocean_tif = next(os.path.join(tdir, fn) for fn in os.listdir(tdir) if "BF2HB2K7" in fn and fn.endswith(".tiff"))
with rasterio.open(ocean_tif) as src:
    to_utm = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
    cx, cy = to_utm.transform(-80.4198, 24.7739)
    r0, c0 = src.index(cx, cy)
    res_o = abs(src.transform.a)
    hw = int(round(600 / res_o))
    z_ocean = src.read(1, window=Window(c0 - hw, r0 - hw, 2 * hw, 2 * hw)).astype(np.float64)
    if src.nodata is not None:
        z_ocean[z_ocean == src.nodata] = np.nan
    z_ocean[z_ocean < -2000] = np.nan
    ocean_extent = [-600, 600, -600, 600]

c1 = ocean_w2["published_wave1_summary"]["pourtales_C1"]
oc_w2 = ocean_w2["wave2_expansion"]
oc_tot_tiles = oc_w2["total_tiles_combined"]
oc_add_tiles = oc_w2["additional_tiles_swept"]
oc_elig = oc_w2["dedup_eligible_native_ge15m_60_to_1800m"]
oc_rej = oc_w2["rejected_total_among_eligible"]
oc_acc = oc_w2["accepted_rim_safe_modern_ge15m"]
pr_top_ft = oc_w2["rim_safe_survivors"][0]["restricted_single_survey_d4_drop_ft"]

# --- Panel 3 data: PIREP-Volume-Normalized Air 1x1 deg grid ([24,50) x [-126,-66)) ---
air_npz = np.load(os.path.join(RES, "air_conus_normalized_grid_v3.npz"))
g_tot = air_npz["grid_total"]
g_sev = air_npz["grid_sev"]
lat_edges = air_npz["lat_edges"]
lon_edges = air_npz["lon_edges"]

rate_grid = np.full(g_tot.shape, np.nan, dtype=np.float64)
mask_1k = g_tot >= 1000
rate_grid[mask_1k] = 1000.0 * g_sev[mask_1k] / g_tot[mask_1k]
n_elig_cells = int(np.sum(mask_1k))
elig_tot_pireps = int(np.sum(g_tot[mask_1k]))

top_cell = air_w2["top15_cells_by_rate_min1000"][0]
banning_exact = 1000.0 * top_cell["sev_extrm_count"] / top_cell["total_pireps"]
top_artcc = air_w2["artcc_ranked_by_sev_per_1000_pireps"][0]
zdv_artcc = next(a for a in air_w2["artcc_ranked_by_sev_per_1000_pireps"] if a["artcc"] == "ZDV")
us_avg_rate = 1000.0 * air_w2["conus_dedup_sev_extrm"] / air_w2["conus_valid_pireps"]
banning_mult = banning_exact / us_avg_rate
sierra_cell = air_w2["top15_cells_by_rate_min1000"][3]
front_range_cell = air_w2["top15_cells_by_rate_min1000"][9]

# --- Panel 4 data: Space Barnard 68 Gaia DR3 + Multi-Globule & Void Summary ---
b68 = next(g for g in space_w2["dark_nebulae_gaia_dr3"] if g["id"] == "barnard68")
g2 = next(g for g in space_w2["dark_nebulae_gaia_dr3"] if g["id"] == "coalsack_g2")
b335 = next(g for g in space_w2["dark_nebulae_gaia_dr3"] if g["id"] == "barnard335")
sdss_med = space_w2["sdss_dr7_voidfinder_douglass2023"]["interior_diameter_mly_p18_stats"]["median"]
boss_med = space_w2["boss_dr12_zobov_mao2017"]["clean_interior_median_diameter_mly_p18"]
lv_mly = space_w2["local_void_comparison"]["literature_diameter_mly"]

ra0, dec0 = b68["refined_core_center_deg"]
cosd = math.cos(math.radians(dec0))
b68_dx, b68_dy = [], []
with open(os.path.join(RAW, "space/barnard68_gaia_dr3_vizier.tsv")) as f:
    hp = False
    for line in f:
        if line.startswith("#") or not line.strip(): continue
        if line.startswith("---"): hp = True; continue
        if not hp: continue
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 4: continue
        try:
            ra = float(parts[1].strip()); dec = float(parts[2].strip()); _g = float(parts[3].strip())
            b68_dx.append((ra - ra0) * cosd * 60.0)
            b68_dy.append((dec - dec0) * 60.0)
        except ValueError:
            continue
b68_dx = np.array(b68_dx)
b68_dy = np.array(b68_dy)
in_box = (np.abs(b68_dx) <= 7.0) & (np.abs(b68_dy) <= 7.0)
n_plot_stars = int(np.sum(in_box))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
})

fig = plt.figure(figsize=(14.8, 10.4), dpi=180, facecolor="#FAF9F6")
gs = fig.add_gridspec(2, 2, left=0.06, right=0.95, top=0.87, bottom=0.08, wspace=0.22, hspace=0.29)

fig.suptitle("SINKHOLES EVERYWHERE: FOUR-REALM REAL-DATA AUDIT (WAVE 2)",
             fontsize=16.5, fontweight="bold", color="#0F172A", y=0.955)
fig.text(0.5, 0.916,
         f"100% public primary datasets: {n_land_tiles} USGS 1 m LiDAR tiles | {oc_tot_tiles} NOAA BlueTopo tiles | "
         f"{air_w2['total_valid_pireps_global']/1e6:.2f}M FAA PIREPs | {len(space_w2['dark_nebulae_gaia_dr3'])} Gaia DR3 dark clouds + SDSS/BOSS voids",
         ha="center", fontsize=9.8, color="#475569")

# === PANEL 1: LAND ===
ax1 = fig.add_subplot(gs[0, 0])
h_l, w_l = z_land.shape
ext_l = [-w_l/2, w_l/2, -h_l/2, h_l/2]
im1 = ax1.imshow(z_land, extent=ext_l, origin="upper", cmap="terrain", vmin=18, vmax=55)
ax1.contour(np.linspace(ext_l[0], ext_l[1], w_l), np.linspace(ext_l[3], ext_l[2], h_l),
            z_land, levels=np.arange(20, 56, 5), colors="#0F172A", linewidths=0.45, alpha=0.55)
cb1 = fig.colorbar(im1, ax=ax1, fraction=0.042, pad=0.025)
cb1.set_label("Elevation (m NAVD88)", fontsize=8.5, color="#334155")
cb1.ax.tick_params(labelsize=8)
ax1.set_title(f"1. LAND: FL & KY Karst ({n_land_tiles} USGS 3DEP 1 m LiDAR Tiles)", fontsize=11.0, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax1.set_xlabel("East-West Distance from Floor (m)", fontsize=9, color="#334155")
ax1.set_ylabel("North-South Distance from Floor (m)", fontsize=9, color="#334155")
ax1.tick_params(labelsize=8.5)
ax1.text(0.025, 0.03,
         f"Devil's Millhopper: {mill['tile_scale_d4_escape_relief_ft']:.1f} ft D4 ({mill['rim_p50_relief_ft']:.0f}-{mill['rim_p90_relief_ft']:.0f} ft rim)\n"
         f"Big Dismal: {big_dismal:.1f} ft | KY plain: {ky_max:.1f} ft (440 m win)\n"
         f"OSM GIS: {n_excl}/{n_leads} suburban/pond filtered",
         transform=ax1.transAxes, fontsize=7.0, color="#0F172A", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFFFFF", edgecolor="#94A3B8", alpha=0.93))

# === PANEL 2: OCEAN ===
ax2 = fig.add_subplot(gs[0, 1])
im2 = ax2.imshow(z_ocean, extent=ocean_extent, origin="upper", cmap="viridis_r", vmin=-265, vmax=-185)
ho, wo = z_ocean.shape
ax2.contour(np.linspace(-600, 600, wo), np.linspace(600, -600, ho),
            z_ocean, levels=np.arange(-260, -185, 10), colors="#FFFFFF", linewidths=0.45, alpha=0.55)
cb2 = fig.colorbar(im2, ax=ax2, fraction=0.042, pad=0.025)
cb2.set_label("Seafloor Depth (m)", fontsize=8.5, color="#334155")
cb2.ax.tick_params(labelsize=8)
ax2.set_title(f"2. OCEAN: Seafloor Depressions ({oc_tot_tiles} BlueTopo Tiles)", fontsize=10.8, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax2.set_xlabel("East-West Distance (m)", fontsize=9, color="#334155")
ax2.set_ylabel("North-South Distance (m)", fontsize=9, color="#334155")
ax2.tick_params(labelsize=8.5)
ax2.text(0.025, 0.03,
         f"Pourtales C1: {c1['background_relief_ft']:.1f} ft bg ({c1['background_relief_m']:.1f} m) | Floor {c1['floor_depth_m']:.1f} m\n"
         f"Wave 2 (+{oc_add_tiles} tiles): {oc_rej}/{oc_elig} >=280m dedup floors rej\n"
         f"Rim-safe single-survey survivor: {oc_acc} (PR lidar {pr_top_ft:.1f} ft)",
         transform=ax2.transAxes, fontsize=7.0, color="#0F172A", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFFFFF", edgecolor="#94A3B8", alpha=0.93))

# === PANEL 3: AIR (PIREP-VOLUME-NORMALIZED RATE) ===
ax3 = fig.add_subplot(gs[1, 0])
ax3.set_facecolor("#F1F5F9")
cmap_air = matplotlib.colormaps["YlOrRd"].copy()
cmap_air.set_bad(color="#E2E8F0", alpha=0.55)
pcm = ax3.pcolormesh(lon_edges, lat_edges, np.ma.masked_invalid(rate_grid),
                     cmap=cmap_air, norm=Normalize(vmin=0.0, vmax=35.0), shading="flat")
# Annotate three prominent western mountain-corridor cells (ranks 1, 4, and 10 among N>=1,000 cells)
for c, lbl, dx_o, dy_o in [
    (top_cell, f"Banning Pass\n{banning_exact:.1f}/1k", 3.0, -3.5),
    (sierra_cell, f"Sierra Wave\n{sierra_cell['sev_per_1000_pireps']:.1f}/1k", -7.5, 3.0),
    (front_range_cell, f"CO Front Range\n{front_range_cell['sev_per_1000_pireps']:.1f}/1k", 3.5, 2.8),
]:
    ax3.scatter([c["lon_center"]], [c["lat_center"]], s=48, facecolors="none", edgecolors="#0F172A", linewidths=1.4, zorder=5)
    ax3.annotate(lbl, xy=(c["lon_center"], c["lat_center"]),
                 xytext=(c["lon_center"] + dx_o, c["lat_center"] + dy_o),
                 fontsize=7.4, fontweight="bold", color="#0F172A",
                 arrowprops=dict(arrowstyle="->", color="#0F172A", lw=0.9),
                 bbox=dict(boxstyle="round,pad=0.2", facecolor="#FFFFFF", edgecolor="#CBD5E1", alpha=0.90), zorder=6)

cb3 = fig.colorbar(pcm, ax=ax3, fraction=0.042, pad=0.025, extend="max")
cb3.set_label("SEV/EXTRM per 1,000 PIREPs (capped at 35)", fontsize=8.3, color="#334155")
cb3.ax.tick_params(labelsize=8)
ax3.set_xlim(-126, -66)
ax3.set_ylim(24, 50)
ax3.set_title("3. AIR: PIREP-Volume-Normalized Turbulence Rate (2024-2026)", fontsize=11.0, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax3.set_xlabel("Longitude (deg E)", fontsize=9, color="#334155")
ax3.set_ylabel("Latitude (deg N)", fontsize=9, color="#334155")
ax3.tick_params(labelsize=8.5)
ax3.text(0.025, 0.03,
         f"{n_elig_cells} cells >=1k PIREPs (box avg: {us_avg_rate:.2f}/1k; N={air_w2['conus_valid_pireps']:,})\n"
         f"#1 ARTCC: {top_artcc['artcc']} ({top_artcc['sev_per_1000_pireps']:.2f}/1k vs {zdv_artcc['artcc']} {zdv_artcc['sev_per_1000_pireps']:.2f}/1k)\n"
         f"#1 cell: Banning Pass ({banning_exact:.2f}/1k = {banning_mult:.1f}x box avg)",
         transform=ax3.transAxes, fontsize=7.5, color="#0F172A", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.28", facecolor="#FFFFFF", edgecolor="#94A3B8", alpha=0.93))

# === PANEL 4: SPACE ===
ax4 = fig.add_subplot(gs[1, 1])
ax4.set_facecolor("#0B1120")
ax4.scatter(b68_dx[in_box], b68_dy[in_box], s=0.35, c="#E2E8F0", alpha=0.72, linewidths=0, rasterized=True)
circ = plt.Circle((0, 0), 1.0, fill=False, edgecolor="#38BDF8", linewidth=1.3, linestyle="--")
ax4.add_patch(circ)
ax4.set_xlim(7.0, -7.0)
ax4.set_ylim(-7.0, 7.0)
ax4.set_aspect("equal", adjustable="box")
ax4.set_title("4. SPACE: Gaia DR3 Dark Clouds & Cosmic Voids", fontsize=11.0, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax4.set_xlabel("Delta RA cos(Dec) (arcmin, East left)", fontsize=9, color="#334155")
ax4.set_ylabel("Delta Dec (arcmin)", fontsize=9, color="#334155")
ax4.tick_params(labelsize=8.5)
ax4.text(0.025, 0.03,
         f"Barnard 68 ({n_plot_stars:,} in +/-7' box): {b68['refined_core_r1_0_optical_drop_pct']:.2f}% drop (dust)\n"
         f"Coalsack G2: {g2['refined_core_r1_0_optical_drop_pct']:.2f}% | B335: {b335['refined_core_r1_0_optical_drop_pct']:.2f}%\n"
         f"Voids: SDSS {sdss_med:.1f} | Local ~{lv_mly:.0f} | BOSS {boss_med:.1f} Mly",
         transform=ax4.transAxes, fontsize=6.7, color="#F8FAFC", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.28", facecolor="#0F172A", edgecolor="#38BDF8", alpha=0.90))

fig.text(0.985, 0.014, "@rpinho_sci", ha="right", va="bottom",
         fontsize=9.5, fontweight="bold", color="#64748B", alpha=0.85)
fig.text(0.06, 0.014,
         "Sources: USGS 3DEP 1 m LiDAR, OSM Overpass, NOAA OCS BlueTopo, IEM FAA PIREPs (through 2026-12-27 00Z), ESA Gaia DR3, Douglass (2023) SDSS DR7, Mao (2017) BOSS DR12.",
         ha="left", va="bottom", fontsize=7.4, color="#64748B")

raw_png = os.path.join(FIG, "sinkholes_everywhere_master_v3_raw.png")
pal_png = os.path.join(FIG, "sinkholes_everywhere_master_v3_pal256.png")
tmp_jpg = os.path.join(FIG, "_tmp_q85_check.jpg")
tmp_pal = os.path.join(FIG, "_tmp_palette.png")

fig.savefig(raw_png, dpi=180, facecolor=fig.get_facecolor())
plt.close(fig)

subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_png, "-vf", "palettegen=max_colors=256:stats_mode=full", tmp_pal], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_png, "-i", tmp_pal, "-lavfi", "paletteuse=dither=none", pal_png], check=True)
subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", raw_png, "--out", tmp_jpg], check=True, stdout=subprocess.DEVNULL)

raw_sz = os.path.getsize(raw_png)
pal_sz = os.path.getsize(pal_png)
jpg_sz = os.path.getsize(tmp_jpg)
ratio = pal_sz / jpg_sz
os.remove(tmp_jpg)
os.remove(tmp_pal)

meta = {"raw_png_bytes": raw_sz, "pal256_png_bytes": pal_sz, "sips_q85_jpg_bytes": jpg_sz, "pal256_to_jpg_ratio": round(ratio, 3)}
with open(os.path.join(RES, "master_v3_figure_meta.json"), "w") as f:
    json.dump(meta, f, indent=2)

print(f"Rendered {pal_png}")
print(f"  raw={raw_sz:,} B | pal256={pal_sz:,} B | sips_Q85_jpg={jpg_sz:,} B | ratio={ratio:.3f} (< 0.50: {ratio < 0.50})")
if ratio >= 0.50:
    raise RuntimeError(f"pal256 ratio {ratio:.3f} >= 0.50 gate!")
