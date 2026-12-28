import os, json, math, requests
import numpy as np

OUT = "./raw_sources/space"
RES = "./results"
os.makedirs(OUT, exist_ok=True)
os.makedirs(RES, exist_ok=True)

MPC_TO_MLY = 3.261563777
H_PLANCK18 = 0.6736
H_STD70 = 0.7000
HMPC_TO_MLY_P18 = MPC_TO_MLY / H_PLANCK18   # 4.8419890 Mly per h^-1 Mpc
HMPC_TO_MLY_70 = MPC_TO_MLY / H_STD70       # 4.6593768 Mly per h^-1 Mpc

GLOBULES = [
    {
        "id": "barnard68",
        "name": "Barnard 68 (Ophiuchus Bok globule)",
        "tsv": "barnard68_gaia_dr3_vizier.tsv",
        "ra": 260.6592, "dec": -23.8261, "cone_arcmin": 9.0,
        "core_search_deg": 2.0, "ctrl_in": 5.0, "ctrl_out": 8.0,
        "dist_pc_low": 125.0, "dist_pc_high": 144.0,
        "dist_ref": "Alves et al. 2001 (125 pc); Zucker et al. 2020 (144 pc)"
    },
    {
        "id": "barnard72",
        "name": "Barnard 72 (Snake Nebula, Ophiuchus)",
        "tsv": "barnard72_14arcmin_gaia_dr3_vizier.tsv",
        "ra": 260.8833, "dec": -23.6333, "cone_arcmin": 14.0,
        "core_search_deg": 3.0, "ctrl_in": 6.0, "ctrl_out": 9.0,
        "dist_pc_low": 125.0, "dist_pc_high": 144.0,
        "dist_ref": "Pipe Nebula complex: Alves & Franco 2007 (~130 pc); Zucker et al. 2020 (~144 pc)"
    },
    {
        "id": "barnard335",
        "name": "Barnard 335 (Aquila isolated Bok globule)",
        "tsv": "barnard335_gaia_dr3_vizier.tsv",
        "ra": 294.2533, "dec": 7.5694, "cone_arcmin": 9.0,
        "core_search_deg": 2.0, "ctrl_in": 5.0, "ctrl_out": 8.0,
        "dist_pc_low": 100.0, "dist_pc_high": 165.0,
        "dist_ref": "Olofsson & Olofsson 2009 (~100 pc); Watson 2020 (164.5 pc)"
    },
    {
        "id": "coalsack_g2",
        "name": "Coalsack Globule 2 (Tapia's Globule 2, Crux)",
        "tsv": "coalsack_g2_16arcmin_gaia_dr3_vizier.tsv",
        "ra": 187.9083, "dec": -63.7333, "cone_arcmin": 16.0,
        "core_search_deg": 3.0, "ctrl_in": 7.0, "ctrl_out": 11.0,
        "dist_pc_low": 150.0, "dist_pc_high": 188.0,
        "dist_ref": "Franco 1989 (~150-180 pc); Zucker et al. 2020 (188 pc)"
    }
]

def fetch_gaia_cone(g):
    dst = os.path.join(OUT, g["tsv"])
    if os.path.exists(dst) and os.path.getsize(dst) > 50_000:
        return dst
    url = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
    params = {
        "-source": "I/355/gaiadr3",
        "-c": f"{g['ra']} {g['dec']}",
        "-c.rm": str(g["cone_arcmin"]),
        "-out": "Source,RA_ICRS,DE_ICRS,Gmag",
        "-out.max": "unlimited"
    }
    print(f"Fetching Gaia DR3 for {g['id']} ({g['cone_arcmin']}' cone)...", flush=True)
    r = requests.get(url, params=params, timeout=180)
    r.raise_for_status()
    with open(dst, "w") as f:
        f.write(r.text)
    print(f"  Saved {dst} ({os.path.getsize(dst)/1e6:.2f} MB)", flush=True)
    return dst

