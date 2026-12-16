"""Iteration 2, block 0: descriptive characterization of the 100-target pool.

Computed before any iteration-2 simulation and used only to define sampling frames and
pre-specified covariates. Nothing here depends on simulation outcomes.

Per target: length, word counts, dictionary coverage under the full embedded dictionary (W) and
under the unaugmented general dictionary (U = W restricted to entries of the unmodified Java list
en-US.dic.orig), similarity of the best seed, and a word-level correctability index.

Correctability of a target word w under dictionary D is the probability that a single
mutation event inside w (substitution, deletion, or insertion, weighted by the model's base
rates) produces an offspring word that the corrector maps back to w. Mutants that are
dictionary words or shorter than two characters are not corrected and contribute zero.
A second index, lateral, is the probability that the corrector maps the mutant to a different
word. Both use the unchanged corrector (bfg_stage2.correct_word candidate rule) and compute
exact probabilities (1/|candidates|) rather than sampling, so no random numbers are drawn.

Also writes a normalization check (CAUTION.md): every seed, target, and dictionary entry is
tested for characters outside the lowercase alphabet the mutation operator treats as letters.
Writes outputs/target_features.json and outputs/normalization_check.json.
"""
import json, os, sys, zipfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(HERE)
PROJECT = os.path.dirname(REV)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PROJECT, "analysis"))
import bfg_stage2 as s2  # noqa
import run_stage2 as r2  # noqa
import dictionary_provenance as dp  # noqa

VC = s2.VALID_CHARS
R = s2.BASE_RATES
_G = {}


def load_U(W):
    z = zipfile.ZipFile(os.path.join(PROJECT, "archive", "original_java", "BFG-master.zip"))
    orig = set(x.lower() for x in dp.read_list(z, "BFG-master/BFG/en-US.dic.orig"))
    return set(W) & orig


def cands_for(m, ws, tg):
    """Exact candidate list of bfg_stage2.correct_word without the random choice."""
    if not m or len(m) < 2 or m in ws:
        return None
    wtgs = set(s2.get_trigrams(m))
    cc = set()
    for t in wtgs:
        if t in tg:
            cc.update(tg[t])
    n = len(m)
    res = []
    for cw in cc:
        lmax = max(n, len(cw))
        if (lmax - abs(n - len(cw))) / lmax < s2.SIMILARITY_THRESHOLD:
            continue
        sim = (lmax - s2.levenshtein(m, cw)) / lmax
        if sim >= s2.SIMILARITY_THRESHOLD:
            res.append((sim, cw))
    res.sort(reverse=True)
    return [cw for _, cw in res[:10]]


def single_edits(w):
    """(mutant, weight) for every single substitution, deletion and insertion inside w."""
    out = []
    ps, pd, pi = R["sub"], R["del"], R["ins"]
    for i, c in enumerate(w):
        for a in VC:
            if a != c:
                out.append((w[:i] + a + w[i + 1:], ps / len(VC)))
        out.append((w[:i] + w[i + 1:], pd))
    for i in range(len(w) + 1):
        for a in VC:
            out.append((w[:i] + a + w[i:], pi / len(VC)))
    return out


def _init(payload):
    _G.update(payload)
    _G["idx"] = {k: s2.build_index(v) for k, v in payload["dicts"].items()}


def word_job(w):
    res = {}
    for k, (ws, tg) in _G["idx"].items():
        tot = back = lat = realword = short = nocand = 0.0
        for m, wt in single_edits(w):
            tot += wt
            if len(m) < 2:
                short += wt
                continue
            if m in ws:
                realword += wt
                continue
            c = cands_for(m, ws, tg)
            if not c:
                nocand += wt
                continue
            back += wt * (c.count(w) / len(c))
            lat += wt * (sum(1 for x in c if x != w) / len(c))
        res[k] = {"in_dict": w in ws, "restore": back / tot, "lateral": lat / tot,
                  "realword": realword / tot, "nocand": nocand / tot, "short": short / tot}
    return w, res


