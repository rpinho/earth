#!/usr/bin/env python3
"""
Render 1600x900 publication-grade 4-panel summary chart (v3, referee-revised)
for the Global Raw-Waveform Rogue Wave Atlas + Matched-Control Azevedo r Test,
quantize to lossless 256-color indexed PNG, and verify < 0.50 * sips Q85 JPG.
"""
import json
import os
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(OUT_DIR, "data")
ASSETS_DIR = os.path.join(OUT_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

cdip = json.load(open(os.path.join(DATA_DIR, "cdip_global_sweep_deep.json")))
imos = json.load(open(os.path.join(DATA_DIR, "imos_southern_ocean_sweep.json")))
az = json.load(open(os.path.join(DATA_DIR, "azevedo_r_matched_control_results.json")))

BG = "#FAF9F6"
PANEL_BG = "#FFFFFF"
INK = "#0F172A"
MUTED = "#475569"
GRID = "#E2E8F0"
CRIMSON = "#DC2626"
NAVY = "#1E3A8A"
TEAL = "#0F766E"
AMBER = "#D97706"
SLATE = "#64748B"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
})

fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=BG)
gs = GridSpec(2, 2, figure=fig, left=0.055, right=0.965, top=0.84, bottom=0.10, wspace=0.29, hspace=0.36,
              height_ratios=[1.08, 1.0], width_ratios=[1.12, 1.0])

tot_hours = cdip["total_buoy_hours"] + imos["total_buoy_hours"]
tot_waves = cdip["total_unique_waves"] + imos["total_unique_waves"]
tot_rogues = cdip["total_verified_rogues"] + imos["total_verified_rogues"]
tot_rej = sum(cdip["qc_rejections"].values()) + sum(imos["qc_rejections"].values())

fig.text(
    0.055, 0.945,
    "Global Raw-Waveform Rogue Wave Atlas: Matched-Control Evaluation of Azevedo r",
    fontsize=19.5, fontweight="bold", color=INK, ha="left", va="top",
)
fig.text(
    0.055, 0.900,
    f"{tot_hours:,.1f} unique buoy-hours  |  {tot_waves:,} unique waves (CDIP H_s>=2.0 m + IMOS H_s>=2.5 m)  |  "
    f"{tot_rogues} QC-passing AI_up>=2.20 rogues ({tot_rej} glitches rejected)",
    fontsize=11.0, color=MUTED, ha="left", va="top",
)

# Panel A: 72-Hour Composite r(t)
ax_a = fig.add_subplot(gs[0, 0], facecolor=PANEL_BG)
comp = az["composite_r_72h"]
lags = np.array(comp["lag_h"])
ax_a.fill_between(lags, comp["ctrl_q25"], comp["ctrl_q75"], color=SLATE, alpha=0.16, label=f"Matched Controls IQR (N={az['n_controls']})")
ax_a.fill_between(lags, comp["rogue_q25"], comp["rogue_q75"], color=CRIMSON, alpha=0.18, label=f"Rogue Storms IQR (N={az['n_rogue_matched']})")
ax_a.plot(lags, comp["ctrl_median"], color=NAVY, lw=2.3, ls="--", label="Matched Non-Rogue Median")
ax_a.plot(lags, comp["rogue_median"], color=CRIMSON, lw=2.6, label="Rogue-Wave Storm Median")
ax_a.axhline(0.60, color=TEAL, lw=1.0, ls=":", alpha=0.85)
ax_a.axhline(0.50, color=AMBER, lw=1.0, ls=":", alpha=0.85)
ax_a.axvline(0.0, color=INK, lw=1.1, ls="-", alpha=0.55)
ax_a.text(-35.2, 0.725, "Rebound threshold r = 0.60", fontsize=8.3, color=TEAL, fontweight="bold",
          bbox=dict(boxstyle="round,pad=0.18", facecolor=PANEL_BG, edgecolor="none", alpha=0.85))
