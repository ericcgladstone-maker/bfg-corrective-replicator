"""Blocks D (character-only fitness), E (dictionary coverage and composition), F (extended horizon).
Writes outputs/D_results.json, E_results.json, F_results.json for whichever blocks have data."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from it2lib import load, cell, diff, did, attained, newcombe, frac_retained, km_rmst, REV  # noqa

S5 = [0, 13, 16, 36, 84]
have = lambda b: os.path.exists(os.path.join(REV, "data", b, "summary.csv"))
A = load("A") if have("A") else []
B = load("B") if have("B") else []
x = lambda rows: [r["n500"] for r in rows]

if have("D"):
    D = load("D")
    out = {}
    for sc in (1.0, 0.5):
        f = lambda r, s=sc: r == s
        cD, cN = cell(D, arm="S5char_D", sc=f), cell(D, arm="S5char_none", sc=f)
        sD, sN = cell(A, arm="D", sc=f), cell(A, arm="none", sc=f)
        o = {"char": diff(x(cD), x(cN)), "standard_blockA": diff(x(sD), x(sN)) if sD else None}
        if sD:
            o["char_minus_standard_effect"] = did(x(cD), x(cN), x(sD), x(sN))
        o["per_target_char"] = {t: (sum(attained(cD, t)), sum(attained(cN, t))) for t in S5}
        o["per_target_standard"] = {t: (sum(attained(sD, t)), sum(attained(sN, t))) for t in S5} if sD else None
        out[str(sc)] = o
    for t in (13, 16):
        cD, cN = cell(D, arm=f"single{t}char_D"), cell(D, arm=f"single{t}char_none")
        o = {}
        for by in (500, 1500):
            o[f"char_by{by}"] = newcombe(sum(attained(cD, t, by)), len(cD), sum(attained(cN, t, by)), len(cN))
            sD, sN = cell(B, arm=f"single{t}_D"), cell(B, arm=f"single{t}_none")
            if sD:
                o[f"standard_by{by}"] = newcombe(sum(attained(sD, t, by)), len(sD), sum(attained(sN, t, by)), len(sN))
        out[f"single{t}"] = o
    json.dump(out, open(os.path.join(REV, "outputs", "D_results.json"), "w"), indent=1)
    print("D", json.dumps(out, indent=1)[:3000])

if have("E"):
    E = load("E")
    out = {}
    for sc in (1.0, 0.5):
        f = lambda r, s=sc: r == s
        aD, aN = cell(A, arm="D", sc=f), cell(A, arm="none", sc=f)
        res = {}
        arms = sorted(set(r["arm"] for r in E if r["sc"] == sc))
        for arm in arms:
            rr = cell(E, arm=arm, sc=f)
            reps = set(int(r["run_id"].split("|")[-1]) for r in rr)
            dref = [r for r in aD if int(r["run_id"].split("|")[-1]) in reps]  # same seeds
            nref = [r for r in aN if int(r["run_id"].split("|")[-1]) in reps]
            o = {"n": len(rr), "vs_none": diff(x(rr), x(nref)), "vs_D": diff(x(rr), x(dref)),
                 "frac_retained": frac_retained(x(rr), x(dref), x(nref), seed=f"it2|E|{sc}|{arm}"),
                 "per_target": {t: sum(attained(rr, t)) for t in S5},
                 "counts_per_run": {k: round(sum(r["counts_d"].get(k, 0) for r in rr) / len(rr), 1)
                                    for k in ("restore", "intro_target", "intro_nontarget")},
                 "dict_words": sorted(set(int(r["dict_words"]) for r in rr))[:3]}
            res[arm] = o
        if aD:
            res["_reference"] = {"D_mean": round(sum(x(aD)) / len(aD), 3), "none_mean": round(sum(x(aN)) / len(aN), 3),
                                 "D_counts_per_run": {k: round(sum(r["counts_d"].get(k, 0) for r in aD) / len(aD), 1)
                                                      for k in ("restore", "intro_target", "intro_nontarget")}}
        # reject minus recognize at each q
        for q in (0.25, 0.5, 1.0):
            a, b = cell(E, arm=f"E1_q{q}_reject", sc=f), cell(E, arm=f"E1_q{q}_recognize", sc=f)
            if a and b:
                res[f"reject_minus_recognize_q{q}"] = diff(x(a), x(b))
        # per-target attainment versus fraction of that target's words removed (E1, both modes)
        import json as _j
        tw = {}
        from it2lib import load as _l  # noqa
        feats = _j.load(open(os.path.join(REV, "outputs", "target_features.json")))["features"]
        for t in S5:
            tw[t] = set(w for w in feats[t]["target"].split() if len(w) >= 2)
        bins = {}
        for r in E:
            if r["sc"] != sc or not r["arm"].startswith("E1"):
                continue
            rem = set(_j.loads(r["dict"]).get("remove", []))
            mode = "reject" if "reject" in r["arm"] else "recognize"
            for t in S5:
                fr = len(tw[t] & rem) / len(tw[t])
                key = f"{mode}|{'0' if fr == 0 else '<=1/3' if fr <= 1/3 else '<=2/3' if fr <= 2/3 else '>2/3'}"
                k, n = bins.get(key, (0, 0))
                bins[key] = (k + (1 if t in r["first"] and r["first"][t] < 500 else 0), n + 1)
        res["target_attainment_by_fraction_removed"] = {k: {"attained": v[0], "target_runs": v[1],
                                                            "p": round(v[0] / v[1], 3)} for k, v in sorted(bins.items())}
        out[str(sc)] = res
    json.dump(out, open(os.path.join(REV, "outputs", "E_results.json"), "w"), indent=1)
    for sc, res in out.items():
        for arm, o in res.items():
            if isinstance(o, dict) and "vs_none" in o:
                print("E", sc, arm, o["n"], "vs none", o["vs_none"]["diff"], [o["vs_none"]["lo"], o["vs_none"]["hi"]],
                      "vs D", o["vs_D"]["diff"], "ret", o["frac_retained"]["est"], o["per_target"], o["counts_per_run"])
        print({k: v for k, v in res.items() if k.startswith("reject_minus") or k.startswith("target_att")})

if have("F"):
    F = load("F")
    out = {}
    rD, rN = cell(F, arm="D"), cell(F, arm="none")
    for by in (500, 1000, 1500, 2000, 3000):
        cnt = lambda rr: [sum(1 for g in r["first"].values() if g < by) for r in rr]
        out[f"by{by}"] = diff(cnt(rD), cnt(rN))
        out[f"by{by}"]["per_target"] = {t: (sum(attained(rD, t, by)), sum(attained(rN, t, by))) for t in S5}
    mx = (0, None)
    for g in range(0, 3000, 25):
        d = (sum(sum(1 for v in r["first"].values() if v <= g) for r in rD) / len(rD)
             - sum(sum(1 for v in r["first"].values() if v <= g) for r in rN) / len(rN))
        if d > mx[0]:
            mx = (d, g)
    out["max_gap"] = {"gap": round(mx[0], 3), "generation": mx[1]}
    for t in S5:
        for nm, rr in (("D", rD), ("none", rN)):
            times = [r["first"].get(t, r["gens"]) for r in rr]
            ev = [1 if t in r["first"] else 0 for r in rr]
            out.setdefault("rmst3000", {}).setdefault(t, {})[nm] = round(km_rmst(times, ev, 3000)[0], 1)
    json.dump(out, open(os.path.join(REV, "outputs", "F_results.json"), "w"), indent=1)
    print("F", json.dumps(out, indent=1)[:2500])
