#!/usr/bin/env python3
"""Render warm-white Nature-style 4-panel forensic figure for L'Aquila 2009 & IRON Radon Audit."""
import json
import pathlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = pathlib.Path(__file__).resolve().parent.parent
radon_res = json.loads((ROOT / "results/iron_radon_molchan.json").read_text())
laq_res = json.loads((ROOT / "results/laquila_2009_foreshocks.json").read_text())
ppv_res = json.loads((ROOT / "results/apennines_21yr_ppv.json").read_text())

df = pd.read_csv(ROOT / "data/ingv_laquila_2008_2009.txt", sep="|")
df["Time"] = pd.to_datetime(df["Time"], format="mixed", utc=True)
df["mag_r"] = df["Magnitude"].round(1)
T_MAIN = pd.Timestamp("2009-04-06T01:32:40.400000Z")
T_JAN = pd.Timestamp("2009-01-01T00:00:00Z")
T_MAR30 = pd.Timestamp("2009-03-30T13:38:38.960000Z")
T_MAR31 = pd.Timestamp("2009-03-31T18:00:00Z")

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

df["dist_ms"] = haversine_km(df["Latitude"].values, df["Longitude"].values, 42.342, 13.380)
fore = df[(df["Time"] >= T_JAN) & (df["Time"] < T_MAIN) & (df["dist_ms"] <= 25.0)].sort_values("Time").copy()

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
    "axes.facecolor": "#FFFFFF",
    "figure.facecolor": "#FAF9F5",
    "grid.color": "#E2E8F0",
    "grid.linewidth": 0.7,
})

fig, axes = plt.subplots(2, 2, figsize=(13.8, 9.2), dpi=180)
fig.subplots_adjust(left=0.065, right=0.975, top=0.885, bottom=0.085, wspace=0.33, hspace=0.34)

fig.suptitle(
    "L'Aquila 2009 & Central Apennines Earthquake Forensics: Radon Gas vs. Real Seismic Precursors (2005-2026)",
    fontsize=13.5, fontweight="bold", color="#0F172A", y=0.962
)
fig.text(
    0.5, 0.922,
    "INGV IRON Soil Radon Network (2009-2021, 7 stations + ERA5 meteo)  |  Official INGV ISIDe Catalog (257,387 earthquakes, 2005-2026)",
    ha="center", fontsize=10, color="#475569"
)

# --- PANEL A: Track 1 IRON Radon Molchan Error Diagram ---
ax = axes[0, 0]
ax.plot([0, 1], [1, 0], linestyle="--", color="#64748B", lw=1.3, label="Random chance (ASS = 0)")
tau_grid = np.linspace(0, 1, 101)
raw_interp, det_interp = [], []
for code, cdata in radon_res["molchan_curves"].items():
    t_d = np.array(cdata["det_tau"])
    n_d = np.array(cdata["det_nu"])
    t_r = np.array(cdata["raw_tau"])
    n_r = np.array(cdata["raw_nu"])
    ax.plot(t_d, n_d, color="#94A3B8", lw=0.9, alpha=0.55)
    det_interp.append(np.interp(tau_grid, t_d, n_d))
    raw_interp.append(np.interp(tau_grid, t_r, n_r))

mean_raw = np.mean(raw_interp, axis=0)
mean_det = np.mean(det_interp, axis=0)
ax.plot(tau_grid, mean_raw, color="#2563EB", lw=2.0, ls=":", label=f"Mean Raw Radon (ASS = {radon_res['mean_raw_ass_6eval']:+.3f})")
ax.plot(tau_grid, mean_det, color="#DC2626", lw=2.3, label=f"Mean Meteo-Detrended (ASS = {radon_res['mean_detrend_ass_6eval']:+.3f})")
# Highlight CTTR (closest to Amatrice/Norcia 2016)
cttr = radon_res["molchan_curves"]["CTTR"]
ax.plot(cttr["det_tau"], cttr["det_nu"], color="#0F766E", lw=1.6, ls="-.", label="CTTR (10.9 km from Amatrice, ASS = -0.021)")

