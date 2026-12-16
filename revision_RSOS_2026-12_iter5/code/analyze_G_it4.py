"""Pilot P4 and Experiment G analysis, written before the P4 and G results were examined
(plan: docs/20_Iteration4_PLAN_2026-12-12.md). Writes outputs/P4_pursuit.json and outputs/G_results.json.
Pursued target of a run: the first target attained if any, otherwise the target with the highest best fitness
among survivors at the final generation (or at generation 500 for the 500-generation horizon)."""
import json, os, random, statistics as st, sys
from it2lib import load, REV, Z, newcombe, km_rmst

RESPONDERS = {77, 86, 75, 13, 11, 36, 46, 45, 64}          # single-target interval above zero (13 respelled)
NONRESPONDERS = {89, 9, 61, 10, 31, 84, 0, 7, 92, 16, 37, 60, 73, 80, 87}  # single-target difference <= 0.0625


def pursued(r, horizon):
    att = {t: g for t, g in r["first"].items() if g < horizon}
    if att:
        return min(att, key=lambda t: (att[t], t))
    best = json.loads(r["best_by_peak_500"] if horizon <= 500 else r["best_by_peak_final"])
    k = max(range(len(best)), key=lambda i: (best[i], -i))
    return r["peaks_l"][k] if best[k] > 0 else None


def n_by(r, h):
    return sum(1 for g in r["first"].values() if g < h)


def first_time(r, h):
    g = [g for g in r["first"].values() if g < h]
    return (min(g), 1) if g else (h, 0)


def rmst_diff(a, b, tau, B=4000, seed="it4|G|boot"):
    ta, tb = [first_time(r, tau) for r in a], [first_time(r, tau) for r in b]
    f = lambda d: km_rmst([x[0] for x in d], [x[1] for x in d], tau)[0]
    est = f(ta) - f(tb); rng = random.Random(seed); bs = []
    for _ in range(B):
        bs.append(f([rng.choice(ta) for _ in ta]) - f([rng.choice(tb) for _ in tb]))
    bs.sort()
    return {"a": round(f(ta), 1), "b": round(f(tb), 1), "diff": round(est, 1), "lo": round(bs[int(0.025 * B)], 1), "hi": round(bs[int(0.975 * B) - 1], 1)}


def mean_diff(a, b):
    ma, mb = st.mean(a), st.mean(b)
    se = (st.variance(a) / len(a) + st.variance(b) / len(b)) ** 0.5
    return {"a": round(ma, 3), "b": round(mb, 3), "diff": round(ma - mb, 3), "lo": round(ma - mb - Z * se, 3), "hi": round(ma - mb + Z * se, 3), "se": se}


def did(x1, x0, y1, y0):
    """(x1 - x0) - (y1 - y0) for independent cells, normal interval."""
    m = [st.mean(v) for v in (x1, x0, y1, y0)]
    se = sum(st.variance(v) / len(v) for v in (x1, x0, y1, y0)) ** 0.5
    d = (m[0] - m[1]) - (m[2] - m[3])
    return {"diff": round(d, 3), "lo": round(d - Z * se, 3), "hi": round(d + Z * se, 3)}


def pursuit_table(rows, horizon):
    c = {}
    for r in rows:
        t = pursued(r, horizon); c[str(t)] = c.get(str(t), 0) + 1
    n = len(rows)
    resp = sum(v for t, v in c.items() if t != "None" and int(t) in RESPONDERS)
    nonr = sum(v for t, v in c.items() if t != "None" and int(t) in NONRESPONDERS)
    modal = max(c.values()) if c else 0
    return {"n": n, "counts": c, "share_responder": round(resp / n, 3), "share_nonresponder": round(nonr / n, 3), "share_modal": round(modal / n, 3)}


def pilot():
    rows = load("P4"); out = {}
    for name in sorted({r["arm"].split("_")[0] for r in rows}):
        sr = [r for r in rows if r["arm"].startswith(name + "_")]
        o = {"peaks": sr[0]["peaks_l"]}
        for arm in ("D", "none"):
            a = [r for r in sr if r["arm"].endswith("_" + arm)]
            o[arm] = {"any_by_500": sum(n_by(r, 500) > 0 for r in a), "any_by_1000": sum(n_by(r, 1000) > 0 for r in a),
                      "pursuit_1000": pursuit_table(a, 1000), "pursuit_500": pursuit_table(a, 500)}
        o["pooled_pursuit_1000"] = pursuit_table(sr, 1000)
        out[name] = o
    json.dump(out, open(os.path.join(REV, "outputs", "P4_pursuit.json"), "w"), indent=1)
    return out


