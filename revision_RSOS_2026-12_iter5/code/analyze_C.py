"""Block C analysis (plan section 3, Block C, and addenda 1 and 2).

C1: per-target responsiveness (attainment by 500 with correction minus without, dictionary U), its
association with prespecified target covariates (exploratory, targets are the unit).
C2: new close-cluster five-target sets, correction effect on targets attained, and agreement of each
member's in-set effect with its C1 single-target effect.
Writes outputs/C_results.json.
"""
import json, os, re, sys
import numpy as np
from it2lib import REV, load, diff, newcombe

FEAT = {f["idx"]: f for f in json.load(open(os.path.join(REV, "outputs", "target_features.json")))["features"]}
COVS = ["n_chars", "n_words", "mean_word_len", "restore_mean_U", "lateral_mean_U", "best_seed_fitness", "n_missing_U"]


def rank(x):
    x = np.asarray(x, float)
    o = x.argsort(kind="mergesort")
    r = np.empty(len(x))
    r[o] = np.arange(len(x))
    for v in np.unique(x):  # average ties
        m = x == v
        r[m] = r[m].mean()
    return r


def spearman(x, y, nperm=5000, seed=1):
    rx, ry = rank(x), rank(y)
    rho = float(np.corrcoef(rx, ry)[0, 1])
    rng = np.random.default_rng(seed)
    perm = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(nperm)])
    return {"rho": round(rho, 3), "p_perm": round(float((np.abs(perm) >= abs(rho) - 1e-12).mean()), 4), "n": len(x)}


def c1():
    rows = load("C1")
    cells = {}
    for r in rows:
        m = re.match(r"C1\|t(\d+)([a-z]*)_(D|none)\|", r["run_id"])
        t, tag, arm = int(m.group(1)), m.group(2), m.group(3)
        g = r["first"].get(t)
        c = cells.setdefault((t, tag), {"D": [], "none": []})
        c[arm].append(g)
    out = []
    for (t, tag), c in sorted(cells.items()):
        a5 = [1 if g is not None and g < 500 else 0 for g in c["D"]]
        b5 = [1 if g is not None and g < 500 else 0 for g in c["none"]]
        a10 = [1 if g is not None else 0 for g in c["D"]]
        b10 = [1 if g is not None else 0 for g in c["none"]]
        nc = newcombe(sum(a5), len(a5), sum(b5), len(b5))
        f = FEAT[t]
        rec = {"target": t, "tag": tag or "c", "n": len(a5), "D500": sum(a5), "none500": sum(b5),
               "resp500": nc["diff"], "lo": nc["lo"], "hi": nc["hi"],
               "D1000": sum(a10), "none1000": sum(b10), "resp1000": round((sum(a10) - sum(b10)) / len(a10), 3),
               "baseline_none500": round(sum(b5) / len(b5), 3)}
        rec.update({k: f[k] for k in COVS})
        if tag == "r":  # respelled 13: honourable -> honorable, now fully covered by U
            rec["n_missing_U"] = 0
            rec["restore_mean_U"] = None  # not recomputed for the respelled string
            rec["lateral_mean_U"] = None
            # honorable has one character fewer than honourable (review R7)
            rec["n_chars"] = f["n_chars"] - 1
            rec["mean_word_len"] = round((f["mean_word_len"] * f["n_words"] - 1) / f["n_words"], 4)
        out.append(rec)
    # association analysis: one row per target string; covered targets (tag c, r) primary
    prim = [r for r in out if r["tag"] in ("c", "r")]
    allr = [r for r in out if r["tag"] in ("c", "r", "m")]
    assoc = {}
    for name, S in (("covered", prim), ("covered_plus_M", allr)):
        assoc[name] = {}
        for k in COVS + ["baseline_none500"]:
            S2 = [r for r in S if r[k] is not None]
            if len({r[k] for r in S2}) < 3:
                continue
            assoc[name][k] = spearman([r[k] for r in S2], [r["resp500"] for r in S2])
    # weighted regression (exploratory): responsiveness on standardized covariates, weights 1/var
    S = [r for r in prim if r["restore_mean_U"] is not None]
    X = np.array([[r[k] for k in ("n_chars", "restore_mean_U", "best_seed_fitness")] for r in S], float)
    X = (X - X.mean(0)) / X.std(0)
    X = np.column_stack([np.ones(len(S)), X])
    y = np.array([r["resp500"] for r in S])
    v = np.array([max(((r["hi"] - r["lo"]) / (2 * 1.96)) ** 2, 1e-4) for r in S])
    Wt = np.diag(1 / v)
    XtWX = X.T @ Wt @ X
    beta = np.linalg.solve(XtWX, X.T @ Wt @ y)
    resid = y - X @ beta
    s2 = float(resid @ Wt @ resid) / max(len(y) - X.shape[1], 1)
    se = np.sqrt(np.diag(np.linalg.inv(XtWX)) * max(s2, 1.0))
    reg = {"terms": ["intercept", "n_chars_z", "restore_mean_U_z", "best_seed_fitness_z"],
           "beta": [round(float(b), 3) for b in beta], "se": [round(float(s), 3) for s in se], "n_targets": len(S),
           "note": "weighted least squares, weights 1/var of the Newcombe interval half-width, SE inflated by residual dispersion when above 1"}
    pooled = {}
    for name, S in (("covered", prim), ("M", [r for r in out if r["tag"] == "m"])):
        k1, n1 = sum(r["D500"] for r in S), sum(r["n"] for r in S)
        k2 = sum(r["none500"] for r in S)
        pooled[name] = newcombe(k1, n1, k2, n1)
        pooled[name]["n_targets"] = len(S)
        pooled[name]["n_positive_interval"] = sum(1 for r in S if r["lo"] > 0)
        pooled[name]["n_negative_interval"] = sum(1 for r in S if r["hi"] < 0)
    return out, assoc, reg, pooled