ax_a.text(-35.2, 0.468, "Dip threshold r = 0.50", fontsize=8.3, color=AMBER, fontweight="bold")
ax_a.text(0.8, 0.805, "Event / Control t = 0", fontsize=8.5, color=INK, fontweight="bold")
ax_a.set_xlim(-36, 36)
ax_a.set_ylim(0.38, 0.85)
ax_a.set_xlabel("Hours Relative to Event Timestamp (t = 0)", fontsize=10, color=INK)
ax_a.set_ylabel("Crest-Trough Correlation r(t)", fontsize=10, color=INK)
ax_a.set_title("A. 72-Hour Composite Azevedo r(t): Rogue vs Matched Storm Controls", fontsize=11.3, fontweight="bold", color=INK, loc="left", pad=8)
ax_a.grid(True, color=GRID, lw=0.7)
ax_a.legend(loc="lower right", fontsize=8.2, frameon=True, facecolor=PANEL_BG, edgecolor=GRID, ncol=2)
ax_a.tick_params(colors=MUTED, labelsize=9)

# Panel B: Azevedo Stated & Pre-Event Inverted-Peak Hit Rates
ax_b = fig.add_subplot(gs[0, 1], facecolor=PANEL_BG)
b_map = {b["metric"]: b for b in az["azevedo_binary_tests"]}
show_keys = [
    ("hit_azevedo_pm36", "Azevedo\nStated +-36h"),
    ("hit_azevedo_pre36_rebound", "Pre-Event\n[-36h, 0h]"),
    ("hit_invpeak_36h", "Narrative\n[-36h, 0h]"),
    ("hit_invpeak_36h_at_t0", "Strict r(t0)>0.6\n[-36h, 0h]"),
    ("hit_invpeak_12h", "Narrative\n[-12h, 0h]"),
]
b_sel = [b_map[k] for k, _ in show_keys]
labels_b = [lbl for _, lbl in show_keys]
r_rates = [100.0 * b["rogue_rate"] for b in b_sel]
c_rates = [100.0 * b["ctrl_rate"] for b in b_sel]
r_err_lo = [100.0 * (b["rogue_rate"] - b["rogue_wilson95"][0]) for b in b_sel]
r_err_hi = [100.0 * (b["rogue_wilson95"][1] - b["rogue_rate"]) for b in b_sel]
c_err_lo = [100.0 * (b["ctrl_rate"] - b["ctrl_wilson95"][0]) for b in b_sel]
c_err_hi = [100.0 * (b["ctrl_wilson95"][1] - b["ctrl_rate"]) for b in b_sel]

x = np.arange(len(labels_b))
w = 0.36
ax_b.bar(x - w / 2, r_rates, w, color=CRIMSON, alpha=0.88, label=f"Rogue Storms (N={az['n_rogue_matched']})",
         yerr=[r_err_lo, r_err_hi], capsize=3.5, error_kw={"ecolor": INK, "lw": 1.0})
ax_b.bar(x + w / 2, c_rates, w, color=NAVY, alpha=0.82, label=f"Matched Controls (N={az['n_controls']})",
         yerr=[c_err_lo, c_err_hi], capsize=3.5, error_kw={"ecolor": INK, "lw": 1.0})

