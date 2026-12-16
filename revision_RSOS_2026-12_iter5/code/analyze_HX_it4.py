"""Addendum docs/24 analysis (written before any HX run). Reference set [0, 13, 16, 36, 84], 120 seeds per set.
HA: dictionary W, target 13 as written (the Block A conditions, fresh seeds). HW: dictionary W, 13 respelled.
HR (from block H): dictionary U, 13 respelled. Writes outputs/HX_results.json."""
import json, os, statistics as st
from it2lib import load, REV, Z, newcombe
from analyze_H_it4 import paired, welch, ARMS


def summarize(rows, name):
    by = {}
    for r in rows:
        nm, arm = r["arm"].split("_", 1)
        if nm == name:
            by.setdefault(r["run_id"].split("|")[3], {})[arm] = r
    keys = sorted(k for k, v in by.items() if all(a in v for a in ARMS))
    Y = {a: [by[k][a]["n500"] for k in keys] for a in ARMS}
    c = [Y["D"][j] - Y["Ionly"][j] - Y["Ronly"][j] + Y["none"][j] for j in range(len(keys))]
    per = {}
    for t in (0, 13, 16, 36, 84):
        h = {a: [1 if (t in by[k][a]["first"] and by[k][a]["first"][t] < 500) else 0 for k in keys] for a in ARMS}
        per[str(t)] = {"counts": {a: sum(v) for a, v in h.items()},
                       "interaction": paired([h["D"][j] - h["Ionly"][j] - h["Ronly"][j] + h["none"][j] for j in range(len(keys))])}
    return {"n_seeds": len(keys), "means": {a: round(st.mean(v), 3) for a, v in Y.items()}, "interaction": paired(c),
            "effects": {a: welch(Y[a], Y["none"]) for a in ("D", "Ionly", "Ronly")}, "per_target": per}


def diff(a, b):
    d = a["est"] - b["est"]; se = (a["se"] ** 2 + b["se"] ** 2) ** 0.5
    return {"diff": round(d, 3), "lo": round(d - Z * se, 3), "hi": round(d + Z * se, 3)}


if __name__ == "__main__":
    HX = load("HX"); H = load("H")
    A = json.load(open(os.path.join(REV, "outputs", "A_interaction_posthoc.json")))
    out = {"HA": summarize(HX, "HA"), "HW": summarize(HX, "HW"), "HR": summarize(H, "HR")}
    I = {k: out[k]["interaction"] for k in ("HA", "HW", "HR")}
    out["contrasts"] = {"HA_minus_HR": diff(I["HA"], I["HR"]), "HA_minus_HW_spelling": diff(I["HA"], I["HW"]),
                        "HW_minus_HR_dictionary": diff(I["HW"], I["HR"])}
    a_se = (A["paired_hi"] - A["paired_lo"]) / (2 * Z)
    w = [1 / a_se ** 2, 1 / I["HA"]["se"] ** 2]
    fe = (w[0] * A["interaction"] + w[1] * I["HA"]["est"]) / sum(w); fse = (1 / sum(w)) ** 0.5
    out["A_plus_HA_fixed_effect"] = {"est": round(fe, 3), "lo": round(fe - Z * fse, 3), "hi": round(fe + Z * fse, 3)}
    out["HA_replicates_A"] = I["HA"]["lo"] > 0
    json.dump(out, open(os.path.join(REV, "outputs", "HX_results.json"), "w"), indent=1)
    print(json.dumps({k: out[k]["interaction"] for k in ("HA", "HW", "HR")}, indent=1))
    print(json.dumps(out["contrasts"], indent=1), out["A_plus_HA_fixed_effect"], "HA replicates:", out["HA_replicates_A"])
