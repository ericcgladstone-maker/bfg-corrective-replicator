"""V0 gates 1 and 2: iteration-2 loop versus the reference runs, field by field."""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE); PROJECT = os.path.dirname(REV)
F = ["mean_fitness", "max_fitness", "n_full_fit", "peaks_colonized", "n_in_slot", "n_valley"]
new = list(csv.DictReader(open(os.path.join(REV, "data", "V0", "per_generation.csv"))))
ref = {}
for r in csv.DictReader(open(os.path.join(PROJECT, "data", "stage2_run2_v2", "stage2_per_generation.csv"))):
    if r["valley_reaper"] == "top_fitness":
        ref[("V0ref|" + r["run_id"], int(r["generation"]))] = r
for r in csv.DictReader(open(os.path.join(PROJECT, "revision_RSOS_2026-12", "data", "a3", "per_generation.csv"))):
    ref[("V0glob|" + r["run_id"], int(r["generation"]))] = r
out = {"ref_rows": 0, "ref_mismatch": 0, "glob_rows": 0, "glob_mismatch": 0, "examples": []}
lens = {}
for r in new:
    k = (r["run_id"], int(r["generation"]))
    if not r["run_id"].startswith(("V0ref", "V0glob")):
        continue
    kind = "ref" if r["run_id"].startswith("V0ref") else "glob"
    if k not in ref:
        out[kind + "_mismatch"] += 1; out["examples"].append(["missing", k]); continue
    out[kind + "_rows"] += 1
    if any(float(r[f]) != float(ref[k][f]) for f in F):
        out[kind + "_mismatch"] += 1; out["examples"].append(k)
# run lengths equal to the reference
refl = {}
for (rid, g) in ref: refl[rid] = max(refl.get(rid, -1), g)
newl = {}
for r in new: newl[r["run_id"]] = max(newl.get(r["run_id"], -1), int(r["generation"]))
out["run_length_mismatch"] = [rid for rid in newl if rid in refl and newl[rid] != refl[rid]]
# single-target architecture equivalence: niche vs global rows identical
s = {}
for r in new:
    if "single13" in r["run_id"]:
        arch = "niche" if "niche" in r["run_id"] else "global"
        rep = r["run_id"].split("|")[-1]
        s.setdefault((rep, int(r["generation"])), {})[arch] = tuple(r[f] for f in ["mean_fitness","max_fitness","n_full_fit","peaks_colonized","best_by_peak"])  # slot/valley split differs by construction
out["single_rows"] = len(s)
out["single_mismatch"] = sum(1 for v in s.values() if v.get("niche") != v.get("global"))
out["verdict"] = "PASS" if (out["ref_mismatch"] == out["glob_mismatch"] == out["single_mismatch"] == 0
                            and not out["run_length_mismatch"] and out["ref_rows"] and out["glob_rows"]) else "FAIL"
json.dump(out, open(os.path.join(REV, "outputs", "V0_validation.json"), "w"), indent=1)
print({k: v for k, v in out.items() if k != "examples"}, out["examples"][:5])