def c2(c1rows):
    rows = load("C2")
    sets = {}
    for r in rows:
        m = re.match(r"C2\|set(\d+)_(D|none)\|", r["run_id"])
        k, arm = int(m.group(1)), m.group(2)
        sets.setdefault(k, {"D": [], "none": [], "peaks": r["peaks_l"]})[arm].append(r)
    single = {r["target"]: r["resp500"] for r in c1rows if r["tag"] == "c"}
    res, pairs = {}, []
    for k, s in sorted(sets.items()):
        d = diff([r["n500"] for r in s["D"]], [r["n500"] for r in s["none"]])
        per = {}
        for t in s["peaks"]:
            a = sum(1 for r in s["D"] if t in r["first"] and r["first"][t] < 500)
            b = sum(1 for r in s["none"] if t in r["first"] and r["first"][t] < 500)
            per[t] = newcombe(a, len(s["D"]), b, len(s["none"]))
            if t in single:
                pairs.append((single[t], per[t]["diff"], k, t))
        res[k] = {"peaks": s["peaks"], "targets_attained": d, "per_target": per}
    agree = spearman([p[0] for p in pairs], [p[1] for p in pairs]) if len(pairs) > 3 else None
    allD = [r["n500"] for s in sets.values() for r in s["D"]]
    alln = [r["n500"] for s in sets.values() for r in s["none"]]
    return res, {"pairs": pairs, "spearman_single_vs_inset": agree, "pooled_sets": diff(allD, alln),
                 "sets_positive_interval": sum(1 for v in res.values() if v["targets_attained"]["lo"] > 0),
                 "sets_negative_interval": sum(1 for v in res.values() if v["targets_attained"]["hi"] < 0)}


def main():
    out = {}
    have = lambda b: os.path.exists(os.path.join(REV, "data", b, "summary.csv"))
    c1rows = []
    if have("C1"):
        c1rows, assoc, reg, pooled = c1()
        out["C1"] = {"targets": c1rows, "association": assoc, "regression": reg, "pooled": pooled}
    if have("C2"):
        res, summ = c2(c1rows)
        out["C2"] = {"sets": res, "summary": summ}
    json.dump(out, open(os.path.join(REV, "outputs", "C_results.json"), "w"), indent=1, default=str)
    if "C1" in out:
        for r in c1rows:
            print(r["target"], r["tag"], r["D500"], r["none500"], r["resp500"], [r["lo"], r["hi"]], r["n_chars"])
        print(json.dumps(out["C1"]["association"], indent=0))
        print(out["C1"]["regression"])
        print(out["C1"]["pooled"])
    if "C2" in out:
        for k, v in out["C2"]["sets"].items():
            print(k, v["peaks"], v["targets_attained"], {t: (p["k1"], p["k2"]) for t, p in v["per_target"].items()})
        print(out["C2"]["summary"])


if __name__ == "__main__":
    main()
