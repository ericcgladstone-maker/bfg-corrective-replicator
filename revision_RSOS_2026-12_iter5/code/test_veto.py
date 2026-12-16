"""V0 gates 3 and 4: unit tests of the veto corrector and the recognize-only dictionary.
Writes outputs/V0_unit_tests.json."""
import contextlib, io, json, os, random, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_iter2 as ri  # noqa
import bfg_iter2 as bi  # noqa
s2 = bi.s2

with contextlib.redirect_stdout(io.StringIO()):
    ri._init()
T = ri._G["targets"]
peaks = [T[i] for i in (0, 13, 16, 36, 84)]
ws, tg, _, _ = ri.get_dict({"base": "W"}, peaks)
tw = set(w for p in peaks for w in p.split())
rng = random.Random(7)
random.seed(3)
parents = [s2.mutate(p, 2.0) for p in peaks for _ in range(60)]
cases = [(s2.mutate(p, 2.0), p) for p in parents for _ in range(4)]
res = {}

# (a) veto None reproduces bfg_stage2.correct: same string and same RNG state afterwards
ok = True
for m, p in cases:
    sd = rng.randrange(1 << 30)
    random.seed(sd); a = s2.correct(m, ws, tg); sa = random.getstate()
    random.seed(sd); b = bi.make_corrector(None, ws, tg, tw, defaultdict(int))(m, p); sb = random.getstate()
    ok &= (a == b and sa == sb)
res["veto_none_equals_reference"] = ok

# (b),(c) each veto: RNG state identical to reference; output differs from reference only at vetoed words,
# where the mutant's word is kept; vetoed words satisfy the veto predicate; counters add up
for veto in bi.VETOES[1:]:
    ok = True; nveto = 0
    for m, p in cases:
        sd = rng.randrange(1 << 30)
        random.seed(sd); ref = s2.correct(m, ws, tg); sref = random.getstate()
        cnt = defaultdict(int)
        random.seed(sd); out = bi.make_corrector(veto, ws, tg, tw, cnt)(m, p); sout = random.getstate()
        ok &= (sref == sout)
        pw = set(p.split(" "))
        if veto == "reversion":
            exp = m if (ref == p and m != p) else ref
            ok &= (out == exp)
            nveto += cnt["reverted_offspring_vetoed"]
            continue
        mw, rw, ow = m.split(" "), ref.split(" "), out.split(" ")
        ok &= (len(mw) == len(rw) == len(ow))
        nv = 0
        for a, r, o in zip(mw, rw, ow):
            if r == a:
                ok &= (o == a)
            elif o == a:   # vetoed
                nv += 1
                inp, ist = r in pw, r in tw
                pred = {"novel": not inp, "restore": inp, "target_novel": (not inp) and ist,
                        "nontarget_novel": (not inp) and not ist}[veto]
                ok &= pred
            else:
                ok &= (o == r)
        ok &= (nv == cnt["vetoed"])
        nveto += nv
    res[f"veto_{veto}"] = {"pass": ok, "vetoes_exercised": nveto}

# (d) recognize-only dictionary
rem = ["honourable", "noble", "brutus", "first"]
ws2, tg2, _, _ = ri.get_dict({"base": "W", "remove": rem, "mode": "recognize"}, peaks)
idx_words = set(w for lst in tg2.values() for w in lst)
s2._correction_cache.clear()
produced = set()
random.seed(5)
for _ in range(3000):
    for w0 in rem:
        m = s2.mutate(w0, 3.0)
        c = s2.correct_word(m, ws2, tg2)
        if c != m:
            produced.add(c)
res["recognize_only"] = {"removed_words_still_members": all(w in ws2 for w in rem),
                         "removed_words_absent_from_index": not (set(rem) & idx_words),
                         "removed_words_never_produced": not (set(rem) & produced),
                         "left_unchanged_when_present": all(s2.correct_word(w, ws2, tg2) == w for w in rem)}
ws3, tg3, _, _ = ri.get_dict({"base": "W", "remove": rem, "mode": "reject"}, peaks)
res["reject"] = {"removed_from_membership": all(w not in ws3 for w in rem),
                 "removed_from_index": not (set(rem) & set(w for l in tg3.values() for w in l))}
res["verdict"] = "PASS" if all((v if isinstance(v, bool) else all(x for k, x in v.items() if k != "vetoes_exercised"))
                               for k, v in res.items()) else "FAIL"
json.dump(res, open(os.path.join(ri.REV, "outputs", "V0_unit_tests.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
