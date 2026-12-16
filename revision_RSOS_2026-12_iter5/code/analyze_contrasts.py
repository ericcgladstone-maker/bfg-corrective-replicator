"""A2 (proofreading), A3 (global selection), A4 (dictionary composition) contrasts.

Reference arms are the seed-identical published runs in data/stage2_run2_v2
(fitness pruning). Intervals: mean +/- 1.96 SE over runs; paired differences use
per-seed differences; difference of differences combines four cell SEs.
Writes outputs/contrasts.json.
"""
import csv, json, math, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
ROOT = os.path.dirname(REV)
V2 = os.path.join(ROOT, "data", "stage2_run2_v2", "stage2_summary.csv")


def rows(path):
    return list(csv.DictReader(open(path))) if os.path.exists(path) else []


def ms(v):
    m = st.mean(v)
    se = st.stdev(v) / math.sqrt(len(v)) if len(v) > 1 else float("nan")
    return {"n": len(v), "mean": round(m, 4), "se": round(se, 4),
            "ci": [round(m - 1.96 * se, 4), round(m + 1.96 * se, 4)]}


def diff(a, b):
    d = a["mean"] - b["mean"]; se = math.hypot(a["se"], b["se"])
    return {"diff": round(d, 4), "se": round(se, 4), "ci": [round(d - 1.96 * se, 4), round(d + 1.96 * se, 4)]}


def paired(xa, xb):
    keys = sorted(set(xa) & set(xb))
    d = [xa[k] - xb[k] for k in keys]
    r = ms(d); r["pairs"] = len(keys); return r


def rep(run_id):
    return int(run_id.rsplit("_", 1)[1])


v2 = [r for r in rows(V2) if r["valley_reaper"] == "top_fitness"]
def ref(sc, ecm):
    return {rep(r["run_id"]): float(r["final_peaks_colonized"]) for r in v2
            if float(r["mutation_scalar"]) == sc and int(r["use_ecm"]) == ecm}

out = {}

# A3: global vs niche
a3 = rows(os.path.join(REV, "data", "a3", "summary.csv"))
if a3:
    res = {}
    for sc in (0.5, 1.0):
        cell = {}
        for ecm in (1, 0):
            g = [float(r["final_peaks_colonized"]) for r in a3
                 if float(r["mutation_scalar"]) == sc and int(r["use_ecm"]) == ecm]
            cell[f"global_ecm{ecm}"] = ms(g)
            cell[f"niche_ecm{ecm}"] = ms(list(ref(sc, ecm).values()))
            cell[f"global_ecm{ecm}_any"] = round(st.mean([1.0 if x >= 1 else 0.0 for x in g]), 3)
        cell["corr_diff_global"] = diff(cell["global_ecm1"], cell["global_ecm0"])
        cell["corr_diff_niche"] = diff(cell["niche_ecm1"], cell["niche_ecm0"])
        dd = cell["corr_diff_niche"]["diff"] - cell["corr_diff_global"]["diff"]
        se = math.hypot(cell["corr_diff_niche"]["se"], cell["corr_diff_global"]["se"])
        cell["diff_of_diffs_niche_minus_global"] = {"diff": round(dd, 4), "se": round(se, 4),
                                                    "ci": [round(dd - 1.96 * se, 4), round(dd + 1.96 * se, 4)]}
        res[str(sc)] = cell
    # pooled over the two multipliers (equal weight)
    pool = {}
    for arch, src in (("global", None), ("niche", None)):
        for ecm in (1, 0):
            if arch == "global":
                v = [float(r["final_peaks_colonized"]) for r in a3 if int(r["use_ecm"]) == ecm]
            else:
                v = list(ref(0.5, ecm).values()) + list(ref(1.0, ecm).values())
            pool[f"{arch}_ecm{ecm}"] = ms(v)
    pool["corr_diff_global"] = diff(pool["global_ecm1"], pool["global_ecm0"])
    pool["corr_diff_niche"] = diff(pool["niche_ecm1"], pool["niche_ecm0"])
    res["pooled"] = pool
    # which peaks reached under global selection
    pk = {}
    for r in a3:
        for k in json.loads(r["per_peak_convergence"]).keys():
            key = f"s{r['mutation_scalar']}_ecm{r['use_ecm']}"
            pk.setdefault(key, {}).setdefault(k, 0); pk[key][k] += 1
    res["peaks_reached_counts"] = pk
    out["A3_global_selection"] = res

