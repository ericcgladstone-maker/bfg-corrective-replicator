"""Iteration 5 figure: fig6_restricted_it5.png, the restricted-corrector figure (main-text Fig. 6) with panel D,
the random-veto control (outputs/RV_results.json). Panels A to C are drawn exactly as in make_figures_it4.fig5."""
import os
import matplotlib.pyplot as plt
import make_figures_it4 as m4
from make_figures_it4 import COL, GRAY, O, load, mci, dot, panel, OUT


def fig6():
    A = load("A"); arm = lambda key: [r["n500"] for r in A if key in r["run_id"]]
    fig = plt.figure(figsize=(12.4, 13.6), layout="constrained")
    top, mid, bot = fig.subfigures(3, 1, height_ratios=[1.0, 1.05, 0.95], hspace=0.05)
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
    a = mid.add_subplot(1, 1, 1)
    Ai = O("A_interaction_posthoc.json"); H = O("H_results.json"); X = O("HX_results.json")
    rows = [("Reference set, default dictionary, 13 as written (panel A)", (Ai["interaction"], Ai["paired_lo"], Ai["paired_hi"]), COL["ecm"], "o"),
            ("Reference set, default dictionary, 13 as written, new seeds", X["HA"]["interaction"], COL["ecm"], "o"),
            ("Reference set, default dictionary, 13 respelled", X["HW"]["interaction"], GRAY, "o"),
            ("Reference set, general word list, 13 respelled", X["HR"]["interaction"], GRAY, "o")]
    for k in range(6):
        p_ = H["per_set"][f"H{k}"]
        rows.append((f"Set {k + 1}, general word list  [{', '.join(str(t) for t in p_['peaks'])}]", p_["interaction"], GRAY, "o"))
    rows.append(("Sets 1 to 6, fixed-effect pooled", H["across_sets"]["fixed_effect"], COL["ecm"], "D"))
    n = len(rows)
    for j, (lab, v, col, mk) in enumerate(rows):
        if isinstance(v, dict): v = (v["est"], v["lo"], v["hi"])
        dot(a, n - 1 - j, v, col, marker=mk, horiz=True)
    a.axvline(0, color=GRAY, lw=1)
    a.set_yticks(range(n)); a.set_yticklabels([r[0] for r in rows][::-1], fontsize=9.5)
    a.set_xlabel("Interaction: full − introductions only − restorations only + none (targets per run)")
    a.set_title("Restoration × introduction interaction, 120 seeds per configuration, multiplier 1.0", loc="left")
    mid.text(0.012, 0.985, "C", transform=mid.transSubfigure, fontsize=14, fontweight="bold", va="top", ha="left")
    a = bot.add_subplot(1, 1, 1)
    RV = O("RV_results.json"); C = RV["configs"]
    rows = [("Reference set, default dictionary, 13 as written, new seeds", "HA")] + \
           [(f"Set {k + 1}, general word list", f"H{k}") for k in range(6)] + [("Sets 1 to 6, fixed-effect pooled", "pooled")]
    n = len(rows)
    for j, (lab, key) in enumerate(rows):
        for dy, k, col, mk, name in ((0.15, "dR", GRAY, "o", "Restorations only − random veto at matched rate"),
                                     (-0.15, "dI", COL["accent"], "s", "Introductions only − random veto at matched rate")):
            if key == "pooled":
                p = RV["pooled"][k]; v = (p["fe"], p["fe_lo"], p["fe_hi"]); mk = "D"
            else:
                e = C[key][k]; v = (e["est"], e["lo"], e["hi"])
            dot(a, n - 1 - j + dy, v, col, name if j == 0 else None, marker=mk, horiz=True)
    a.axvline(0, color=GRAY, lw=1)
    a.set_yticks(range(n)); a.set_yticklabels([r[0] for r in rows][::-1], fontsize=9.5)
    a.set_xlabel("Difference in targets reached by generation 500, paired by seed (targets per run)")
    a.set_title("Restricted correctors versus random thinning at matched replacement rate, 120 seeds per configuration", loc="left")
    bot.legend(*a.get_legend_handles_labels(), loc="outside lower center", ncol=2, fontsize=9.5, frameon=False)
    bot.text(0.012, 0.985, "D", transform=bot.transSubfigure, fontsize=14, fontweight="bold", va="top", ha="left")
    fig.savefig(os.path.join(OUT, "fig6_restricted_it5.png"), dpi=300); plt.close(fig)


if __name__ == "__main__":
    fig6()
