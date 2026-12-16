"""Performance-only replacement for bfg_stage2.correct_word (iteration 2).

Produces the identical candidate list for every word (same trigram candidate set, same
similarity expression (lmax - d) / lmax compared with the same threshold, same ordering by
(similarity, word) descending, same top-10 cut) and the identical use of the module cache
(bfg_stage2._correction_cache, same 60,000-entry clearing rule) and of random.choice, so the
random stream and all outputs are unchanged. Only the arithmetic is vectorized (numpy +
rapidfuzz.process.cdist). bfg_stage2.py itself is not modified: install() rebinds
bfg_stage2.correct_word in the running process. Equivalence is checked by
test_fastcorrect.py and by re-running validation gate V0.
"""
import random
import numpy as np
from rapidfuzz import process
from rapidfuzz.distance import Levenshtein

import bfg_stage2 as s2

_IDX = {}
_WNP = [None]  # id(tg_idx) -> (words array, lens array, trigram -> np.int32 index array)


def _prep(tg_idx):
    key = id(tg_idx)
    if key in _IDX:
        return _IDX[key]
    words = sorted(set(w for lst in tg_idx.values() for w in lst))
    pos = {w: i for i, w in enumerate(words)}
    lens = np.fromiter((len(w) for w in words), dtype=np.int64, count=len(words))
    tmap = {}
    for t, lst in tg_idx.items():
        a = np.fromiter((pos[w] for w in lst), dtype=np.int32, count=len(lst))
        a = a[np.argsort(lens[a], kind="stable")]
        tmap[t] = (a, lens[a])
    _IDX.clear()
    _WNP[0] = np.array(words, dtype=object)
    _IDX[key] = (words, lens, tmap, tg_idx)  # keep tg_idx alive so id() stays unique
    return _IDX[key]


_MEMO = {"key": None, "d": {}}


def candidates(w, tg_idx):
    """Memoized per dictionary index. Candidate lists depend only on (w, dictionary), so the memo
    changes speed only."""
    if _MEMO["key"] != id(tg_idx) or len(_MEMO["d"]) > 3_000_000:
        _MEMO["key"], _MEMO["d"] = id(tg_idx), {}
    d = _MEMO["d"]
    r = d.get(w)
    if r is None:
        r = d[w] = _candidates(w, tg_idx)
    return r


def _candidates(w, tg_idx):
    words, lens, tmap, _ = _prep(tg_idx)
    n = len(w)
    thr = s2.SIMILARITY_THRESHOLD
    # generous length window (one character wider than the exact prefilter on each side);
    # the exact prefilter below decides membership
    lo, hi = int(np.floor(n * thr)) - 1, int(np.ceil(n / thr)) + 1
    arrs = []
    for t in set(s2.get_trigrams(w)):
        if t in tmap:
            a, la = tmap[t]
            i, j = np.searchsorted(la, lo, "left"), np.searchsorted(la, hi, "right")
            if j > i:
                arrs.append(a[i:j])
    if not arrs:
        return []
    ids = np.unique(np.concatenate(arrs))
    L = lens[ids]
    lmax = np.maximum(L, n)
    # the original's length prefilter (an optimization implied by the similarity test)
    keep = ((lmax - np.abs(n - L)) / lmax) >= thr
    ids, lmax = ids[keep], lmax[keep]
    if len(ids) == 0:
        return []
    cw = _WNP[0][ids]
    # distances above this generous cutoff are reported as cutoff + 1 and fail the exact test below
    cut = int(np.ceil(int(lmax.max()) * (1 - thr))) + 1
    d = process.cdist([w], cw, scorer=Levenshtein.distance, score_cutoff=cut, workers=1)[0].astype(np.int64)
    sim = (lmax - d) / lmax
    ok = np.nonzero(sim >= thr)[0]
    res = sorted(((float(sim[k]), cw[k]) for k in ok), reverse=True)
    return [c for _, c in res[:10]]


def correct_word(w, word_set, tg_idx):
    if not w or len(w) < 2:
        return w
    if w in word_set:
        return w
    cache = s2._correction_cache
    if w in cache:
        cands = cache[w]
        return random.choice(cands) if cands else w
    cands = list(candidates(w, tg_idx))
    if len(cache) > 60000:
        cache.clear()
    cache[w] = cands if cands else None
    return random.choice(cands) if cands else w


ORIGINAL = s2.correct_word


def install():
    s2.correct_word = correct_word
