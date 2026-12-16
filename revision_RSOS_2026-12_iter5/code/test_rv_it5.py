"""Comparator-validity tests (docs/30, section 2): REPRO must reproduce archived H/HX rows exactly, and RV with
q = 1 must equal full correction exactly. Reads data/REPRO and data/RVTEST. Writes outputs/RV_validity.json."""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); REV = os.path.dirname(HERE)
F = ("generations_run", "final_peaks_colonized", "per_peak_convergence", "colonization_source", "best_by_peak_500",
     "best_by_peak_final", "best_str_500", "best_str_final", "counts", "offspring_total", "seed")
L = lambda b: {r["run_id"]: r for r in csv.DictReader(open(os.path.join(REV, "data", b, "summary.csv")))}
arch = {**L("H"), **L("HX")}
rep = L("REPRO")
mism = [rid for rid, r in rep.items() if any(r[f] != arch[rid][f] for f in F)]
rv = L("RVTEST")
q1 = []
for rid, r in rv.items():
    if r["rv_q"] in ("1.0", "1"):
        nm = r["arm"].split("_")[0]; k = rid.split("|")[-1]
        d = arch[f"{'HX' if nm == 'HA' else 'H'}|{nm}_D|s1.0|{k}"]
        q1.append((rid, all(r[f] == d[f] for f in F)))
out = {"repro_n": len(rep), "repro_mismatches": mism, "q1_n": len(q1), "q1_all_equal": all(x for _, x in q1),
       "q1": q1, "pass": len(rep) == 56 and not mism and len(q1) == 4 and all(x for _, x in q1)}
json.dump(out, open(os.path.join(REV, "outputs", "RV_validity.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "q1"}))
