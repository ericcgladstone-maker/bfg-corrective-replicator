"""Revision figures, rendered from outputs/*.json and outputs/a5_curves.csv only.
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
E = json.load(open(os.path.join(REV, "outputs", "a1_events.json")))
C = json.load(open(os.path.join(REV, "outputs", "contrasts.json")))
GREEN = COL["accent"]; GRAY = COL["gray"]


def m(x): return x["mean"] if isinstance(x, dict) else x
def ci(x): return x["ci"]


# ---------------- Fig. 6: mechanism ----------------
fig, ax = plt.subplots(1, 3, figsize=(13.6, 4.3), gridspec_kw={"width_ratios": [1.25, 1.25, 1.0]})
labels = ["Exact\nreversion", "Partial\nrestoration", "New target\nword", "Character\ngain only", "Character\nloss", "No change\nin similarity"]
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
a.set_xticks(x); a.set_xticklabels(labels, fontsize=9)
a.set_ylabel("Percent of correction events"); a.set_ylim(0, 48)
a.set_title("Correction events by class", loc="left")
panel(a, "A")

a = ax[1]; w = 0.36
a.bar(x - w / 2, [100 * k for k in kept], w, color=COL["ecm"], label="Corrected offspring", edgecolor="white", linewidth=1.5)
a.bar(x + w / 2, [100 * k for k in cf], w, color=COL["no"], label="Same mutant, uncorrected\n(approximate counterfactual)", edgecolor="white", linewidth=1.5)
a.set_yscale("log"); a.set_ylim(0.005, 150)
a.set_xticks(x); a.set_xticklabels(labels, fontsize=9)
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
finish(fig, os.path.join(OUT, "fig6_mechanism.png"))

# ---------------- Fig. 7: conditions ----------------
fig, ax = plt.subplots(1, 3, figsize=(13.6, 4.2), gridspec_kw={"width_ratios": [1.0, 1.0, 1.25]})
a = ax[0]
r = C["A3_global_selection"]["pooled"]
for j, (arch, lab) in enumerate([("niche", "Target-specific\nretention"), ("global", "Global\nselection")]):
    for dx, ecm, col, name in ((-0.12, 1, COL["ecm"], "Correction"), (0.12, 0, COL["no"], "No correction")):
        v = r[f"{arch}_ecm{ecm}"]
        a.errorbar(j + dx, v["mean"], yerr=[[v["mean"] - v["ci"][0]], [v["ci"][1] - v["mean"]]], fmt="o", color=col,
                   ms=8, mec="white", mew=1.5, capsize=3, label=name if j == 0 else None)
a.set_xticks([0, 1]); a.set_xticklabels(["Target-specific\nretention", "Global\nselection"]); a.set_xlim(-0.5, 1.5)
a.set_ylabel("Peaks reached by generation 500"); a.set_ylim(0, 1.5)
a.set_title("Retention architecture", loc="left"); a.legend(loc="upper right")
panel(a, "A")

a = ax[1]
p = C["A2_proofreading"]
for j, sc in enumerate(["0.5", "1.0"]):
    for dx, key, col, name in ((-0.18, "dictionary", COL["ecm"], "Dictionary correction"), (0.0, "proofread", GREEN, "Restoration-only proofreading"), (0.18, "none", COL["no"], "No correction")):
        v = p[sc][key]
        a.errorbar(j + dx, v["mean"], yerr=[[v["mean"] - v["ci"][0]], [v["ci"][1] - v["mean"]]], fmt="o", color=col,
                   ms=8, mec="white", mew=1.5, capsize=3, label=name if j == 0 else None)
a.set_xticks([0, 1]); a.set_xticklabels(["Multiplier 0.5", "Multiplier 1.0"]); a.set_xlim(-0.5, 1.5)
a.set_ylabel("Peaks reached by generation 500"); a.set_ylim(0, 1.6)
a.set_title("Corrector type", loc="left"); a.legend(loc="upper left", fontsize=8.8)
panel(a, "B")

a = ax[2]
d = C["A4_dictionary_composition"]
pts = [(51, d["0.00"]["peaks"]), (3376, d["0.03"]["peaks"]), (11134, d["0.10"]["peaks"]), (33299, d["0.30"]["peaks"]), (110879, d["full_dictionary"])]
xs = [q for q, _ in pts]; ys = [v["mean"] for _, v in pts]
a.plot(xs, ys, color=COL["ecm"], lw=1.4, alpha=0.6)
for q, v in pts:
    a.errorbar(q, v["mean"], yerr=[[v["mean"] - v["ci"][0]], [v["ci"][1] - v["mean"]]], fmt="o", color=COL["ecm"], ms=8, mec="white", mew=1.5, capsize=3)
nv = d["none"]
a.axhspan(nv["ci"][0], nv["ci"][1], color=COL["no"], alpha=0.12, lw=0)
a.axhline(nv["mean"], color=COL["no"], lw=1.6, ls="--")
a.text(70, nv["mean"] - 0.13, "No correction", color="black", fontsize=9.5)
a.text(110879, ys[-1] + 0.42, "Full\ndictionary", ha="center", fontsize=9)
a.text(51, ys[0] + 0.42, "Target\nwords only", ha="center", fontsize=9)
a.set_xscale("log"); a.set_xlim(25, 300000)
a.set_xlabel("Dictionary size (all 51 active target words retained)")
a.set_ylabel("Peaks reached by generation 500"); a.set_ylim(0, 2.1)
a.set_title("Non-target vocabulary", loc="left")
panel(a, "C")
finish(fig, os.path.join(OUT, "fig7_conditions.png"))

# ---------------- Fig. S5: cumulative attainment ----------------
cur = {}
for row in csv.DictReader(open(os.path.join(REV, "outputs", "a5_curves.csv"))):
    cur.setdefault(row["design"], []).append((int(row["generation"]), float(row["mean_N_ecm"]), float(row["mean_N_noecm"])))
fig, ax = plt.subplots(1, 2, figsize=(11.0, 4.0))
for a, key, T, title, letter in ((ax[0], "headline_pooled", 500, "Standard horizon, 320 runs per condition", "A"),
                                 (ax[1], "extended", 1500, "Extended horizon, 40 runs per condition", "B")):
    rows = sorted(cur[key]); g = [r[0] for r in rows]; e1 = [r[1] for r in rows]; e0 = [r[2] for r in rows]
    a.fill_between(g, e0, e1, color=GREEN, alpha=0.18, lw=0, label="Area between curves")
    a.plot(g, e1, color=COL["ecm"], label="Correction"); a.plot(g, e0, color=COL["no"], label="No correction")
    if T > 500: a.axvline(500, color=GRAY, ls=":", lw=1.2)
    a.set_xlim(0, T); a.set_xlabel("Generation"); a.set_ylabel("Mean distinct peaks reached")
    a.set_title(title, loc="left"); panel(a, letter)
ax[0].legend(loc="upper left")
finish(fig, os.path.join(OUT, "figS5_cumulative.png"))
print("ok")
