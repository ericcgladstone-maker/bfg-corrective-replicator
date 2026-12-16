"""Iteration 4, values added after the precision review R15 (post hoc, existing data only).
Writes outputs/precision_it4.json:
 F_decline: change in the correction difference from generation 500 (and 1,250) to 3,000, from per-run changes
 F_gap_1250: difference in mean targets reached by generation 1,250 (first attainment < 1,250) and by 1,251
 stall: runs ending one valid wrong word short, of all runs and of stalled runs (Block B single targets)
 lineage_class2: target-word restoration shares on lines of descent versus all retained offspring (Dec 11 a1)
 inert_target_words: active reference-target words that the corrector can never produce or replace
 honourable_candidates: candidate list for 'honourable' under dictionary U"""
import json, os, sys, statistics as st
from it2lib import load, REV, newcombe, diff

out = {}
F = load("F")
D = [r for r in F if r["arm"] == "D"]; N = [r for r in F if r["arm"] == "none"]
cnt = lambda r, g: sum(1 for v in r["first"].values() if v < g)
for g0 in (500, 1250):
    out[f"F_decline_{g0}_to_3000"] = diff([cnt(r, g0) - cnt(r, 3000) for r in D], [cnt(r, g0) - cnt(r, 3000) for r in N])
for g in (500, 1250, 1251, 3000):
    out[f"F_diff_by_{g}"] = diff([cnt(r, g) for r in D], [cnt(r, g) for r in N])

T = json.load(open(os.path.join(REV, "outputs", "traps_B.json")))["summary"]
stalled = {a: sum(T[f"B|{a}"][k] for k in ("misaligned", "one_word_nonword", "one_word_valid", "several_words")) for a in ("D", "none")}
ov = {a: int(T[f"B|{a}"]["one_word_valid"]) for a in ("D", "none")}
out["stall"] = {"stalled": stalled, "one_word_valid": ov,
                "of_all_400": newcombe(ov["D"], 400, ov["none"], 400),
                "of_stalled": newcombe(ov["D"], int(stalled["D"]), ov["none"], int(stalled["none"]))}

A = json.load(open(os.path.join(os.path.dirname(REV), "revision_RSOS_2026-12", "outputs", "a1_events.json")))
out["lineage_class_shares"] = {k: {c: {"lod": A[k]["lod_share"].get(c, {}).get("mean"), "bg": A[k]["bg_share"].get(c, {}).get("mean")}
                                   for c in ("1", "2", "3", "4")} for k in ("s0.5_ecm1", "s1.0_ecm1", "s1.5_ecm1")}

sys.path.insert(0, os.path.join(os.path.dirname(REV), "analysis"))
import bfg_stage2 as s2, run_iter2 as ri
ri._init()
W, U = ri._G["W"], ri._G["U"]
targ = ri._G["targets"]
act = sorted(set(w for i in (0, 13, 16, 36, 84) for w in targ[i].split() if len(w) >= 2))
ws, tg = s2.build_index(set(W) - set(act))
import random
random.seed(0)
def cands(word, ws_, tg_):
    seen = set()
    for _ in range(400):
        c = s2.correct_word(word, ws_, tg_)
        seen.add(c)
    return sorted(seen)
inert = [w for w in act if len(w) <= 3]
nocand = [w for w in act if len(w) > 3 and cands(w, ws, tg) == [w]]
out["inert_target_words"] = {"n_active": len(act), "short_le3": inert, "n_short": len(inert),
                             "no_candidate_when_removed": nocand}
wsU, tgU = s2.build_index(set(U))
out["honourable_candidates_U"] = sorted(c for c in cands("honourable", wsU, tgU) if c != "honourable")
json.dump(out, open(os.path.join(REV, "outputs", "precision_it4.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
