import os, json, math
import numpy as np

OUT = "./raw_sources/space"
RES = "./results"
os.makedirs(RES, exist_ok=True)

MPC_TO_MLY = 3.261563777
H_PLANCK18 = 0.6736
H_STD70 = 0.7000
HMPC_TO_MLY_P18 = MPC_TO_MLY / H_PLANCK18   # 4.8419890 Mly per h^-1 Mpc
HMPC_TO_MLY_70 = MPC_TO_MLY / H_STD70       # 4.6593768 Mly per h^-1 Mpc

# --- 1. Barnard 68 (ESA Gaia DR3 via VizieR I/355/gaiadr3) ---
ra0, dec0 = 260.6592, -23.8261
cosd = math.cos(math.radians(dec0))

total_sources = 0
ras, decs, gmags = [], [], []
with open(os.path.join(OUT, "barnard68_gaia_dr3_vizier.tsv")) as f:
    hp = False
    for line in f:
        if line.startswith("#") or not line.strip(): continue
        if line.startswith("---"): hp = True; continue
        if not hp: continue
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 4: continue
        total_sources += 1
        try:
            ra = float(parts[1].strip()); dec = float(parts[2].strip()); g = float(parts[3].strip())
            ras.append(ra); decs.append(dec); gmags.append(g)
        except ValueError:
            continue

ras = np.array(ras); decs = np.array(decs); gmags = np.array(gmags)
dx = (ras - ra0) * cosd * 60.0
dy = (decs - dec0) * 60.0

# Fixed nominal center check
rad_fixed = np.hypot(dx, dy)
fixed_core_stars = int(np.sum(rad_fixed < 1.0))
fixed_ctrl_stars = int(np.sum((rad_fixed >= 5.0) & (rad_fixed < 8.0)))
fixed_drop_pct = (1.0 - (fixed_core_stars / math.pi) / (fixed_ctrl_stars / (39.0 * math.pi))) * 100.0

# Refined minimum-count center on 0.1' grid in +/-2' square
grid = np.linspace(-2.0, 2.0, 41)
best_cnt = 1e9; cx = 0.0; cy = 0.0
for gx in grid:
    for gy in grid:
        c = int(np.sum((dx - gx)**2 + (dy - gy)**2 <= 1.25**2))
        if c < best_cnt:
            best_cnt = c; cx = float(gx); cy = float(gy)

dx_c = dx - cx; dy_c = dy - cy
rad_c = np.hypot(dx_c, dy_c)
core10 = int(np.sum(rad_c < 1.0))
core125 = int(np.sum(rad_c < 1.25))
ctrl = int(np.sum((rad_c >= 5.0) & (rad_c < 8.0)))
core10_dens = core10 / math.pi
core125_dens = core125 / (math.pi * 1.25**2)
ctrl_dens = ctrl / (39.0 * math.pi)
drop10 = (1.0 - core10_dens / ctrl_dens) * 100.0
drop125 = (1.0 - core125_dens / ctrl_dens) * 100.0

bins = np.arange(0.0, 8.5, 0.5)
radial_profile = []
for i in range(len(bins) - 1):
    r_in, r_out = float(bins[i]), float(bins[i+1])
    area = math.pi * (r_out**2 - r_in**2)
    cnt = int(np.sum((rad_c >= r_in) & (rad_c < r_out)))
    radial_profile.append({
        "r_in_arcmin": r_in, "r_out_arcmin": r_out, "r_mid_arcmin": 0.5*(r_in+r_out),
        "stars": cnt, "density_per_sq_arcmin": round(cnt / area, 3)
    })

half_r = next((row["r_mid_arcmin"] for row in radial_profile if row["density_per_sq_arcmin"] >= 0.5 * ctrl_dens), None)
def arcmin_to_ly(arcmin, dist_pc):
    return dist_pc * MPC_TO_MLY * math.radians(arcmin / 60.0)

