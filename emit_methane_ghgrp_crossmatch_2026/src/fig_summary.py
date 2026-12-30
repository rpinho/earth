"""Release figure from verified outputs only: real tier A/B hits vs chance expectation at each displacement scale.
Reads results/controls.json (frozen N1) and results/r1_n1_displacement_scale.txt (post-hoc referee sensitivity)."""
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
ctl = json.load(open(os.path.join(RES, "controls.json")))
real_all, real_same = ctl["N1"]["real_hits"], ctl["N1"]["real_hits_same_year"]
rows = []
for line in open(os.path.join(RES, "r1_n1_displacement_scale.txt")):
    m = re.match(r"displace\s+([\d.]+)-([\d.]+)\s+km: .*null hits mean\s+([\d.]+).*same-year null hits ([\d.]+)", line)
    if m:
        rows.append((f"{m.group(1)}–{m.group(2)} km", float(m.group(3)), float(m.group(4))))
# the 20-60 km band is the frozen N1 (1,000 realizations, controls.json); the others are the post-hoc 300-realization runs
rows = [r for r in rows if not r[0].startswith("20")][::-1]
rows = [("20–60 km (frozen)", ctl["N1"]["null_hits_mean"], ctl["N1"]["null_hits_same_year_mean"])] + rows
BLUE, GREY, INK, INK2 = "#257de0", "#b3b3b3", "#191919", "#666666"
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
for ax, real, k, title in ((axes[0], real_all, 1, "All quantified US plumes (n = 305)"),
                           (axes[1], real_same, 2, "Same-year report only (2022–23, n = 65)")):
    labels = ["Real plume positions"] + [f"Chance, plumes moved {r[0]}" for r in rows]
    vals = [real] + [r[k] for r in rows]
    cols = [BLUE] + [GREY] * len(rows)
    y = range(len(vals))[::-1]
    ax.barh(list(y), vals, color=cols, height=0.62, edgecolor="white", linewidth=2)
    for yy, v in zip(y, vals):
        ax.text(v + max(vals) * 0.02, yy, f"{v:.1f}" if v != int(v) else f"{int(v)}", va="center", color=INK, fontsize=9)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, color=INK, fontsize=9)
    ax.set_title(title, color=INK, fontsize=10, loc="left")
    ax.set_xlabel("plumes in tier A or B (2 km)", color=INK2, fontsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GREY); ax.spines["bottom"].set_color(GREY)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.set_xlim(0, max(vals) * 1.18)
fig.suptitle("EMIT plumes on GHGRP sites reporting little or no methane, vs chance alignment "
             "(20–60 km is the frozen null; others post hoc)", color=INK, fontsize=10, x=0.01, ha="left")
fig.tight_layout()
fig.savefig(os.path.join(RES, "fig_hits_vs_chance.png"), dpi=200)
print("wrote results/fig_hits_vs_chance.png")
