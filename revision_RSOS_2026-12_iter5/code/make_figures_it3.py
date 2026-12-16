"""Iteration 3 main-text figures (restructured manuscript), rendered only from data/<block>/summary.csv via
it2lib and outputs/*_results.json. Replaces the four-panel iteration 2 Fig. 7 with one figure per argument step.
Style: analysis/pubfig.py (Wong palette; blue = correction, vermillion = no correction).

fig3_timing.png       Block F, 3,000 generations: mean targets reached and the difference by generation
fig5_restricted.png   Block A: correctors with one class of replacement removed, multipliers 1.0 and 0.5
fig6_vocabulary.png   Block E: coverage of target words (two removal modes) and vocabulary composition
fig7_generality.png   Blocks C2, C1, D: new target sets, single targets, character-only fitness
fig8_retention.png    Block B: target-specific retention versus global selection, with and without target 16
"""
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
GRAY = COL["gray"]
O = lambda n: json.load(open(os.path.join(REV, "outputs", n)))


def mci(x):
    m, se = mean_ci(x)
    return m, m - Z * se, m + Z * se


def dot(a, x, v, col, label=None, marker="o", horiz=False, ms=8):
    m, lo, hi = v
    if horiz:
        a.errorbar(m, x, xerr=[[m - lo], [hi - m]], fmt=marker, color=col, ms=ms, mec="white", mew=1.5, capsize=3, label=label)
    else:
        a.errorbar(x, m, yerr=[[m - lo], [hi - m]], fmt=marker, color=col, ms=ms, mec="white", mew=1.5, capsize=3, label=label)


n500 = lambda rows: [r["n500"] for r in rows]
A = load("A")
arm = lambda rows, key: [r for r in rows if key in r["run_id"]]

# ---------------------------------------------------------------- Fig. 3 timing
F = load("F")
T = 3000
g = np.arange(T + 1)
curves = {}
for k in ("D", "none"):
    rs = [r for r in F if f"F|{k}|" in r["run_id"]]
    N = np.zeros((len(rs), T + 1))
    for i, r in enumerate(rs):
        for t0 in r["first"].values():
            N[i, int(t0):] += 1
    curves[k] = N
fig, ax = plt.subplots(1, 2, figsize=(12.4, 4.6))
a = ax[0]
for k, col, name in (("D", COL["ecm"], "Correction"), ("none", COL["no"], "No correction")):
    N = curves[k]; m = N.mean(0); se = N.std(0, ddof=1) / np.sqrt(len(N))
    a.fill_between(g, m - Z * se, m + Z * se, color=col, alpha=0.15, lw=0)
    a.plot(g, m, color=col, label=f"{name} (n = {len(N)})")
a.axvline(500, color=GRAY, ls=":", lw=1.2)
a.set_xlim(0, T); a.set_ylim(0, 5); a.set_xlabel("Generation"); a.set_ylabel("Mean distinct targets reached")
a.set_title("Targets reached over 3,000 generations", loc="left"); a.legend(loc="lower right")
panel(a, "A")
a = ax[1]
d = curves["D"].mean(0) - curves["none"].mean(0)
se = np.sqrt(curves["D"].var(0, ddof=1) / len(curves["D"]) + curves["none"].var(0, ddof=1) / len(curves["none"]))
a.fill_between(g, d - Z * se, d + Z * se, color=COL["ecm"], alpha=0.18, lw=0)
a.plot(g, d, color=COL["ecm"])
a.axhline(0, color=GRAY, lw=1); a.axvline(500, color=GRAY, ls=":", lw=1.2)
a.set_xlim(0, T); a.set_xlabel("Generation"); a.set_ylabel("Correction minus no correction")
a.set_title("Difference in targets reached", loc="left")
panel(a, "B")
finish(fig, os.path.join(OUT, "fig3_timing.png"))

# ---------------------------------------------------------------- Fig. 5 restricted correctors
fig, ax = plt.subplots(1, 2, figsize=(12.4, 4.9), gridspec_kw={"width_ratios": [1.35, 1.0]})
arms1 = [("D", "Full correction"), ("DmN", "No non-target\nintroductions*"), ("Drev", "No exact\nreturns"),
         ("Ionly", "Introductions only\n(no restorations)"), ("DmT", "No target-word\nintroductions*"),
         ("Ronly", "Restorations only"), ("none", "No correction")]
