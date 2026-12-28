#!/usr/bin/env python3
"""Render dead-simple 2-second phone-readable ELI5 card for L'Aquila 2009 Radon & Foreshock Forensics."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

OUT_DIR = Path(__file__).resolve().parent
RAW_PNG = OUT_DIR / "_card1_raw.png"

fig, ax = plt.subplots(figsize=(12, 6.75), dpi=150)
fig.patch.set_facecolor("#FAF9F6")
ax.set_facecolor("#FAF9F6")
ax.set_xlim(0, 12)
ax.set_ylim(0, 6.75)
ax.axis("off")

# Top accent bar
ax.add_patch(FancyBboxPatch((0.55, 6.18), 1.35, 0.09, boxstyle="round,pad=0.01",
                            facecolor="#DC2626", edgecolor="none"))

# Headline & Subtitle
ax.text(0.55, 5.76, "Can Radon or Foreshocks Predict Italian Quakes?",
        fontsize=25, fontweight="bold", color="#0F172A", family="sans-serif", va="center")
ax.text(0.55, 5.26, "21-year audit of L'Aquila 2009 & Central Italy  |  INGV real sensor archives",
        fontsize=14, color="#475569", family="sans-serif", va="center")

# Two clean high-contrast stat cards
card_y, card_h, card_w = 1.02, 3.82, 5.22

# Left Card: Radon
ax.add_patch(FancyBboxPatch((0.55, card_y), card_w, card_h,
                            boxstyle="round,pad=0.06,rounding_size=0.18",
                            facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=1.6))
ax.text(0.90, 4.44, "RADON GAS PRECURSORS", fontsize=12, fontweight="bold",
        color="#64748B", family="sans-serif", va="center")
ax.text(0.90, 3.60, "0 / 7", fontsize=52, fontweight="bold",
        color="#DC2626", family="sans-serif", va="center")
ax.text(0.90, 2.74, "Italian stations beat chance", fontsize=18, fontweight="bold",
        color="#0F172A", family="sans-serif", va="center")
ax.text(0.90, 2.24, "15,561 station-days (2009-2021)\nUp to 60% driven by weather & seasons",
        fontsize=13, color="#475569", family="sans-serif", va="center", linespacing=1.42)

# Visual row of 7 radon station circles (0 passed = all hollow/red-x muted)
for i in range(7):
    cx = 1.15 + i * 0.67
    cy = 1.44
    ax.add_patch(Circle((cx, cy), 0.22, facecolor="#FEE2E2", edgecolor="#DC2626", linewidth=2.0))
    ax.text(cx, cy - 0.01, "x", fontsize=14, fontweight="bold", color="#DC2626",
            ha="center", va="center", family="sans-serif")

# Right Card: Foreshock Swarms
rx = 6.23
ax.add_patch(FancyBboxPatch((rx, card_y), card_w, card_h,
                            boxstyle="round,pad=0.06,rounding_size=0.18",
                            facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=1.6))
ax.text(rx + 0.35, 4.44, "L'AQUILA-LIKE SWARMS", fontsize=12, fontweight="bold",
        color="#64748B", family="sans-serif", va="center")
ax.text(rx + 0.35, 3.60, "4 of 5", fontsize=52, fontweight="bold",
        color="#DC2626", family="sans-serif", va="center")
ax.text(rx + 0.35, 2.74, "ended with zero big quake", fontsize=18, fontweight="bold",
        color="#0F172A", family="sans-serif", va="center")
ax.text(rx + 0.35, 2.24, "257,387 INGV quakes (2005-2026)\n80% false alarms; missed Amatrice 2016",
        fontsize=13, color="#475569", family="sans-serif", va="center", linespacing=1.42)

# Visual row of 5 swarm circles: 1 teal hit (L'Aquila) + 4 red false alarms
labels = ["Hit", "False", "False", "False", "False"]
for i, lbl in enumerate(labels):
    cx = rx + 0.68 + i * 0.90
    cy = 1.44
    if i == 0:
        ax.add_patch(Circle((cx, cy), 0.25, facecolor="#0F766E", edgecolor="#0F766E", linewidth=2.0))
        ax.text(cx, cy - 0.01, "HIT", fontsize=10, fontweight="bold", color="#FFFFFF",
                ha="center", va="center", family="sans-serif")
    else:
        ax.add_patch(Circle((cx, cy), 0.25, facecolor="#FEE2E2", edgecolor="#DC2626", linewidth=2.0))
        ax.text(cx, cy - 0.01, "x", fontsize=14, fontweight="bold", color="#DC2626",
                ha="center", va="center", family="sans-serif")

# Footer & subtle bottom-right watermark
ax.text(0.55, 0.44, "Sources: INGV ISIDe (2005-2026), INGV IRON (2009-2021), Open-Meteo  |  Zenodo 10.5281/zenodo.25717423",
        fontsize=10.5, color="#64748B", family="sans-serif", va="center")
ax.text(11.45, 0.44, "@rpinho_sci", fontsize=11.5, fontweight="bold",
        color="#94A3B8", family="sans-serif", ha="right", va="center")

plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
fig.savefig(RAW_PNG, dpi=150, facecolor=fig.get_facecolor())
plt.close(fig)
print(f"Saved {RAW_PNG}")
