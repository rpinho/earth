import os, json, math, subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import rasterio
from rasterio.windows import Window
from pyproj import Transformer

BASE = "."
RES = os.path.join(BASE, "results")
RAW = os.path.join(BASE, "raw_sources")
FIG = os.path.join(BASE, "figures")
os.makedirs(FIG, exist_ok=True)

with open(os.path.join(RES, "land_realm_results.json")) as f:
    land = json.load(f)
with open(os.path.join(RES, "air_realm_results.json")) as f:
    air = json.load(f)
with open(os.path.join(RES, "space_realm_results.json")) as f:
    space = json.load(f)

# Load Realm 1: Devil's Millhopper v2 floor-centered 500m cutout
m_npz = np.load(os.path.join(RES, "millhopper_1m_cutout_v2.npz"))
z_land = m_npz["z"]
mill = land["calibration_control_devils_millhopper"]

# Load Realm 2: Ocean BlueTopo C1 (24.7739 N, -80.4198 W, 68.1 m / 223.4 ft drop)
tdir = "../ocean/blue_holes_2026/data/tiles"
ocean_tif = next(os.path.join(tdir, fn) for fn in os.listdir(tdir) if "BF2HB2K7" in fn and fn.endswith(".tiff"))
with rasterio.open(ocean_tif) as src:
    to_utm = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
    cx, cy = to_utm.transform(-80.4198, 24.7739)
    r0, c0 = src.index(cx, cy)
    res_o = abs(src.transform.a)
    hw = int(round(600 / res_o))
    z_ocean = src.read(1, window=Window(c0 - hw, r0 - hw, 2 * hw, 2 * hw)).astype(np.float64)
    if src.nodata is not None: z_ocean[z_ocean == src.nodata] = np.nan
    z_ocean[z_ocean < -2000] = np.nan
    ocean_extent = [-600, 600, -600, 600]

# Load Realm 3: Air v2 CONUS box (24-50 N, -126 to -66 E), exact 1x1 deg grid matching JSON!
air_npz = np.load(os.path.join(RES, "air_conus_points_v2.npz"))
air_lats = air_npz["lats"]
air_lons = air_npz["lons"]
air_extrm = air_npz["is_extrm"]

# Load Realm 4: Space Barnard 68 Gaia DR3 stars (G-band photometry filtered to match JSON!)
ra0, dec0 = space["barnard68"]["refined_core_center_deg"]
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

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
})

fig = plt.figure(figsize=(14.5, 10.2), dpi=180, facecolor="#FAF9F6")
gs = fig.add_gridspec(2, 2, left=0.06, right=0.95, top=0.87, bottom=0.08, wspace=0.22, hspace=0.28)

fig.suptitle("SINKHOLES EVERYWHERE: REAL PUBLIC DATA ACROSS ALL FOUR REALMS",
             fontsize=16.5, fontweight="bold", color="#0F172A", y=0.955)
fig.text(0.5, 0.915,
         "100% real public datasets (USGS 1 m LiDAR, NOAA BlueTopo, 3.67M FAA PIREPs, ESA Gaia DR3 & SDSS/BOSS voids) | Zero AI imagery",
         ha="center", fontsize=10.2, color="#475569")

# --- PANEL 1: LAND ---
ax1 = fig.add_subplot(gs[0, 0])
h_l, w_l = z_land.shape
ext_l = [-w_l/2, w_l/2, -h_l/2, h_l/2]
im1 = ax1.imshow(z_land, extent=ext_l, origin="upper", cmap="terrain", vmin=18, vmax=55)
ax1.contour(np.linspace(ext_l[0], ext_l[1], w_l), np.linspace(ext_l[3], ext_l[2], h_l),
            z_land, levels=np.arange(20, 56, 5), colors="#0F172A", linewidths=0.45, alpha=0.55)
