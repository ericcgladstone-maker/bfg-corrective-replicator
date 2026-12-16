"""Experiment H analysis, written before the H results were examined (plan: docs/20_Iteration4_PLAN_2026-12-12.md).
Outcome Y = number of the set's targets reached by generation 500. Arms D, Ronly (restorations only), Ionly
(introductions only), none; one seed per (set, replicate) shared across arms.
Writes outputs/H_results.json."""
import json, math, os, statistics as st
from it2lib import load, REV, Z, newcombe

T975 = {5: 2.570581835636314, 4: 2.776445105197793}
ARMS = ("D", "Ionly", "Ronly", "none")
NEW = [f"H{k}" for k in range(6)]


def paired(c):
    m = st.mean(c); se = st.stdev(c) / len(c) ** 0.5
    return {"est": round(m, 3), "lo": round(m - Z * se, 3), "hi": round(m + Z * se, 3), "se": round(se, 4), "n": len(c)}


def welch(a, b):
    ma, mb = st.mean(a), st.mean(b)
    se = (st.variance(a) / len(a) + st.variance(b) / len(b)) ** 0.5
    d = ma - mb
    return {"a": round(ma, 3), "b": round(mb, 3), "diff": round(d, 3), "lo": round(d - Z * se, 3), "hi": round(d + Z * se, 3)}


