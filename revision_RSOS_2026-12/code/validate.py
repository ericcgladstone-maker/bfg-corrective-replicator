"""Validation gate V1: compare re-executed runs with the seed-identical published runs.

Usage: python3 validate.py <revision data dir> [reference data dir (default data/stage2_run2_v2)]
Compares every per-generation row present in the new output with the reference run's row for
the same run_id and generation, and (for runs that reached their natural end) the run summary.
Writes a JSON report next to the new data and prints a one-line verdict.
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
FIELDS = ["mean_fitness", "max_fitness", "n_full_fit", "peaks_colonized", "n_in_slot", "n_valley"]


def main():
    new_dir = sys.argv[1]
    ref_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PROJECT, "data", "stage2_run2_v2")
    ref = {}
    for r in csv.DictReader(open(os.path.join(ref_dir, "stage2_per_generation.csv"))):
        if r.get("valley_reaper", "top_fitness") != "top_fitness":
            continue
        ref[(r["run_id"], int(r["generation"]))] = r
    refsum = {r["run_id"]: r for r in csv.DictReader(open(os.path.join(ref_dir, "stage2_summary.csv")))}
    newsum = {r["run_id"]: r for r in csv.DictReader(open(os.path.join(new_dir, "summary.csv")))}
    n_rows = n_bad = 0
    bad = []
    for r in csv.DictReader(open(os.path.join(new_dir, "per_generation.csv"))):
        key = (r["run_id"], int(r["generation"]))
        if key not in ref:
            bad.append({"missing_in_reference": key}); n_bad += 1; continue
        n_rows += 1
        for f in FIELDS:
            if float(r[f]) != float(ref[key][f]):
                n_bad += 1
                bad.append({"key": key, "field": f, "new": r[f], "ref": ref[key][f]})
                break
    n_sum = n_sum_bad = 0
    for rid, s in newsum.items():
        rs = refsum.get(rid)
        if rs is None:
            continue
        if int(s["generations_run"]) != int(rs["generations_run"]):
            continue  # truncated validation run; row comparison above covers it
        n_sum += 1
        for f in ["final_peaks_colonized", "per_peak_convergence", "colonization_source"]:
            a, b = s[f], rs[f]
            if f != "final_peaks_colonized":
                a, b = json.loads(a), json.loads(b)
            else:
                a, b = int(a), int(b)
            if a != b:
                n_sum_bad += 1
                bad.append({"run": rid, "field": f, "new": a, "ref": b})
    report = {"new_dir": new_dir, "ref_dir": ref_dir, "rows_compared": n_rows, "row_mismatches": n_bad,
              "summaries_compared": n_sum, "summary_mismatches": n_sum_bad, "examples": bad[:20],
              "verdict": "PASS" if (n_bad == 0 and n_sum_bad == 0 and n_rows > 0) else "FAIL"}
    json.dump(report, open(os.path.join(new_dir, "validation_report.json"), "w"), indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != "examples"}))
    if bad:
        print(bad[:5])


if __name__ == "__main__":
    main()
