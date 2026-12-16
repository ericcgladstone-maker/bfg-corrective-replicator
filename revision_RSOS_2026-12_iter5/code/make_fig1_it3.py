"""Iteration 3 copy of analysis/make_schematic.py (Fig. 1). Changes: the worked example now shows a correction the
implemented corrector can make (candidates checked against the 110,879-word dictionary), and the selection box
names the valley remnant."""
"""Conceptual schematic (Fig 1): the model cycle (A) and how correction constrains variation (B).
Hand-drawn in matplotlib in the shared pubfig palette. No data; purely explanatory."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import pubfig
pubfig.apply()
COL = pubfig.COL
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse

OUT = os.path.join(REV, "figures", "fig1_schematic_it3.png")

fig, (axA, axB) = plt.subplots(1, 2, figsize=(10.5, 4.2), gridspec_kw={"width_ratios": [1.15, 1]})

# ---------------- Panel A: the generation cycle ----------------
axA.set_xlim(0, 10); axA.set_ylim(0, 10); axA.axis("off")
pubfig.panel(axA, "A", dx=-0.02, dy=1.02)
axA.set_title("A single generation", fontweight="bold", loc="center")

# Correction box is widened rightward into the panel whitespace so the label fits at the
# same 9.5 pt as the other boxes. Its left edge (7.1) and vertical centre (7.3) are unchanged.
boxes = [
    (1.6, 7.3, "Replicator\n(a sentence)", "#EEEEEE", 9.5, 2.6),
    (5.0, 7.3, "Mutation\nrandom\ncharacter edits", "#FBE3D3", 9.5, 2.6),
    (9.025, 7.3, "Correction\nreplace eligible nonwords\nwith similar valid words", "#D6E7F2", 9.5, 3.85),
]
bh = 1.9
cx = {}
for x, y, label, fc, fs, bw in boxes:
    b = FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh, boxstyle="round,pad=0.08,rounding_size=0.18",
                       linewidth=1.3, edgecolor="#888888", facecolor=fc, clip_on=False)
    axA.add_patch(b)
    axA.text(x, y, label, ha="center", va="center", fontsize=fs, clip_on=False)
    cx[label[:4]] = (x, y)

# selection box (wider, below)
sel = FancyBboxPatch((2.7, 2.2), 4.6, 2.0, boxstyle="round,pad=0.08,rounding_size=0.18",
                     linewidth=1.3, edgecolor="#888888", facecolor="#DFF0E6")
axA.add_patch(sel)
axA.text(5.0, 3.2, "Selection into peak niches\n(fittest fill each peak's slots,\nup to 200 of the rest enter\nthe valley remnant)",
         ha="center", va="center", fontsize=9.5)

def arrow(x1, y1, x2, y2, color="#555555", style="-|>", rad=0.0, lw=1.6):
    axA.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=14,
                                  linewidth=lw, color=color,
                                  connectionstyle=f"arc3,rad={rad}"))

arrow(2.9, 7.3, 3.7, 7.3)               # replicator -> mutation
arrow(6.3, 7.3, 7.1, 7.3)               # mutation -> correction
arrow(9.025, 6.35, 6.9, 4.2, rad=-0.25) # correction -> selection
arrow(3.1, 4.2, 1.6, 6.35, rad=-0.25, color=COL["accent"])  # selection -> next gen (loop)
axA.text(1.0, 5.3, "next\ngeneration", color=COL["accent"], fontsize=8.5, ha="center", style="italic")

# worked example strip: each string with its label directly beneath it
for x, txt, lab in [(1.6, "“first i would have”", "original"), (5.0, "“irst i woud have”", "mutated (nonwords)"),
                    (8.4, "“first i would have”", "one possible correction")]:
    axA.text(x, 1.05, txt, ha="center", va="center", fontsize=8.5, family="monospace")
    axA.text(x, 0.55, lab, ha="center", va="center", fontsize=7.5, color="#777777")
for x in (3.3, 6.7):
    axA.text(x, 1.05, "→", ha="center", va="center", fontsize=10, family="DejaVu Sans")
axA.text(5.0, -0.05, "irst has one candidate, first, and woud has two, would and wound, drawn at random", ha="center", va="center",
         fontsize=7.0, color="#777777")

# ---------------- Panel B: constrained variation ----------------
axB.set_title("Correction redirects eligible nonwords\ntoward admissible forms", fontweight="bold", loc="center", fontsize=10)
pubfig.panel(axB, "B", dx=-0.10, dy=1.02)
axB.set_xlim(0, 10); axB.set_ylim(0, 10); axB.axis("off")

# admissible set (valid word forms) as a shaded region that contains the target components
adm = Ellipse((6.3, 5.6), 7.0, 6.6, angle=12, facecolor="#EAF3FA",
              edgecolor=COL["ecm"], lw=1.6, alpha=0.9, zorder=1)
axB.add_patch(adm)
axB.text(6.9, 9.75, "admissible set\n(valid word forms)", ha="center", va="center",
         color=COL["ecm"], fontsize=8.5)
for tx, ty in [(5.3, 6.2), (7.6, 4.6), (6.6, 7.2)]:
    axB.plot(tx, ty, marker="*", ms=13, color="#333333", zorder=5)
axB.text(4.9, 5.4, "target\ncomponents", ha="center", va="top", fontsize=8)

# parent near the edge
px, py = 2.0, 3.2
axB.plot(px, py, "o", ms=9, color="#333333", zorder=6)
axB.text(px - 0.45, py + 0.05, "parent", ha="right", va="center", fontsize=8.5)

# uncorrected mutation: offspring scattered broadly, several outside the admissible set
offs = [(3.5, 1.0), (1.0, 5.4), (3.9, 3.1), (0.9, 2.0), (2.5, 6.7)]
for ox, oy in offs:
    axB.add_patch(FancyArrowPatch((px, py), (ox, oy), arrowstyle="-|>", mutation_scale=11,
                                  lw=1.2, color=COL["no"], alpha=0.7, zorder=3))
    axB.plot(ox, oy, "o", ms=5, color=COL["no"], zorder=4)
axB.text(-0.4, -0.5, "without correction:\nvariants can remain outside\nthe admissible set", color=COL["no"], fontsize=8.0, ha="left", va="bottom")

# correction: projects the outside offspring onto the admissible set
for (ox, oy), (tx, ty) in [((3.5, 1.0), (4.7, 3.6)), ((0.9, 2.0), (3.5, 4.4)), ((1.0, 5.4), (3.3, 5.6))]:
    axB.add_patch(FancyArrowPatch((ox, oy), (tx, ty), arrowstyle="-|>", mutation_scale=11,
                                  lw=1.7, color=COL["ecm"], ls="--", connectionstyle="arc3,rad=0.2", zorder=4))
axB.text(8.4, 1.5, "correction:\nredirects eligible nonwords\ntoward admissible forms",
         color=COL["ecm"], fontsize=8.0, ha="center")

fig.tight_layout()
fig.savefig(OUT, bbox_inches="tight")
plt.close(fig)
print("schematic ->", OUT)
