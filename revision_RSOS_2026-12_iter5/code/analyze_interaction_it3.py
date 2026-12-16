"""Post hoc (iteration 3, not in the plan): restoration x introduction interaction in Block A.
The arms D (restorations and introductions allowed), Ionly (introductions only), Ronly (restorations only), and none
(neither) form a 2 x 2 design with seeds shared across arms (run index NNN). Interaction contrast per seed:
D - Ionly - Ronly + none. Reported with a paired normal interval and, for comparison, an unpaired interval."""
import json, os, statistics as st
from it2lib import load, REV, Z
A = load("A")
for s in ("1.0",):
    by = {}
    for r in A:
        p = r["run_id"].split("|")
        if p[2] != f"s{s}": continue
        by.setdefault(p[3], {})[p[1]] = r["n500"]
    keys = [k for k, v in by.items() if all(a in v for a in ("D", "Ionly", "Ronly", "none"))]
    c = [by[k]["D"] - by[k]["Ionly"] - by[k]["Ronly"] + by[k]["none"] for k in keys]
    m = st.mean(c); se = st.stdev(c) / len(c) ** 0.5
    arms = {a: [by[k][a] for k in keys] for a in ("D", "Ionly", "Ronly", "none")}
    se_u = sum(st.variance(v) / len(v) for v in arms.values()) ** 0.5
    eff = {a: round(st.mean(arms[a]) - st.mean(arms["none"]), 3) for a in ("D", "Ionly", "Ronly")}
    out = {"multiplier": s, "n_seeds": len(keys), "means": {a: round(st.mean(v), 3) for a, v in arms.items()},
           "effects_vs_none": eff, "additive_prediction": round(eff["Ionly"] + eff["Ronly"], 3),
           "interaction": round(m, 3), "paired_lo": round(m - Z * se, 3), "paired_hi": round(m + Z * se, 3),
           "unpaired_lo": round(m - Z * se_u, 3), "unpaired_hi": round(m + Z * se_u, 3)}
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(REV, "outputs", "A_interaction_posthoc.json"), "w"), indent=1)


# Per-target breakdown (added after the iteration 3 verification review R13): first attainment of each
# reference target by generation 500 in each arm, and the seed-paired interaction contrast per target.
from it2lib import newcombe
rows = {}
for r in A:
    p = r["run_id"].split("|")
    if p[2] == "s1.0":
        rows.setdefault(p[3], {})[p[1]] = r
keys = [k for k, v in rows.items() if all(a in v for a in ("D", "Ionly", "Ronly", "none"))]
per = {}
for t in (0, 13, 16, 36, 84):
    hit = {a: [1 if (t in rows[k][a]["first"] and rows[k][a]["first"][t] < 500) else 0 for k in keys] for a in ("D", "Ionly", "Ronly", "none")}
    c = [hit["D"][j] - hit["Ionly"][j] - hit["Ronly"][j] + hit["none"][j] for j in range(len(keys))]
    m = st.mean(c); se = st.stdev(c) / len(c) ** 0.5
    per[t] = {"counts": {a: sum(v) for a, v in hit.items()}, "n": len(keys),
              "interaction": round(m, 3), "lo": round(m - Z * se, 3), "hi": round(m + Z * se, 3),
              "Ionly_vs_none": newcombe(sum(hit["Ionly"]), len(keys), sum(hit["none"]), len(keys)),
              "Ronly_vs_none": newcombe(sum(hit["Ronly"]), len(keys), sum(hit["none"]), len(keys))}
out["per_target"] = per
print(json.dumps(per, indent=1))
json.dump(out, open(os.path.join(REV, "outputs", "A_interaction_posthoc.json"), "w"), indent=1)