for i, b in enumerate(b_sel):
    ax_b.text(x[i] - w / 2, r_rates[i] + r_err_hi[i] + 1.4, f"{r_rates[i]:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=CRIMSON)
    ax_b.text(x[i] + w / 2, c_rates[i] + c_err_hi[i] + 1.4, f"{c_rates[i]:.1f}%", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=NAVY)
    ax_b.text(x[i], max(r_rates[i] + r_err_hi[i], c_rates[i] + c_err_hi[i]) + 7.8, f"q={b['q_bh_fdr_cluster']:.2f}", ha="center", va="bottom", fontsize=7.6, color=MUTED)

ax_b.set_xticks(x)
ax_b.set_xticklabels(labels_b, fontsize=8.4, color=INK)
ax_b.set_ylim(0, 93)
ax_b.set_ylabel("Precursor Hit Rate (%)", fontsize=10, color=INK)
ax_b.set_title("B. Precursor Rates (95% Wilson CIs, Cluster BH-FDR q, All NS)", fontsize=11.3, fontweight="bold", color=INK, loc="left", pad=8)
ax_b.grid(True, axis="y", color=GRID, lw=0.7)
ax_b.legend(loc="upper right", fontsize=8.3, frameon=True, facecolor=PANEL_BG, edgecolor=GRID)
ax_b.tick_params(colors=MUTED, labelsize=9)

# Panel C: 1-Wave Excess Kurtosis Drop vs Linear Gaussian JONSWAP Null
ax_c = fig.add_subplot(gs[1, 0], facecolor=PANEL_BG)
pairs = az["matched_pairs"]
rk_full = np.array([p["event"]["k4_full"] for p in pairs])
rk_exc = np.array([p["event"]["k4_excised"] for p in pairs])
ck_full = np.array([c["k4_full"] for p in pairs for c in p["controls"]])
ck_exc = np.array([c["k4_excised"] for p in pairs for c in p["controls"]])

ax_c.scatter(ck_full, ck_exc, s=26, color=NAVY, alpha=0.45, edgecolors="none", label=f"Matched Controls (N={az['n_controls']})")
ax_c.scatter(rk_full, rk_exc, s=46, color=CRIMSON, alpha=0.88, edgecolors=INK, linewidths=0.5, label=f"Rogue Windows (N={az['n_rogue_matched']})")
lims = [-0.45, 1.55]
ax_c.plot(lims, lims, color=SLATE, lw=1.1, ls="--", alpha=0.7, label="No Change (y = x)")
ax_c.axhline(0.0, color=TEAL, lw=1.1, ls=":", alpha=0.85)
ax_c.text(-0.39, 0.045, "Gaussian (k4 = 0)", fontsize=8.2, color=TEAL, ha="left", fontweight="bold")

kf = az["tayfun_fedele_kurtosis"]
ln = kf["linear_gaussian_null"]
ax_c.scatter([ln["sim_rogue_k4_full_median"]], [ln["sim_rogue_k4_excised_median"]], s=105, marker="D",
             color=TEAL, edgecolors=INK, linewidths=0.8, zorder=5, label="Linear Gaussian Null (AI>=2.2)")
ax_c.scatter([0.3234], [0.1125], s=110, marker="*", color=AMBER, edgecolors=INK, linewidths=0.7, zorder=5,
             label="Papa 2022 Benchmark (-65%)")

ax_c.text(
    0.03, 0.94,
    f"Observed rogues: +{kf['rogue_k4_full_median']:.3f} -> +{kf['rogue_k4_excised_median']:.3f} (-{kf['rogue_pct_drop_median_pos_k4']:.1f}%)\n"
    f"Linear Gaussian null: +{ln['sim_rogue_k4_full_median']:.3f} -> +{ln['sim_rogue_k4_excised_median']:.3f}\n"
    f"Matched controls: {kf['ctrl_k4_full_median']:+.3f} -> {kf['ctrl_k4_excised_median']:+.3f} (null {ln['sim_ctrl_k4_full_median']:+.3f}->{ln['sim_ctrl_k4_excised_median']:+.3f})",
    transform=ax_c.transAxes, fontsize=8.1, va="top", ha="left", color=INK,
    bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF2F2", edgecolor="#FECACA", lw=0.9),
)

ax_c.set_xlim(-0.42, 1.55)
ax_c.set_ylim(-0.42, 1.05)
ax_c.set_xlabel("Full 30-Min Excess Kurtosis k4 (With Wave)", fontsize=10, color=INK)
ax_c.set_ylabel("Excised 30-Min Excess Kurtosis k4 (1 Wave Removed)", fontsize=10, color=INK)
ax_c.set_title("C. 1-Wave Excess Kurtosis Drop Matches Linear Gaussian Null", fontsize=11.3, fontweight="bold", color=INK, loc="left", pad=8)
ax_c.grid(True, color=GRID, lw=0.7)
ax_c.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor=PANEL_BG, edgecolor=GRID)
ax_c.tick_params(colors=MUTED, labelsize=9)

