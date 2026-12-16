"""Equivalence of fastcorrect.candidates with bfg_stage2.correct_word's candidate lists."""
import contextlib, io, json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run_iter2 as ri, bfg_iter2 as bi, fastcorrect as fc  # noqa
s2 = bi.s2
with contextlib.redirect_stdout(io.StringIO()):
    ri._init()
T = ri._G["targets"]; S = ri._G["seeds"]
res = {}
for dk in ({"base": "W"}, {"base": "U"}, {"base": "T"}):
    peaks = [T[i] for i in (0, 13, 16, 36, 84)]
    ws, tg, _, _ = ri.get_dict(dk, peaks)
    rng = random.Random(1); random.seed(2)
    words = set()
    src = T + S
    while len(words) < (40000 if dk["base"] != "T" else 20000):
        s = s2.mutate(rng.choice(src), rng.choice([0.5, 1.0, 2.0, 4.0]))
        for w in s.split(" "):
            if w and len(w) >= 2 and w not in ws:
                words.add(w)
    words = sorted(words)
    t0 = time.time(); orig = {}
    for w in words:
        s2._correction_cache.clear(); fc.ORIGINAL(w, ws, tg); orig[w] = s2._correction_cache[w] or []
    t1 = time.time(); fast = {w: fc.candidates(w, tg) for w in words}; t2 = time.time()
    mism = [w for w in words if orig[w] != fast[w]]
    res[dk["base"]] = {"nonwords": len(words), "mismatches": len(mism), "examples": mism[:5],
                       "with_candidates": sum(1 for w in words if orig[w]),
                       "sec_original": round(t1 - t0, 1), "sec_fast": round(t2 - t1, 1)}
    print(dk, res[dk["base"]], flush=True)
res["verdict"] = "PASS" if all(v["mismatches"] == 0 for v in res.values()) else "FAIL"
json.dump(res, open(os.path.join(ri.REV, "outputs", "V0_fastcorrect_equivalence.json"), "w"), indent=1)
print(res["verdict"])