def main():
    W, _, seeds, targets = r2.load_real_data()
    U = load_U(W)
    # ---- normalization check (CAUTION.md) ----
    letters = set("abcdefghijklmnopqrstuvwxyz-'")
    def bad(s, allow_space=True):
        return sorted(set(ch for ch in s if ch not in letters and not (allow_space and ch == " ")))
    norm = {
        "seeds_with_nonletter_chars": {i: bad(s) for i, s in enumerate(seeds) if bad(s)},
        "targets_with_nonletter_chars": {i: bad(t) for i, t in enumerate(targets) if bad(t)},
        "seeds_not_lowercase": [i for i, s in enumerate(seeds) if s != s.lower()],
        "targets_not_lowercase": [i for i, t in enumerate(targets) if t != t.lower()],
        "dict_W_entries_not_lowercase": sorted(x for x in W if x != x.lower())[:50],
        "dict_W_entries_with_non_ascii_letters": len([x for x in W if bad(x, False)]),
        "dict_U_entries_with_non_ascii_letters": len([x for x in U if bad(x, False)]),
        "dict_W_non_ascii_examples": sorted(x for x in W if bad(x, False))[:20],
        "targets_with_double_or_edge_spaces": [i for i, t in enumerate(targets)
                                                if "  " in t or t != t.strip()],
        "W_size": len(W), "U_size": len(U),
    }
    norm["verdict"] = ("PASS" if not (norm["seeds_with_nonletter_chars"] or norm["targets_with_nonletter_chars"]
                                      or norm["seeds_not_lowercase"] or norm["targets_not_lowercase"]
                                      or norm["dict_W_entries_not_lowercase"]
                                      or norm["targets_with_double_or_edge_spaces"]) else "CHECK")
    json.dump(norm, open(os.path.join(REV, "outputs", "normalization_check.json"), "w"), indent=2)
    print("normalization:", norm["verdict"], "non-ascii dict entries W/U:",
          norm["dict_W_entries_with_non_ascii_letters"], norm["dict_U_entries_with_non_ascii_letters"])

    tw = sorted(set(w for t in targets for w in t.split() if len(w) >= 2))
    with Pool(10, initializer=_init, initargs=({"dicts": {"W": W, "U": U}},)) as p:
        wres = dict(p.map(word_job, tw, chunksize=4))

    feats = []
    for i, t in enumerate(targets):
        words = t.split()
        dw = sorted(set(words))
        elig = [w for w in dw if len(w) >= 2]
        f = {"idx": i, "target": t, "n_chars": len(t), "n_words": len(words), "n_distinct": len(dw),
             "mean_word_len": sum(map(len, words)) / len(words),
             "n_single_letter_words": sum(1 for w in words if len(w) < 2)}
        for k, D in (("W", W), ("U", U)):
            miss = [w for w in dw if w not in D]
            f[f"missing_{k}"] = miss
            f[f"n_missing_{k}"] = len(miss)
            rs = [wres[w][k]["restore"] for w in elig]
            ls = [wres[w][k]["lateral"] for w in elig]
            f[f"restore_mean_{k}"] = sum(rs) / len(rs)
            f[f"restore_min_{k}"] = min(rs)
            f[f"lateral_mean_{k}"] = sum(ls) / len(ls)
            f[f"realword_mean_{k}"] = sum(wres[w][k]["realword"] for w in elig) / len(elig)
        sc = [s2._score_against(s, t, set(words)) for s in seeds]
        f["best_seed_fitness"] = max(sc)
        f["best_seed_char_sim"] = max((max(len(s), len(t)) - s2.levenshtein(s, t)) / max(len(s), len(t))
                                      for s in seeds)
        f["best_seed_idx"] = max(range(len(seeds)), key=lambda j: sc[j])
        feats.append(f)
    out = {"features": feats, "word_level": wres,
           "notes": "restore/lateral: probability over single in-word mutation events (rate-weighted) "
                    "that the corrector returns the original word / a different word."}
    json.dump(out, open(os.path.join(REV, "outputs", "target_features.json"), "w"), indent=1)
    for f in feats:
        if f["idx"] in (0, 13, 16, 36, 84):
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in f.items()
                   if k not in ("target",)})


if __name__ == "__main__":
    main()