for p, (s, arms, title) in enumerate((("1.0", arms1, "Mutation multiplier 1.0, 120 runs per arm"),
                                       ("0.5", [x for x in arms1 if x[0] in ("D", "Drev", "DmT", "Ronly", "none")],
                                        "Multiplier 0.5, 60 runs per arm"))):
    a = ax[p]
    for j, (k, lab) in enumerate(arms):
        v = mci(n500(arm(A, f"A|{k}|s{s}|")))
        col = COL["no"] if k == "none" else COL["ecm"] if k == "D" else GRAY
        dot(a, len(arms) - 1 - j, v, col, horiz=True)
    a.set_yticks(range(len(arms))); a.set_yticklabels([l for _, l in arms][::-1], fontsize=9.5)
    a.set_xlabel("Targets reached by generation 500"); a.set_title(title, loc="left")
    a.set_xlim(0.4, 1.6)
    panel(a, "AB"[p], dx=-0.36 if p == 0 else -0.42)
finish(fig, os.path.join(OUT, "fig5_restricted.png"))

# ---------------------------------------------------------------- Fig. 6 vocabulary
E = load("E")
fig, ax = plt.subplots(1, 2, figsize=(12.4, 4.9), gridspec_kw={"width_ratios": [1.2, 1.0]})
a = ax[0]
D0 = mci(n500(arm(A, "A|D|s1.0|"))); N0 = mci(n500(arm(A, "A|none|s1.0|")))
a.axhspan(N0[1], N0[2], color=COL["no"], alpha=0.12, lw=0)
a.axhline(N0[0], color=COL["no"], lw=1.6, ls="--")
a.text(0.62, N0[1] - 0.09, "No correction", fontsize=9.5)
for mode, col, mk, name, dx in (("recognize", COL["ecm"], "o", "Removed words left intact, never produced", -0.012),
                                 ("reject", GRAY, "s", "Removed words treated as errors", 0.012)):
    xs, vs = [0.0], [D0]
    for q in ("0.25", "0.5", "1.0"):
        xs.append(float(q)); vs.append(mci(n500(arm(E, f"E|E1_q{q}_{mode}|s1.0|"))))
    a.plot([x + dx for x in xs], [v[0] for v in vs], color=col, lw=1.3, alpha=0.6)
    for i, (x, v) in enumerate(zip(xs, vs)):
        dot(a, x + dx, v, col, name if i == 1 else None, mk)
a.set_xticks([0, 0.25, 0.5, 1.0]); a.set_xlabel("Fraction of active target words removed from the corrector")
a.set_ylabel("Targets reached by generation 500"); a.set_ylim(-0.05, 1.6); a.set_xlim(-0.08, 1.08)
a.set_title("Coverage of target words", loc="left"); a.legend(loc="upper right", fontsize=9)
panel(a, "A")
a = ax[1]
rows = [("Full dictionary", D0, COL["ecm"], 120), ("Near neighbors of\ntarget words removed", mci(n500(arm(E, "E|E2_noneighbors|"))), GRAY, 60),
        ("Size-matched random\nwords removed", mci(n500(arm(E, "E|E2_sizematched|"))), GRAY, 60),
        ("Target words only\n(51 words)", mci(n500(arm(E, "E|E2_targetonly|"))), GRAY, 60), ("No correction", N0, COL["no"], 120)]
for j, (lab, v, col, n) in enumerate(rows):
    dot(a, len(rows) - 1 - j, v, col, horiz=True)
a.set_yticks(range(len(rows))); a.set_yticklabels([r[0] for r in rows][::-1], fontsize=9.5)
a.set_xlim(0.4, 1.8); a.set_xlabel("Targets reached by generation 500")
a.set_title("Vocabulary with all target words kept", loc="left")
panel(a, "B", dx=-0.42)
finish(fig, os.path.join(OUT, "fig6_vocabulary.png"))

# ---------------------------------------------------------------- Fig. 7 generality
C = O("C_results.json")
C2 = load("C2")
fig = plt.figure(figsize=(12.4, 8.4))
gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.15], height_ratios=[1, 1], wspace=0.42, hspace=0.42)
a = fig.add_subplot(gs[0, 0])
sets = json.load(open(os.path.join(REV, "outputs", "C_results.json")))["C2"]
labs = []
for k in range(6):
    d = [r["n500"] for r in C2 if r["run_id"].startswith(f"C2|set{k}_D|")]
    n = [r["n500"] for r in C2 if r["run_id"].startswith(f"C2|set{k}_none|")]
    md, sd = mean_ci(d); mn, sn = mean_ci(n); diff = md - mn; se = (sd ** 2 + sn ** 2) ** 0.5
    dot(a, 6 - k, (diff, diff - Z * se, diff + Z * se), COL["ecm"], horiz=True)
    labs.append(f"Set {k + 1}")
