"""Iteration 4 figures, rendered from outputs/*_results.json and data/<block>/summary.csv.
fig5_restricted_it4.png  Block A restricted correctors (A, B) and the restoration x introduction interaction across
                         configurations and target sets (C): Block A, HA, HW, HR, H0 to H5, fixed-effect pooled H0 to H5.
fig7_generality_it4.png  Fig. 7 with the H full-correction comparisons added to panel A (120 runs per condition per set).
fig8_retention_it4.png   Retention architecture: Block B (A) and Experiment G correction effects by set and architecture (B)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(REV), "analysis"))
import pubfig
from pubfig import COL, panel, finish
import matplotlib.pyplot as plt
from it2lib import load, mean_ci, Z

pubfig.apply(); plt.rcParams["axes.axisbelow"] = True
OUT = os.path.join(REV, "figures"); GRAY = COL["gray"]
O = lambda n: json.load(open(os.path.join(REV, "outputs", n)))


def mci(x):
    m, se = mean_ci(x); return m, m - Z * se, m + Z * se


def dot(a, x, v, col, label=None, marker="o", horiz=False, ms=8):
    m, lo, hi = v
    kw = dict(fmt=marker, color=col, ms=ms, mec="white", mew=1.5, capsize=3, label=label)
    if horiz: a.errorbar(m, x, xerr=[[m - lo], [hi - m]], **kw)
    else: a.errorbar(x, m, yerr=[[m - lo], [hi - m]], **kw)


def fig5():
    A = load("A"); arm = lambda key: [r["n500"] for r in A if key in r["run_id"]]
    fig = plt.figure(figsize=(12.4, 9.8), layout="constrained")
    top, bot = fig.subfigures(2, 1, height_ratios=[1.0, 1.05], hspace=0.06)
    gs = top.add_gridspec(1, 2, width_ratios=[1.35, 1.0])
    arms1 = [("D", "Full correction"), ("DmN", "No non-target\nintroductions*"), ("Drev", "No exact\nreturns"),
             ("Ionly", "Introductions only\n(no restorations)"), ("DmT", "No target-word\nintroductions*"),
             ("Ronly", "Restorations only"), ("none", "No correction")]
    for p, (s, arms, title) in enumerate((("1.0", arms1, "Mutation multiplier 1.0, 120 runs per arm"),
                                           ("0.5", [x for x in arms1 if x[0] in ("D", "Drev", "DmT", "Ronly", "none")],
                                            "Multiplier 0.5, 60 runs per arm"))):
        a = top.add_subplot(gs[0, p])
        for j, (k, lab) in enumerate(arms):
            col = COL["no"] if k == "none" else COL["ecm"] if k == "D" else GRAY
            dot(a, len(arms) - 1 - j, mci(arm(f"A|{k}|s{s}|")), col, horiz=True)
        a.set_yticks(range(len(arms))); a.set_yticklabels([l for _, l in arms][::-1], fontsize=9.5)
        a.set_xlabel("Targets reached by generation 500"); a.set_title(title, loc="left"); a.set_xlim(0.4, 1.6)
        panel(a, "AB"[p], dx=-0.36 if p == 0 else -0.42)
    a = bot.add_subplot(1, 1, 1)
    Ai = O("A_interaction_posthoc.json"); H = O("H_results.json"); X = O("HX_results.json")
    rows = [("Reference set, default dictionary, 13 as written (panel A)", (Ai["interaction"], Ai["paired_lo"], Ai["paired_hi"]), COL["ecm"], "o"),
            ("Reference set, default dictionary, 13 as written, new seeds", X["HA"]["interaction"], COL["ecm"], "o"),
            ("Reference set, default dictionary, 13 respelled", X["HW"]["interaction"], GRAY, "o"),
            ("Reference set, general word list, 13 respelled", X["HR"]["interaction"], GRAY, "o")]
    for k in range(6):
        p_ = H["per_set"][f"H{k}"]
        rows.append((f"Set {k + 1}, general word list  [{', '.join(str(t) for t in p_['peaks'])}]", p_["interaction"], GRAY, "o"))
    fe = H["across_sets"]["fixed_effect"]
    rows.append(("Sets 1 to 6, fixed-effect pooled", fe, COL["ecm"], "D"))
    n = len(rows)
    for j, (lab, v, col, mk) in enumerate(rows):
        if isinstance(v, dict): v = (v["est"], v["lo"], v["hi"])
        dot(a, n - 1 - j, v, col, marker=mk, horiz=True)
    a.axvline(0, color=GRAY, lw=1)
    a.set_yticks(range(n)); a.set_yticklabels([r[0] for r in rows][::-1], fontsize=9.5)
    a.set_xlabel("Interaction: full − introductions only − restorations only + none (targets per run)")
    a.set_title("Restoration × introduction interaction, 120 seeds per configuration, multiplier 1.0", loc="left")
    bot.text(0.012, 0.985, "C", transform=bot.transSubfigure, fontsize=14, fontweight="bold", va="top", ha="left")
    fig.savefig(os.path.join(OUT, "fig5_restricted_it4.png"), dpi=300); plt.close(fig)


def fig8():
    B = load("B"); G = O("G_results.json"); Gr = load("G")
    fig = plt.figure(figsize=(12.4, 9.0))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1.0], height_ratios=[1, 1], wspace=0.32, hspace=0.42)
    ax = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, :]), fig.add_subplot(gs[0, 1])]
    a = ax[0]
    cells = [("S5_niche", "All five,\ntarget-specific"), ("S4_niche", "Without 16,\ntarget-specific"),
             ("S5_global", "All five,\nglobal"), ("S4_global", "Without 16,\nglobal")]
    for j, (c, lab) in enumerate(cells):
        for dx, k, col, name in ((-0.13, "D", COL["ecm"], "Correction"), (0.13, "none", COL["no"], "No correction")):
            dot(a, j + dx, mci([r["n500"] for r in B if r["run_id"].startswith(f"B|{c}_{k}|")]), col, name if j == 0 else None)
    a.set_xticks(range(4)); a.set_xticklabels([l for _, l in cells], fontsize=8.5); a.set_xlim(-0.5, 3.5)
    a.set_ylabel("Targets reached by generation 500"); a.set_ylim(0, 1.6); a.legend(loc="upper right")
    a.set_title("Reference set", loc="left"); panel(a, "A")
    a = ax[1]
    order = [("G1", "G1"), ("G3", "G3"), ("G2", "G2"), ("G4", "G4"), ("G5", "G5"), ("GK", "GK")]
    h = f"h{G['primary_horizon']}"
    for j, (s, lab) in enumerate(order):
        for dx, sel, col, mk, name in ((-0.13, "niche", COL["ecm"], "o", "Target-specific retention"), (0.13, "global", COL["no"], "s", "Global selection")):
            v = G["sets"][s][h][sel]["any_reached"]
            dot(a, j + dx, (v["diff"], v["lo"], v["hi"]), col, name if j == 0 else None, marker=mk)
    a.axhline(0, color=GRAY, lw=1); a.axvline(4.5, color=GRAY, lw=0.8, ls=":")
    a.set_xticks(range(len(order))); a.set_xticklabels([l for _, l in order], fontsize=9.5); a.set_xlim(-0.5, 5.5)
    a.set_ylim(-0.25, 0.75)
    a.set_ylabel(f"Correction minus no correction,\nproportion reaching a target by {G['primary_horizon']}")
    a.legend(loc="upper left", fontsize=9, ncol=2, handletextpad=0.3, columnspacing=0.8)
    a.set_title("Five-target sets", loc="left")
    panel(a, "C", dx=-0.075, dy=1.08)
    a = ax[2]
    import numpy as np
    gens = np.arange(0, 1001, 5)
    for k, col, name in (("D", COL["ecm"], "Correction"), ("none", COL["no"], "No correction")):
        rs = [r for r in Gr if r["arm"] in (f"G1_global_{k}", f"G3_global_{k}")]
        ft = [min(r["first"].values()) if r["first"] else 10 ** 9 for r in rs]
        a.plot(gens, [sum(1 for t in ft if t < g) / len(ft) for g in gens], color=col, lw=2, label=name)
    a.axvline(G["primary_horizon"], color=GRAY, lw=0.8, ls=":")
    a.set_xlabel("Generation"); a.set_ylabel("Proportion reaching a target")
    a.set_xlim(0, 1000); a.set_ylim(0, 0.6); a.legend(loc="upper left", fontsize=9)
    a.set_title("Global selection, G1 and G3", loc="left"); panel(a, "B", dx=-0.2)
    finish(fig, os.path.join(OUT, "fig8_retention_it4.png"))


def fig7():
    A = load("A"); n500 = lambda rows: [r["n500"] for r in rows]; arm = lambda rows, key: [r for r in rows if key in r["run_id"]]
    import numpy as np
    # ---------------------------------------------------------------- Fig. 7 generality
    C = O("C_results.json")
    C2 = load("C2")
    fig = plt.figure(figsize=(12.4, 8.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.15], height_ratios=[1, 1], wspace=0.42, hspace=0.42)
    a = fig.add_subplot(gs[0, 0])
    Hr = load("H")
    def dd(d, n):
        md, sd = mean_ci(d); mn, sn = mean_ci(n); diff = md - mn; se = (sd ** 2 + sn ** 2) ** 0.5
        return diff, diff - Z * se, diff + Z * se
    for k in range(6):
        dot(a, 6 - k + 0.15, dd([r["n500"] for r in C2 if r["run_id"].startswith(f"C2|set{k}_D|")],
                                [r["n500"] for r in C2 if r["run_id"].startswith(f"C2|set{k}_none|")]), GRAY, "40 runs per condition" if k == 0 else None, horiz=True, ms=6)
        dot(a, 6 - k - 0.15, dd([r["n500"] for r in Hr if r["arm"] == f"H{k}_D"], [r["n500"] for r in Hr if r["arm"] == f"H{k}_none"]),
            COL["ecm"], "120 runs per condition" if k == 0 else None, horiz=True, ms=6)
    dot(a, 0.15, dd([r["n500"] for r in C2 if "_D|" in r["run_id"]], [r["n500"] for r in C2 if "_none|" in r["run_id"]]), GRAY, horiz=True, marker="D", ms=6)
    NEWH = [f"H{k}" for k in range(6)]
    dot(a, -0.15, dd([r["n500"] for r in Hr if r["arm"] in [f"{s}_D" for s in NEWH]], [r["n500"] for r in Hr if r["arm"] in [f"{s}_none" for s in NEWH]]),
        COL["ecm"], horiz=True, marker="D", ms=6)
    a.axvline(0, color=GRAY, lw=1)
    a.set_yticks(range(7)); a.set_yticklabels(["Pooled"] + [f"Set {k + 1}" for k in range(6)][::-1])
    a.set_xlabel("Targets reached by generation 500,\ncorrection minus no correction")
    a.set_ylim(-0.5, 7.7); a.legend(loc="upper right", fontsize=8.5, ncol=2, handletextpad=0.3, columnspacing=0.8)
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
    finish(fig, os.path.join(OUT, "fig7_generality_it4.png"))


if __name__ == "__main__":
    fig5()
    fig7()
    if os.path.exists(os.path.join(REV, "outputs", "G_results.json")):
        fig8()
    print("ok")