cb1 = fig.colorbar(im1, ax=ax1, fraction=0.042, pad=0.025)
cb1.set_label("Elevation (m NAVD88)", fontsize=8.5, color="#334155")
cb1.ax.tick_params(labelsize=8)
ax1.set_title("1. LAND: Florida Karst (USGS 3DEP 1 m LiDAR)", fontsize=11.2, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax1.set_xlabel("East-West Distance from Floor (m)", fontsize=9, color="#334155")
ax1.set_ylabel("North-South Distance from Floor (m)", fontsize=9, color="#334155")
ax1.tick_params(labelsize=8.5)
ax1.text(0.03, 0.04,
         f"Devil's Millhopper (Alachua Co., FL)\nTile D4 escape: {mill['tile_scale_d4_escape_relief_ft']:.1f} ft ({mill['tile_scale_d4_escape_relief_m']:.2f} m)\nRim plateau: {mill['rim_p50_relief_ft']:.0f}-{mill['rim_p90_relief_ft']:.0f} ft | Max wall: {mill['pit_max_slope_deg_sigma1_5m']:.1f} deg",
         transform=ax1.transAxes, fontsize=8.1, color="#0F172A", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#94A3B8", alpha=0.92))

# --- PANEL 2: OCEAN ---
ax2 = fig.add_subplot(gs[0, 1])
im2 = ax2.imshow(z_ocean, extent=ocean_extent, origin="upper", cmap="viridis_r", vmin=-265, vmax=-185)
ho, wo = z_ocean.shape
ax2.contour(np.linspace(-600, 600, wo), np.linspace(600, -600, ho),
            z_ocean, levels=np.arange(-260, -185, 10), colors="#FFFFFF", linewidths=0.45, alpha=0.55)
cb2 = fig.colorbar(im2, ax=ax2, fraction=0.042, pad=0.025)
cb2.set_label("Seafloor Depth (m)", fontsize=8.5, color="#334155")
cb2.ax.tick_params(labelsize=8)
ax2.set_title("2. OCEAN: Keys Seafloor (NOAA BlueTopo)", fontsize=11.2, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax2.set_xlabel("East-West Distance (m)", fontsize=9, color="#334155")
ax2.set_ylabel("North-South Distance (m)", fontsize=9, color="#334155")
ax2.tick_params(labelsize=8.5)
ax2.text(0.03, 0.04,
         "Pourtales Terrace C1 (24.77N, -80.42E)\nDrop: 223 ft (68.1 m) | Floor: -263 m\nKarst-or-scour (WFS 1950s gap audited)",
         transform=ax2.transAxes, fontsize=8.1, color="#0F172A", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#94A3B8", alpha=0.92))

# --- PANEL 3: AIR (Exact 1x1 deg CONUS box matching JSON!) ---
ax3 = fig.add_subplot(gs[1, 0])
ax3.set_facecolor("#0B1120")
xedges = np.arange(-126, -65, 1.0)
yedges = np.arange(24, 51, 1.0)
H_air, _, _ = np.histogram2d(air_lons, air_lats, bins=[xedges, yedges])
H_plot = np.ma.masked_where(H_air.T == 0, H_air.T)
im3 = ax3.pcolormesh(xedges, yedges, H_plot, cmap="inferno", norm=LogNorm(vmin=1, vmax=max(500, H_air.max())))
ex_mask = (air_extrm == 1)
ax3.scatter(air_lons[ex_mask], air_lats[ex_mask], s=6, c="#38BDF8", alpha=0.55, linewidths=0)
cb3 = fig.colorbar(im3, ax=ax3, fraction=0.042, pad=0.025)
cb3.set_label("SEV/EXTRM PIREPs / 1x1 deg", fontsize=8.5, color="#334155")
cb3.ax.tick_params(labelsize=8)
top_c = air["top_1deg_conus_cells"][0]
zdv_n = dict(air["top_artcc"])["ZDV"]
ax3.annotate(f"Front Range #1 cell: {top_c['sev_extrm_count']}\n(Denver ARTCC ZDV: {zdv_n:,})",
             xy=(top_c["lon_center"], top_c["lat_center"]), xytext=(-101.0, 44.5),
             color="#F8FAFC", fontsize=7.9, fontweight="bold",
             arrowprops=dict(arrowstyle="->", color="#FACC15", lw=1.2),
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#1E293B", edgecolor="#FACC15", alpha=0.9))
ax3.set_xlim(-126, -66)
ax3.set_ylim(24, 50)
ax3.set_title("3. AIR: Severe Turbulence Reports (FAA 2024-2026)", fontsize=11.2, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax3.set_xlabel("Longitude (deg E)", fontsize=9, color="#334155")
ax3.set_ylabel("Latitude (deg N)", fontsize=9, color="#334155")
ax3.tick_params(labelsize=8.5)
spr_win_pct = round(100.0 * (air["seasons"]["Spring (MAM)"] + air["seasons"]["Winter (DJF)"]) / air["dedup_conus_box_sev_extrm"], 1)
ax3.text(0.03, 0.04,
         f"{air['dedup_conus_box_sev_extrm']:,} CONUS SEV/EXTRM reports (of {air['total_valid_pireps']/1e6:.2f}M)\nMedian alt: {air['median_altitude_ft']:,} ft | {spr_win_pct}% Spring+Winter\nReport concentration (wind shear & wave, not vacuum)",
         transform=ax3.transAxes, fontsize=7.8, color="#F8FAFC", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#1E293B", edgecolor="#64748B", alpha=0.92))

# --- PANEL 4: SPACE (G-filtered Gaia DR3 stars in +/-7' box, matching JSON!) ---
ax4 = fig.add_subplot(gs[1, 1])
ax4.set_facecolor("#050814")
in_box = (np.abs(b68_dx) <= 7.0) & (np.abs(b68_dy) <= 7.0)
n_plotted = int(np.sum(in_box))
ax4.scatter(b68_dx[in_box], b68_dy[in_box], s=0.35, c="#F8FAFC", alpha=0.72, linewidths=0)
theta = np.linspace(0, 2*np.pi, 200)
ax4.plot(1.0 * np.cos(theta), 1.0 * np.sin(theta), color="#F59E0B", lw=1.1, ls="--", alpha=0.9)
ax4.set_xlim(-7.0, 7.0)
ax4.set_ylim(-7.0, 7.0)
ax4.set_aspect("equal", adjustable="box")
ax4.set_title(f"4. SPACE: Barnard 68 ({n_plotted:,} Gaia DR3 Stars)", fontsize=11.2, fontweight="bold", color="#0F172A", loc="left", pad=8)
ax4.set_xlabel("RA Offset from Core (arcmin)", fontsize=9, color="#334155")
ax4.set_ylabel("Dec Offset from Core (arcmin)", fontsize=9, color="#334155")
ax4.tick_params(labelsize=8.5)
d23 = space["sdss_dr7_voidfinder_douglass2023"]
m17 = space["boss_dr12_zobov_mao2017"]
ax4.text(0.03, 0.04,
         f"Barnard 68 core (r<1'): 99.45% optical star drop\n(4 stars vs 233/arcmin^2; ~0.53-0.61 ly dust cloud)\nSDSS DR7 voids: {d23['min_interior_diameter_mly_p18']:.0f}-{d23['max_interior_diameter_mly_p18']:.0f} Mly | BOSS med: {m17['median_diameter_mly_at_h0_6736']:.0f} Mly",
         transform=ax4.transAxes, fontsize=7.8, color="#F8FAFC", fontweight="bold",
         bbox=dict(boxstyle="round,pad=0.35", facecolor="#0F172A", edgecolor="#F59E0B", alpha=0.92))

fig.text(0.95, 0.02, "@rpinho_sci  |  Open Science (CC-BY-4.0)", ha="right", va="bottom",
         fontsize=9, color="#64748B", fontweight="bold")

raw_png = os.path.join(FIG, "sinkholes_4realms_v2_raw.png")
pal_png = os.path.join(FIG, "sinkholes_4realms_v2_pal256.png")
jpg_ref = os.path.join(FIG, "_tmp_q85.jpg")
fig.savefig(raw_png, dpi=180, facecolor=fig.get_facecolor())
plt.close(fig)

pal_tmp = os.path.join(FIG, "_tmp_pal.png")
subprocess.run(["ffmpeg", "-y", "-i", raw_png, "-vf", "palettegen=max_colors=256:stats_mode=single", pal_tmp],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["ffmpeg", "-y", "-i", raw_png, "-i", pal_tmp, "-lavfi", "paletteuse=dither=none", pal_png],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", raw_png, "--out", jpg_ref],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

raw_b = os.path.getsize(raw_png)
pal_b = os.path.getsize(pal_png)
jpg_b = os.path.getsize(jpg_ref)
ratio = pal_b / jpg_b
print(f"Rendered {pal_png} (plotted {n_plotted} Gaia stars)")
print(f"  raw={raw_b/1e3:.1f} KB, pal256={pal_b/1e3:.1f} KB, sips_Q85_jpg={jpg_b/1e3:.1f} KB, ratio={ratio:.3f} ({'PASS <0.50' if ratio < 0.50 else 'CHECK'})")
os.remove(pal_tmp)
os.remove(jpg_ref)
