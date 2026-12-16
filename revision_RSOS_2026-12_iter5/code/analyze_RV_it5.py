"""Analysis of the random-veto experiment (docs/30, sections 5 and 6), written before any RV run.
Unrounded values are stored. Writes outputs/RV_results.json."""
import csv, json, os, statistics as st
from it2lib import load, REV, Z
T5 = 2.570581835636314  # t(0.975, 5)
SETS = ["H0", "H1", "H2", "H3", "H4", "H5"]
ARMS = ["D", "Ronly", "Ionly", "none", "RVR", "RVI"]
ACC = ("restore", "intro_target", "intro_nontarget")


def paired(d):
    m = st.mean(d); se = st.stdev(d) / len(d) ** 0.5
    return {"est": m, "se": se, "lo": m - Z * se, "hi": m + Z * se, "n": len(d)}


def pool(ests):
    w = [1 / e["se"] ** 2 for e in ests]
    fe = sum(wi * e["est"] for wi, e in zip(w, ests)) / sum(w); fse = (1 / sum(w)) ** 0.5
    m = st.mean(e["est"] for e in ests); s = st.stdev(e["est"] for e in ests) / len(ests) ** 0.5
    return {"fe": fe, "fe_lo": fe - Z * fse, "fe_hi": fe + Z * fse,
            "unw": m, "unw_lo": m - T5 * s, "unw_hi": m + T5 * s}


def collect():
    by = {}
    for blk in ("H", "HX", "RV"):
        for r in load(blk):
            nm, arm = r["arm"].split("_", 1)
            if nm not in SETS + ["HA"]:
                continue
            by.setdefault(nm, {}).setdefault(r["seed_run_id"], {})[arm] = r
    return by


def mean_fitness_at(blk_rows_pg, gens=(100, 250, 499)):
    out = {}
    for rid, rows in blk_rows_pg.items():
        rows.sort(key=lambda x: x[0]); v = {}
        for g in gens:
            prior = [f for gg, f in rows if gg <= g]
            v[g] = prior[-1] if prior else None
        out[rid] = v
    return out


