"""Full-precision recomputation of summary values that the prespecified scripts built from rounded intermediates
(audit R17). Written after the results. Does not change any prespecified analysis. Writes outputs/unrounded_it4.json."""
import json, os, statistics as st
from it2lib import load, REV, Z, newcombe
from analyze_H_it4 import ARMS

H, HX = load("H"), load("HX")
A = json.load(open(os.path.join(REV, "outputs", "A_interaction_posthoc.json")))


def contrasts(rows, name):
    by = {}
    for r in rows:
        nm, arm = r["arm"].split("_", 1)
        if nm == name:
            by.setdefault(r["run_id"].split("|")[3], {})[arm] = r
    keys = sorted(by)
    Y = {a: [by[k][a]["n500"] for k in keys] for a in ARMS}
    c = [Y["D"][j] - Y["Ionly"][j] - Y["Ronly"][j] + Y["none"][j] for j in range(len(keys))]
    m = st.mean(c); se = st.stdev(c) / len(c) ** 0.5
    pk = sorted({t for k in keys for a in ARMS for t in by[k][a]["first"]} | set())
    dec = {"gain": 0.0, "loss": 0.0, "neutral": 0.0}
    for t in pk:
        h = {a: [1 if (t in by[k][a]["first"] and by[k][a]["first"][t] < 500) else 0 for k in keys] for a in ARMS}
        v = st.mean([h["D"][j] - h["Ionly"][j] - h["Ronly"][j] + h["none"][j] for j in range(len(keys))])
        cls = "gain" if sum(h["D"]) > sum(h["none"]) else ("loss" if sum(h["D"]) < sum(h["none"]) else "neutral")
        dec[cls] += v
    mean = {a: st.mean(Y[a]) for a in ARMS}
    ratio = {"Ronly": mean["Ronly"] / mean["none"], "Ionly": mean["Ionly"] / mean["none"], "D": mean["D"] / mean["none"]}
    ratio["product"] = ratio["Ronly"] * ratio["Ionly"]
    return m, se, dec, ratio


out = {"sets": {}}
for s in [f"H{k}" for k in range(6)] + ["HR"]:
    m, se, dec, ratio = contrasts(H, s)
    out["sets"][s] = {"est": m, "se": se, "decomposition": dec, "ratio": ratio}
for s in ("HA", "HW"):
    m, se, dec, ratio = contrasts(HX, s)
    out["sets"][s] = {"est": m, "se": se, "decomposition": dec, "ratio": ratio}
six = [out["sets"][f"H{k}"] for k in range(6)]
w = [1 / x["se"] ** 2 for x in six]; fe = sum(wi * x["est"] for wi, x in zip(w, six)) / sum(w)
out["Q"] = sum(wi * (x["est"] - fe) ** 2 for wi, x in zip(w, six))
out["decomposition_sum"] = {c: sum(x["decomposition"][c] for x in six) for c in ("gain", "loss", "neutral")}
S = out["sets"]
d = lambda a, b: (a["est"] - b["est"], (a["se"] ** 2 + b["se"] ** 2) ** 0.5)
for nm, (a, b) in {"HA_minus_HR": ("HA", "HR"), "HA_minus_HW": ("HA", "HW"), "HW_minus_HR": ("HW", "HR")}.items():
    m, se = d(S[a], S[b]); out[nm] = [m, m - Z * se, m + Z * se]
# A + HA fixed effect from the unrounded Block A contrast
Ar = load("A")
by = {}
for r in Ar:
    p = r["run_id"].split("|")
    if p[2] == "s1.0" and p[1] in ("D", "Ionly", "Ronly", "none"):
        by.setdefault(p[3], {})[p[1]] = r["n500"]
keys = [k for k, v in by.items() if len(v) == 4]
c = [by[k]["D"] - by[k]["Ionly"] - by[k]["Ronly"] + by[k]["none"] for k in keys]
am, ase = st.mean(c), st.stdev(c) / len(c) ** 0.5
out["A_unrounded"] = [am, am - Z * ase, am + Z * ase, len(keys)]
w = [1 / ase ** 2, 1 / S["HA"]["se"] ** 2]; fe = (w[0] * am + w[1] * S["HA"]["est"]) / sum(w); fse = (1 / sum(w)) ** 0.5
out["A_plus_HA_FE"] = [fe, fe - Z * fse, fe + Z * fse]
# G: per-target global effects at 500, unconditional on pursuit
G = load("G"); pt = {}
for s in ("G1", "G2", "G3", "G4", "G5", "GK"):
    for t in (86, 45, 11, 16):
        a = [1 if (t in r["first"] and r["first"][t] < 500) else 0 for r in G if r["arm"] == f"{s}_global_D"]
        b = [1 if (t in r["first"] and r["first"][t] < 500) else 0 for r in G if r["arm"] == f"{s}_global_none"]
        if any(t in r["first"] or True for r in G if r["arm"] == f"{s}_global_D") and t in json.load(open(os.path.join(REV, "outputs", "G_results.json")))["sets"][s]["peaks"]:
            pt[f"{s}_{t}"] = [sum(a), sum(b)] + list(newcombe(sum(a), len(a), sum(b), len(b)).values())[:3]
out["G_global_per_target_500"] = pt
json.dump(out, open(os.path.join(REV, "outputs", "unrounded_it4.json"), "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in out.items() if k != "sets"}, indent=1, default=float))
print({k: (round(v["est"], 4), {c: round(x, 4) for c, x in v["ratio"].items()}) for k, v in S.items()})