ax.set_title("A. Track 1: INGV IRON Radon Molchan Diagram (M >= 4.0, 100 km)", loc="left", fontsize=10.2, fontweight="bold", color="#0F172A", pad=8)
ax.set_xlabel("Alarm-Time Fraction (tau)", fontsize=9.5, color="#1E293B")
ax.set_ylabel("Miss Rate (nu = 1 - Recall)", fontsize=9.5, color="#1E293B")
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
ax.grid(True, alpha=0.8)
ax.legend(loc="lower left", fontsize=7.9, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")
ax.text(0.97, 0.94, "Raw: 0/6 BH-FDR | Dobrovolsky: 0/7\nDetrended: 1/6 (FRME n=5, gap-sensitive)\nCalendar circular shifts (<= 2,000)\nSeason+meteo OOS R^2 up to 59.9%",
        ha="right", va="top", fontsize=7.6, color="#334155",
        bbox=dict(boxstyle="round,pad=0.32", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

# --- PANEL B: Track 2A L'Aquila 2009 Foreshock Sequence ---
ax = axes[0, 1]
early = fore[fore["Time"] < T_MAR30]
late = fore[fore["Time"] >= T_MAR30]
ax.scatter(early["Time"], early["Magnitude"], s=18, color="#3B82F6", alpha=0.65, edgecolors="none", label=f"Jan 1 - Mar 30 (n={len(early)}, 2.3/d)")
ax.scatter(late["Time"], late["Magnitude"], s=28, color="#DC2626", alpha=0.85, edgecolors="#7F1D1D", lw=0.4, label=f"Mar 30 - Apr 6 (n={len(late)}, 21.2/d)")
ax.axvline(T_MAR30, color="#B91C1C", ls="--", lw=1.3)
ax.axvline(T_MAR31, color="#D97706", ls=":", lw=1.3)
ax.axvline(T_MAIN, color="#0F172A", ls="-", lw=1.5)

ax.annotate("Mar 30 Mw 4.0", xy=(T_MAR30, 4.0), xytext=(pd.Timestamp("2009-02-25", tz="UTC"), 4.25),
            fontsize=8.2, fontweight="bold", color="#991B1B",
            arrowprops=dict(arrowstyle="->", color="#991B1B", lw=1.0))
ax.annotate("Mar 31 Commission\nmeeting", xy=(T_MAR31, 2.8), xytext=(pd.Timestamp("2009-02-12", tz="UTC"), 3.35),
            fontsize=7.8, color="#92400E",
            arrowprops=dict(arrowstyle="->", color="#D97706", lw=0.9))
ax.annotate("Apr 6 Mw 6.1 (INGV)\n[Mw 6.3 USGS]", xy=(T_MAIN, 4.55), xytext=(pd.Timestamp("2009-03-04", tz="UTC"), 4.72),
            fontsize=8.0, fontweight="bold", color="#0F172A",
            arrowprops=dict(arrowstyle="->", color="#0F172A", lw=1.0))

ax.set_title("B. Track 2A: L'Aquila 2009 Foreshock Swarm (<= 25 km, N=346)", loc="left", fontsize=10.2, fontweight="bold", color="#0F172A", pad=8)
ax.set_xlabel("Date (UTC, 2009)", fontsize=9.5, color="#1E293B")
ax.set_ylabel("Magnitude (INGV ISIDe)", fontsize=9.5, color="#1E293B")
ax.set_ylim(0.5, 5.1)
ax.set_xlim(pd.Timestamp("2009-01-01", tz="UTC"), pd.Timestamp("2009-04-08", tz="UTC"))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.xaxis.set_major_locator(mdates.DayLocator(interval=18))
ax.grid(True, alpha=0.8)
ax.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")
ax.text(0.03, 0.55, "Depth IQR: 1.22 -> 0.80 km\n(Levene p = 4.7e-5)\nDist to MS: 2.89 -> 2.57 km\n(MWU p = 0.0031)",
        transform=ax.transAxes, fontsize=7.8, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

# --- PANEL C: Track 2A Gutenberg-Richter b-Value Plunge ---
ax = axes[1, 0]
mc = 1.5
m_e = early["mag_r"].values; m_e = m_e[m_e >= mc - 1e-9]
m_l = late["mag_r"].values; m_l = m_l[m_l >= mc - 1e-9]
bins = np.round(np.arange(1.5, 4.15, 0.1), 1)
cum_e = np.array([np.sum(m_e >= b - 1e-9) for b in bins])
cum_l = np.array([np.sum(m_l >= b - 1e-9) for b in bins])

me_ok = cum_e > 0
ml_ok = cum_l > 0
ax.scatter(bins[me_ok], np.log10(cum_e[me_ok]), color="#2563EB", s=34, zorder=4, label=f"Jan 1 - Mar 30 (n={len(m_e)}): b = 1.067 ± 0.092")
ax.scatter(bins[ml_ok], np.log10(cum_l[ml_ok]), color="#DC2626", s=34, marker="s", zorder=4, label=f"Mar 30 - Apr 6 (n={len(m_l)}): b = 0.736 ± 0.074")

# Fitted discrete MLE lines anchored at M_c = 1.5
m_line = np.linspace(1.5, 4.0, 50)
ax.plot(m_line, np.log10(len(m_e)) - 1.0668 * (m_line - 1.5), color="#2563EB", lw=2.0, ls="--")
ax.plot(m_line, np.log10(len(m_l)) - 0.7358 * (m_line - 1.5), color="#DC2626", lw=2.2, ls="-")

ax.set_title("C. Track 2A: L'Aquila Gutenberg-Richter b-Value Drop (M >= 1.5)", loc="left", fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
ax.set_xlabel("Magnitude Threshold M", fontsize=9.5, color="#1E293B")
ax.set_ylabel("log10 N(>= M)", fontsize=9.5, color="#1E293B")
ax.set_xlim(1.4, 4.15); ax.set_ylim(-0.15, 2.25)
ax.grid(True, alpha=0.8)
ax.legend(loc="lower left", fontsize=8.2, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")
ax.text(0.97, 0.94, "Discrete MLE b-value shift:\nDelta b = -0.331\n10,000-perm p = 0.0042\nFinal 72h: b = 0.652 ± 0.168",
        transform=ax.transAxes, ha="right", va="top", fontsize=8.2, color="#7F1D1D", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF2F2", edgecolor="#FECACA"))

# --- PANEL D: Track 2B 21-Year Central Apennines Blind PPV ---
ax = axes[1, 1]
rules = ppv_res["primary_mc15_target59"]["rules"]
labels = [
    "Rule 3: Full L'Aquila\n(Swarm + M>=4\n+ Tight + b-Drop)",
    "Rule 2: M >= 4.0\n+ 90-Day Swarm\n(>= 30 events)",
    "Rule 1: Any\nNon-Aftershock\nM >= 4.0 Event",
]
keys = ["rule3_laquila_full_signature", "rule2_m4_plus_90d_swarm", "rule1_any_m4_non_aftershock"]
hits = [rules[k]["hits"] for k in keys]
fas = [rules[k]["false_alarms"] for k in keys]
ppvs = [rules[k]["ppv"] * 100 for k in keys]
y_pos = np.arange(len(labels))

ax.barh(y_pos, hits, color="#0F766E", height=0.48, label="True Hit (M >= 5.9 in 30d: L'Aquila)")
ax.barh(y_pos, fas, left=hits, color="#E11D48", alpha=0.82, height=0.48, label="False Alarm (Zero M >= 5.5)")

for i, (h, f, p) in enumerate(zip(hits, fas, ppvs)):
    tot = h + f
    ax.text(tot + 0.4, i, f"{h}/{tot} hits (PPV {p:.1f}%, FAR {100-p:.1f}%)",
            va="center", fontsize=8.4, fontweight="bold", color="#0F172A")

ax.set_yticks(y_pos)
ax.set_yticklabels(labels, fontsize=8.4, color="#1E293B")
ax.set_xlabel("Distinct Alarm Episodes in Central Apennines (2005-2026)", fontsize=9.5, color="#1E293B")
ax.set_title("D. Track 2B: 21-Yr Retrospective Base-Rate Test (M_c=1.5, N=257,387)", loc="left", fontsize=9.8, fontweight="bold", color="#0F172A", pad=8)
ax.set_xlim(0, 30.5)
ax.set_ylim(-0.75, 2.55)
ax.grid(True, axis="x", alpha=0.8)
ax.legend(loc="lower right", fontsize=7.8, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")
ax.text(0.98, 0.39, "All rules miss Amatrice 2016 Mw 6.0\n(Recall = 50% of 2 indep. M>=5.9 seqs)\nLeave-L'Aquila-out Rule 3: 0 / 4 hits",
        transform=ax.transAxes, ha="right", va="top", fontsize=7.6, color="#334155",
        bbox=dict(boxstyle="round,pad=0.32", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

# Subtle bottom-right watermark
fig.text(0.985, 0.015, "@rpinho_sci", ha="right", va="bottom", fontsize=9.5, color="#64748B", alpha=0.75, fontweight="bold")
fig.text(0.015, 0.015, "Sources: INGV ISIDe FDSNWS (2005-2026); INGV IRON (Nature Sci. Data 2025, DOI 10.6084/m9.figshare.27292554.v1); Open-Meteo ERA5",
         ha="left", va="bottom", fontsize=7.5, color="#64748B")

raw_png = ROOT / "figures/laquila_2009_forensics_v1_raw.png"
fig.savefig(raw_png, dpi=180, facecolor=fig.get_facecolor())
print("Saved raw PNG:", raw_png, raw_png.stat().st_size, "bytes")