b68 = {
    "catalog": "ESA Gaia DR3 (VizieR I/355/gaiadr3, 9 arcmin cone)",
    "total_unique_sources_in_cone": total_sources,
    "sources_with_g_photometry": int(len(ras)),
    "sources_without_g_excluded": total_sources - int(len(ras)),
    "sources_with_g_in_plot_box_pm7arcmin": int(np.sum((np.abs(dx_c) <= 7.0) & (np.abs(dy_c) <= 7.0))),
    "nominal_center_deg": [ra0, dec0],
    "refined_core_center_deg": [round(ra0 + cx / (60.0 * cosd), 5), round(dec0 + cy / 60.0, 5)],
    "refined_core_r1_0_stars": core10,
    "refined_core_r1_0_density_per_sq_arcmin": round(core10_dens, 3),
    "refined_core_r1_0_optical_drop_pct": round(drop10, 2),
    "refined_core_r1_25_stars": core125,
    "refined_core_r1_25_optical_drop_pct": round(drop125, 2),
    "fixed_nominal_center_r1_0_stars": fixed_core_stars,
    "fixed_nominal_center_r1_0_optical_drop_pct": round(fixed_drop_pct, 2),
    "control_annulus_5_to_8_arcmin_stars": ctrl,
    "control_annulus_density_per_sq_arcmin": round(ctrl_dens, 3),
    "binned_half_density_diameter_arcmin": round(2.0 * half_r, 2) if half_r else None,
    "assumed_distance_diameter_ly_at_125pc": round(arcmin_to_ly(2.0 * half_r, 125.0), 3) if half_r else None,
    "assumed_distance_diameter_ly_at_144pc": round(arcmin_to_ly(2.0 * half_r, 144.0), 3) if half_r else None,
    "physical_interpretation_note": "Measures projected optical star-count contrast caused by dense molecular-cloud dust extinction blocking background Milky Way stars, not an absence of matter.",
    "radial_profile": radial_profile
}

# --- 2. Douglass et al. (2023) SDSS DR7 VoidFinder (VizieR J/ApJS/265/7 table1, Planck2018) ---
t1_rows = []
cur_table = None; cols = None; in_data = False
with open(os.path.join(OUT, "douglass2023_sdss_dr7_voids.tsv")) as f:
    for line in f:
        if line.startswith("#Name: J/ApJS/265/7/"):
            cur_table = line.strip().split("/")[-1]
            cols = None; in_data = False
            continue
        if line.startswith("#") or not line.strip(): continue
        if cols is None: cols = [c.strip() for c in line.rstrip("\n").split("\t")]; continue
        if line.startswith("---"): in_data = True; continue
        if not in_data or cur_table != "table1": continue
        parts = [p.strip() for p in line.rstrip("\n").split("\t")]
        if len(parts) >= 11 and parts[0] == "Planck2018":
            t1_rows.append({
                "void_id": int(parts[5]), "edge": int(parts[6]),
                "ra": float(parts[8]), "dec": float(parts[9]),
                "rad_hmpc": float(parts[4]), "reff_hmpc": float(parts[10])
            })

int_rows = [r for r in t1_rows if r["edge"] == 0]
int_reff = np.array([r["reff_hmpc"] for r in int_rows])
top5_d = sorted(int_rows, key=lambda x: x["reff_hmpc"], reverse=True)[:5]

douglass = {
    "catalog": "Douglass et al. (2023, ApJS 265, 7) SDSS DR7 VAST VoidFinder (VizieR J/ApJS/265/7 table1, Planck2018)",
    "native_length_unit": "h^-1 Mpc (comoving)",
    "display_cosmology": "Planck 2018 (h = 0.6736; 1 h^-1 Mpc = 4.8420 Mly)",
    "total_voids": len(t1_rows),
    "interior_voids_edge0": len(int_rows),
    "min_interior_reff_hmpc": round(float(np.min(int_reff)), 2),
    "min_interior_diameter_mly_p18": round(float(2.0 * np.min(int_reff) * HMPC_TO_MLY_P18), 1),
    "median_interior_reff_hmpc": round(float(np.median(int_reff)), 2),
    "median_interior_diameter_mly_p18": round(float(2.0 * np.median(int_reff) * HMPC_TO_MLY_P18), 1),
    "max_interior_reff_hmpc": round(float(np.max(int_reff)), 2),
    "max_interior_diameter_mly_p18": round(float(2.0 * np.max(int_reff) * HMPC_TO_MLY_P18), 1),
    "pct_interior_diameter_ge_100mly": round(100.0 * float(np.mean(2.0 * int_reff * HMPC_TO_MLY_P18 >= 100.0)), 1),
    "top5_largest_interior": [
        {**v, "diameter_mly_p18": round(2.0 * v["reff_hmpc"] * HMPC_TO_MLY_P18, 1)} for v in top5_d
    ]
}

# --- 3. Mao et al. (2017) BOSS DR12 ZOBOV Voids (VizieR J/ApJ/835/161, native h^-1 Mpc!) ---
mao_voids = []
with open(os.path.join(OUT, "mao2017_boss_dr12_voids.tsv")) as f:
    in_data = False
    for line in f:
        if line.startswith("#") or not line.strip(): continue
        if line.startswith("---"): in_data = True; continue
        if not in_data: continue
        parts = [p.strip() for p in line.rstrip("\n").split("\t")]
        if len(parts) < 13: continue
        try:
            mao_voids.append({
                "sample": parts[0], "id": int(parts[1]),
                "ra": float(parts[2]), "dec": float(parts[3]), "z": float(parts[4]),
                "ngal": int(parts[5]), "vol_hmpc3": float(parts[6]),
                "reff_hmpc": float(parts[7]), "nmin_h3mpc_3": float(parts[8]),
                "delmin": float(parts[9]), "dbound_hmpc": float(parts[12])
            })
        except ValueError:
            continue

