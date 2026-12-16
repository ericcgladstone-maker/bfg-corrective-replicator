"""Trap diagnosis for single-target runs that did not attain their target.

For each such run, the final best string is aligned with the target word by word (only when the
word counts agree; otherwise the run is classified 'misaligned'). Each mismatched position is
described by: whether the wrong word is a dictionary word, its edit distance to the target word,
and, for dictionary words, the fate under the corrector of the single-edit steps that move it one
edit closer to the target word: returned to the wrong word, turned into the target word, turned
into some other word, or left as a nonword. Probabilities are exact (1/|candidates|), computed
with the unchanged candidate rule, so no random numbers are used.
Usage: python3 analyze_traps.py <block> [<block> ...]. Writes outputs/traps_<blocks>.json.
"""
import contextlib, io, json, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run_iter2 as ri  # noqa
import fastcorrect as fc  # noqa
from it2lib import load, REV  # noqa
s2 = ri.s2


def steps_toward(a, b):
    """All single edits (alphabet of the mutation operator) of a that reduce edit distance to b."""
    d0 = s2.levenshtein(a, b)
    out = set()
    for i in range(len(a) + 1):
        for c in s2.VALID_CHARS:
            out.add(a[:i] + c + a[i:])
            if i < len(a):
                out.add(a[:i] + c + a[i + 1:])
        if i < len(a):
            out.add(a[:i] + a[i + 1:])
    return [m for m in out if m != a and s2.levenshtein(m, b) == d0 - 1]


def fate(m, wrong, right, ws, tg):
    if m in ws:
        return {"word": 1.0}
    if len(m) < 2:
        return {"nonword_kept": 1.0}
    c = fc.candidates(m, tg)
    if not c:
        return {"nonword_kept": 1.0}
    f = Counter()
    for x in c:
        f["back_to_wrong" if x == wrong else "to_target" if x == right else "other_word"] += 1 / len(c)
    return dict(f)


def main(blocks):
    with contextlib.redirect_stdout(io.StringIO()):
        ri._init()
    res = {"runs": [], "summary": {}}
    agg = defaultdict(lambda: defaultdict(float))
    for b in blocks:
        for r in load(b):
            if len(r["peaks_l"]) != 1:
                continue
            t = r["peaks_l"][0]
            if t in r["first"] or not r.get("best_str_final"):
                continue
            resp = {int(k): v for k, v in json.loads(r["respell"]).items()}
            target = resp.get(t, ri._G["targets"][t])
            best = json.loads(r["best_str_final"])[0]
            spec = json.loads(r["dict"])
            ws, tg, _, _ = ri.get_dict(spec, [target])
            arm = "D" if r["use_ecm"] == "1" else "none"
            tw, bw = target.split(" "), best.split(" ")
            rec = {"block": b, "run_id": r["run_id"], "arm": arm, "target": t, "best": best,
                   "fitness": json.loads(r["best_by_peak_final"])[0]}
            if len(tw) != len(bw):
                rec["class"] = "misaligned"
            else:
                mism = []
                for a, c in zip(bw, tw):
                    if a == c:
                        continue
                    e = {"wrong": a, "right": c, "dist": s2.levenshtein(a, c), "wrong_is_word": a in ws}
                    if a in ws and arm == "D":
                        st = steps_toward(a, c)
                        tot = Counter()
                        for m in st:
                            for k, v in fate(m, a, c, ws, tg).items():
                                tot[k] += v / len(st)
                        e["step_fates"] = {k: round(v, 3) for k, v in tot.items()}
                    mism.append(e)
                rec["mismatches"] = mism
                rec["class"] = ("one_word_valid" if len(mism) == 1 and mism[0]["wrong_is_word"] else
                                "one_word_nonword" if len(mism) == 1 else "several_words")
            res["runs"].append(rec)
            agg[f"{b}|{arm}"][rec["class"]] += 1
            for e in rec.get("mismatches", []):
                agg[f"{b}|{arm}"]["wrong_word_dist_" + str(min(e["dist"], 3))] += 1
                agg[f"{b}|{arm}"]["wrong_is_word" if e["wrong_is_word"] else "wrong_is_nonword"] += 1
                for k, v in e.get("step_fates", {}).items():
                    agg[f"{b}|{arm}"]["stepfate_" + k] += v
    res["summary"] = {k: dict(v) for k, v in agg.items()}
    json.dump(res, open(os.path.join(REV, "outputs", f"traps_{'_'.join(blocks)}.json"), "w"), indent=1)
    print(json.dumps(res["summary"], indent=1))
    for rec in res["runs"][:12]:
        print(rec["arm"], rec["target"], rec["class"], [(e["wrong"], e["right"], e.get("step_fates")) for e in rec.get("mismatches", [])])


if __name__ == "__main__":
    main(sys.argv[1:])
