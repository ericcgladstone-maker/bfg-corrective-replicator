"""Per-peak first-colonization counts (existing headline data and revision arms).
Peak order is the close-cluster order [0, 13, 16, 36, 84]; peak 1 is target 13."""
import csv, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE); ROOT = os.path.dirname(REV)
out = {}
def tally(rows, key):
    c = collections.defaultdict(lambda: [0] * 5); n = collections.Counter()
    for r in rows:
        k = key(r); n[k] += 1
        for p in json.loads(r["per_peak_convergence"] or "{}"):
            c[k][int(p)] += 1
    return {k: {"runs": n[k], "per_peak": c[k], "total": sum(c[k])} for k in sorted(n)}
H = []
for f in ("stage2_run2_fixed", "stage2_run2_v2"):
    H += list(csv.DictReader(open(os.path.join(ROOT, "data", f, "stage2_summary.csv"))))
H = [r for r in H if r.get("valley_reaper", "top_fitness") in ("top_fitness", "random")]
out["headline_pooled"] = tally(H, lambda r: f"ecm{r['use_ecm']}")
out["headline_by_multiplier"] = tally(H, lambda r: f"s{float(r['mutation_scalar'])}_ecm{r['use_ecm']}")
for a in ("a2", "a3", "a4", "a6"):
    p = os.path.join(REV, "data", a, "summary.csv")
    if os.path.exists(p):
        rows = list(csv.DictReader(open(p)))
        out[a] = tally(rows, lambda r: f"{r['arm']}_s{r['mutation_scalar']}_ecm{r['use_ecm']}_f{r['dict_fraction']}")
json.dump(out, open(os.path.join(REV, "outputs", "perpeak.json"), "w"), indent=1)
for k, v in out.items():
    print(k)
    for kk, vv in v.items():
        print("  ", kk, vv["runs"], vv["per_peak"], vv["total"])