def analyze_globule(g):
    path = fetch_gaia_cone(g)
    ra0, dec0 = g["ra"], g["dec"]
    cosd = math.cos(math.radians(dec0))
    total_sources = 0
    ras, decs, gmags = [], [], []
    with open(path) as f:
        hp = False
        for line in f:
            if line.startswith("#") or not line.strip(): continue
            if line.startswith("---"): hp = True; continue
            if not hp: continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 4: continue
            total_sources += 1
            try:
                ra = float(parts[1].strip()); dec = float(parts[2].strip()); gm = float(parts[3].strip())
                ras.append(ra); decs.append(dec); gmags.append(gm)
            except ValueError:
                continue

    ras = np.array(ras); decs = np.array(decs); gmags = np.array(gmags)
    dx = (ras - ra0) * cosd * 60.0
    dy = (decs - dec0) * 60.0

    c_in, c_out = g["ctrl_in"], g["ctrl_out"]
    ctrl_area = math.pi * (c_out**2 - c_in**2)

    rad_fixed = np.hypot(dx, dy)
    fixed_core = int(np.sum(rad_fixed < 1.0))
    fixed_ctrl = int(np.sum((rad_fixed >= c_in) & (rad_fixed < c_out)))
    fixed_drop = (1.0 - (fixed_core / math.pi) / (fixed_ctrl / ctrl_area)) * 100.0 if fixed_ctrl > 0 else 0.0

    # Refined minimum-count center on 0.1' grid
    s_lim = g["core_search_deg"]
    n_grid = int(round(2 * s_lim / 0.1)) + 1
    grid = np.linspace(-s_lim, s_lim, n_grid)
    best_cnt = 1e9; cx = 0.0; cy = 0.0
    for gx in grid:
        for gy in grid:
            c = int(np.sum((dx - gx)**2 + (dy - gy)**2 <= 1.25**2))
            if c < best_cnt:
                best_cnt = c; cx = float(gx); cy = float(gy)

    # Verify 100% geometric containment of refined control annulus inside downloaded cone
    shift_arcmin = math.hypot(cx, cy)
    if shift_arcmin + c_out > g["cone_arcmin"] + 1e-6:
        raise RuntimeError(f"{g['id']} control annulus clips cone! shift={shift_arcmin:.2f}' + c_out={c_out}' > cone={g['cone_arcmin']}'")

    dx_c = dx - cx; dy_c = dy - cy
    rad_c = np.hypot(dx_c, dy_c)
    core10 = int(np.sum(rad_c < 1.0))
    core125 = int(np.sum(rad_c < 1.25))
    ctrl = int(np.sum((rad_c >= c_in) & (rad_c < c_out)))
    core10_dens = core10 / math.pi
    core125_dens = core125 / (math.pi * 1.25**2)
    ctrl_dens = ctrl / ctrl_area
    drop10 = (1.0 - core10_dens / ctrl_dens) * 100.0 if ctrl_dens > 0 else 0.0
    drop125 = (1.0 - core125_dens / ctrl_dens) * 100.0 if ctrl_dens > 0 else 0.0

    bins = np.arange(0.0, c_out + 0.5, 0.5)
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

    return {
        "id": g["id"],
        "name": g["name"],
        "catalog": f"ESA Gaia DR3 (VizieR I/355/gaiadr3, {g['cone_arcmin']} arcmin cone)",
        "total_unique_sources_in_cone": total_sources,
        "sources_with_g_photometry": int(len(ras)),
        "sources_without_g_excluded": total_sources - int(len(ras)),
        "nominal_center_deg": [ra0, dec0],
        "refined_core_center_deg": [round(ra0 + cx / (60.0 * cosd), 5), round(dec0 + cy / 60.0, 5)],
        "refined_core_r1_0_stars": core10,
        "refined_core_r1_0_density_per_sq_arcmin": round(core10_dens, 3),
        "refined_core_r1_0_optical_drop_pct": round(drop10, 2),
        "refined_core_r1_25_stars": core125,
        "refined_core_r1_25_optical_drop_pct": round(drop125, 2),
        "fixed_nominal_center_r1_0_stars": fixed_core,
        "fixed_nominal_center_r1_0_optical_drop_pct": round(fixed_drop, 2),
        "control_annulus_arcmin": [c_in, c_out],
        "control_annulus_stars": ctrl,
        "control_annulus_density_per_sq_arcmin": round(ctrl_dens, 3),
        "binned_half_density_diameter_arcmin": round(2.0 * half_r, 2) if half_r else None,
        "assumed_distance_pc_range": [g["dist_pc_low"], g["dist_pc_high"]],
        "assumed_distance_diameter_ly_range": [
            round(arcmin_to_ly(2.0 * half_r, g["dist_pc_low"]), 3),
            round(arcmin_to_ly(2.0 * half_r, g["dist_pc_high"]), 3)
        ] if half_r else None,
        "distance_ref": g["dist_ref"],
        "radial_profile": radial_profile
    }