def main():
    by = collect()
    pg = {}
    for blk in ("H", "HX", "RV"):
        for r in csv.DictReader(open(os.path.join(REV, "data", blk, "per_generation.csv"))):
            pg.setdefault(r["run_id"], []).append((int(r["generation"]), float(r["mean_fitness"])))
    mf = mean_fitness_at(pg)
    res = {"configs": {}}
    for nm in SETS + ["HA"]:
        keys = sorted(k for k, v in by[nm].items() if all(a in v for a in ARMS))
        Y = {a: [by[nm][k][a]["n500"] for k in keys] for a in ARMS}
        Y250 = {a: [sum(1 for g in by[nm][k][a]["first"].values() if g < 250) for k in keys] for a in ARMS}
        c = lambda a, b, Yy=Y: paired([x - y for x, y in zip(Yy[a], Yy[b])])
        exp = {}
        for a in ARMS:
            if a == "none":
                continue
            rs = [by[nm][k][a] for k in keys]; cn = [json.loads(r["counts"]) for r in rs]
            A = sum(sum(x.get(k, 0) for k in ACC) for x in cn); O = sum(int(r["offspring_total"]) for r in rs)
            V = sum(x.get("vetoed", 0) for x in cn)
            e = {"acc_per_offspring": A / O, "accepted": A, "vetoed": V, "offspring": O,
                 "restore_share_accepted": sum(x.get("restore", 0) for x in cn) / A if A else None}
            if a.startswith("RV") or a == "D":
                pr = sum(x.get("restore", 0) + x.get("vetoed_restore", 0) for x in cn)
                e["restore_share_proposed"] = pr / (A + V) if A + V else None
            e["share_accepted_of_proposed"] = A / (A + V) if A + V else None
            exp[a] = e
        exp["ratio_RVR_to_Ronly"] = exp["RVR"]["acc_per_offspring"] / exp["Ronly"]["acc_per_offspring"]
        exp["ratio_RVI_to_Ionly"] = exp["RVI"]["acc_per_offspring"] / exp["Ionly"]["acc_per_offspring"]
        tg = sorted({t for k in keys for a in ARMS for t in by[nm][k][a]["first"]} | set(json.loads(by[nm][keys[0]]["D"]["peaks"])))
        per_t = {str(t): {a: sum(1 for k in keys if t in by[nm][k][a]["first"] and by[nm][k][a]["first"][t] < 500) for a in ARMS} for t in tg}
        fit = {a: {str(g): st.mean(mf[by[nm][k][a]["run_id"]][g] for k in keys if mf.get(by[nm][k][a]["run_id"], {}).get(g) is not None)
                   for g in (100, 250, 499)} for a in ARMS}
        res["configs"][nm] = {
            "n_seeds": len(keys), "means500": {a: st.mean(Y[a]) for a in ARMS}, "means250": {a: st.mean(Y250[a]) for a in ARMS},
            "dR": c("Ronly", "RVR"), "dI": c("Ionly", "RVI"),
            "S1_RVR_none": c("RVR", "none"), "S1_RVI_none": c("RVI", "none"),
            "S2_D_RVR": c("D", "RVR"), "S2_D_RVI": c("D", "RVI"),
            "S3_dR_minus_dI": paired([(a - b) - (cc - d) for a, b, cc, d in zip(Y["Ronly"], Y["RVR"], Y["Ionly"], Y["RVI"])]),
            "dR_250": c("Ronly", "RVR", Y250), "dI_250": c("Ionly", "RVI", Y250),
            "exposure": exp, "per_target_500": per_t, "mean_fitness": fit}
    C = res["configs"]
    res["pooled"] = {k: pool([C[s][k] for s in SETS]) for k in
                     ("dR", "dI", "S1_RVR_none", "S1_RVI_none", "S2_D_RVR", "S2_D_RVI", "S3_dR_minus_dI", "dR_250", "dI_250")}
    pooled_ratio = {}
    for arm, comp in (("RVR", "Ronly"), ("RVI", "Ionly")):
        a = sum(C[s]["exposure"][arm]["accepted"] for s in SETS) / sum(C[s]["exposure"][arm]["offspring"] for s in SETS)
        b = sum(C[s]["exposure"][comp]["accepted"] for s in SETS) / sum(C[s]["exposure"][comp]["offspring"] for s in SETS)
        pooled_ratio[arm] = a / b
    res["pooled_exposure_ratio"] = pooled_ratio
    verdict = {}
    for k, arm in (("dR", "RVR"), ("dI", "RVI")):
        p = res["pooled"][k]; ha = C["HA"][k]
        det = (p["fe_lo"] > 0 and p["unw_lo"] > 0) or (p["fe_hi"] < 0 and p["unw_hi"] < 0)
        side = 1 if p["fe"] > 0 else -1
        v = {"composition_effect_detected": det,
             "holds_in_HA": det and ((ha["lo"] > 0) if side > 0 else (ha["hi"] < 0)),
             "equivalent_within_0.10": p["fe_lo"] > -0.10 and p["fe_hi"] < 0.10,
             "exposure_matched": 0.8 <= pooled_ratio[arm] <= 1.25,
             "signs": [1 if C[s][k]["est"] > 0 else (-1 if C[s][k]["est"] < 0 else 0) for s in SETS]}
        v["label"] = "composition effect detected" if det else ("equivalent within ±0.10" if v["equivalent_within_0.10"] else "undetermined")
        verdict[k] = v
    res["verdict"] = verdict
    json.dump(res, open(os.path.join(REV, "outputs", "RV_results.json"), "w"), indent=1)
    print(json.dumps({"pooled": {k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in res["pooled"].items()},
                      "HA": {k: round(C["HA"][k]["est"], 3) for k in ("dR", "dI")}, "exposure": pooled_ratio, "verdict": verdict}, indent=1))


if __name__ == "__main__":
    main()
