"""Rows of the iteration 4 electronic supplementary tables S11 to S14, computed from the analysis outputs
(outputs/A_interaction_posthoc.json, H_results.json, HX_results.json, G_results.json). No value is typed by hand."""
import json, os
REV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = lambda f: json.load(open(os.path.join(REV, "outputs", f)))


from decimal import Decimal, ROUND_HALF_UP


def n(v, d=3):
    """Half-up rounding of the stored value (stored values carry three decimals), with a typographic minus."""
    q = Decimal(str(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:.{d}f}"
    if s.startswith("-"):
        s = "−" + s[1:]
    return s.replace("−0.000", "0.000") if d else s.replace("−0", "0") if s == "−0" else s


def ci(est, lo, hi, d=3):
    return f"{n(est, d)} ({n(lo, d)} to {n(hi, d)})"


def tgt(peaks, respelled=False):
    return ", ".join(f"{p}r" if (respelled and p == 13) else str(p) for p in peaks)


def table_s11():
    A, H, X = O("A_interaction_posthoc.json"), O("H_results.json"), O("HX_results.json")
    rows = [["Configuration", "Full", "Introductions only", "Restorations only", "None", "Interaction (95% CI)"]]
    m = A["means"]
    rows.append(["Reference set, default dictionary, original runs", n(m["D"]), n(m["Ionly"]), n(m["Ronly"]), n(m["none"]),
                 ci(A["interaction"], A["paired_lo"], A["paired_hi"])])
    for key, lab in (("HA", "Reference set, default dictionary, new seeds"),
                     ("HW", "Reference set, default dictionary, 13 respelled")):
        r = X[key]; m = r["means"]; i = r["interaction"]
        rows.append([lab, n(m["D"]), n(m["Ionly"]), n(m["Ronly"]), n(m["none"]), ci(i["est"], i["lo"], i["hi"])])
    for k in ["HR"] + [f"H{j}" for j in range(6)]:
        r = H["per_set"][k]; m = r["means"]; i = r["interaction"]
        lab = "Reference set, general word list, 13 respelled" if k == "HR" else f"Set {int(k[1]) + 1} ({tgt(r['peaks'])})"
        rows.append([lab, n(m["D"]), n(m["Ionly"]), n(m["Ronly"]), n(m["none"]), ci(i["est"], i["lo"], i["hi"])])
    a = H["across_sets"]
    for key, lab in (("fixed_effect", "Sets 1 to 6, fixed effect"), ("unweighted_t", "Sets 1 to 6, unweighted mean (t, 5 df)"),
                     ("random_effects", "Sets 1 to 6, random effects")):
        e = a[key]; rows.append([lab, "", "", "", "", ci(e["est"], e["lo"], e["hi"])])
    return rows


def table_s12():
    H = O("H_results.json")
    rows = [["Set", "Full − none", "Restorations only − none", "Introductions only − none", "Gain targets", "Loss targets"]]
    for k in [f"H{j}" for j in range(6)] + ["HR"]:
        r = H["per_set"][k]; e = r["effects"]; dc = r["decomposition"]
        lab = "Reference, 13 respelled" if k == "HR" else f"Set {int(k[1]) + 1}"
        rows.append([lab] + [ci(e[a]["diff"], e[a]["lo"], e[a]["hi"]) for a in ("D", "Ronly", "Ionly")]
                    + [n(dc["gain_targets"]), n(dc["loss_targets"])])
    return rows


G_ORDER = ["G1", "G3", "GK", "G2", "G4", "G5"]


def table_s13():
    G = O("G_results.json"); S = G["sets"]
    rows = [["Set", "Targets", "Target-specific retention", "Global selection", "Global, time to first attainment"]]
    for s in G_ORDER:
        h = S[s]["h500"]; ni, gl = h["niche"]["any_reached"], h["global"]["any_reached"]; rm = h["global"]["rmst_first"]
        rows.append([s, tgt(S[s]["peaks"], respelled=True),
                     f"{ni['k1']} versus {ni['k2']}, {ci(ni['diff'], ni['lo'], ni['hi'])}",
                     f"{gl['k1']} versus {gl['k2']}, {ci(gl['diff'], gl['lo'], gl['hi'])}",
                     ci(rm["diff"], rm["lo"], rm["hi"], 0)])
    return rows


def table_s14():
    G = O("G_results.json"); S = G["sets"]
    pt = lambda d: ", ".join(f"{t}: {c}" for t, c in sorted(d["counts"].items(), key=lambda kv: -kv[1]))
    rows = [["Set", "Global, any target by 1,000", "Target-specific, targets reached by 1,000", "Interaction, targets reached by 1,000",
             "Pursued under global selection, correction", "Pursued under global selection, no correction"]]
    for s in G_ORDER:
        h = S[s]["h1000"]; gl = h["global"]["any_reached"]; nt = h["niche"]["targets_reached"]; it = h["interaction_targets_reached"]
        rows.append([s, ci(gl["diff"], gl["lo"], gl["hi"]), ci(nt["diff"], nt["lo"], nt["hi"]), ci(it["diff"], it["lo"], it["hi"]),
                     pt(S[s]["h500"]["global"]["pursuit_D"]), pt(S[s]["h500"]["global"]["pursuit_none"])])
    return rows


if __name__ == "__main__":
    for f in (table_s11, table_s12, table_s13, table_s14):
        print(f.__name__)
        for r in f():
            print("  |", " | ".join(r))