# A2: proofreading
a2 = rows(os.path.join(REV, "data", "a2", "summary.csv"))
if a2:
    res = {}
    for sc in (0.5, 1.0):
        pr = {rep(r["run_id"]): float(r["final_peaks_colonized"]) for r in a2 if float(r["mutation_scalar"]) == sc}
        exp = [int(r["offspring_changed_by_corrector"]) / int(r["offspring_total"]) for r in a2
               if float(r["mutation_scalar"]) == sc and r["offspring_changed_by_corrector"]]
        d1, d0 = ref(sc, 1), ref(sc, 0)
        res[str(sc)] = {"proofread": ms(list(pr.values())), "dictionary": ms(list(d1.values())),
                        "none": ms(list(d0.values())),
                        "proof_minus_dict_paired": paired(pr, d1),
                        "proof_minus_none": diff(ms(list(pr.values())), ms(list(d0.values()))),
                        "exposure_share_changed": ms(exp) if exp else None}
    out["A2_proofreading"] = res

# A4: dictionary composition
a4 = rows(os.path.join(REV, "data", "a4", "summary.csv"))
if a4:
    res = {}
    d1, d0 = ref(1.0, 1), ref(1.0, 0)
    res["full_dictionary"] = ms(list(d1.values())); res["none"] = ms(list(d0.values()))
    for f in sorted({float(r["dict_fraction"]) for r in a4}, reverse=True):
        sub = [r for r in a4 if float(r["dict_fraction"]) == f]
        x = {rep(r["run_id"]): float(r["final_peaks_colonized"]) for r in sub}
        exp = [int(r["offspring_changed_by_corrector"]) / int(r["offspring_total"]) for r in sub
               if r["offspring_changed_by_corrector"]]
        byd = {}
        for r in sub:
            byd.setdefault(r["dict_draw"], []).append(float(r["final_peaks_colonized"]))
        res[f"{f:.2f}"] = {"dict_words": sorted({int(r["dict_words"]) for r in sub}),
                          "peaks": ms(list(x.values())),
                          "minus_full_paired": paired(x, d1),
                          "minus_none": diff(ms(list(x.values())), res["none"]),
                          "by_draw": {k: ms(v) for k, v in byd.items()},
                          "exposure_share_changed": ms(exp) if exp else None}
    out["A4_dictionary_composition"] = res

os.makedirs(os.path.join(REV, "outputs"), exist_ok=True)
json.dump(out, open(os.path.join(REV, "outputs", "contrasts.json"), "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])

# A6: target 13 respelled, target-derived dictionary entries removed (addendum A6)
a6 = rows(os.path.join(REV, "data", "a6", "summary.csv"))
if a6:
    res = {}
    for sc in (0.5, 1.0, "pooled"):
        sel = (lambda r: True) if sc == "pooled" else (lambda r, sc=sc: float(r["mutation_scalar"]) == sc)
        e1 = ms([float(r["final_peaks_colonized"]) for r in a6 if sel(r) and int(r["use_ecm"]) == 1])
        e0 = ms([float(r["final_peaks_colonized"]) for r in a6 if sel(r) and int(r["use_ecm"]) == 0])
        scs = (0.5, 1.0) if sc == "pooled" else (sc,)
        p1 = ms([v for s in scs for v in ref(s, 1).values()]); p0 = ms([v for s in scs for v in ref(s, 0).values()])
        d6 = diff(e1, e0); dp = diff(p1, p0)
        dd = d6["diff"] - dp["diff"]; se = math.hypot(d6["se"], dp["se"])
        res[str(sc)] = {"usspell_ecm1": e1, "usspell_ecm0": e0, "corr_diff_usspell": d6,
                        "published_ecm1": p1, "published_ecm0": p0, "corr_diff_published": dp,
                        "usspell_minus_published_diff": {"diff": round(dd, 4), "se": round(se, 4),
                                                         "ci": [round(dd - 1.96 * se, 4), round(dd + 1.96 * se, 4)]}}
    out["A6_unmodified_list"] = res
    json.dump(out, open(os.path.join(REV, "outputs", "contrasts.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
