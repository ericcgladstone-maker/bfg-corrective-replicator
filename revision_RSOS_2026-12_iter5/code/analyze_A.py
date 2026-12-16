"""Block A: restoration versus introduction. Writes outputs/A_results.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from it2lib import load, cell, diff, frac_retained, attained, newcombe, mean_ci, REV  # noqa

R = load("A")
S5 = [0, 13, 16, 36, 84]
out = {}
for sc in (1.0, 0.5):
    arms = sorted(set(r["arm"] for r in R if r["sc"] == sc))
    rows = {a: cell(R, arm=a, sc=lambda v, s=sc: v == s) for a in arms}
    x = {a: [r["n500"] for r in rows[a]] for a in arms}
    res = {"n": {a: len(x[a]) for a in arms}, "mean": {}, "vs_none": {}, "vs_D": {}, "frac_retained": {},
           "per_target": {}, "counts_per_run": {}, "share_two_plus": {}}
    for a in arms:
        m, se = mean_ci(x[a])
        res["mean"][a] = {"mean": round(m, 3), "se": round(se, 3)}
        res["share_two_plus"][a] = round(sum(1 for v in x[a] if v >= 2) / len(x[a]), 3)
        if a != "none":
            res["vs_none"][a] = diff(x[a], x["none"])
        if a != "D":
            res["vs_D"][a] = diff(x[a], x["D"])
        if a not in ("D", "none"):
            res["frac_retained"][a] = frac_retained(x[a], x["D"], x["none"], seed=f"it2|A|{sc}|{a}")
        res["per_target"][a] = {t: sum(attained(rows[a], t)) for t in S5}
        keys = ["restore", "intro_target", "intro_nontarget", "vetoed", "reverted_offspring_vetoed"]
        res["counts_per_run"][a] = {k: round(sum(r["counts_d"].get(k, 0) for r in rows[a]) / len(rows[a]), 1)
                                    for k in keys}
    # target 13 versus the other four, per arm, as differences from none
    res["t13_vs_none"] = {a: newcombe(sum(attained(rows[a], 13)), len(rows[a]),
                                      sum(attained(rows["none"], 13)), len(rows["none"])) for a in arms if a != "none"}
    res["others_vs_none"] = {a: diff([n - at for n, at in zip(x[a], attained(rows[a], 13))],
                                     [n - at for n, at in zip(x["none"], attained(rows["none"], 13))])
                             for a in arms if a != "none"}
    out[str(sc)] = res
json.dump(out, open(os.path.join(REV, "outputs", "A_results.json"), "w"), indent=1)
for sc, res in out.items():
    print("multiplier", sc, res["n"])
    for a, v in res["mean"].items():
        print(f"  {a:6s} mean {v['mean']:.3f}  vs none {res['vs_none'].get(a, {}).get('diff', '')} "
              f"[{res['vs_none'].get(a, {}).get('lo', '')},{res['vs_none'].get(a, {}).get('hi', '')}]  "
              f"retained {res['frac_retained'].get(a, '')}  per-target {res['per_target'][a]}  counts {res['counts_per_run'][a]}")
