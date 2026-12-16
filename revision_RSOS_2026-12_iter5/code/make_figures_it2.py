"""Iteration 2 figures, rendered only from data/<block>/summary.csv via it2lib and outputs/*_results.json.
Style: analysis/pubfig.py (Wong palette; blue = correction, vermillion = no correction).
Fig. 7 (replaces the December 11 Fig. 7): horizon, what correction contributes, coverage, retention.
Fig. S6: single-target responsiveness across targets (Block C1), written when C1 data exist."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(REV), "analysis"))
import pubfig
from pubfig import COL, panel, finish
import matplotlib.pyplot as plt
import numpy as np
from it2lib import load, mean_ci, Z

pubfig.apply()
plt.rcParams["axes.axisbelow"] = True
OUT = os.path.join(REV, "figures"); os.makedirs(OUT, exist_ok=True)
GREEN, GRAY = COL["accent"], COL["gray"]
O = lambda n: json.load(open(os.path.join(REV, "outputs", n)))


def mci(x):
    m, se = mean_ci(x)
    return m, m - Z * se, m + Z * se


def dot(a, x, v, col, label=None, marker="o"):
    m, lo, hi = v
    a.errorbar(x, m, yerr=[[m - lo], [hi - m]], fmt=marker, color=col, ms=8, mec="white", mew=1.5, capsize=3, label=label)


fig, ax = plt.subplots(2, 2, figsize=(12.4, 9.0))

# A. horizon (Block F)
a = ax[0, 0]
F = load("F")
T = 3000
g = np.arange(T + 1)
for arm, col, name in (("D", COL["ecm"], "Correction"), ("none", COL["no"], "No correction")):
    rs = [r for r in F if f"F|{arm}|" in r["run_id"]]
    N = np.zeros((len(rs), T + 1))
    for i, r in enumerate(rs):
        for t0 in r["first"].values():
            N[i, int(t0):] += 1
    m = N.mean(0); se = N.std(0, ddof=1) / np.sqrt(len(rs))
    a.fill_between(g, m - Z * se, m + Z * se, color=col, alpha=0.15, lw=0)
    a.plot(g, m, color=col, label=f"{name} (n = {len(rs)})")
a.axvline(500, color=GRAY, ls=":", lw=1.2)
a.set_xlim(0, T); a.set_ylim(0, 5); a.set_xlabel("Generation"); a.set_ylabel("Mean distinct targets reached")
a.set_title("Extended horizon", loc="left"); a.legend(loc="lower right")
panel(a, "A")

# B. what correction contributes (Block A, multiplier 1.0)
a = ax[0, 1]
A = load("A")
arms = [("D", "Full correction"), ("DmN", "No non-target\nintroductions*"), ("Drev", "No exact\nreversions"),
        ("Ionly", "No restorations"), ("DmT", "No target-word\nintroductions*"), ("Ronly", "Restoration only"), ("none", "No correction")]
for j, (k, lab) in enumerate(arms):
    v = mci([r["n500"] for r in A if f"A|{k}|s1.0|" in r["run_id"]])
    m, lo, hi = v
    col = COL["no"] if k == "none" else COL["ecm"] if k == "D" else GRAY
    a.errorbar(m, len(arms) - 1 - j, xerr=[[m - lo], [hi - m]], fmt="o", color=col, ms=8, mec="white", mew=1.5, capsize=3)
a.set_yticks(range(len(arms))); a.set_yticklabels([l for _, l in arms][::-1], fontsize=9.5)
a.set_xlim(0.4, 1.6); a.set_xlabel("Targets reached by generation 500")
a.set_title("Corrections removed from the reference corrector", loc="left")
panel(a, "B", dx=-0.36)

# C. coverage (Block E1, multiplier 1.0)
a = ax[1, 0]
E = load("E")
D0 = mci([r["n500"] for r in A if "A|D|s1.0|" in r["run_id"]])
N0 = mci([r["n500"] for r in A if "A|none|s1.0|" in r["run_id"]])
a.axhspan(N0[1], N0[2], color=COL["no"], alpha=0.12, lw=0)
a.axhline(N0[0], color=COL["no"], lw=1.6, ls="--")
a.text(0.62, N0[1] - 0.09, "No correction", fontsize=9.5)
for mode, col, mk, name, dx in (("recognize", COL["ecm"], "o", "Removed words recognized, never produced", -0.012),
                                 ("reject", GRAY, "s", "Removed words rejected as errors", 0.012)):
    xs, vs = [0.0], [D0]
    for q in ("0.25", "0.5", "1.0"):
        xs.append(float(q)); vs.append(mci([r["n500"] for r in E if f"E|E1_q{q}_{mode}|s1.0|" in r["run_id"]]))
    a.plot([x + dx for x in xs], [v[0] for v in vs], color=col, lw=1.3, alpha=0.6)
    for i, (x, v) in enumerate(zip(xs, vs)):
        dot(a, x + dx, v, col, name if i == 1 else None, mk)
a.set_xticks([0, 0.25, 0.5, 1.0]); a.set_xlabel("Fraction of active target words removed from the corrector")
a.set_ylabel("Targets reached by generation 500"); a.set_ylim(-0.05, 1.6); a.set_xlim(-0.08, 1.08)
a.set_title("Coverage of target components", loc="left"); a.legend(loc="upper right", fontsize=9)
panel(a, "C")

# D. retention architecture and target 16 (Block B)
a = ax[1, 1]
B = load("B")
cells = [("S5_niche", "All five,\ntarget-specific"), ("S4_niche", "Without 16,\ntarget-specific"),
         ("S5_global", "All five,\nglobal"), ("S4_global", "Without 16,\nglobal")]
for j, (c, lab) in enumerate(cells):
    for dx, arm, col, name in ((-0.13, "D", COL["ecm"], "Correction"), (0.13, "none", COL["no"], "No correction")):
        v = mci([r["n500"] for r in B if r["run_id"].startswith(f"B|{c}_{arm}|")])
        dot(a, j + dx, v, col, name if j == 0 else None)
a.set_xticks(range(4)); a.set_xticklabels([l for _, l in cells], fontsize=9.5); a.set_xlim(-0.5, 3.5)
a.set_ylabel("Targets reached by generation 500"); a.set_ylim(0, 1.6)
a.set_title("Retention architecture and target set", loc="left"); a.legend(loc="upper right")
panel(a, "D")
finish(fig, os.path.join(OUT, "fig7_conditions_it2.png"))

# Fig. S6: C1 responsiveness
cp = os.path.join(REV, "outputs", "C_results.json")
if os.path.exists(cp) and "C1" in O("C_results.json"):
    C1 = O("C_results.json")["C1"]["targets"]
    C1 = sorted(C1, key=lambda r: r["resp500"])
    fig, ax = plt.subplots(1, 2, figsize=(12.4, 5.2), gridspec_kw={"width_ratios": [1.5, 1.0]})
    a = ax[0]
    for i, r in enumerate(C1):
        col = COL["no"] if r["tag"] in ("m", "asis") else COL["ecm"]
        a.errorbar(r["resp500"], i, xerr=[[r["resp500"] - r["lo"]], [r["hi"] - r["resp500"]]], fmt="o", color=col, ms=6,
                   mec="white", mew=1.0, capsize=2)
    a.axvline(0, color=GRAY, lw=1)
    a.set_yticks(range(len(C1)))
    a.set_yticklabels([f"{r['target']}{' (as written)' if r['tag']=='asis' else ' (respelled)' if r['tag']=='r' else ' (word missing)' if r['tag']=='m' else ''}" for r in C1], fontsize=7.5)
    a.set_xlabel("Attainment by generation 500, correction minus none")
    a.set_title("Single-target responsiveness (dictionary U)", loc="left"); panel(a, "A", dx=-0.2)
    a = ax[1]
    S = [r for r in C1 if r["tag"] in ("c", "r")]
    a.scatter([r["baseline_none500"] for r in S], [r["resp500"] for r in S], color=COL["ecm"], s=36, edgecolor="white")
    a.axhline(0, color=GRAY, lw=1)
    a.set_xlabel("Attainment by generation 500 without correction"); a.set_ylabel("Correction minus none")
    a.set_title("Responsiveness and baseline difficulty", loc="left"); panel(a, "B")
    finish(fig, os.path.join(OUT, "figS6_responsiveness.png"))
print("ok")