globule_results = [analyze_globule(g) for g in GLOBULES]

# --- SDSS DR7 (Douglass 2023) & BOSS DR12 (Mao 2017) Deep Interior Voids ---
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
int_diam_mly = 2.0 * int_reff * HMPC_TO_MLY_P18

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

mao_clean_int = [v for v in mao_voids if v["reff_hmpc"] <= v["dbound_hmpc"]]
mao_clean_delmin = np.array([v["delmin"] for v in mao_clean_int])
mao_clean_reff = np.array([v["reff_hmpc"] for v in mao_clean_int])
mao_all_delmin = np.array([v["delmin"] for v in mao_voids])
mao_all_reff = np.array([v["reff_hmpc"] for v in mao_voids])

# Deepest clean interior voids in BOSS DR12 (Reff <= Dbound, sorted by delmin)
deepest_clean_boss = sorted(mao_clean_int, key=lambda x: x["delmin"])[:10]

# Local Void literature comparison (Tully et al. 2019, ApJ 880, 24 - Cosmicflows-3)
local_void_ref = {
    "name": "Local Void (adjacent to the Local Group / Milky Way)",
    "source": "Tully et al. (2019), ApJ 880, 24 (Cosmicflows-3)",
    "literature_diameter_mpc": 60.0,
    "literature_diameter_mpc_range": [51.0, 69.0],
    "literature_diameter_mly": round(60.0 * MPC_TO_MLY, 1),
    "note": "Literature benchmark from Tully et al. (2019, ApJ 880, 24, Cosmicflows-3: ~69 x 51 x 60 Mpc at a specified density contour, characteristic scale ~60 Mpc / ~195.7 Mly; not a row in SDSS DR7 or BOSS DR12 because it is too nearby). At 60 Mpc (195.7 Mly), it sits at the 90.2nd percentile of SDSS DR7 VoidFinder interior voids (70.8th to 97.0th percentile across the 51-69 Mpc axis range) and the 1.2nd percentile of BOSS DR12 ZOBOV Reff<=Dbound voids (median 508.3 Mly at h=0.6736).",
    "sdss_dr7_interior_percentile_of_local_void": round(100.0 * float(np.mean(int_diam_mly <= 60.0 * MPC_TO_MLY)), 1),
    "sdss_dr7_interior_percentile_range_51_69mpc": [
        round(100.0 * float(np.mean(int_diam_mly <= 51.0 * MPC_TO_MLY)), 1),
        round(100.0 * float(np.mean(int_diam_mly <= 69.0 * MPC_TO_MLY)), 1),
    ],
    "boss_dr12_interior_percentile_of_local_void": round(100.0 * float(np.mean(2.0 * mao_clean_reff * HMPC_TO_MLY_P18 <= 60.0 * MPC_TO_MLY)), 1)
}