# Panel D: Multi-Region Coverage
ax_d = fig.add_subplot(gs[1, 1], facecolor=PANEL_BG)
basin_rows = []
for b, st in cdip["by_basin"].items():
    if st["hours"] > 0:
        basin_rows.append((b, st["hours"], st["rogues"]))
basin_rows.append(("Southern Ocean (IMOS AU)", imos["total_buoy_hours"], imos["total_verified_rogues"]))
basin_rows.sort(key=lambda r: r[1])

b_names = [r[0] for r in basin_rows]
b_hours = [r[1] for r in basin_rows]
b_rogues = [r[2] for r in basin_rows]
y_pos = np.arange(len(b_names))

colors_d = [TEAL if "IMOS" in n else NAVY for n in b_names]
ax_d.barh(y_pos, b_hours, height=0.66, color=colors_d, alpha=0.84)
for i, (hrs, rog) in enumerate(zip(b_hours, b_rogues)):
    lbl = f"{hrs:,.0f} h  |  {rog} rogue" + ("s" if rog != 1 else "")
    ax_d.text(hrs + 90, y_pos[i], lbl, va="center", ha="left", fontsize=8.3, color=INK, fontweight="bold" if rog >= 4 else "normal")

ax_d.set_yticks(y_pos)
ax_d.set_yticklabels(b_names, fontsize=8.6, color=INK)
ax_d.set_xlim(0, max(b_hours) * 1.38)
ax_d.set_xlabel("Unique Non-Overlapping Storm Buoy-Hours Swept", fontsize=10, color=INK)
ax_d.set_title("D. Multi-Region Raw-Heave Coverage (Both Hemispheres)", fontsize=11.3, fontweight="bold", color=INK, loc="left", pad=8)
ax_d.grid(True, axis="x", color=GRID, lw=0.7)
ax_d.tick_params(colors=MUTED, labelsize=9)

fig.text(
    0.055, 0.022,
    "Data: Scripps CDIP (127 deployments, 1.28 Hz, H_s>=2.0 m) & IMOS AODN (8 Southern Ocean buoys, 2.5 Hz, H_s>=2.5 m). "
    "Azevedo r per Ocean Sci. 22, 367-386 (2026).",
    fontsize=8.2, color=MUTED, ha="left",
)
fig.text(0.965, 0.022, "@rpinho_sci", fontsize=10.5, fontweight="bold", color="#64748B", ha="right")

raw_png = os.path.join(ASSETS_DIR, "_raw_summary.png")
pal_png = os.path.join(ASSETS_DIR, "global_rogue_atlas_azevedo_test_v3_pal256.png")
tmp_jpg = os.path.join(ASSETS_DIR, "_tmp_q85.jpg")
palette = os.path.join(ASSETS_DIR, "_palette.png")

fig.savefig(raw_png, dpi=100, facecolor=BG)
plt.close(fig)

subprocess.check_call(["ffmpeg", "-y", "-i", raw_png, "-vf", "palettegen=max_colors=256:stats_mode=diff", palette],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.check_call(["ffmpeg", "-y", "-i", raw_png, "-i", palette, "-lavfi", "paletteuse=dither=none", pal_png],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.check_call(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", raw_png, "--out", tmp_jpg],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

png_b = os.path.getsize(pal_png)
jpg_b = os.path.getsize(tmp_jpg)
ratio = png_b / jpg_b
for f in [raw_png, tmp_jpg, palette]:
    if os.path.exists(f):
        os.remove(f)

print(f"Rendered {pal_png}: {png_b:,} bytes vs sips Q85 JPG {jpg_b:,} bytes (ratio = {ratio:.3f} < 0.50: {'PASS' if ratio < 0.50 else 'FAIL'})")