def main():
    rows = load("H")
    sets = {}
    for r in rows:
        name, arm = r["arm"].split("_", 1)
        rep = r["run_id"].split("|")[3]
        sets.setdefault(name, {"peaks": r["peaks_l"], "by": {}})["by"].setdefault(rep, {})[arm] = r
    out = {"per_set": {}, "n_runs": len(rows)}
    for name, S in sorted(sets.items()):
        keys = sorted(k for k, v in S["by"].items() if all(a in v for a in ARMS))
        Y = {a: [S["by"][k][a]["n500"] for k in keys] for a in ARMS}
        c = [Y["D"][j] - Y["Ionly"][j] - Y["Ronly"][j] + Y["none"][j] for j in range(len(keys))]
        res = {"peaks": S["peaks"], "n_seeds": len(keys), "means": {a: round(st.mean(v), 3) for a, v in Y.items()},
               "interaction": paired(c),
               "effects": {a: welch(Y[a], Y["none"]) for a in ("D", "Ionly", "Ronly")}}
        mn = st.mean(Y["none"])
        res["ratio"] = ({"Ronly": round(st.mean(Y["Ronly"]) / mn, 3), "Ionly": round(st.mean(Y["Ionly"]) / mn, 3),
                         "product": round(st.mean(Y["Ronly"]) * st.mean(Y["Ionly"]) / mn ** 2, 3),
                         "D": round(st.mean(Y["D"]) / mn, 3)} if mn > 0 else None)
        res["independent_facilitation"] = {a: res["effects"][a]["lo"] > 0 for a in ("Ionly", "Ronly")}
        per = {}
        gain = loss = neutral = 0.0
        for t in S["peaks"]:
            h = {a: [1 if (t in S["by"][k][a]["first"] and S["by"][k][a]["first"][t] < 500) else 0 for k in keys] for a in ARMS}
            ct = [h["D"][j] - h["Ionly"][j] - h["Ronly"][j] + h["none"][j] for j in range(len(keys))]
            pd, pn = st.mean(h["D"]), st.mean(h["none"])
            cls = "gain" if pd > pn else ("loss" if pd < pn else "neutral")
            per[str(t)] = {"counts": {a: sum(v) for a, v in h.items()}, "class": cls, "interaction": paired(ct),
                           "D_vs_none": newcombe(sum(h["D"]), len(keys), sum(h["none"]), len(keys)),
                           "Ionly_vs_none": newcombe(sum(h["Ionly"]), len(keys), sum(h["none"]), len(keys)),
                           "Ronly_vs_none": newcombe(sum(h["Ronly"]), len(keys), sum(h["none"]), len(keys))}
            v = st.mean(ct)
            if cls == "gain": gain += v
            elif cls == "loss": loss += v
            else: neutral += v
        res["per_target"] = per
        res["decomposition"] = {"gain_targets": round(gain, 3), "loss_targets": round(loss, 3), "neutral_targets": round(neutral, 3)}
        res["replicates"] = res["interaction"]["lo"] > 0
        out["per_set"][name] = res

    # cross-set estimates over the six new sets (HR excluded by design)
    est = [out["per_set"][s]["interaction"]["est"] for s in NEW if s in out["per_set"]]
    ses = [out["per_set"][s]["interaction"]["se"] for s in NEW if s in out["per_set"]]
    if len(est) == 6:
        w = [1 / s ** 2 for s in ses]
        fe = sum(wi * e for wi, e in zip(w, est)) / sum(w); fe_se = (1 / sum(w)) ** 0.5
        Q = sum(wi * (e - fe) ** 2 for wi, e in zip(w, est)); k = len(est)
        tau2 = max(0.0, (Q - (k - 1)) / (sum(w) - sum(wi ** 2 for wi in w) / sum(w)))
        wr = [1 / (s ** 2 + tau2) for s in ses]
        re_ = sum(wi * e for wi, e in zip(wr, est)) / sum(wr); re_se = (1 / sum(wr)) ** 0.5
        um = st.mean(est); usd = st.stdev(est)
        from math import erf
        p_Q = None
        try:
            from scipy.stats import chi2
            p_Q = round(float(chi2.sf(Q, k - 1)), 4)
        except Exception:
            pass
        loo = {}
        for drop in range(6):
            e2 = [e for i, e in enumerate(est) if i != drop]
            m2, s2 = st.mean(e2), st.stdev(e2) / len(e2) ** 0.5
            loo[NEW[drop]] = {"mean": round(m2, 3), "lo": round(m2 - T975[4] * s2, 3), "hi": round(m2 + T975[4] * s2, 3)}
        out["across_sets"] = {
            "set_estimates": dict(zip(NEW, est)),
            "fixed_effect": {"est": round(fe, 3), "lo": round(fe - Z * fe_se, 3), "hi": round(fe + Z * fe_se, 3)},
            "unweighted_t": {"est": round(um, 3), "lo": round(um - T975[5] * usd / 6 ** 0.5, 3), "hi": round(um + T975[5] * usd / 6 ** 0.5, 3)},
            "random_effects": {"est": round(re_, 3), "lo": round(re_ - Z * re_se, 3), "hi": round(re_ + Z * re_se, 3),
                               "tau2": round(tau2, 4), "Q": round(Q, 3), "Q_df": k - 1, "Q_p": p_Q,
                               "prediction_lo": round(re_ - T975[4] * (tau2 + re_se ** 2) ** 0.5, 3),
                               "prediction_hi": round(re_ + T975[4] * (tau2 + re_se ** 2) ** 0.5, 3)},
            "n_positive": sum(e > 0 for e in est),
            "n_ci_above_0": sum(out["per_set"][s]["interaction"]["lo"] > 0 for s in NEW),
            "n_ci_below_0": sum(out["per_set"][s]["interaction"]["hi"] < 0 for s in NEW),
            "leave_one_out_t": loo,
            "decomposition_sum": {c: round(sum(out["per_set"][s]["decomposition"][c] for s in NEW), 3)
                                  for c in ("gain_targets", "loss_targets", "neutral_targets")},
            "n_sets_independent_facilitation": {a: sum(out["per_set"][s]["independent_facilitation"][a] for s in NEW) for a in ("Ionly", "Ronly")},
        }
        A = out["across_sets"]
        if A["unweighted_t"]["lo"] > 0 and A["n_positive"] >= 5 and A["n_ci_below_0"] == 0:
            verdict = "general across the sampled close-cluster configurations"
        elif A["fixed_effect"]["lo"] > 0:
            verdict = "conditional"
        else:
            verdict = "not supported beyond the reference set"
        A["verdict_by_plan"] = verdict
    if "HR" in out["per_set"]:
        out["HR_replicates_reference"] = out["per_set"]["HR"]["interaction"]["lo"] > 0
    json.dump(out, open(os.path.join(REV, "outputs", "H_results.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    o = main()
    for s, r in o["per_set"].items():
        print(s, r["peaks"], r["means"], "I", r["interaction"], "decomp", r["decomposition"], "indep", r["independent_facilitation"])
    print(json.dumps(o.get("across_sets", {}), indent=1))
    print("HR replicates:", o.get("HR_replicates_reference"))
