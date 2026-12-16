"""Secondary H summaries (plan secondary estimand: arm effects relative to none), computed after the primary
analysis: full correction versus none pooled over sets H0 to H5 (run level, 720 runs per arm, approximate because
targets recur across sets; and sets as units with a t interval on 5 df), and counts of sets with each arm's
interval above zero. Writes outputs/H_secondary.json."""
import json, os, statistics as st
from it2lib import load, REV, Z, diff
T5 = 2.570581835636314
H = json.load(open(os.path.join(REV, "outputs", "H_results.json")))
rows = load("H"); NEW = [f"H{k}" for k in range(6)]
Y = {a: [r["n500"] for r in rows if r["arm"].split("_")[0] in NEW and r["arm"].split("_", 1)[1] == a] for a in ("D", "Ionly", "Ronly", "none")}
out = {"run_level": {a: diff(Y[a], Y["none"]) for a in ("D", "Ionly", "Ronly")}}
for a in ("D", "Ionly", "Ronly"):
    d = [H["per_set"][s]["effects"][a]["diff"] for s in NEW]; m = st.mean(d); se = st.stdev(d) / 6 ** 0.5
    out[f"sets_as_units_{a}"] = {"mean": round(m, 3), "lo": round(m - T5 * se, 3), "hi": round(m + T5 * se, 3), "set_diffs": d,
                                 "n_sets_lo_above_0": sum(H["per_set"][s]["effects"][a]["lo"] > 0 for s in NEW)}
json.dump(out, open(os.path.join(REV, "outputs", "H_secondary.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