def confirm(primary_h):
    rows = load("G"); out = {"primary_horizon": primary_h, "sets": {}}
    for name in sorted({r["arm"].split("_")[0] for r in rows}):
        sr = [r for r in rows if r["arm"].startswith(name + "_")]
        cell = {(s, a): [r for r in sr if r["arm"] == f"{name}_{s}_{a}"] for s in ("niche", "global") for a in ("D", "none")}
        o = {"peaks": sr[0]["peaks_l"], "n": {f"{s}_{a}": len(v) for (s, a), v in cell.items()}}
        for h in (500, 1000):
            H = {}
            for s in ("niche", "global"):
                d, n = cell[(s, "D")], cell[(s, "none")]
                H[s] = {"targets_reached": mean_diff([n_by(r, h) for r in d], [n_by(r, h) for r in n]),
                        "any_reached": newcombe(sum(n_by(r, h) > 0 for r in d), len(d), sum(n_by(r, h) > 0 for r in n), len(n)),
                        "rmst_first": rmst_diff(d, n, h),
                        "per_target": {str(t): newcombe(sum(t in r["first"] and r["first"][t] < h for r in d), len(d),
                                                        sum(t in r["first"] and r["first"][t] < h for r in n), len(n)) for t in o["peaks"]},
                        "pursuit_D": pursuit_table(d, h), "pursuit_none": pursuit_table(n, h)}
                for k in ("targets_reached",):
                    H[s][k].pop("se", None)
            g, ni = cell[("global", "D")], cell[("global", "none")]
            nd, nn = cell[("niche", "D")], cell[("niche", "none")]
            H["interaction_targets_reached"] = did([n_by(r, h) for r in g], [n_by(r, h) for r in ni], [n_by(r, h) for r in nd], [n_by(r, h) for r in nn])
            H["interaction_any_reached"] = did([int(n_by(r, h) > 0) for r in g], [int(n_by(r, h) > 0) for r in ni],
                                               [int(n_by(r, h) > 0) for r in nd], [int(n_by(r, h) > 0) for r in nn])
            o[f"h{h}"] = H
        out["sets"][name] = o
    S = out["sets"]; hp = f"h{primary_h}"
    # Addendum docs/22: the decoy is GK (K86), replacing G2, which failed its premise in the pilot.
    cg = lambda nm: [int(n_by(r, primary_h) > 0) for r in rows if r["arm"] == nm]
    for a_ in ("G1", "G3"):
        if a_ in S and "GK" in S:
            out[f"{a_}_minus_GK_global_effect_any"] = did(cg(f"{a_}_global_D"), cg(f"{a_}_global_none"), cg("GK_global_D"), cg("GK_global_none"))
    if "G1" in S and "G3" in S:
        g1, g3 = S["G1"][hp]["global"]["any_reached"], S["G3"][hp]["global"]["any_reached"]
        n1, n3 = S["G1"][hp]["niche"]["any_reached"], S["G3"][hp]["niche"]["any_reached"]
        if g1["lo"] > 0 and g3["diff"] > 0:
            v = "correction facilitates search under global selection when search concentrates on a responder"
            if out.get("G1_minus_GK_global_effect_any", {}).get("lo", -1) > 0:
                v += "; the global correction effect tracks target identity"
        elif g1["lo"] <= 0 <= g1["hi"] and g3["lo"] <= 0 <= g3["hi"] and g1["hi"] < n1["diff"] and g3["hi"] < n3["diff"]:
            v = "consistent with lineage preservation being required"
        else:
            v = "undetermined"
        out["verdict_by_plan"] = v
    json.dump(out, open(os.path.join(REV, "outputs", "G_results.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "pilot":
        print(json.dumps(pilot(), indent=1))
    else:
        print(json.dumps(confirm(int(sys.argv[2])), indent=1))