reffs_m = np.array([v["reff_hmpc"] for v in mao_voids])
delmins = np.array([v["delmin"] for v in mao_voids])
interior_diag = [v for v in mao_voids if v["reff_hmpc"] <= v["dbound_hmpc"]]
int_m_reffs = np.array([v["reff_hmpc"] for v in interior_diag])

mao = {
    "catalog": "Mao et al. (2017, ApJ 835, 161) BOSS DR12 ZOBOV Cosmic Voids (VizieR J/ApJ/835/161)",
    "native_length_unit": "h^-1 Mpc (verified from VizieR #Column metadata: Mpc/h)",
    "total_voids": len(mao_voids),
    "voids_with_delmin_le_minus_0_80": int(np.sum(delmins <= -0.80)),
    "pct_voids_delmin_le_minus_0_80": round(100.0 * float(np.mean(delmins <= -0.80)), 1),
    "median_reff_hmpc": round(float(np.median(reffs_m)), 2),
    "median_diameter_mly_at_h0_6736": round(float(2.0 * np.median(reffs_m) * HMPC_TO_MLY_P18), 1),
    "median_diameter_mly_at_h0_70": round(float(2.0 * np.median(reffs_m) * HMPC_TO_MLY_70), 1),
    "median_delmin": round(float(np.median(delmins)), 3),
    "min_delmin": round(float(np.min(delmins)), 3),
    "boundary_diagnostic_reff_le_dbound_count": len(interior_diag),
    "boundary_diagnostic_reff_gt_dbound_count": len(mao_voids) - len(interior_diag),
    "boundary_diagnostic_median_reff_hmpc": round(float(np.median(int_m_reffs)), 2),
    "boundary_diagnostic_max_reff_hmpc": round(float(np.max(int_m_reffs)), 2),
    "boundary_diagnostic_max_diameter_mly_at_h0_6736": round(float(2.0 * np.max(int_m_reffs) * HMPC_TO_MLY_P18), 1),
    "tail_caveat": "122 of 1,228 ZOBOV watershed voids have formal spherical Reff > Dbound (including extreme tail entry LOWZ North ID 13788 with Reff=452.73 h^-1 Mpc, Dbound=7.26 h^-1 Mpc, NGal=109,066). Because watershed zone trees are absent from the TSV, extreme-tail equivalent diameters must not be interpreted as single physically empty spheres; delta_min is local minimum tracer density contrast, not empty volume fraction.",
    "top5_deepest_delmin": [
        {
            "sample": v["sample"], "id": v["id"], "z": v["z"],
            "reff_hmpc": v["reff_hmpc"],
            "diameter_mly_at_h0_6736": round(2.0 * v["reff_hmpc"] * HMPC_TO_MLY_P18, 1),
            "delmin": v["delmin"],
            "min_density_deficit_pct": round(-100.0 * v["delmin"], 1),
            "reff_le_dbound": v["reff_hmpc"] <= v["dbound_hmpc"]
        }
        for v in sorted(mao_voids, key=lambda x: x["delmin"])[:5]
    ]
}

with open(os.path.join(RES, "space_realm_results.json"), "w") as f:
    json.dump({"barnard68": b68, "sdss_dr7_voidfinder_douglass2023": douglass, "boss_dr12_zobov_mao2017": mao}, f, indent=2)

print("=== SPACE REALM v2 (ALL 3 CATALOGS, CORRECTED h^-1 Mpc UNITS) ===")
print(f"Barnard 68: {b68['refined_core_r1_0_optical_drop_pct']}% drop (refined), {b68['fixed_nominal_center_r1_0_optical_drop_pct']}% (fixed), {b68['sources_with_g_photometry']}/{b68['total_unique_sources_in_cone']} stars")
print(f"Douglass 2023 VoidFinder (Planck2018): {douglass['interior_voids_edge0']} interior, {douglass['min_interior_diameter_mly_p18']}-{douglass['max_interior_diameter_mly_p18']} Mly (median {douglass['median_interior_diameter_mly_p18']} Mly)")
print(f"Mao 2017 BOSS DR12 ZOBOV: {mao['total_voids']} voids, median {mao['median_reff_hmpc']} h^-1 Mpc = {mao['median_diameter_mly_at_h0_6736']} Mly (h=0.6736), {mao['pct_voids_delmin_le_minus_0_80']}% with delmin<=-0.80")