out = {
    "dark_nebulae_gaia_dr3": globule_results,
    "sdss_dr7_voidfinder_douglass2023": {
        "catalog": "Douglass et al. (2023, ApJS 265, 7) SDSS DR7 VAST VoidFinder (Planck2018)",
        "total_voids": len(t1_rows),
        "interior_voids_edge0": len(int_rows),
        "interior_diameter_mly_p18_stats": {
            "min": round(float(np.min(int_diam_mly)), 1),
            "p25": round(float(np.percentile(int_diam_mly, 25)), 1),
            "median": round(float(np.median(int_diam_mly)), 1),
            "p75": round(float(np.percentile(int_diam_mly, 75)), 1),
            "p90": round(float(np.percentile(int_diam_mly, 90)), 1),
            "max": round(float(np.max(int_diam_mly)), 1),
        },
        "top5_largest_interior": [
            {**v, "diameter_mly_p18": round(2.0 * v["reff_hmpc"] * HMPC_TO_MLY_P18, 1)}
            for v in sorted(int_rows, key=lambda x: x["reff_hmpc"], reverse=True)[:5]
        ]
    },
    "boss_dr12_zobov_mao2017": {
        "catalog": "Mao et al. (2017, ApJ 835, 161) BOSS DR12 ZOBOV (native h^-1 Mpc)",
        "total_voids": len(mao_voids),
        "clean_interior_reff_le_dbound_count": len(mao_clean_int),
        "boundary_tail_reff_gt_dbound_count": len(mao_voids) - len(mao_clean_int),
        "all_voids_median_diameter_mly_p18": round(float(2.0 * np.median(mao_all_reff) * HMPC_TO_MLY_P18), 1),
        "all_voids_pct_delmin_le_minus_0_80": round(100.0 * float(np.mean(mao_all_delmin <= -0.80)), 1),
        "clean_interior_median_diameter_mly_p18": round(float(2.0 * np.median(mao_clean_reff) * HMPC_TO_MLY_P18), 1),
        "clean_interior_max_diameter_mly_p18": round(float(2.0 * np.max(mao_clean_reff) * HMPC_TO_MLY_P18), 1),
        "clean_interior_pct_delmin_le_minus_0_80": round(100.0 * float(np.mean(mao_clean_delmin <= -0.80)), 1),
        "clean_interior_pct_delmin_le_minus_0_90": round(100.0 * float(np.mean(mao_clean_delmin <= -0.90)), 1),
        "clean_interior_deepest_delmin": round(float(np.min(mao_clean_delmin)), 3),
        "top5_deepest_clean_interior": [
            {
                "sample": v["sample"], "id": v["id"], "z": v["z"],
                "reff_hmpc": v["reff_hmpc"], "dbound_hmpc": v["dbound_hmpc"],
                "diameter_mly_p18": round(2.0 * v["reff_hmpc"] * HMPC_TO_MLY_P18, 1),
                "delmin": v["delmin"],
                "min_density_deficit_pct": round(-100.0 * v["delmin"], 1)
            }
            for v in deepest_clean_boss[:5]
        ]
    },
    "local_void_comparison": local_void_ref
}

with open(os.path.join(RES, "space_realm_wave2_results.json"), "w") as f:
    json.dump(out, f, indent=2)

print("=== SPACE REALM WAVE 2 SUMMARY ===")
for gr in globule_results:
    print(f"  {gr['id']}: {gr['sources_with_g_photometry']:,} Gaia G-stars | core r<1': {gr['refined_core_r1_0_stars']} stars ({gr['refined_core_r1_0_optical_drop_pct']}% drop, fixed={gr['fixed_nominal_center_r1_0_optical_drop_pct']}%) | bg={gr['control_annulus_density_per_sq_arcmin']}/arcmin^2 | diam={gr['binned_half_density_diameter_arcmin']}' ({gr['assumed_distance_diameter_ly_range']} ly)")
print(f"SDSS DR7 interior (N={len(int_rows)}): {out['sdss_dr7_voidfinder_douglass2023']['interior_diameter_mly_p18_stats']}")
print(f"BOSS DR12 clean interior (N={len(mao_clean_int)}/{len(mao_voids)}): median={out['boss_dr12_zobov_mao2017']['clean_interior_median_diameter_mly_p18']} Mly, deepest delmin={out['boss_dr12_zobov_mao2017']['clean_interior_deepest_delmin']}")
print(f"Local Void (~195.7 Mly): {local_void_ref['sdss_dr7_interior_percentile_of_local_void']}th pct of SDSS DR7 interior, {local_void_ref['boss_dr12_interior_percentile_of_local_void']}th pct of BOSS DR12 interior")
