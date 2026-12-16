"""Iteration 3: main-text Fig. 4 only, from code/make_figures.py lines for fig6_mechanism, with event-class labels
matching the text (exact return, target-word restoration, completion). Inputs are the Dec 11 outputs.
Original docstring: Revision figures, rendered from outputs/*.json and outputs/a5_curves.csv only.
Style: analysis/pubfig.py (Wong palette; blue = correction, vermillion = no correction).
Fig. 6 mechanism, Fig. 7 conditions, Fig. S5 cumulative attainment."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(REV), "analysis"))
import pubfig
from pubfig import COL, panel, finish
import matplotlib.pyplot as plt
plt.rcParams["axes.axisbelow"] = True
import numpy as np

pubfig.apply()
OUT = os.path.join(REV, "figures"); os.makedirs(OUT, exist_ok=True)
E = json.load(open(os.path.join(os.path.dirname(REV), "revision_RSOS_2026-12", "outputs", "a1_events.json")))
C = json.load(open(os.path.join(os.path.dirname(REV), "revision_RSOS_2026-12", "outputs", "contrasts.json")))
GREEN = COL["accent"]; GRAY = COL["gray"]


def m(x): return x["mean"] if isinstance(x, dict) else x
def ci(x): return x["ci"]


# ---------------- Fig. 6: mechanism ----------------
fig, ax = plt.subplots(1, 3, figsize=(13.6, 4.3), gridspec_kw={"width_ratios": [1.25, 1.25, 1.0]})
labels = ["Exact\nreturn", "Target-word\nrestoration", "Completion", "Character\ngain only", "Character\nloss", "No change\nin similarity"]
keys = [[1], [2], [3, 4], [5], [6], [7]]
e = E["s1.0_ecm1"]["events"]
share = [sum(m(e[f"share_{k}"]) for k in ks) for ks in keys]
# retention: corrected vs counterfactual uncorrected mutant, event-weighted across classes in a group
def grp(ks, field):
    w = [m(e[f"share_{k}"]) for k in ks]; v = [m(e.get(f"{field}_{k}")) or 0 for k in ks]
    return sum(a * b for a, b in zip(w, v)) / sum(w) if sum(w) > 0 else 0
kept = [grp(ks, "kept") for ks in keys]; cf = [grp(ks, "cfkept") for ks in keys]
x = np.arange(len(labels))
a = ax[0]
a.bar(x, [100 * s for s in share], color=COL["ecm"], width=0.62, edgecolor="white", linewidth=1.5)
for xi, s in zip(x, share):
    a.text(xi, 100 * s + 0.8, f"{100*s:.1f}" if s >= 0.001 else "<0.1", ha="center", va="bottom", fontsize=9.5)
a.set_xticks(x); a.set_xticklabels(labels, fontsize=8)
a.set_ylabel("Percent of correction events"); a.set_ylim(0, 48)
a.set_title("Correction events by class", loc="left")
panel(a, "A")

a = ax[1]; w = 0.36
a.bar(x - w / 2, [100 * k for k in kept], w, color=COL["ecm"], label="Corrected offspring", edgecolor="white", linewidth=1.5)
a.bar(x + w / 2, [100 * k for k in cf], w, color=COL["no"], label="Same mutant, uncorrected\n(approximate counterfactual)", edgecolor="white", linewidth=1.5)
a.set_yscale("log"); a.set_ylim(0.005, 150)
a.set_xticks(x); a.set_xticklabels(labels, fontsize=8)
a.set_ylabel("Percent retained (log scale)")
a.set_title("Retention by event class", loc="left")
a.legend(loc="upper right", fontsize=8.8)
panel(a, "B")

a = ax[2]
arms = [("s0.5_ecm1", "0.5"), ("s1.0_ecm1", "1.0"), ("s1.5_ecm1", "1.5"),
        ("proof_s0.5", "0.5"), ("proof_s1.0", "1.0"), ("s0.5_ecm0", "0.5"), ("s1.0_ecm0", "1.0")]
mg = [m(E[k]["lod_acquisitions"]["mut_gain_per_lineage"]) for k, _ in arms]
cn = [m(E[k]["lod_acquisitions"]["corr_novel_per_lineage"]) for k, _ in arms]
nl = [E[k]["n_runs_with_colonization"] for k, _ in arms]
xx = np.arange(len(arms))
a.bar(xx, mg, 0.62, color=GRAY, label="Gained by mutation", edgecolor="white", linewidth=1.5)
a.bar(xx, cn, 0.62, bottom=mg, color=COL["ecm"], label="Completed by correction", edgecolor="white", linewidth=1.5)
for xi, t, n in zip(xx, np.add(mg, cn), nl):
    a.text(xi, t + 0.2, f"n={n}", ha="center", va="bottom", fontsize=8.5)
a.set_xticks(xx); a.set_xticklabels([l for _, l in arms], fontsize=9)
for cx, name in ((1, "Dictionary"), (3.5, "Proofreading"), (5.5, "None")):
    a.text(cx, -0.105, name, transform=a.get_xaxis_transform(), ha="center", va="top", fontsize=9.5)

a.set_ylabel("Target words acquired per\nsuccessful line of descent"); a.set_ylim(0, 15.5)
a.set_title("Origin of acquired target words", loc="left")
a.legend(loc="upper right", fontsize=8.8)
panel(a, "C")
finish(fig, os.path.join(OUT, "fig4_mechanism_it3.png"))