d = [r["n500"] for r in C2 if "_D|" in r["run_id"]]; n = [r["n500"] for r in C2 if "_none|" in r["run_id"]]
md, sd = mean_ci(d); mn, sn = mean_ci(n); diff = md - mn; se = (sd ** 2 + sn ** 2) ** 0.5
dot(a, 0, (diff, diff - Z * se, diff + Z * se), "black", horiz=True, marker="D")
a.axvline(0, color=GRAY, lw=1)
a.set_yticks(range(7)); a.set_yticklabels(["Pooled"] + labs[::-1])
a.set_xlabel("Targets reached by generation 500,\ncorrection minus no correction")
a.set_title("Six new five-target sets", loc="left"); panel(a, "A", dx=-0.25)

a = fig.add_subplot(gs[1, 0])
Dr = O("D_results.json")["1.0"]
std = [mci(n500(arm(A, "A|D|s1.0|"))), mci(n500(arm(A, "A|none|s1.0|")))]
D = load("D")
chr_ = [mci(n500(arm(D, "D|S5char_D|s1.0|"))), mci(n500(arm(D, "D|S5char_none|s1.0|")))]
for j, (lab, (vd, vn)) in enumerate((("Standard fitness", std), ("Character similarity\nonly", chr_))):
    dot(a, j - 0.12, vd, COL["ecm"], "Correction" if j == 0 else None)
    dot(a, j + 0.12, vn, COL["no"], "No correction" if j == 0 else None)
a.set_xticks([0, 1]); a.set_xticklabels(["Standard fitness", "Character similarity\nonly"]); a.set_xlim(-0.5, 1.5)
a.set_ylim(0, 3); a.set_ylabel("Targets reached by generation 500")
a.set_title("Fitness function, reference set", loc="left"); a.legend(loc="upper left"); panel(a, "C")

a = fig.add_subplot(gs[:, 1])
C1 = sorted(C["C1"]["targets"], key=lambda r: r["resp500"])
for i, r in enumerate(C1):
    col = COL["no"] if r["tag"] in ("m", "asis") else COL["ecm"]
    a.errorbar(r["resp500"], i, xerr=[[r["resp500"] - r["lo"]], [r["hi"] - r["resp500"]]], fmt="o", color=col, ms=5,
               mec="white", mew=1.0, capsize=2)
a.axvline(0, color=GRAY, lw=1)
a.set_yticks(range(len(C1)))
a.set_yticklabels([f"{r['target']}{' (as written)' if r['tag']=='asis' else ' (respelled)' if r['tag']=='r' else ' (word missing)' if r['tag']=='m' else ''}" for r in C1], fontsize=7.5)
a.set_xlabel("Proportion reaching the target by generation 500,\ncorrection minus no correction")
a.set_title("34 targets searched singly", loc="left"); panel(a, "B", dx=-0.2)
finish(fig, os.path.join(OUT, "fig7_generality.png"))

# ---------------------------------------------------------------- Fig. 8 retention
B = load("B")
fig, a = plt.subplots(1, 1, figsize=(7.4, 4.8))
cells = [("S5_niche", "All five,\ntarget-specific"), ("S4_niche", "Without 16,\ntarget-specific"),
         ("S5_global", "All five,\nglobal"), ("S4_global", "Without 16,\nglobal")]
for j, (c, lab) in enumerate(cells):
    for dx, k, col, name in ((-0.13, "D", COL["ecm"], "Correction"), (0.13, "none", COL["no"], "No correction")):
        dot(a, j + dx, mci([r["n500"] for r in B if r["run_id"].startswith(f"B|{c}_{k}|")]), col, name if j == 0 else None)
a.set_xticks(range(4)); a.set_xticklabels([l for _, l in cells], fontsize=9.5); a.set_xlim(-0.5, 3.5)
a.set_ylabel("Targets reached by generation 500"); a.set_ylim(0, 1.6)
a.legend(loc="upper right")
finish(fig, os.path.join(OUT, "fig8_retention.png"))
print("ok")
