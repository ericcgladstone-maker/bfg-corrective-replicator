"""Block B: retention architecture and target identity. Writes outputs/B_results.json."""
import csv, json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from it2lib import load, cell, diff, did, attained, newcombe, km_rmst, REV  # noqa

R = load("B")
S5 = [0, 13, 16, 36, 84]
out = {"multi": {}, "single": {}, "interaction": {}, "per_target_multi": {}, "global_concentration": {}}
x = lambda arm: [r["n500"] for r in cell(R, arm=arm)]
for st in ("S5", "S4"):
    for sel in ("niche", "global"):
        a, b = x(f"{st}_{sel}_D"), x(f"{st}_{sel}_none")
        out["multi"][f"{st}_{sel}"] = diff(a, b)
        out["multi"][f"{st}_{sel}"]["two_plus_D"] = round(sum(v >= 2 for v in a) / len(a), 3)
        out["multi"][f"{st}_{sel}"]["two_plus_none"] = round(sum(v >= 2 for v in b) / len(b), 3)
        pt = {}
        for t in (S5 if st == "S5" else [0, 13, 36, 84]):
            rD, rN = cell(R, arm=f"{st}_{sel}_D"), cell(R, arm=f"{st}_{sel}_none")
            pt[t] = newcombe(sum(attained(rD, t)), len(rD), sum(attained(rN, t)), len(rN))
        out["per_target_multi"][f"{st}_{sel}"] = pt
        # which target is reached first
        for arm in (f"{st}_{sel}_D", f"{st}_{sel}_none"):
            firsts = Counter()
            for r in cell(R, arm=arm):
                if r["first"]:
                    t, g = min(r["first"].items(), key=lambda kv: (kv[1], kv[0]))
                    if g < 500:
                        firsts[t] += 1
            out["global_concentration"].setdefault(arm, {})["first_target_counts"] = dict(firsts)
    out["interaction"][st] = did(x(f"{st}_niche_D"), x(f"{st}_niche_none"), x(f"{st}_global_D"), x(f"{st}_global_none"))
for t in S5:
    rD, rN = cell(R, arm=f"single{t}_D"), cell(R, arm=f"single{t}_none")
    res = {}
    for by in (500, 1000, 1500):
        res[f"by{by}"] = newcombe(sum(attained(rD, t, by)), len(rD), sum(attained(rN, t, by)), len(rN))
    for nm, rr in (("D", rD), ("none", rN)):
        times = [r["first"].get(t, r["gens"]) for r in rr]
        ev = [1 if t in r["first"] else 0 for r in rr]
        res[f"rmst1500_{nm}"] = round(km_rmst(times, ev, 1500)[0], 1)
        res[f"rmst500_{nm}"] = round(km_rmst(times, ev, 500)[0], 1)
    out["single"][t] = res

# survivor concentration over time from thinned per-generation rows (every 10 generations)
conc = defaultdict(lambda: defaultdict(list))
for r in csv.DictReader(open(os.path.join(REV, "data", "B", "per_generation.csv"))):
    if r["arm"].startswith("S"):
        g = int(r["generation"])
        if g in (50, 100, 200, 300, 400, 490):
            conc[r["arm"]][g].append((float(r["max_peak_share"]), int(r["peaks_occupied"])))
for arm, d in conc.items():
    out["global_concentration"].setdefault(arm, {})["by_gen"] = {
        g: {"mean_max_share": round(sum(v[0] for v in vs) / len(vs), 3),
            "mean_peaks_occupied": round(sum(v[1] for v in vs) / len(vs), 2), "n": len(vs)} for g, vs in sorted(d.items())}
json.dump(out, open(os.path.join(REV, "outputs", "B_results.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("multi", "interaction")}, indent=1))
for t, v in out["single"].items():
    print("single", t, v["by500"], "| by1500", v["by1500"]["p1"], v["by1500"]["p2"],
          "| rmst1500", v["rmst1500_D"], v["rmst1500_none"])
for k, v in out["per_target_multi"].items():
    print(k, {t: (d["k1"], d["k2"]) for t, d in v.items()})
for k, v in out["global_concentration"].items():
    print(k, v.get("first_target_counts"), {g: (s["mean_max_share"], s["mean_peaks_occupied"]) for g, s in v.get("by_gen", {}).items() if g in (100, 490)})
